"""
mission2_spectra_sqnr.py -- Mission 2, laptop-only part (no board needed). Team 7.

1. Spectrum of a silence clip at 48 kHz, at 8 kHz without the anti-alias filter,
   and at 8 kHz with it. Finds the regulator whine at 48 kHz, predicts where it
   lands at 8 kHz (distance to the nearest whole multiple of fs), and checks the
   prediction against the measured 8 kHz peak.
2. SQNR for int16 and int8 (S = 1, 0.5, 0.25) on every clip, reported per class,
   plus how many samples each S clips.

Run from anywhere:  python Mission2/mission2_spectra_sqnr.py
Writes: Mission2/mission2_figures/mission2_spectra_silence.png
        Mission2/mission2_figures/mission2_sqnr_measured.png
        Mission2/mission2_spectra_sqnr_results.txt
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))          # repo root: team_audio, quant
from team_audio import CLASSES, CLIPS_PER_CLASS, clip_list, get_clip   # noqa: E402
from quant import reconstruct, sqnr_db, clip_fraction                   # noqa: E402

TEAM = 7
FIG_DIR = os.path.join(HERE, "mission2_figures")
os.makedirs(FIG_DIR, exist_ok=True)
out_lines = []


def say(s=""):
    print(s)
    out_lines.append(s)


def spectrum_db(x, fs):
    """Hann-windowed power spectrum in dB (relative to full scale)."""
    w = np.hanning(len(x))
    X = np.fft.rfft(x * w)
    p = np.abs(X) ** 2 / np.sum(w ** 2)
    return np.fft.rfftfreq(len(x), 1 / fs), 10 * np.log10(np.maximum(p, 1e-20))


def peak(f, db, lo, hi):
    m = (f >= lo) & (f <= hi)
    i = np.argmax(db[m])
    return f[m][i], db[m][i]


def alias(f, fs):
    """Where a tone at f appears after sampling at fs."""
    return abs(f - round(f / fs) * fs)


# ------------------------------------------------------------------ 1. spectra
silence_id = CLASSES.index("_silence") * CLIPS_PER_CLASS      # clip 120
x48 = get_clip(TEAM, silence_id, fs=48000)
x8_raw = get_clip(TEAM, silence_id, fs=8000, antialias=False)
x8_aa = get_clip(TEAM, silence_id, fs=8000, antialias=True)

f48, d48 = spectrum_db(x48, 48000)
f8r, d8r = spectrum_db(x8_raw, 8000)
f8a, d8a = spectrum_db(x8_aa, 8000)

whine, whine_db = peak(f48, d48, 1000, 24000)     # above the hum, anywhere up to Nyquist
hum, hum_db = peak(f48, d48, 20, 500)
pred = alias(whine, 8000)
meas, meas_db = peak(f8r, d8r, 500, 4000)
aa_at_pred = d8a[np.argmin(np.abs(f8a - pred))]
raw_at_pred = d8r[np.argmin(np.abs(f8r - pred))]

say("=== 1. Aliasing (silence clip %d) ===" % silence_id)
say(f"48 kHz: mains hum at {hum:.0f} Hz ({hum_db:.1f} dB), regulator whine at {whine:.0f} Hz ({whine_db:.1f} dB)")
say(f"Whine is above the 8 kHz Nyquist limit (4000 Hz), so it must alias.")
say(f"Prediction: |{whine:.0f} - round({whine:.0f}/8000)*8000| = {pred:.0f} Hz")
say(f"8 kHz, no filter: strongest peak above 500 Hz is at {meas:.0f} Hz ({meas_db:.1f} dB)  -> matches the prediction"
    if abs(meas - pred) <= 2 else f"8 kHz, no filter: strongest peak above 500 Hz is at {meas:.0f} Hz (prediction {pred:.0f} Hz)")
say(f"8 kHz, with filter: level at {pred:.0f} Hz is {aa_at_pred:.1f} dB, vs {raw_at_pred:.1f} dB without "
    f"-> filter removes {raw_at_pred - aa_at_pred:.1f} dB")
say("Why the filter must come first: after sampling, the alias at "
    f"{pred:.0f} Hz is a genuine in-band frequency; no later filter can tell it from real sound at {pred:.0f} Hz.")

fig, axs = plt.subplots(3, 1, figsize=(11, 9), sharey=True)
for ax, (f, d, title, nyq) in zip(axs, [
        (f48, d48, "48 kHz (no decimation)", 24000),
        (f8r, d8r, "8 kHz, antialias=False (every 6th sample)", 4000),
        (f8a, d8a, "8 kHz, antialias=True (low-pass then decimate)", 4000)]):
    ax.plot(f, d, lw=0.6)
    ax.set_title(f"Team {TEAM} silence clip {silence_id}: {title}")
    ax.set_xlim(0, nyq); ax.set_ylabel("Power (dB)")
    ax.grid(alpha=0.3)
axs[0].annotate(f"whine {whine:.0f} Hz", (whine, whine_db), xytext=(whine + 1500, whine_db - 5),
                arrowprops=dict(arrowstyle="->"))
axs[0].axvline(4000, ls="--", c="gray"); axs[0].text(4100, -120, "8 kHz Nyquist", color="gray")
axs[1].annotate(f"alias {meas:.0f} Hz\n(= |{whine:.0f} - 8000|)", (meas, meas_db), xytext=(meas + 600, meas_db - 8),
                arrowprops=dict(arrowstyle="->"))
axs[2].axvline(pred, ls=":", c="red"); axs[2].text(pred + 50, 5, f"{pred:.0f} Hz: alias gone", color="red")
axs[2].set_xlabel("Frequency (Hz)")
axs[0].set_ylim(-140, 25)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "mission2_spectra_silence.png"), dpi=150)
plt.close(fig)

# ------------------------------------------------------------------ 2. SQNR
settings = [("i16", 1.0), ("i8", 1.0), ("i8", 0.5), ("i8", 0.25), ("i8", 0.1)]
clips = clip_list(TEAM)
sq = {s: {c: [] for c in CLASSES} for s in settings}
clipped = {s: {c: [] for c in CLASSES} for s in settings}
peak_abs = {c: [] for c in CLASSES}
for cid, lab in clips:
    x = get_clip(TEAM, cid, fs=16000, antialias=True)
    peak_abs[lab].append(np.max(np.abs(x)))
    for fmt, S in settings:
        sq[(fmt, S)][lab].append(sqnr_db(x, reconstruct(x, fmt, S)))
        clipped[(fmt, S)][lab].append(clip_fraction(x, S))

say()
say("=== 2. SQNR in dB, 16 kHz antialias=True, mean over the 24 clips of each class ===")
hdr = f"{'setting':14s}" + "".join(f"{c:>10s}" for c in CLASSES)
say(hdr)
for s in settings:
    say(f"{s[0]+' S='+str(s[1]):14s}" + "".join(f"{np.mean(sq[s][c]):10.1f}" for c in CLASSES))
say()
say("Single clips (first clip of the class), as in the brief: word = 'on' clip 0, silence = clip 120")
for s in settings:
    say(f"  {s[0]} S={s[1]:<5}  word {sq[s]['on'][0]:6.1f} dB   silence {sq[s]['_silence'][0]:6.1f} dB")
say()
say("Fraction of samples clipped (|x| > S), mean per class:")
say(hdr)
for s in settings:
    say(f"{s[0]+' S='+str(s[1]):14s}" + "".join(f"{100*np.mean(clipped[s][c]):9.2f}%" for c in CLASSES))
say()
say("Loudest sample per class (max |x| over 24 clips): " +
    ", ".join(f"{c} {np.max(peak_abs[c]):.3f}" for c in CLASSES))
say("Reading: smaller S gives finer steps (higher SQNR) only while nothing clips. Silence never exceeds "
    "~0.1, so it keeps gaining; words clip once S drops below their peak, and the clipping error dominates.")

# bar chart of the measured values
fig, ax = plt.subplots(figsize=(12, 6))
xpos = np.arange(len(CLASSES)); wd = 0.8 / len(settings)
for i, s in enumerate(settings):
    vals = [np.mean(sq[s][c]) for c in CLASSES]
    b = ax.bar(xpos + (i - (len(settings) - 1) / 2) * wd, vals, wd, label=f"{s[0]}, S={s[1]}")
    ax.bar_label(b, fmt="%.0f", fontsize=7, padding=1)
ax.set_xticks(xpos); ax.set_xticklabels(CLASSES)
ax.set_ylabel("SQNR (dB), mean of 24 clips"); ax.set_title(f"Team {TEAM}: SQNR by class and quantisation setting (16 kHz)")
ax.legend(); ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "mission2_sqnr_measured.png"), dpi=150)
plt.close(fig)

with open(os.path.join(HERE, "mission2_spectra_sqnr_results.txt"), "w") as fh:
    fh.write("\n".join(out_lines) + "\n")
print("\nwrote mission2_figures/mission2_spectra_silence.png, mission2_figures/mission2_sqnr_measured.png, "
      "mission2_spectra_sqnr_results.txt")
