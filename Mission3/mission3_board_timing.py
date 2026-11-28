"""
mission3_board_timing.py -- stream audio with features ON and measure the board. Mission 3, team 7.

Reports: compute_us per frame (vs the hop budget), lag_s (is the board keeping up?),
lost feature frames, the board's summary, and how far the board's features are from
NumPy run on the SAME quantised samples (target: within 0.05 dB).
Each run is appended to Mission3/mission3_timing_results.csv.

    python Mission3/mission3_board_timing.py --port COM13 --seconds 10 --tag fast-fft
    python Mission3/mission3_board_timing.py --port COM13 --seconds 1 --wait 150 --tag starter
    python Mission3/mission3_board_timing.py --port COM13 --speed 4 --tag fast-fft      # faster than real time
    python Mission3/mission3_board_timing.py --port COM13 --win 400 --hop 160 --tag 25ms10ms
    python Mission3/mission3_board_timing.py --port COM13 --mfcc 13 --tag mfcc13
    python Mission3/mission3_board_timing.py --port COM13 --no-feat --speed 0 --tag pipe-only
"""
import argparse
import csv
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from board_link import Board                                # noqa: E402
from team_audio import clip_list, get_clip                  # noqa: E402
from quant import to_payload                                # noqa: E402
from features_np import features                            # noqa: E402
from mission3_check import board_input                      # noqa: E402

TEAM = 7
CSV = os.path.join(HERE, "mission3_timing_results.csv")


def drain(b, quiet=1.0, limit=600):
    """Read and discard until the line has been silent for `quiet` seconds."""
    old = b.ser.timeout
    b.ser.timeout = quiet
    t0, n = time.time(), 0
    try:
        while time.time() - t0 < limit:
            chunk = b.ser.read(65536)
            if not chunk:
                break
            n += len(chunk)
    finally:
        b.ser.timeout = old
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="COM13")
    ap.add_argument("--baud", type=int, default=921600, help="baud the board is at now (COM port)")
    ap.add_argument("--set-baud", type=int, default=0, help="COM port: switch to this baud for the run, then back")
    ap.add_argument("--seconds", type=int, default=10, help="audio length: the first N clips, 1 s each")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--wait", type=float, default=10.0, help="extra seconds to wait for the board after sending")
    ap.add_argument("--fs", type=int, default=16000)
    ap.add_argument("--win", type=int, default=480)
    ap.add_argument("--hop", type=int, default=320)
    ap.add_argument("--nfft", type=int, default=512)
    ap.add_argument("--mels", type=int, default=40)
    ap.add_argument("--mfcc", type=int, default=0)
    ap.add_argument("--no-feat", action="store_true")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()

    # spread the clips over all classes so the audio is varied (clip 0, 24, 48, ... then 1, 25, ...)
    ids = [cid for k in range(24) for cid in range(k, 144, 24)][: a.seconds]
    x = np.concatenate([get_clip(TEAM, cid, fs=a.fs, antialias=True) for cid in ids])
    payload = to_payload(x, "i16", 1.0)
    budget_us = a.hop / a.fs * 1e6

    b = Board(a.port, a.baud)
    drain(b, quiet=0.5)
    if a.set_baud and a.set_baud != a.baud:      # COM port only: change the UART speed for this run
        b.set_baud(a.set_baud)
        print(f"UART switched to {a.set_baud} baud")
    print(f"Streaming {a.seconds} s ({len(x):,} samples) at speed={a.speed}, feat={'off' if a.no_feat else 'on'}, "
          f"win={a.win} hop={a.hop} nfft={a.nfft} mels={a.mels} mfcc={a.mfcc} on {a.port}")
    t = time.time()
    r = b.stream(payload, fs=a.fs, fmt="i16", scale=1.0, win=a.win, hop=a.hop, nfft=a.nfft, mels=a.mels,
                 mfcc=a.mfcc, feat=not a.no_feat, store="none", speed=a.speed, samples_per_packet=320, wait=a.wait)
    wall = time.time() - t
    left = drain(b, quiet=2.0)            # anything the board was still sending after we stopped listening
    if a.set_baud and a.set_baud != a.baud:
        b.set_baud(a.baud)                # put the board back to the default for the next run
    b.close()

    bd = r["board"] or {}
    us = r["compute_us"]
    lag = r["lag_s"]
    n_got = len(r["frame_numbers"])
    print(f"\nwall time {wall:.1f} s for {r['audio_seconds']:.0f} s of audio; send took {r['send_seconds']:.1f} s "
          f"(-> {r['bytes_sent'] / max(r['send_seconds'], 1e-9):,.0f} B/s)")
    print(f"board summary: {bd if bd else 'NONE (board still busy when we stopped waiting)'}")
    if left:
        print(f"(drained {left:,} late bytes after the stream)")
    print(f"features: expected {r['expected_features']}, received {n_got}, lost {r['lost_features']}, "
          f"bad CRC on the way back {r['bad_crc_back']}")

    row = dict(tag=a.tag, port=f"{a.port}@{a.set_baud or a.baud}", seconds=a.seconds, speed=a.speed, feat=int(not a.no_feat), win=a.win,
               hop=a.hop, nfft=a.nfft, mels=a.mels, mfcc=a.mfcc, expected=r["expected_features"], received=n_got,
               seq_gaps=bd.get("seq_gaps", ""), uart_errors=bd.get("uart_errors", ""), wall_s=round(wall, 2),
               send_Bps=round(r["bytes_sent"] / max(r["send_seconds"], 1e-9)), budget_us=round(budget_us))
    if n_got:
        out_dim = a.mfcc or a.mels
        back_Bps = (13 + 8 + 4 * out_dim) * a.fs / a.hop
        print(f"compute_us per frame: mean {us.mean():,.0f}, max {us.max():,.0f}, budget {budget_us:,.0f} "
              f"(hop/fs) -> {'FITS' if us.max() < budget_us else 'TOO SLOW'} "
              f"({us.mean() / budget_us * 100:.1f}% of budget)")
        print(f"bytes sent back: {13 + 8 + 4 * out_dim} per frame x {a.fs / a.hop:.0f} frames/s = {back_Bps:,.0f} B/s")
        if len(lag):
            print(f"lag_s: first {lag[0]:.3f}, median {np.median(lag):.3f}, last {lag[-1]:.3f}, max {lag.max():.3f} "
                  f"-> {'keeping up' if lag[-1] < 0.5 and lag[-1] < lag[0] + 0.2 else 'FALLING BEHIND (lag grows)'}")
        # same quantised samples through NumPy
        xb = board_input(x).astype(np.float64)
        ref = features(xb, a.fs, a.win, a.hop, a.nfft, a.mels, a.mfcc)
        k = r["first_sample"] // a.hop
        ok = (r["first_sample"] % a.hop == 0) & (k < len(ref))
        d = np.abs(r["features"][ok] - ref[k[ok]])
        print(f"board vs NumPy (same quantised samples): mean {d.mean():.2e}, worst {d.max():.2e} "
              f"{'MFCC units' if a.mfcc else 'dB'} -> {'PASS' if d.max() <= 0.05 else 'FAIL'} (limit 0.05)")
        row.update(us_mean=round(us.mean()), us_max=int(us.max()), lag_first=round(float(lag[0]), 3) if len(lag) else "",
                   lag_last=round(float(lag[-1]), 3) if len(lag) else "", back_Bps=round(back_Bps),
                   worst_diff=float(f"{d.max():.3g}"))

    new = not os.path.exists(CSV)
    cols = ["tag", "port", "seconds", "speed", "feat", "win", "hop", "nfft", "mels", "mfcc", "expected", "received",
            "seq_gaps", "uart_errors", "wall_s", "send_Bps", "budget_us", "us_mean", "us_max", "lag_first",
            "lag_last", "back_Bps", "worst_diff"]
    with open(CSV, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"\nappended to {os.path.basename(CSV)}")


if __name__ == "__main__":
    main()
