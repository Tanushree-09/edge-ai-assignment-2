"""
mission4_stream_all.py -- stream all 144 clips with features on, and account for every
packet, sample and feature frame. Mission 4, team 7.

    python Mission4/mission4_stream_all.py --port COM13 --tag full --save          # the real run (+ SAVE to flash)
    python Mission4/mission4_stream_all.py --port COM13 --skip 10 11 200 --speed 4 --tag skip   # loss test

Settings: 16 kHz, antialias on, int16, S = 1.0, win 480, hop 320, nfft 512, 40 mels,
320 samples per packet, store in PSRAM.
The raw result is saved to Mission4/runs/<tag>.npz for labelling (mission4_label.py).
"""
import argparse
import json
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from board_link import Board                       # noqa: E402
from team_audio import clip_list, get_clip         # noqa: E402
from quant import to_payload                       # noqa: E402
from features_np import features                   # noqa: E402

TEAM, FS, FMT, S = 7, 16000, "i16", 1.0
WIN, HOP, NFFT, MELS, SPP = 480, 320, 512, 40, 320
RUN_DIR = os.path.join(HERE, "runs")


def row(name, got, want):
    ok = got == want
    print(f"  {'OK ' if ok else 'BAD'} {name:34s} {got!s:>12}   expected {want!s:>12}")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="COM13")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--skip", type=int, nargs="*", default=[])
    ap.add_argument("--store", default="psram", choices=["psram", "sram", "none"])
    ap.add_argument("--save", action="store_true", help="SAVE the recording to flash afterwards and check its CRC")
    ap.add_argument("--tag", default="run")
    a = ap.parse_args()
    skip = sorted(set(a.skip))

    clips = clip_list(TEAM)
    x = np.concatenate([get_clip(TEAM, cid, fs=FS, antialias=True) for cid, _ in clips])
    payload = to_payload(x, FMT, S)
    n = len(x)
    n_packets = -(-n // SPP)

    # ---------------------------------------------------------------- predictions
    exp_frames = 1 + (n - WIN) // HOP
    print("PREDICTION")
    print(f"  samples {n:,}  packets {n_packets:,} (+1 END)  feature frames {exp_frames:,}  "
          f"audio {n / FS:.0f} s -> about {n / FS / a.speed if a.speed else 0:.0f} s at speed={a.speed}")
    if skip:
        lost_samples = sum(min(SPP, n - k * SPP) for k in skip)
        # a frame is lost if its window overlaps a missing packet
        missing = np.zeros(n, bool)
        for k in skip:
            missing[k * SPP:(k + 1) * SPP] = True
        starts = np.arange(exp_frames) * HOP
        cum = np.r_[0, np.cumsum(missing)]
        hit = (cum[starts + WIN] - cum[starts]) > 0
        print(f"  skipping packets {skip}: {lost_samples:,} samples never sent; "
              f"{hit.sum()} feature frames overlap them (frames {list(np.flatnonzero(hit))})")

    # ---------------------------------------------------------------- stream
    b = Board(a.port, a.baud)
    b.free()
    t0 = time.time()
    r = b.stream(payload, fs=FS, fmt=FMT, scale=S, win=WIN, hop=HOP, nfft=NFFT, mels=MELS, feat=True,
                 store=a.store, max_bytes=len(payload), speed=a.speed, samples_per_packet=SPP,
                 skip=tuple(skip), wait=30)
    wall = time.time() - t0
    bd = r["board"] or {}
    print(f"\nSTREAM done in {wall:.1f} s; board: {bd}")

    # ---------------------------------------------------------------- accounting
    got = len(r["frame_numbers"])
    print("\nACCOUNTING")
    ok = all([
        row("packets_sent (laptop)", r["packets_sent"], n_packets - len(skip)),
        row("frames_ok (board, data + END)", bd.get("frames_ok"), n_packets - len(skip) + 1),
        row("seq_gaps (board)", bd.get("seq_gaps"), len(skip)),
        row("bad_crc (board)", bd.get("bad_crc"), 0),
        row("dup (board)", bd.get("dup"), 0),
        row("bad_crc_back (laptop)", r["bad_crc_back"], 0),
        row("uart_errors", bd.get("uart_errors"), 0),
        row("store_full", bd.get("store_full"), 0),
    ])
    print(f"  ..  samples (board counted)          {bd.get('samples'):>12,}   sent {n - sum(min(SPP, n - k * SPP) for k in skip):>12,}"
          f"   (stream length {n:,})")
    print(f"  ..  stored bytes                     {bd.get('stored'):>12,}")
    print(f"  ..  features: expected {r['expected_features']:,}, received {got:,}, "
          f"lost {r['lost_features']:,}; board sent {bd.get('features')}")
    fn = r["frame_numbers"]
    if got:
        holes = np.setdiff1d(np.arange(fn.min(), fn.max() + 1), fn)
        print(f"  ..  feature frames missing on the way back (gaps in the board's frame counter): {len(holes)}")

    # where do the samples jump? (board's first_sample should step by exactly HOP)
    fs_ = r["first_sample"]
    jumps = np.flatnonzero(np.diff(fs_) != HOP)
    print(f"\nFIRST_SAMPLE continuity: {len(jumps)} place(s) where it does not step by {HOP}")
    found = []
    for j in jumps:
        # the hole lies after the end of the last good window and before the next frame's start;
        # packets cover whole multiples of SPP, so the lost ones are those fully inside [lo, hi)
        lo, hi = fs_[j] + WIN, fs_[j + 1]
        pk = list(range(-(-lo // SPP), hi // SPP))
        found += pk
        print(f"  frame {j} -> {j + 1}: first_sample {fs_[j]:,} -> {fs_[j + 1]:,} (jump {fs_[j + 1] - fs_[j]:,}); "
              f"no audio covered in [{lo:,}, {hi:,}) -> lost packet(s) {pk}")
    if skip:
        print(f"  packets located from first_sample: {found}; packets we skipped: {skip} -> "
              f"{'EXACT MATCH' if found == skip else 'DIFFERENT'}")

    # are the labels right? compare every board frame with NumPy at the position the board claims
    xb = (np.round(x * np.float32(32767)).astype(np.float32) * np.float32(1 / 32767)).astype(np.float64)
    ref = features(xb, FS, WIN, HOP, NFFT, MELS)
    k = fs_ // HOP
    d = np.abs(r["features"] - ref[np.clip(k, 0, len(ref) - 1)]).max(1)
    bad = np.flatnonzero(d > 0.05)
    print(f"\nPOSITION CHECK: board frames whose features do NOT match NumPy at the claimed first_sample: {len(bad)} of {got}")
    if len(bad):
        # find the true position of each mismatched frame (search a few frames ahead)
        offs = []
        for i in bad[:: max(1, len(bad) // 200)]:
            cand = [np.abs(r["features"][i] - ref[min(k[i] + o, len(ref) - 1)]).max() for o in range(0, 8)]
            offs.append(int(np.argmin(cand)))
        vals, cnt = np.unique(offs, return_counts=True)
        print(f"  first mismatch at board frame {bad[0]} (claimed first_sample {fs_[bad[0]]:,}); "
              f"true position is later by {dict(zip((vals * HOP).tolist(), cnt.tolist()))} samples (sampled)")
        print("  -> every label after a lost packet would be shifted onto the wrong audio")

    # ---------------------------------------------------------------- save to flash
    saved = None
    if a.save:
        sent_crc = zlib.crc32(payload)
        print("\nSAVE to flash ...")
        sv = b.save()
        c = b.crc("flash")
        print(f"  SAVE n={sv.get('n'):,} in {sv.get('us', 0) / 1e6:.1f} s")
        ok &= row("flash crc", f"{c.get('crc', 0):08x}", f"{sent_crc:08x}") if not skip else True
        saved = dict(save=sv, flash=c, sent_crc=f"{sent_crc:08x}")
    b.close()

    os.makedirs(RUN_DIR, exist_ok=True)
    path = os.path.join(RUN_DIR, f"{a.tag}.npz")
    np.savez_compressed(
        path, features=r["features"].astype(np.float32), first_sample=fs_, frame_numbers=fn,
        compute_us=r["compute_us"], lag_s=r["lag_s"],
        meta=json.dumps(dict(team=TEAM, fs=FS, fmt=FMT, scale=S, antialias=True, win=WIN, hop=HOP, nfft=NFFT,
                             mels=MELS, spp=SPP, speed=a.speed, skip=skip, port=a.port, store=a.store,
                             board=bd, expected_features=r["expected_features"], received=got,
                             packets_sent=r["packets_sent"], bad_crc_back=r["bad_crc_back"],
                             send_seconds=r["send_seconds"], wall_s=wall, saved=saved,
                             when=time.strftime("%Y-%m-%d %H:%M:%S"))))
    print(f"\n{'ALL COUNTS AS EXPECTED' if ok else 'SOME COUNTS DIFFER'}; raw run saved to runs/{a.tag}.npz")


if __name__ == "__main__":
    main()
