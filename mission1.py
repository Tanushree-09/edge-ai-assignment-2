"""Mission 1: The pipe. Run:  python mission1.py
Edit TEAM, COM_PORT, USB_PORT below first."""
import csv, time
import numpy as np
import matplotlib.pyplot as plt
from board_link import Board
from team_audio import clip_list, get_clip

TEAM = 7                 # team number from TEAMS.csv
COM_PORT = "COM4"        # bridge (COM/UART) port, used for uploading
USB_PORT = "COM3"        # native USB port
START_BAUD = 921600      # baud the board starts with on COM (check README / info())
REPEATS = 3              # measured runs per setting (one extra warm-up run is discarded)

# ---- build int16 audio once (16 kHz, filter on, S = 1.0) ----
clips = clip_list(TEAM)
x = np.concatenate([get_clip(TEAM, cid, fs=16000, antialias=True) for cid, _ in clips[:10]])

def make_payload(seconds):
    n = int(seconds * 16000)
    xs = x[:n]
    return np.clip(np.round(xs * 32767), -32768, 32767).astype("<i2").tobytes()

def run(b, payload, spp):
    """One stream with the board only receiving. Returns (B/s by wall clock, B/s by board summary, summary)."""
    t0 = time.perf_counter()
    r = b.stream(payload, fs=16000, fmt="i16", scale=1.0,
                 feat=False, store="none", speed=0, samples_per_packet=spp)
    wall = time.perf_counter() - t0
    wire_bytes = r["bytes_sent"]
    return wire_bytes / wall, wire_bytes / r["send_seconds"], r["board"], r

def measure(b, payload, spp=320):
    wall_rates, send_rates, last = [], [], None
    for i in range(REPEATS + 1):
        w, s, summ, r = run(b, payload, spp)
        if i == 0:
            continue                      # first run is often slower: discard
        wall_rates.append(w); send_rates.append(s); last = summ
    return np.mean(wall_rates), np.std(wall_rates), np.mean(send_rates), last

rows = []
def record(port, baud, spp, mean_wall, std_wall, mean_send, summ):
    rows.append(dict(port=port, baud=baud, spp=spp,
                     wall_Bps=round(mean_wall), wall_std=round(std_wall),
                     send_Bps=round(mean_send),
                     seq_gaps=summ["seq_gaps"], bad_crc=summ["bad_crc"],
                     board_samples=summ["samples"]))
    print(rows[-1])

# ---- 1) COM port: speed vs baud ----
com = Board(COM_PORT, baud=START_BAUD)
print(com.info())
com_results = {}
for baud in (115200, 921600, 2000000):
    com.set_baud(baud)
    secs = 2 if baud == 115200 else 10    # keep the slow run short
    mw, sw, ms, summ = measure(com, make_payload(secs))
    com_results[baud] = mw
    record("COM", baud, 320, mw, sw, ms, summ)

# ---- 2) USB port ----
usb = Board(USB_PORT)
print(usb.info())
mw, sw, ms, summ = measure(usb, make_payload(10))
usb_rate = mw
record("USB", 0, 320, mw, sw, ms, summ)

# ---- 3) packet size sweep, on both ports (COM at 2,000,000) ----
com.set_baud(2000000)
for name, b in (("COM", com), ("USB", usb)):
    for spp in (8, 64, 320, 1024):
        mw, sw, ms, summ = measure(b, make_payload(10), spp)
        record(name, 2000000 if name == "COM" else 0, spp, mw, sw, ms, summ)

# ---- save ----
with open("mission1_results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)

# ---- plot speed vs baud ----
bauds = sorted(com_results)
plt.figure(figsize=(7, 4))
plt.plot(bauds, [com_results[b] for b in bauds], "o-", label="COM (measured)")
plt.plot(bauds, [b / 10 for b in bauds], "k--", label="baud / 10 (theory)")
plt.axhline(usb_rate, color="C1", label="USB (measured, baud irrelevant)")
plt.xscale("log"); plt.yscale("log")
plt.xlabel("baud"); plt.ylabel("bytes per second")
plt.legend(); plt.grid(True, which="both", alpha=0.3)
plt.tight_layout(); plt.savefig("mission1_speed_vs_baud.png", dpi=150)
print("saved mission1_results.csv and mission1_speed_vs_baud.png")

# ---- 4) real-time table: does each format run at speed=1 without loss? ----
# needed B/s: f32@16k=64000, i16@16k=32000, i8@16k=16000, i16@8k=16000, i8@8k=8000
# Quick test with feat=False, speed=1; check seq_gaps == 0 and send time ~ audio time.
def realtime_ok(b, fs, fmt, bpp, seconds=5):
    xs = np.concatenate([get_clip(TEAM, cid, fs=fs, antialias=True) for cid, _ in clips[:5]])
    if fmt == "f32":
        pl = xs.astype("<f4").tobytes()
    elif fmt == "i16":
        pl = np.clip(np.round(xs * 32767), -32768, 32767).astype("<i2").tobytes()
    else:
        pl = np.clip(np.round(xs * 127), -128, 127).astype(np.int8).tobytes()
    t0 = time.perf_counter()
    r = b.stream(pl, fs=fs, fmt=fmt, scale=1.0, feat=False, store="none",
                 speed=1.0, samples_per_packet=320)
    wall = time.perf_counter() - t0
    return dict(fs=fs, fmt=fmt, audio_s=len(xs) / fs, wall_s=round(wall, 2),
                seq_gaps=r["board"]["seq_gaps"], bad_crc=r["board"]["bad_crc"])

rt_rows = []
for name, b in (("COM@2M", com), ("USB", usb)):
    for fs, fmt in ((16000, "f32"), (16000, "i16"), (16000, "i8"), (8000, "i16"), (8000, "i8")):
        try:
            res = realtime_ok(b, fs, fmt, None)
            res["port"] = name
            res["real_time"] = res["wall_s"] <= res["audio_s"] * 1.05 and res["seq_gaps"] == 0
            rt_rows.append(res); print(res)
        except Exception as e:
            print(name, fs, fmt, "FAILED:", repr(e))
with open("mission1_realtime.csv", "w", newline="") as f:
    if rt_rows:
        w = csv.DictWriter(f, fieldnames=rt_rows[0].keys()); w.writeheader(); w.writerows(rt_rows)

# ---- 5) bytes per second sent back as features (prediction; compare with your own count) ----
for label, hop_ms, vals, bpv in (("40 log-mel, hop 20 ms, f32", 20, 40, 4),
                                 ("13 MFCC, hop 10 ms, f32", 10, 13, 4)):
    frames_per_s = 1000 / hop_ms
    print(label, "->", frames_per_s * (vals * bpv + 13), "B/s (13 B overhead per frame)")