
import numpy as np
from board_link import Board

PORT = "COM4"
FS = 16000

b = Board(PORT, baud=921600)

# Test increasing PSRAM recording durations
durations = [32, 64, 128, 192, 224, 240, 250]

for duration in durations:
    samples = FS * duration
    payload = np.zeros(samples, dtype="<i2").tobytes()

    print(f"\nTesting PSRAM: {duration} seconds")
    print("Payload:", len(payload), "bytes")

    try:
        result = b.stream(
            payload,
            fs=FS,
            fmt="i16",
            scale=1.0,
            feat=False,
            store="psram",
            max_bytes=len(payload),
            speed=4.0,
            samples_per_packet=320
        )

        board = result["board"]

        print("Stored:", board["stored"])
        print("Store full:", board["store_full"])
        print("CRC errors:", board["bad_crc"])

        if board["stored"] == len(payload) and board["store_full"] == 0:
            recovered = b.dump("psram")
            if isinstance(recovered, np.ndarray):
                recovered = recovered.tobytes()
            else:
                recovered = bytes(recovered)

            print("Exact match:", recovered == payload)
        else:
            print("INCOMPLETE")

    except RuntimeError as e:
        print("ALLOCATION FAILED:", e)
        break
