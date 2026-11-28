"""
mission2_record_save.py -- Mission 2, board part. Team 7.

Stream all 144 clips into PSRAM, SAVE them to flash, and prove the copy is exact.
Then, after a power cut, prove flash kept it and PSRAM did not.

Settings (the team's Mission 2 choice): 16 kHz, anti-alias filter on, int16, S = 1.0,
clips concatenated in clip_list() order. That is 2,304,000 samples = 4,608,000 bytes.

    python Mission2/mission2_record_save.py --port COM4 record    # stream + SAVE + CRC checks
    (unplug the board, plug it back in)
    python Mission2/mission2_record_save.py --port COM4 check     # dump flash, compare with what we sent

COM4 = the COM (UART) port on our laptop, COM3 = native USB. Change --port if yours differ.
"""
import argparse
import json
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from board_link import Board                      # noqa: E402
from team_audio import clip_list, get_clip        # noqa: E402
from quant import to_payload, unpack              # noqa: E402

TEAM, FS, FMT, S, SPP = 7, 16000, "i16", 1.0, 320
RECORD_FILE = os.path.join(HERE, "mission2_recording.json")


def build_payload():
    x = np.concatenate([get_clip(TEAM, cid, fs=FS, antialias=True) for cid, _ in clip_list(TEAM)])
    return to_payload(x, FMT, S)


def sync(b, tries=5):
    """Get the board into a known state: discard boot messages until PING -> PONG."""
    for _ in range(tries):
        b.ser.reset_input_buffer()
        b.ser.write(b"PING\n")
        line = b.ser.readline().decode(errors="replace").strip()
        if line == "PONG":
            return
        time.sleep(0.3)
    raise RuntimeError("board did not answer PING (port? baud? sketch flashed?)")


def check(name, got, want):
    ok = got == want
    print(f"  {'OK ' if ok else 'BAD'} {name:28s} got {got!s:>12}   expected {want!s:>12}")
    return ok


def record(b, speed):
    payload = build_payload()
    n_samples = len(payload) // 2
    n_packets = -(-n_samples // SPP)
    sent_crc = zlib.crc32(payload)
    print(f"Prediction: {n_samples:,} samples, {len(payload):,} bytes, {n_packets:,} data packets + 1 END, "
          f"{n_samples / FS:.0f} s of audio -> about {n_samples / FS / max(speed, 1e-9):.0f} s at speed={speed}")
    print(f"CRC of what we send: {sent_crc:08x}")

    b.free()                                   # release any old recording first
    t = time.time()
    r = b.stream(payload, fs=FS, fmt=FMT, scale=S, feat=False, store="psram", max_bytes=len(payload),
                 speed=speed, samples_per_packet=SPP)
    bd = r["board"] or {}
    print(f"\nStream finished in {time.time() - t:.1f} s, board says why={bd.get('why')}")
    ok = all([
        check("packets_sent (laptop)", r["packets_sent"], n_packets),
        check("frames_ok (board, +END)", bd.get("frames_ok"), n_packets + 1),
        check("seq_gaps", bd.get("seq_gaps"), 0),
        check("bad_crc", bd.get("bad_crc"), 0),
        check("dup", bd.get("dup"), 0),
        check("uart_errors", bd.get("uart_errors"), 0),
        check("samples", bd.get("samples"), n_samples),
        check("stored bytes", bd.get("stored"), len(payload)),
        check("store_full", bd.get("store_full"), 0),
    ])
    c = b.crc("psram")
    ok &= check("PSRAM crc", f"{c.get('crc', 0):08x}", f"{sent_crc:08x}")

    print("\nSAVE (PSRAM -> flash) ...")
    sv = b.save()
    print(f"  board: n={sv.get('n'):,} bytes in {sv.get('us', 0) / 1e6:.2f} s "
          f"({sv.get('n', 0) / max(sv.get('us', 1), 1):.2f} MB/s)")
    ok &= check("SAVE crc", f"{sv.get('crc', 0):08x}", f"{sent_crc:08x}")
    c = b.crc("flash")
    ok &= check("flash n", c.get("n"), len(payload))
    ok &= check("flash crc", f"{c.get('crc', 0):08x}", f"{sent_crc:08x}")
    info = b.info()
    print(f"  flash file system: {info.get('fs_used', 0):,} of {info.get('fs_total', 0):,} bytes used, "
          f"{info.get('fs_total', 0) - info.get('fs_used', 0):,} free")

    with open(RECORD_FILE, "w") as fh:
        json.dump(dict(team=TEAM, fs=FS, fmt=FMT, scale=S, antialias=True, samples=n_samples,
                       bytes=len(payload), crc=f"{sent_crc:08x}", saved_us=sv.get("us"),
                       fs_total=info.get("fs_total"), fs_used=info.get("fs_used"),
                       when=time.strftime("%Y-%m-%d %H:%M:%S")), fh, indent=2)
    print(f"\n{'ALL CHECKS PASSED' if ok else 'SOME CHECKS FAILED'}; wrote {os.path.basename(RECORD_FILE)}")
    print("Now unplug the board, plug it back in, and run:  ... check")


def after_replug(b):
    payload = build_payload()
    sent_crc = zlib.crc32(payload)
    print(f"Expected: {len(payload):,} bytes, crc {sent_crc:08x}")

    c = b.crc("psram")
    print(f"PSRAM after power cut: n={c.get('n')} bytes  -> {'lost, as expected (PSRAM is volatile)' if not c.get('n') else 'still there?!'}")

    t = time.time()
    data = b.dump("flash")
    print(f"Dumped {len(data):,} bytes from flash in {time.time() - t:.1f} s")
    ok = check("flash bytes", len(data), len(payload))
    ok &= check("crc of dumped bytes", f"{zlib.crc32(data):08x}", f"{sent_crc:08x}")
    bc = b.crc("flash")
    ok &= check("board's own flash crc", f"{bc.get('crc', 0):08x}", f"{sent_crc:08x}")
    if len(data) == len(payload):
        diff = np.count_nonzero(unpack(data, FMT) != unpack(payload, FMT))
        ok &= check("samples that differ", diff, 0)
    print(f"\n{'RECORDING SURVIVED THE POWER CUT' if ok else 'MISMATCH: recording did not survive intact'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--speed", type=float, default=1.0, help="1 = real time (the brief), 0 = as fast as possible")
    ap.add_argument("what", choices=["record", "check"])
    a = ap.parse_args()
    b = Board(a.port, a.baud)
    try:
        sync(b)
        record(b, a.speed) if a.what == "record" else after_replug(b)
    finally:
        b.close()


if __name__ == "__main__":
    main()
