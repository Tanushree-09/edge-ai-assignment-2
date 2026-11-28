"""
mission5_settings.py -- the stream settings compared in Mission 5 (team 7), and helpers shared
by mission5_board_runs.py and mission5_analysis.py.

Every setting keeps the same TIME framing (30 ms window, 20 ms hop) and 40 mel bands from 20 Hz
to fs/2, so only the sampling rate, filter, number format and scale change.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from team_audio import clip_list, get_clip          # noqa: E402
from quant import quantise, FORMATS                 # noqa: E402

TEAM = 7
MELS = 40

# name -> settings.  "run" = where the board's result is stored
SETTINGS = {
    "i16_S1_16k":        dict(fs=16000, fmt="i16", S=1.0,  antialias=True,
                              run=os.path.join(ROOT, "Mission4", "runs", "full.npz")),
    "i8_S1_16k":         dict(fs=16000, fmt="i8",  S=1.0,  antialias=True),
    "i8_S0.5_16k":       dict(fs=16000, fmt="i8",  S=0.5,  antialias=True),
    "i8_S0.25_16k":      dict(fs=16000, fmt="i8",  S=0.25, antialias=True),
    "i16_S1_8k_nofilter": dict(fs=8000, fmt="i16", S=1.0,  antialias=False),
}
for name, s in SETTINGS.items():
    s.setdefault("run", os.path.join(HERE, "runs", f"{name}.npz"))
    s["win"] = int(0.030 * s["fs"])          # 480 at 16 kHz, 240 at 8 kHz
    s["hop"] = int(0.020 * s["fs"])          # 320 at 16 kHz, 160 at 8 kHz
    s["nfft"] = 1 << int(np.ceil(np.log2(s["win"])))   # 512 / 256
    s["clip_len"] = s["fs"]                  # 1-second clips


def stream_audio(s):
    """The 144 clips back to back, as the doorbell's microphone would deliver them for setting s."""
    return np.concatenate([get_clip(TEAM, cid, fs=s["fs"], antialias=s["antialias"])
                           for cid, _ in clip_list(TEAM)])


def board_samples(x, s):
    """What the board computes its features from: quantise, then q * (1/qmax) * scale in float32."""
    bits, _ = FORMATS[s["fmt"]]
    qm = 2 ** (bits - 1) - 1
    q = quantise(x, bits, s["S"])
    return (q.astype(np.float32) * np.float32(1.0 / qm) * np.float32(s["S"])).astype(np.float32)
