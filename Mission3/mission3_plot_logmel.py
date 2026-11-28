"""
mission3_plot_logmel.py -- log-mel features of one clip of each class. Mission 3, team 7.
No board needed.   python Mission3/mission3_plot_logmel.py
Writes Mission3/mission3_figures/mission3_logmel_per_class.png
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from team_audio import CLASSES, CLIPS_PER_CLASS, get_clip      # noqa: E402
from features_np import features, hz2mel, mel2hz               # noqa: E402

TEAM, FS, WIN, HOP, NFFT, MELS = 7, 16000, 480, 320, 512, 40
FIG_DIR = os.path.join(HERE, "mission3_figures")
os.makedirs(FIG_DIR, exist_ok=True)

centres = mel2hz(np.linspace(hz2mel(20), hz2mel(FS / 2), MELS + 2))[1:-1]
feats = {lab: features(get_clip(TEAM, c * CLIPS_PER_CLASS, FS, antialias=True), FS, WIN, HOP, NFFT, MELS)
         for c, lab in enumerate(CLASSES)}
vmin = min(f.min() for f in feats.values())
vmax = max(f.max() for f in feats.values())

fig, axs = plt.subplots(2, 3, figsize=(15, 8), sharex=True, sharey=True)
for ax, (c, lab) in zip(axs.flat, enumerate(CLASSES)):
    F = feats[lab]
    t = (np.arange(F.shape[0]) * HOP + WIN / 2) / FS
    im = ax.imshow(F.T, origin="lower", aspect="auto", cmap="magma", vmin=vmin, vmax=vmax,
                   extent=[t[0] - HOP / FS / 2, t[-1] + HOP / FS / 2, -0.5, MELS - 0.5])
    ax.set_title(f"'{lab}' (clip {c * CLIPS_PER_CLASS})")
    if c % 3 == 0:
        ax.set_ylabel("mel band")
    if c >= 3:
        ax.set_xlabel("time (s)")
# label a few bands with their centre frequency on the right-hand plots
for ax in axs[:, -1]:
    sec = ax.secondary_yaxis("right", functions=(lambda b: np.interp(b, np.arange(MELS), centres),
                                                  lambda f: np.interp(f, centres, np.arange(MELS))))
    sec.set_ylabel("Hz")
fig.colorbar(im, ax=axs, shrink=0.8, pad=0.07, label="log-mel power (dB)")
fig.suptitle(f"Team {TEAM}: log-mel features (16 kHz, win {WIN}, hop {HOP}, nfft {NFFT}, {MELS} mels)")
fig.savefig(os.path.join(FIG_DIR, "mission3_logmel_per_class.png"), dpi=150, bbox_inches="tight")

whine_band = int(np.argmax(feats["_silence"].mean(0)[10:])) + 10
print(f"silence: brightest band above band 10 is {whine_band} (centre {centres[whine_band]:.0f} Hz) "
      f"-> the regulator whine; mains hum sits in band {int(np.argmin(np.abs(centres - 100)))}")
print("wrote mission3_figures/mission3_logmel_per_class.png")
