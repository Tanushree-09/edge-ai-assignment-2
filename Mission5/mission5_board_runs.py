"""
mission5_board_runs.py -- stream all 144 clips to the board for each Mission 5 setting and keep
the board's features. Mission 5, team 7.

    python Mission5/mission5_board_runs.py --port COM14 --speed 2                 # every setting not yet run
    python Mission5/mission5_board_runs.py --port COM14 --only i8_S1_16k --force  # one setting again

The int16 / S=1 / 16 kHz baseline is the Mission 4 run (Mission4/runs/full.npz) and is not repeated.
store="none": these runs do not touch the recording kept in flash.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mission5_settings import SETTINGS, MELS, stream_audio, ROOT   # noqa: E402
sys.path.insert(0, ROOT)
from board_link import Board                                        # noqa: E402
from quant import to_payload                                        # noqa: E402

SPP = 320


def run_one(b, name, s, speed):
    x = stream_audio(s)
    payload = to_payload(x, s["fmt"], s["S"])
    n = len(x)
    exp_packets = -(-n // SPP)
    exp_frames = 1 + (n - s["win"]) // s["hop"]
    print(f"\n=== {name}: fs={s['fs']} fmt={s['fmt']} S={s['S']} antialias={s['antialias']} "
          f"win={s['win']} hop={s['hop']} nfft={s['nfft']}; {len(payload):,} bytes, "
          f"expect {exp_packets} packets, {exp_frames} frames")
    t = time.time()
    r = b.stream(payload, fs=s["fs"], fmt=s["fmt"], scale=s["S"], win=s["win"], hop=s["hop"], nfft=s["nfft"],
                 mels=MELS, feat=True, store="none", speed=speed, samples_per_packet=SPP, wait=30)
    bd = r["board"] or {}
    got = len(r["frame_numbers"])
    clean = (bd.get("seq_gaps") == 0 and bd.get("bad_crc") == 0 and bd.get("uart_errors") == 0
             and got == exp_frames and r["bad_crc_back"] == 0 and bd.get("frames_ok") == exp_packets + 1)
    print(f"  {time.time() - t:.0f} s; frames_ok {bd.get('frames_ok')}, seq_gaps {bd.get('seq_gaps')}, "
          f"bad_crc {bd.get('bad_crc')}, uart_errors {bd.get('uart_errors')}, features {got}/{exp_frames}, "
          f"avg {bd.get('avg_us')} us -> {'CLEAN' if clean else 'LOSS - rerun this setting'}")
    os.makedirs(os.path.dirname(s["run"]), exist_ok=True)
    np.savez_compressed(s["run"], features=r["features"].astype(np.float32), first_sample=r["first_sample"],
                        frame_numbers=r["frame_numbers"], compute_us=r["compute_us"],
                        meta=json.dumps(dict(name=name, fs=s["fs"], fmt=s["fmt"], scale=s["S"],
                                             antialias=s["antialias"], win=s["win"], hop=s["hop"],
                                             nfft=s["nfft"], mels=MELS, spp=SPP, speed=speed, board=bd,
                                             expected_features=exp_frames, received=got, clean=clean,
                                             when=time.strftime("%Y-%m-%d %H:%M:%S"))))
    return clean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM14")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--speed", type=float, default=2.0)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--force", action="store_true", help="re-run even if the result file exists")
    a = ap.parse_args()
    b = Board(a.port, a.baud)
    for name, s in SETTINGS.items():
        if name == "i16_S1_16k" or (a.only and name not in a.only):
            continue
        if os.path.exists(s["run"]) and not a.force:
            print(f"{name}: already have {os.path.relpath(s['run'], ROOT)} (use --force to redo)")
            continue
        run_one(b, name, s, a.speed)
    b.close()


if __name__ == "__main__":
    main()
