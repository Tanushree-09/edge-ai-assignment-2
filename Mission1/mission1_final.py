"""Mission 1, FINAL.   Run:  python mission1_final.py

Before you run it: close the Arduino Serial Monitor, keep BOTH cables plugged in, press RST on the board.
Takes about 10 to 15 minutes (the 115,200 baud runs are the slow ones).

Every stage is protected: if one stage fails, the error is recorded and the next stage still runs.
All files are re-saved after every stage, so a late failure never costs you earlier results.

Writes, in the folder you run it from:
  mission1_results.csv         every run, with a 'valid' flag (board got every sample, 0 gaps, 0 bad CRC)
  mission1_realtime.csv        real-time table at speed=1 (valid AND time <= 1.05 x audio length)
  mission1_speed_vs_baud.png   plot of VALID runs only
  mission1_features_check.txt  features returned, compute time, bytes per second sent back
  mission1_summary.txt         all the tables for the record, plus any stage that failed
"""
import csv, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from board_link import Board
from team_audio import clip_list, get_clip

TEAM, COM_PORT, USB_PORT, START_BAUD = 7, "COM4", "COM3", 921600
REPEATS = 3
clips = clip_list(TEAM)
rows, rt, errors, feat_lines = [], [], [], []
ports = {}

# ------------------------------------------------------------------ audio and packing
_audio_cache = {}
def audio(fs, seconds):
    if fs not in _audio_cache:
        _audio_cache[fs] = np.concatenate([get_clip(TEAM, cid, fs=fs, antialias=True) for cid, _ in clips[:10]])
    return _audio_cache[fs][: int(seconds * fs)]

def pack(x, fmt):
    if fmt == "f32": return x.astype("<f4").tobytes()
    if fmt == "i16": return np.clip(np.round(x * 32767), -32768, 32767).astype("<i2").tobytes()
    return np.clip(np.round(x * 127), -128, 127).astype(np.int8).tobytes()

# ------------------------------------------------------------------ ports
def close_port(key):
    b = ports.pop(key, None)
    if b is not None:
        try: b.ser.close()
        except Exception: pass

def open_port(key, port, baud=None):
    close_port(key)                       # only one object may hold a port at a time
    ports[key] = Board(port, baud=baud) if baud else Board(port)
    return ports[key]

def set_baud_safe(b, baud):
    for attempt in range(3):
        try:
            b.ser.reset_input_buffer(); time.sleep(0.5)
            b.set_baud(baud)
            return True
        except RuntimeError as e:
            print(f"set_baud({baud}) attempt {attempt + 1} failed: {e}"[:160])
    return False

def drain(b, quiet=4.0, limit=300):
    """Discard whatever the board is still sending (e.g. the backlog of feature frames after a stream the
    slow starter code could not keep up with) until it has been quiet for `quiet` seconds."""
    t_end = time.time() + limit; last = time.time()
    while time.time() < t_end and time.time() - last < quiet:
        n = b.ser.in_waiting
        if n: b.ser.read(n); last = time.time()
        else: time.sleep(0.05)

# ------------------------------------------------------------------ one measured run
def one_run(b, x, fs, fmt, spp, speed):
    payload = pack(x, fmt)
    t0 = time.perf_counter()
    r = b.stream(payload, fs=fs, fmt=fmt, scale=1.0, feat=False, store="none",
                 speed=speed, samples_per_packet=spp)
    wall = time.perf_counter() - t0
    s = r["board"]
    ok = (s["samples"] == len(x)) and s["seq_gaps"] == 0 and s["bad_crc"] == 0
    out = dict(valid=ok, wall_Bps=r["bytes_sent"] / wall, send_Bps=r["bytes_sent"] / r["send_seconds"],
               wall_s=wall, samples=s["samples"], seq_gaps=s["seq_gaps"], bad_crc=s["bad_crc"])
    try: b.ser.reset_input_buffer()
    except Exception: pass
    time.sleep(0.3)                       # let the board settle between runs
    return out

def sweep(b, port, baud, spp, seconds, tag=""):
    x = audio(16000, seconds)
    runs = [one_run(b, x, 16000, "i16", spp, 0) for _ in range(REPEATS + 1)][1:]   # first run is a discarded warm-up
    for i, r in enumerate(runs):
        rows.append(dict(port=port, baud=baud, spp=spp, run=i + 1, expected=len(x), note=tag,
                         **{k: (round(v) if k.endswith("Bps") else v) for k, v in r.items() if k != "wall_s"}))
    good = [r["wall_Bps"] for r in runs if r["valid"]]
    print(f"{port} baud={baud} spp={spp}: valid {len(good)}/{len(runs)}  "
          f"mean valid = {np.mean(good) if good else float('nan'):,.0f} B/s")

def realtime_grid(name, b, spp=320):
    for fs, fmt in ((16000, "f32"), (16000, "i16"), (16000, "i8"), (8000, "i16"), (8000, "i8")):
        x = audio(fs, 5)
        try:
            r = one_run(b, x, fs, fmt, spp, 1.0)
            r.update(port=name, fs=fs, fmt=fmt, audio_s=len(x) / fs)
            r["real_time"] = bool(r["valid"] and r["wall_s"] <= r["audio_s"] * 1.05)
            rt.append({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
            print(name, fs, fmt, "real_time =", r["real_time"], f"({r['wall_s']:.1f}s for {r['audio_s']:.0f}s)")
        except Exception as e:
            print(name, fs, fmt, "FAILED:", repr(e)[:120])

def mean_valid(port, baud, spp, note):
    sel = [r for r in rows if r["port"] == port and r["baud"] == baud and r["spp"] == spp and r["note"] == note]
    v = [r["wall_Bps"] for r in sel if r["valid"]]
    return (float(np.mean(v)) if v else None), len(v), len(sel)

# ------------------------------------------------------------------ saving (called after every stage)
def save_all():
    if rows:
        with open("mission1_results.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    if rt:
        with open("mission1_realtime.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rt[0].keys()); w.writeheader(); w.writerows(rt)
    if feat_lines:
        open("mission1_features_check.txt", "w").write("\n".join(feat_lines))
    # ---- plot: valid runs only ----
    com = {b: mean_valid("COM", b, 320, "")[0] for b in (115200, 921600, 2000000)}
    com = {b: v for b, v in com.items() if v}
    usb = {}
    for s in {r["spp"] for r in rows if r["port"] == "USB" and r["note"] == "packet-size"}:
        m = mean_valid("USB", 0, s, "packet-size")[0]
        if m: usb[s] = m
    if com or usb:
        plt.figure(figsize=(7.5, 4.5))
        if com:
            bs = sorted(com)
            plt.plot(bs, [com[b] for b in bs], "o-", label="COM (valid runs, spp 320)")
            plt.plot(bs, [b / 10 for b in bs], "k--", label="baud / 10 (theory)")
        for m in usb.values(): plt.axhline(m, color="C1", ls=":", lw=0.8)
        if usb:
            top = max(usb, key=usb.get)
            plt.axhline(usb[top], color="C1", label=f"USB best zero-loss (spp {top}): {usb[top]:,.0f} B/s")
        plt.axhline(64000, color="gray", ls="-.", lw=0.8, label="needed: 16 kHz float32 (64,000 B/s)")
        plt.xscale("log"); plt.yscale("log")
        plt.xlabel("baud (COM only; USB has no baud)"); plt.ylabel("bytes per second")
        plt.title("Mission 1: speed vs baud (zero-loss runs only)")
        plt.legend(fontsize=7.5, loc="lower right"); plt.grid(True, which="both", alpha=0.3)
        plt.tight_layout(); plt.savefig("mission1_speed_vs_baud.png", dpi=150); plt.close()
    # ---- summary text ----
    L = ["COM speed vs baud (spp 320, valid runs)", "baud | theory B/s | measured B/s | efficiency | valid runs"]
    for b in (115200, 921600, 2000000):
        m, k, n = mean_valid("COM", b, 320, "")
        L.append(f"{b} | {b // 10} | {m:,.0f} | {m / (b / 10):.0%} | {k}/{n}" if m else f"{b} | {b // 10} | none valid | - | {k}/{n}")
    for port, baud in (("COM", 2000000), ("USB", 0)):
        L += ["", f"{port} packet size (speed=0; baud {baud}): spp | mean valid B/s | valid runs"]
        for s in sorted({r["spp"] for r in rows if r["port"] == port and r["baud"] == baud and r["note"] == "packet-size"}):
            m, k, n = mean_valid(port, baud, s, "packet-size")
            got = [r["samples"] for r in rows if r["port"] == port and r["baud"] == baud and r["spp"] == s and r["note"] == "packet-size"]
            L.append(f"{s} | {f'{m:,.0f}' if m else 'LOSS'} | {k}/{n} | board received (of {rows[0]['expected'] if rows else '?'}): {got}")
    L += ["", "USB baud independence (spp 32): baud | mean valid B/s | valid runs"]
    for b in (9600, 115200, 2000000):
        m, k, n = mean_valid("USB", b, 32, "baud-independence")
        L.append(f"{b} | {f'{m:,.0f}' if m else 'LOSS'} | {k}/{n}")
    L += ["", "Real-time at speed=1 (True = zero loss AND time <= 1.05 x audio)"]
    for r in rt: L.append(f"{r['port']} | {r['fs']} Hz {r['fmt']} | {r['real_time']} | {r['wall_s']} s for {r['audio_s']} s")
    if feat_lines: L += ["", "Features check"] + feat_lines
    if errors: L += ["", "STAGES THAT STOPPED WITH AN ERROR (send these to your helper)"] + errors
    open("mission1_summary.txt", "w").write("\n".join(L))

# ------------------------------------------------------------------ stages
def stage_com():
    """COM: baud ascending (the order that works), real-time grid at each baud, packet size at 2 Mbaud."""
    com = open_port("com", COM_PORT, START_BAUD)
    print(com.info())
    for baud in (115200, 921600, 2000000):
        if not set_baud_safe(com, baud):
            print(f"SKIPPING COM at {baud}: board refused the baud change"); continue
        sweep(com, "COM", baud, 320, 2 if baud == 115200 else 10)
        realtime_grid(f"COM@{baud}", com)
        if baud == 2000000:
            for spp in (8, 64, 320, 1024):
                sweep(com, "COM", 2000000, spp, 10, "packet-size")

def stage_usb_small():
    """USB with small packets (expected loss-free)."""
    usb = open_port("usb", USB_PORT)
    usb.stream(pack(audio(16000, 0.4), "i16"), fs=16000, fmt="i16", feat=False, store="none", speed=1.0)  # warm-up
    for spp in (8, 16, 32, 48):
        sweep(usb, "USB", 0, spp, 10, "packet-size")

def stage_usb_baud():
    """Does the baud passed to the USB port change anything?"""
    for baud in (9600, 115200, 2000000):
        b = open_port("usb", USB_PORT, baud)
        sweep(b, "USB", baud, 32, 10, "baud-independence")

def stage_usb_realtime():
    realtime_grid("USB", open_port("usb", USB_PORT))

def stage_usb_lossy():
    """USB with large packets: these are EXPECTED to lose data, so they run late."""
    b = open_port("usb", USB_PORT)
    for spp in (64, 128, 320, 1024):
        try:
            sweep(b, "USB", 0, spp, 10, "packet-size")
        except Exception as e:
            errors.append(f"USB lossy spp={spp}: {type(e).__name__}: {str(e)[:100]!r}")
            print(f"USB spp={spp} stopped, skipping the larger sizes"); break

def stage_features():
    """Features coming back. LAST, because the starter's feature code is slow and leaves a backlog on the board."""
    b = open_port("usb", USB_PORT)
    print("draining anything the board is still sending (4 s quiet needed)...")
    drain(b)
    x = audio(16000, 3)
    r = b.stream(pack(x, "i16"), fs=16000, fmt="i16", scale=1.0, win=480, hop=320, nfft=512, mels=40,
                 feat=True, store="none", speed=1.0, samples_per_packet=320)
    fe = np.asarray(r["features"]); fps = 16000 / 320
    n_out = fe.shape[1] if fe.ndim == 2 and fe.shape[0] else 40
    frame_bytes = 9 + 8 + 4 * n_out + 4        # header 9 + (first_sample, compute_us) 8 + float32 values + CRC 4
    cu = np.asarray(r["compute_us"], dtype=float)
    lag = np.asarray(r.get("lag_s", []), dtype=float)
    feat_lines[:] = [
        f"stream keys: {sorted(r.keys())}",
        f"features shape {fe.shape} dtype {fe.dtype}; expected {r['expected_features']}, lost {r['lost_features']}",
        f"compute_us mean {cu.mean():.0f} max {cu.max():.0f}" if cu.size else "compute_us: none returned",
        f"lag_s max {lag.max():.2f}" if lag.size else "lag_s: none",
        f"bytes per feature frame {frame_bytes} (the board always sends float32)",
        f"bytes per second sent back at 50 frames/s: {fps * frame_bytes:.0f} B/s",
    ]
    print("\n".join(feat_lines))

def stage(name, fn):
    print(f"\n=== {name} ===")
    try:
        fn()
    except Exception as e:
        msg = f"{name}: {type(e).__name__}: {str(e)[:150]!r}"
        errors.append(msg); print("!!", msg)
    finally:
        for k in list(ports): close_port(k)
        save_all()

if __name__ == "__main__":
    stage("A. COM port: baud sweep, real-time grid, packet size", stage_com)
    stage("B. USB: small packets", stage_usb_small)
    stage("C. USB: baud independence", stage_usb_baud)
    stage("D. USB: real-time grid", stage_usb_realtime)
    stage("E. USB: large packets (data loss expected)", stage_usb_lossy)
    stage("F. Features sent back (last)", stage_features)
    print("\ndone. Files: mission1_results.csv, mission1_realtime.csv, mission1_speed_vs_baud.png, "
          "mission1_features_check.txt, mission1_summary.txt")
    print("Stages with errors:", errors if errors else "none")
    print("Press RST on the board before you start Mission 2.")