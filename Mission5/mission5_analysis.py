"""
mission5_analysis.py -- laptop vs board features (domain shift), cause separation, heat maps,
and a nearest-centroid classifier. Mission 5, team 7. No board needed (uses the saved runs).

    python Mission5/mission5_analysis.py

For every setting and every kept frame (straddlers dropped, as in Mission 4):
  B = board features (from the run)
  L = laptop features of the ORIGINAL float32 clip, filter on, at the setting's fs
      (for "8 kHz no filter" this is the filtered 8 kHz clip, as the brief asks)
  Q = NumPy features of exactly the quantised samples the board received
  B - L = total laptop-vs-board difference
  Q - L = the part caused by what we SENT (quantisation, clipping, aliasing)
  B - Q = the part caused by the board's own arithmetic (float32 FFT etc.)

Writes Mission5/mission5_results.txt, mission5_per_band.csv and figures in mission5_figures/.
"""
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mission5_settings import SETTINGS, MELS, TEAM, stream_audio, board_samples, ROOT   # noqa: E402
sys.path.insert(0, ROOT)
from team_audio import CLASSES, CLIPS_PER_CLASS, clip_list, get_clip                   # noqa: E402
from features_np import features, hz2mel, mel2hz                                       # noqa: E402

FIG = os.path.join(HERE, "mission5_figures")
os.makedirs(FIG, exist_ok=True)
CLIPS = clip_list(TEAM)
N_CLIPS = len(CLIPS)
LABEL_ID = np.array([CLASSES.index(lab) for _, lab in CLIPS])
out = []


def say(s=""):
    print(s)
    out.append(s)


def per_clip_frames(F, first, s):
    """Board/stream frames -> array (clips, frames_per_clip, MELS), dropping straddlers."""
    L, win, hop = s["clip_len"], s["win"], s["hop"]
    fpc = 1 + (L - win) // hop
    cube = np.full((N_CLIPS, fpc, MELS), np.nan, dtype=np.float64)
    c = first // L
    j = (first - c * L) // hop
    ok = ((first + win - 1) // L == c) & (c < N_CLIPS) & (j < fpc)
    cube[c[ok], j[ok]] = F[ok]
    return cube


def laptop_cube(s):
    """Laptop reference: each original float32 clip, filter ON, at the setting's fs."""
    return np.stack([features(get_clip(TEAM, cid, fs=s["fs"], antialias=True).astype(np.float64),
                              s["fs"], s["win"], s["hop"], s["nfft"], MELS) for cid, _ in CLIPS])


def clip_vectors(cube):
    """Per-clip mean and standard deviation of each band -> (clips, 2*MELS)."""
    return np.concatenate([np.nanmean(cube, axis=1), np.nanstd(cube, axis=1)], axis=1)


# fixed 2/3 - 1/3 split, stratified: 16 training and 8 test clips per class
rng = np.random.default_rng(TEAM)
train = np.zeros(N_CLIPS, bool)
for c in range(len(CLASSES)):
    ids = c * CLIPS_PER_CLASS + rng.permutation(CLIPS_PER_CLASS)
    train[ids[:16]] = True
test = ~train


def nearest_centroid(Xtr, ytr, Xte):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9        # standardise with the TRAINING set only
    Ztr, Zte = (Xtr - mu) / sd, (Xte - mu) / sd
    cent = np.stack([Ztr[ytr == k].mean(0) for k in range(len(CLASSES))])
    d = ((Zte[:, None, :] - cent[None, :, :]) ** 2).sum(-1)
    return d.argmin(1)


results = {}
band_rows = []
for name, s in SETTINGS.items():
    r = np.load(s["run"])
    meta = json.loads(str(r["meta"]))
    first = r["first_sample"].astype(np.int64)
    B = per_clip_frames(r["features"].astype(np.float64), first, s)
    Lc = laptop_cube(s)
    xq = board_samples(stream_audio(s), s).astype(np.float64)
    Qall = features(xq, s["fs"], s["win"], s["hop"], s["nfft"], MELS)
    Q = per_clip_frames(Qall[first // s["hop"]], first, s)

    dBL, dQL, dBQ = B - Lc, Q - Lc, B - Q
    m = ~np.isnan(dBL)
    res = dict(
        mean_abs=np.nanmean(np.abs(dBL)), worst=np.nanmax(np.abs(dBL)), bias=np.nanmean(dBL),
        mean_abs_QL=np.nanmean(np.abs(dQL)), worst_QL=np.nanmax(np.abs(dQL)),
        mean_abs_BQ=np.nanmean(np.abs(dBQ)), worst_BQ=np.nanmax(np.abs(dBQ)),
        per_band=np.nanmean(np.abs(dBL), axis=(0, 1)), per_band_signed=np.nanmean(dBL, axis=(0, 1)),
        per_band_worst=np.nanmax(np.abs(dBL), axis=(0, 1)),
        per_class=np.array([np.nanmean(np.abs(dBL[LABEL_ID == k])) for k in range(len(CLASSES))]),
        per_class_worst=np.array([np.nanmax(np.abs(dBL[LABEL_ID == k])) for k in range(len(CLASSES))]),
        class_band=np.stack([np.nanmean(dBL[LABEL_ID == k], axis=(0, 1)) for k in range(len(CLASSES))]),
        frames=int(m[..., 0].sum()), dBL=dBL, B=B, L=Lc,
    )
    # classifier: train on LAPTOP features, test on laptop, then on board
    Vl, Vb = clip_vectors(Lc), clip_vectors(B)
    pl = nearest_centroid(Vl[train], LABEL_ID[train], Vl[test])
    pb = nearest_centroid(Vl[train], LABEL_ID[train], Vb[test])
    res["acc_laptop"] = float((pl == LABEL_ID[test]).mean())
    res["acc_board"] = float((pb == LABEL_ID[test]).mean())
    res["confusion_board"] = np.array([[np.sum((LABEL_ID[test] == t) & (pb == p)) for p in range(len(CLASSES))]
                                       for t in range(len(CLASSES))])
    res["changed"] = int((pl != pb).sum())
    res["clean"] = meta.get("clean", meta.get("received") == meta.get("expected_features"))
    results[name] = res
    for k in range(MELS):
        band_rows.append((name, k, res["per_band"][k], res["per_band_signed"][k], res["per_band_worst"][k]))

# ------------------------------------------------------------------ report
say(f"Team {TEAM} - Mission 5: laptop vs board ({N_CLIPS} clips, straddling frames dropped)")
say("B = board, L = laptop on original float32 clips (filter on), Q = NumPy on the quantised samples sent\n")
say(f"{'setting':20s} {'frames':>6s} | {'B-L mean':>8s} {'worst':>7s} {'bias':>6s} | {'Q-L mean':>8s} {'worst':>7s} | "
    f"{'B-Q mean':>8s} {'worst':>8s}   (dB)")
for name, r in results.items():
    say(f"{name:20s} {r['frames']:6d} | {r['mean_abs']:8.3f} {r['worst']:7.2f} {r['bias']:+6.2f} | "
        f"{r['mean_abs_QL']:8.3f} {r['worst_QL']:7.2f} | {r['mean_abs_BQ']:8.5f} {r['worst_BQ']:8.5f}")
say("\nMean |B-L| per class (dB), worst in brackets:")
say(f"{'setting':20s} " + "".join(f"{c:>16s}" for c in CLASSES))
for name, r in results.items():
    say(f"{name:20s} " + "".join(f"{a:8.2f} ({w:5.1f})" for a, w in zip(r["per_class"], r["per_class_worst"])))
say("\nMean |B-L| per band (dB): bands 0..39, low to high frequency")
for name, r in results.items():
    say(f"{name:20s} " + " ".join(f"{v:.1f}" for v in r["per_band"]))
say("\nNearest centroid, trained on LAPTOP features (16 train / 8 test clips per class; chance = 16.7 %):")
say(f"{'setting':20s} {'test on laptop':>15s} {'test on board':>14s} {'predictions changed':>20s}")
for name, r in results.items():
    say(f"{name:20s} {100 * r['acc_laptop']:14.1f}% {100 * r['acc_board']:13.1f}% {r['changed']:>13d} of {test.sum()}")
for name, r in results.items():
    if r["acc_board"] < r["acc_laptop"]:
        say(f"\nconfusion on board features, {name} (rows true, cols predicted; {', '.join(CLASSES)}):")
        for k, row in enumerate(r["confusion_board"]):
            say(f"  {CLASSES[k]:9s} " + " ".join(f"{v:2d}" for v in row))
if not all(r["clean"] for r in results.values()):
    say("\nWARNING: some board runs were not clean (lost data)")

with open(os.path.join(HERE, "mission5_results.txt"), "w") as fh:
    fh.write("\n".join(out) + "\n")
with open(os.path.join(HERE, "mission5_per_band.csv"), "w") as fh:
    fh.write("setting,band,mean_abs_dB,mean_signed_dB,worst_abs_dB\n")
    for row in band_rows:
        fh.write(f"{row[0]},{row[1]},{row[2]:.4f},{row[3]:.4f},{row[4]:.4f}\n")

# ------------------------------------------------------------------ figures
names = list(results)
lim = max(np.abs(results[n]["class_band"]).max() for n in names)
fig, axs = plt.subplots(len(names), 1, figsize=(12, 2.0 * len(names) + 1), sharex=True)
for ax, n in zip(axs, names):
    im = ax.imshow(results[n]["class_band"], aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim)
    ax.set_yticks(range(len(CLASSES)))
    ax.set_yticklabels(CLASSES, fontsize=8)
    ax.set_title(f"{n}: mean board - laptop (dB); |mean| {results[n]['mean_abs']:.2f}, worst {results[n]['worst']:.1f}",
                 fontsize=10)
axs[-1].set_xlabel("mel band (0 = 20 Hz ... 39 = fs/2)")
fig.colorbar(im, ax=axs, shrink=0.6, label="board - laptop (dB)")
fig.savefig(os.path.join(FIG, "mission5_heatmap_class_band.png"), dpi=150, bbox_inches="tight")
plt.close(fig)

# time x band difference for one word clip and the silence clip, every setting
fig, axs = plt.subplots(2, len(names), figsize=(4 * len(names), 6.5), sharey=True)
for col, n in enumerate(names):
    for row, cid in enumerate([0, 120]):
        d = results[n]["dBL"][cid]
        im = axs[row, col].imshow(d.T, origin="lower", aspect="auto", cmap="RdBu_r", vmin=-20, vmax=20)
        axs[row, col].set_title(f"{n}\nclip {cid} ({CLIPS[cid][1]})", fontsize=9)
        if row == 1:
            axs[row, col].set_xlabel("frame")
fig.subplots_adjust(hspace=0.35)
axs[0, 0].set_ylabel("mel band")
axs[1, 0].set_ylabel("mel band")
fig.colorbar(im, ax=axs, shrink=0.6, label="board - laptop (dB), clipped to +-20")
fig.savefig(os.path.join(FIG, "mission5_heatmap_time_band.png"), dpi=130, bbox_inches="tight")
plt.close(fig)

fig, ax = plt.subplots(figsize=(11, 5))
for n in names:
    ax.plot(results[n]["per_band"], marker=".", label=n)
ax.set_yscale("log")
ax.set_xlabel("mel band")
ax.set_ylabel("mean |board - laptop| (dB, log scale)")
ax.set_title(f"Team {TEAM}: laptop vs board difference per band")
ax.grid(alpha=0.3, which="both")
ax.legend()
fig.savefig(os.path.join(FIG, "mission5_per_band.png"), dpi=150, bbox_inches="tight")
plt.close(fig)
print("\nwrote mission5_results.txt, mission5_per_band.csv, mission5_figures/*.png")
