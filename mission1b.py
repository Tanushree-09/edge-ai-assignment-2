"""Mission 1, part C. Run:  python mission1c.py
Fixes the 'Access is denied' error: only ONE Board object may hold COM3 at a time.
Press RST on the board before running, because the last sweep left it in a lossy state."""
import time
import numpy as np
from board_link import Board
from team_audio import clip_list, get_clip

TEAM, USB_PORT = 7, "COM3"
clips = clip_list(TEAM)
x = np.concatenate([get_clip(TEAM, cid, fs=16000, antialias=True) for cid, _ in clips[:10]])
payload = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2").tobytes()
n_expected = len(payload) // 2

def valid_run(b, spp, speed=0):
    t0 = time.perf_counter()
    r = b.stream(payload, fs=16000, fmt="i16", scale=1.0, feat=False, store="none",
                 speed=speed, samples_per_packet=spp)
    wall = time.perf_counter() - t0
    s = r["board"]
    ok = s["samples"] == n_expected and s["seq_gaps"] == 0 and s["bad_crc"] == 0
    return ok, r["bytes_sent"] / wall, s

def open_board(baud=None):
    return Board(USB_PORT, baud=baud) if baud else Board(USB_PORT)

# 1) Where does loss start? Repeat each size 3 times to see if it is deterministic.
b = open_board()
b.stream(payload[:6400], fs=16000, fmt="i16", feat=False, store="none", speed=1.0)  # warm-up
print("Boundary (3 runs each, speed=0)")
for spp in (16, 32, 40, 48, 56, 64):
    res = []
    for _ in range(3):
        ok, rate, s = valid_run(b, spp)
        res.append((ok, round(rate), s["samples"]))
    print(f"spp={spp:3d}", res)
b.ser.close()                       # release COM3 before opening it again

# 2) Does the baud passed to the port change USB speed? (spp 32 was valid)
print("USB baud independence (spp=32)")
for baud in (9600, 115200, 2000000):
    bb = open_board(baud)
    ok, rate, s = valid_run(bb, 32)
    print(f"baud={baud:8d}  valid={ok}  {rate:9.0f} B/s")
    bb.ser.close()

# 3) Bytes per second sent back as features (real stream, 10 s, speed=1)
b = open_board()
r = b.stream(payload, fs=16000, fmt="i16", scale=1.0, win=480, hop=320, nfft=512, mels=40,
             feat=True, store="none", speed=1.0, samples_per_packet=320)
print("stream keys:", sorted(r.keys()))
f = r["features"]
print("features shape", f.shape, "dtype", f.dtype, "expected", r["expected_features"],
      "lost", r["lost_features"])
print("compute_us mean", np.mean(r["compute_us"]), "max", np.max(r["compute_us"]))
fps = 16000 / 320
print("predicted back-rate if f32:", fps * (f.shape[1] * 4 + 13), "B/s")
print("predicted back-rate if i16:", fps * (f.shape[1] * 2 + 13), "B/s")
b.ser.close()