"""
mission3_check.py -- compare features.h (compiled on the laptop) with features_np.py.
Mission 3, team 7. No board needed.

Both sides get the SAME quantised samples (int16, S=1, then dequantised in float32
exactly like the board's pushSamples), so any difference is pure maths/rounding.
The target is: every output within 0.05 dB.

    python Mission3/mission3_check.py                          # the README's default settings
    python Mission3/mission3_check.py --win 400 --hop 160      # 25 ms / 10 ms
    python Mission3/mission3_check.py --mfcc 13
    python Mission3/mission3_check.py --header path/to/features.h   # test another copy
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from team_audio import CLASSES, CLIPS_PER_CLASS, get_clip   # noqa: E402
from quant import quantise                                  # noqa: E402
from features_np import features                            # noqa: E402

TEAM = 7


def board_input(x, fmt="i16", S=1.0):
    """What the board computes features from: q * (1/qmax) * scale, in float32."""
    bits, qm = (16, 32767) if fmt == "i16" else (8, 127)
    q = quantise(x, bits, S)
    return (q.astype(np.float32) * np.float32(1.0 / qm) * np.float32(S)).astype(np.float32)


def build(header_dir, exe):
    cmd = ["g++", "-O2", "-std=gnu++17", f"-I{header_dir}", os.path.join(HERE, "features_host.cpp"), "-o", exe]
    subprocess.run(cmd, check=True)


def run_cpp(exe, x, a):
    with tempfile.TemporaryDirectory() as td:
        fin, fout = os.path.join(td, "in.f32"), os.path.join(td, "out.f32")
        x.astype("<f4").tofile(fin)
        r = subprocess.run([exe, fin, fout] + [str(v) for v in (a.fs, a.win, a.hop, a.nfft, a.mels, a.mfcc)],
                           check=True, capture_output=True, text=True)
        out = np.fromfile(fout, dtype="<f4").reshape(-1, a.mfcc or a.mels)
    return out, r.stderr.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--header", default=os.path.join(ROOT, "doorbell_board_starter", "features.h"))
    ap.add_argument("--fs", type=int, default=16000)
    ap.add_argument("--win", type=int, default=480)
    ap.add_argument("--hop", type=int, default=320)
    ap.add_argument("--nfft", type=int, default=512)
    ap.add_argument("--mels", type=int, default=40)
    ap.add_argument("--mfcc", type=int, default=0)
    ap.add_argument("--clips", type=int, default=2, help="clips per class to test")
    a = ap.parse_args()

    if not shutil.which("g++"):
        sys.exit("g++ not found")
    hdr = os.path.abspath(a.header)
    with tempfile.TemporaryDirectory() as td:
        # copy the header to a temp dir as features.h so any file name can be tested
        shutil.copy(hdr, os.path.join(td, "features.h"))
        exe = os.path.join(td, "features_host.exe")
        build(td, exe)

        worst, worst_where, diffs, timing = 0.0, None, [], ""
        for c, lab in enumerate(CLASSES):
            for k in range(a.clips):
                cid = c * CLIPS_PER_CLASS + k
                xb = board_input(get_clip(TEAM, cid, fs=a.fs, antialias=True))
                ref = features(xb.astype(np.float64), a.fs, a.win, a.hop, a.nfft, a.mels, a.mfcc)
                got, timing = run_cpp(exe, xb, a)
                d = np.abs(got.astype(np.float64) - ref)
                diffs.append(d)
                if d.max() > worst:
                    i, j = np.unravel_index(d.argmax(), d.shape)
                    worst, worst_where = d.max(), (cid, lab, i, j, ref[i, j], got[i, j])

    d = np.concatenate(diffs)
    unit = "MFCC units" if a.mfcc else "dB"
    print(f"header: {hdr}")
    print(f"settings: fs={a.fs} win={a.win} hop={a.hop} nfft={a.nfft} mels={a.mels} mfcc={a.mfcc}; "
          f"{len(diffs)} clips, {d.shape[0]} frames x {d.shape[1]} outputs")
    print(f"|features.h - numpy|: mean {d.mean():.2e}, 99.9th pct {np.percentile(d, 99.9):.2e}, worst {worst:.2e} {unit}")
    cid, lab, i, j, r, g = worst_where
    print(f"  worst at clip {cid} ({lab}) frame {i} output {j}: numpy {r:.4f}, features.h {g:.4f}")
    print(f"  {timing}")
    print("PASS (within 0.05)" if worst <= 0.05 else "FAIL (over 0.05)")


if __name__ == "__main__":
    main()
