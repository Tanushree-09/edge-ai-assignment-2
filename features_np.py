"""
features_np.py -- the laptop's log-mel / MFCC pipeline (Module 2, team 7).

Follows the README recipe (section 5), which is also what features.h does on the board:
  1. frame k = samples k*hop .. k*hop+win-1, whole frames only
  2. multiply by np.hanning(win)                (symmetric Hann)
  3. zero-pad to nfft, FFT, P[k] = |X[k]|^2 / nfft   for k = 0 .. nfft/2
  4. mels HTK triangles, edges evenly spaced on mel = 2595*log10(1 + f/700), 20 Hz .. fs/2
  5. 10*log10(max(band, 1e-10))
  6. optional: orthonormal DCT-II, keep the first mfcc values

    from features_np import features
    F = features(x, fs=16000, win=480, hop=320, nfft=512, mels=40, mfcc=0)   # (frames, 40)
"""
import numpy as np


def hz2mel(f):
    return 2595.0 * np.log10(1.0 + np.asarray(f, dtype=np.float64) / 700.0)


def mel2hz(m):
    return 700.0 * (10.0 ** (np.asarray(m, dtype=np.float64) / 2595.0) - 1.0)


def mel_filterbank(fs, nfft, mels, fmin=20.0):
    """(mels, nfft/2+1) matrix of triangle weights.

    A bin at frequency f belongs to triangle m with edges lo < centre < hi:
      rising edge   lo < f <= centre : (f - lo) / (centre - lo)
      falling edge  centre < f < hi  : (hi - f) / (hi - centre)
    The < / <= choices are the same as features.h, so edge bins match exactly.
    """
    nb = nfft // 2 + 1
    edges = mel2hz(np.linspace(hz2mel(fmin), hz2mel(fs / 2.0), mels + 2))
    f = np.arange(nb) * fs / nfft
    W = np.zeros((mels, nb))
    for m in range(mels):
        lo, ce, hi = edges[m], edges[m + 1], edges[m + 2]
        up = (f > lo) & (f <= ce)
        down = (f > ce) & (f < hi)
        W[m, up] = (f[up] - lo) / (ce - lo)
        W[m, down] = (hi - f[down]) / (hi - ce)
    return W


def dct_matrix(mfcc, mels):
    """Orthonormal DCT-II rows: D[q, m] = s_q * cos(pi*q*(2m+1)/(2*mels))."""
    q = np.arange(mfcc)[:, None]
    m = np.arange(mels)[None, :]
    D = np.cos(np.pi * q * (2 * m + 1) / (2.0 * mels))
    D *= np.where(q == 0, np.sqrt(1.0 / mels), np.sqrt(2.0 / mels))
    return D


def frame_starts(n_samples, win, hop):
    """First sample of every whole frame."""
    if n_samples < win:
        return np.zeros(0, dtype=np.int64)
    return np.arange(1 + (n_samples - win) // hop, dtype=np.int64) * hop


def power_spectrum(x, fs=16000, win=480, hop=320, nfft=512):
    """(frames, nfft/2+1) power spectrum P = |X|^2/nfft of Hann-windowed frames."""
    if nfft < win or nfft & (nfft - 1):
        raise ValueError("nfft must be a power of 2 and at least win")
    x = np.asarray(x, dtype=np.float64)
    starts = frame_starts(len(x), win, hop)
    if len(starts) == 0:
        return np.zeros((0, nfft // 2 + 1))
    frames = x[starts[:, None] + np.arange(win)[None, :]]      # (frames, win)
    X = np.fft.rfft(frames * np.hanning(win), n=nfft, axis=1)  # zero-pads to nfft
    return (np.abs(X) ** 2) / nfft


def features(x, fs=16000, win=480, hop=320, nfft=512, mels=40, mfcc=0):
    """Log-mel (or MFCC if mfcc > 0) features, one row per frame."""
    P = power_spectrum(x, fs, win, hop, nfft)
    logmel = 10.0 * np.log10(np.maximum(P @ mel_filterbank(fs, nfft, mels).T, 1e-10))
    if mfcc:
        return logmel @ dct_matrix(mfcc, mels).T
    return logmel


if __name__ == "__main__":
    # sanity check: a 1 kHz tone should light up the mel band whose centre is nearest 1 kHz
    fs = 16000
    t = np.arange(fs) / fs
    F = features(0.5 * np.sin(2 * np.pi * 1000 * t), fs)
    centres = mel2hz(np.linspace(hz2mel(20), hz2mel(fs / 2), 42))[1:-1]
    print("shape", F.shape, "(expected (49, 40))")
    print("loudest band", F.mean(0).argmax(), "centre %.0f Hz" % centres[F.mean(0).argmax()],
          "| band nearest 1 kHz:", np.abs(centres - 1000).argmin())
