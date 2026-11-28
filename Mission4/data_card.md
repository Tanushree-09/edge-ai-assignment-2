# Data card: `team_07_dataset.npz`

**Team 7 (SynaptiX) · AI255TBD Edge AI, Module 2 "The Doorbell's Ears" · recorded 28 Nov 2026**

## Source
144 one-second clips from `team_audio.py` for team 7: 24 each of `on`, `off`, `stop`, `go`, `_unknown` (other words) and `_silence`. Words are speech-synthesiser recordings from `speech_pool.npz` (many voices and accents), placed at a random time in the clip at a random level (0.35–0.7) and speed (±7 %). Every clip, silence included, contains our doorbell's "room": noise, 100 Hz mains hum and the power-supply whine at 6,351 Hz.

## How it was made
| Setting | Value |
|---|---|
| Sampling | 16 kHz, anti-alias filter on (`antialias=True`) |
| Format sent | int16, scale S = 1.0 (`q = round(x·32767)`) |
| Link | ESP32-S3 COM (UART) port at 921,600 baud, `speed=1` (real time), 320 samples per packet |
| Features | log-mel, computed **on the board** while streaming: win 480 (30 ms), hop 320 (20 ms), nfft 512, Hann window, 40 HTK mel bands 20 Hz–8 kHz, `10·log10(max(band, 1e-10))` |
| Board compute | 700 µs per frame on average (max 726 µs), 3.5 % of the 20 ms budget |
| Recording | 4,608,000 bytes in PSRAM, then `SAVE` to flash (FAT), CRC `2fc66214` |

## Contents
7,056 frames × 40 features (float32 dB), each with `label`, `label_id`, `clip_id` (0–143), `first_sample` and `frame_in_clip` (0–48).
**Frames per class: 1,176 each** (24 clips × 49 frames). The 143 frames that straddle two clips were dropped (listed in `dropped_first_sample`).

## What was lost, and how we know
**Nothing was lost in this run.** Every count was checked against a prediction made before streaming:

| Count | Predicted | Measured |
|---|---|---|
| Data packets sent / received | 7,200 / 7,200 | `packets_sent` 7,200, `frames_ok` 7,201 (incl. END) |
| Sequence gaps, bad CRC, duplicates, UART errors | 0 | 0, 0, 0, 0 |
| Samples | 2,304,000 | 2,304,000 |
| Feature frames | 7,199 | 7,199 received, 0 bad CRC on the way back |

- `first_sample` steps by exactly 320 on every frame.
- All 7,199 board frames match NumPy (run on the same quantised samples) at the position the board reports, worst 0.00012 dB.
- The flash copy's CRC matches what was sent. An earlier SAVE of the identical recording (same CRC) passed an unplug/replug check with 0 differing samples.

**How the loss accounting was tested.** We deliberately skipped packets 10, 11 and 200. The board reported `seq_gaps=3`, and the three packets were located from jumps in `first_sample`. The 5 feature frames whose windows overlap them were missing.

The sketch was changed so a lost packet cannot shift any later label: missing samples are counted and zero-filled, and the next frame restarts on the hop grid. Labels come only from `first_sample`, never from counting frames.

## Known problems
- **Labels are per clip, not per frame.** A word fills only part of its 1-second clip (a few hundred ms in our log-mel plots), so many frames in a word clip are only background. They still carry the word's label.
- **Room sounds are present in every class.** The whine (mel bands 36–37) and the hum (band 1) are identical across classes, so a model could latch onto level differences in them.
- **Neighbouring frames overlap by 160 samples and are strongly correlated.** Split train and test by `clip_id`, never by frame, or the test score will be too optimistic.
- **The data is small and synthetic.** There are 24 clips per class, all synthetic voices, all in one simulated room (team 7's). There are no real microphones, distances or reverberation.
- **Quantisation sets a noise floor.** Data is int16 with S = 1: SQNR about 72 dB on silence and 76–80 dB on words. The quietest bands sit on this floor.

## Do not use this data for
- Claiming accuracy on real doorbell audio, other rooms or real microphones.
- Speaker or accent recognition: voices are synthetic and their identities are not recorded.
- Finding exactly when a word starts or stops: the labels don't say.
- Comparing with other teams' data: each team's room and speakers differ.
- Evaluating with a random frame-level split.
