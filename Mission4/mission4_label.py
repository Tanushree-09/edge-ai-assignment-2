"""
mission4_label.py -- label every board feature frame and save the dataset. Mission 4, team 7.

    python Mission4/mission4_label.py                    # uses runs/full.npz
    python Mission4/mission4_label.py --run runs/skip_after_fix.npz --out test.npz

Labelling rule
  The stream is the 144 clips of clip_list(7) back to back, 16,000 samples each, in order.
  A frame's clip is decided ONLY by the board's own first_sample (never by counting frames),
  so a lost packet or a lost feature frame cannot shift the labels of the frames after it:
      clip of first sample = first_sample // 16000
      clip of last sample  = (first_sample + win - 1) // 16000
  If those differ, the frame STRADDLES two clips. We drop it: with win 480 / hop 320 the
  straddler is 320 samples of one clip and 160 of the next, so neither label is honest.
  It is the 50th frame of every clip except the last: 143 frames.

Output: Mission4/team_07_dataset.npz with, for every kept frame,
  features (n, 40) float32   log-mel dB computed ON THE BOARD
  label    (n,)    str       on / off / stop / go / _unknown / _silence
  label_id (n,)    int       index into CLASSES
  clip_id  (n,)    int       0..143
  first_sample (n,) int      the board's first_sample
  frame_in_clip (n,) int     0..48
plus dropped_first_sample (frames dropped as straddlers) and meta (JSON: settings, counts, board summary).
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from team_audio import CLASSES, clip_list          # noqa: E402

TEAM, CLIP_LEN = 7, 16000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=os.path.join(HERE, "runs", "full.npz"))
    ap.add_argument("--out", default=os.path.join(HERE, "team_07_dataset.npz"))
    a = ap.parse_args()

    r = np.load(a.run)
    meta = json.loads(str(r["meta"]))
    F, fs_ = r["features"], r["first_sample"].astype(np.int64)
    win, hop = meta["win"], meta["hop"]
    clips = dict(clip_list(TEAM))                    # clip_id -> label
    n_clips = len(clips)

    c_first = fs_ // CLIP_LEN
    c_last = (fs_ + win - 1) // CLIP_LEN
    straddle = c_first != c_last
    beyond = c_first >= n_clips                      # cannot happen for a clean stream; guard anyway
    keep = ~straddle & ~beyond

    clip_id = c_first[keep]
    label = np.array([clips[int(c)] for c in clip_id])
    label_id = np.array([CLASSES.index(l) for l in label])
    frame_in_clip = (fs_[keep] - clip_id * CLIP_LEN) // hop

    # ---------------------------------------------------------------- report
    per_clip = np.bincount(clip_id, minlength=n_clips)
    expect_per_clip = 1 + (CLIP_LEN - win) // hop
    lines = [
        f"run: {os.path.basename(a.run)}  ({meta['when']}, port {meta['port']}, speed {meta['speed']}, skip {meta['skip']})",
        f"frames received from the board: {len(fs_):,} (expected {meta['expected_features']:,})",
        f"straddling two clips (dropped):  {int(straddle.sum()):,}",
        f"kept and labelled:               {int(keep.sum()):,}",
        f"frames per clip: min {per_clip.min()}, max {per_clip.max()} (a whole clip gives {expect_per_clip})",
    ]
    short = np.flatnonzero(per_clip < expect_per_clip)
    if len(short):
        lines.append(f"clips with fewer than {expect_per_clip} frames (lost packets/frames): "
                     + ", ".join(f"{c} ({clips[int(c)]}): {per_clip[c]}" for c in short))
    lines.append("frames per class: " + ", ".join(f"{c} {int((label == c).sum())}" for c in CLASSES))
    for s in lines:
        print(s)

    np.savez_compressed(
        a.out, features=F[keep].astype(np.float32), label=label, label_id=label_id, clip_id=clip_id,
        first_sample=fs_[keep], frame_in_clip=frame_in_clip, dropped_first_sample=fs_[straddle | beyond],
        classes=np.array(CLASSES),
        meta=json.dumps(dict(team=TEAM, source_run=os.path.basename(a.run), fs=meta["fs"], fmt=meta["fmt"],
                             scale=meta["scale"], antialias=meta["antialias"], win=win, hop=hop, nfft=meta["nfft"],
                             mels=meta["mels"], feature="log-mel dB, computed on the ESP32-S3",
                             straddle_rule="dropped frames whose window spans two clips",
                             n_kept=int(keep.sum()), n_dropped=int((straddle | beyond).sum()),
                             frames_per_class={c: int((label == c).sum()) for c in CLASSES},
                             board=meta["board"], saved=meta.get("saved"))))
    with open(os.path.splitext(a.out)[0] + "_summary.txt", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"wrote {os.path.relpath(a.out, os.path.dirname(HERE))} and its _summary.txt")


if __name__ == "__main__":
    main()
