"""
quant.py -- quantise, pack, unpack and SQNR for Module 2 (team 7).

Follows the README's quantisation recipe exactly:

    q    = clip(round(x / S * (2**(b-1) - 1)), -2**(b-1), 2**(b-1) - 1)
    xhat = q * S / (2**(b-1) - 1)

The board dequantises the same way (pushSamples: x = q * qmaxInv * scale,
with qmaxInv = 1/32767 for i16 and 1/127 for i8), so xhat here is exactly
what the board computes its features from.

Used by Missions 2, 4 and 5:
    from quant import quantise, dequantise, pack, unpack, sqnr_db, to_payload
"""
import numpy as np

# fmt name -> (bits, little-endian numpy dtype); f32 is sent as-is
FORMATS = {"i16": (16, "<i2"), "i8": (8, "i1"), "f32": (32, "<f4")}


def qmax(bits: int) -> int:
    """Largest positive code: 32767 for int16, 127 for int8."""
    return 2 ** (bits - 1) - 1


def quantise(x: np.ndarray, bits: int, S: float = 1.0) -> np.ndarray:
    """Float samples -> integer codes. Values beyond +-S are clipped.

    The arithmetic stays in x's own precision (float32 for get_clip() output).
    That matches how the 144-clip recording on flash was made: doing it in
    float64 instead rounds a few exact-half samples the other way and gives a
    different CRC.
    """
    qm = qmax(bits)
    x = np.asarray(x)
    q = np.round(x / x.dtype.type(S) * x.dtype.type(qm))
    return np.clip(q, -qm - 1, qm).astype(np.int64)


def dequantise(q: np.ndarray, bits: int, S: float = 1.0) -> np.ndarray:
    """Integer codes -> float samples (what the board reconstructs)."""
    return np.asarray(q, dtype=np.float64) * S / qmax(bits)


def pack(q: np.ndarray, fmt: str) -> bytes:
    """Integer codes (or floats for f32) -> raw little-endian bytes for board_link.stream()."""
    _, dtype = FORMATS[fmt]
    return np.asarray(q).astype(dtype).tobytes()


def unpack(data: bytes, fmt: str) -> np.ndarray:
    """Raw bytes (e.g. from Board.dump()) -> integer codes (or floats for f32)."""
    _, dtype = FORMATS[fmt]
    return np.frombuffer(data, dtype=dtype)


def to_payload(x: np.ndarray, fmt: str, S: float = 1.0) -> bytes:
    """Shortcut: float audio -> bytes ready to stream, in format fmt with scale S."""
    if fmt == "f32":
        return pack(np.asarray(x, dtype=np.float32), "f32")
    bits, _ = FORMATS[fmt]
    return pack(quantise(x, bits, S), fmt)


def reconstruct(x: np.ndarray, fmt: str, S: float = 1.0) -> np.ndarray:
    """What the board will see after quantise -> dequantise."""
    if fmt == "f32":
        return np.asarray(x, dtype=np.float32).astype(np.float64)
    bits, _ = FORMATS[fmt]
    return dequantise(quantise(x, bits, S), bits, S)


def sqnr_db(x: np.ndarray, xhat: np.ndarray) -> float:
    """SQNR = 10*log10(signal power / error power)."""
    x = np.asarray(x, dtype=np.float64)
    err = x - np.asarray(xhat, dtype=np.float64)
    return 10 * np.log10(np.mean(x ** 2) / max(np.mean(err ** 2), 1e-30))


def clip_fraction(x: np.ndarray, S: float) -> float:
    """Fraction of samples whose magnitude exceeds S (they get clipped)."""
    return float(np.mean(np.abs(x) > S))


if __name__ == "__main__":
    # self-test: pack/unpack round trip and the known int16 step size
    rng = np.random.default_rng(0)
    x = rng.uniform(-1, 1, 1000)
    for fmt in ("i16", "i8"):
        bits, _ = FORMATS[fmt]
        q = quantise(x, bits)
        assert np.array_equal(unpack(pack(q, fmt), fmt), q), fmt
        print(f"{fmt}: round trip OK, SQNR of uniform noise = {sqnr_db(x, dequantise(q, bits)):.1f} dB "
              f"(theory ~ 6.02*{bits} = {6.02 * bits:.1f} dB)")
