// features.h -- the board's feature pipeline, FAST version (Mission 3, team 7)
// Same definition as the handout and the starter (outputs agree to well under 0.05 dB):
//   frame -> Hann (symmetric, numpy.hanning) -> zero-pad to nfft -> |FFT|^2 / nfft
//   -> HTK mel triangles, 20 Hz .. fs/2 -> 10*log10(max(m,1e-10)) -> optional DCT-II (ortho)
// Pure C++, no Arduino calls, so it also compiles on a laptop (Mission3/features_host.cpp).
//
// What changed from the starter (kept in Mission3/features_starter.h):
//  1. Twiddle table. The starter called cosf() and sinf() 257*480 = 123,360 times EACH per
//     frame. Every value it needed is cos/sin(2*pi*k/nfft) for one of nfft/2 angles, so we
//     compute those once in begin() (in double, then store as float) and only look them up.
//  2. Radix-2 FFT instead of the DFT formula. The DFT does nb*win ~ 123,000 multiply-adds;
//     an iterative radix-2 FFT does (nfft/2)*log2(nfft) = 256*9 = 2,304 butterflies.
//     Step A: put sample n at position bitrev(n) (bit-reversal permutation).
//     Step B: log2(nfft) stages; stage with block size L combines pairs (a, a+L/2) using
//             twiddle W = exp(-j*2*pi*j/L) = table entry j*(nfft/L).
//  3. Sparse mel filterbank. Each triangle covers only a few bins, so instead of a dense
//     mels x nb matrix (40*257 = 10,280 multiplies, mostly by zero) we store, per band,
//     the first non-zero bin and its run of weights (~2*nb = ~514 multiplies in total).
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct FeatCfg {
  int fs = 16000, win = 480, hop = 320, nfft = 512, mels = 40, mfcc = 0;
};

class FeaturePipeline {
 public:
  FeatCfg c;
  bool ok = false;

  bool begin(const FeatCfg &cfg) {
    end();
    c = cfg;
    if (c.nfft < 16 || c.nfft > 2048 || (c.nfft & (c.nfft - 1)) || c.win > c.nfft || c.win < 2 ||
        c.hop < 1 || c.mels < 1 || c.mels > 128 || c.mfcc < 0 || c.mfcc > c.mels) return false;
    nb = c.nfft / 2 + 1;
    log2n = 0;
    while ((1 << log2n) < c.nfft) log2n++;

    window = alloc(c.win); re = alloc(c.nfft); im = alloc(c.nfft); pw = alloc(nb); melv = alloc(c.mels);
    twc = alloc(c.nfft / 2); tws = alloc(c.nfft / 2);
    bitrev = (uint16_t *)malloc(sizeof(uint16_t) * c.nfft);
    melStart = (uint16_t *)malloc(sizeof(uint16_t) * c.mels);
    melLen = (uint16_t *)malloc(sizeof(uint16_t) * c.mels);
    melOff = (uint16_t *)malloc(sizeof(uint16_t) * c.mels);
    if (c.mfcc) dct = alloc((size_t)c.mfcc * c.mels);
    if (!window || !re || !im || !pw || !melv || !twc || !tws || !bitrev || !melStart || !melLen || !melOff ||
        (c.mfcc && !dct)) { end(); return false; }

    // Hann window, identical to the starter (and to numpy.hanning)
    for (int n = 0; n < c.win; n++) window[n] = 0.5f - 0.5f * cosf(2.0f * (float)M_PI * n / (c.win - 1));

    // 1. twiddle table: W^k = cos(2*pi*k/N) - j*sin(2*pi*k/N), k = 0 .. N/2-1 (computed in double)
    for (int k = 0; k < c.nfft / 2; k++) {
      double a = 2.0 * M_PI * k / c.nfft;
      twc[k] = (float)cos(a);
      tws[k] = (float)sin(a);
    }
    // bit-reversal table: bitrev[n] = n with its log2n bits in reverse order
    for (int n = 0; n < c.nfft; n++) {
      int r = 0;
      for (int b = 0; b < log2n; b++) if (n & (1 << b)) r |= 1 << (log2n - 1 - b);
      bitrev[n] = (uint16_t)r;
    }

    // 3. HTK mel filterbank, same triangles as the starter, stored sparsely
    auto hz2mel = [](double f) { return 2595.0 * log10(1.0 + f / 700.0); };
    auto mel2hz = [](double m) { return 700.0 * (pow(10.0, m / 2595.0) - 1.0); };
    double m0 = hz2mel(20.0), m1 = hz2mel(c.fs / 2.0);
    double *edge = (double *)malloc(sizeof(double) * (c.mels + 2));
    float *dense = alloc(nb);
    if (!edge || !dense) { free(edge); free(dense); end(); return false; }
    for (int i = 0; i < c.mels + 2; i++) edge[i] = mel2hz(m0 + (m1 - m0) * i / (c.mels + 1));
    int total = 0;
    for (int pass = 0; pass < 2; pass++) {          // pass 0: count weights, pass 1: store them
      total = 0;
      for (int m = 0; m < c.mels; m++) {
        int first = -1, last = -1;
        for (int k = 0; k < nb; k++) {
          double f = (double)k * c.fs / c.nfft, lo = edge[m], ce = edge[m + 1], hi = edge[m + 2], w = 0;
          if (f > lo && f <= ce) w = (f - lo) / (ce - lo);
          else if (f > ce && f < hi) w = (hi - f) / (hi - ce);
          dense[k] = (float)w;
          if (w != 0) { if (first < 0) first = k; last = k; }
        }
        int len = first < 0 ? 0 : last - first + 1;
        if (pass == 1) {
          melStart[m] = (uint16_t)(first < 0 ? 0 : first);
          melLen[m] = (uint16_t)len;
          melOff[m] = (uint16_t)total;
          for (int i = 0; i < len; i++) melw[total + i] = dense[first + i];
        }
        total += len;
      }
      if (pass == 0) {
        melw = alloc(total > 0 ? total : 1);
        if (!melw) { free(edge); free(dense); end(); return false; }
      }
    }
    free(edge);
    free(dense);

    for (int q = 0; q < c.mfcc; q++)
      for (int m = 0; m < c.mels; m++)
        dct[(size_t)q * c.mels + m] = (float)((q == 0 ? sqrt(1.0 / c.mels) : sqrt(2.0 / c.mels)) *
                                              cos(M_PI * q * (2 * m + 1) / (2.0 * c.mels)));
    ok = true;
    return true;
  }

  int outSize() const { return c.mfcc ? c.mfcc : c.mels; }

  // frame: c.win float samples (already dequantised). out: outSize() floats.
  void compute(const float *frame, float *out) {
    // window + zero-pad, written straight into bit-reversed order (step A of the FFT)
    for (int n = 0; n < c.nfft; n++) {
      int r = bitrev[n];
      re[r] = n < c.win ? frame[n] * window[n] : 0.0f;
      im[r] = 0.0f;
    }
    fft();
    for (int k = 0; k < nb; k++) pw[k] = (re[k] * re[k] + im[k] * im[k]) / c.nfft;
    for (int m = 0; m < c.mels; m++) {
      const float *w = melw + melOff[m];
      const float *p = pw + melStart[m];
      float s = 0;
      for (int i = 0; i < melLen[m]; i++) s += w[i] * p[i];
      melv[m] = 10.0f * log10f(s > 1e-10f ? s : 1e-10f);
    }
    if (!c.mfcc) { memcpy(out, melv, sizeof(float) * c.mels); return; }
    for (int q = 0; q < c.mfcc; q++) {
      const float *d = dct + (size_t)q * c.mels; float s = 0;
      for (int m = 0; m < c.mels; m++) s += d[m] * melv[m];
      out[q] = s;
    }
  }

  void end() {
    float **fs_[] = {&window, &re, &im, &pw, &melw, &melv, &dct, &twc, &tws};
    for (auto p : fs_) { free(*p); *p = nullptr; }
    uint16_t **us_[] = {&bitrev, &melStart, &melLen, &melOff};
    for (auto p : us_) { free(*p); *p = nullptr; }
    ok = false;
  }
  ~FeaturePipeline() { end(); }

 private:
  int nb = 0, log2n = 0;
  float *window = nullptr, *re = nullptr, *im = nullptr, *pw = nullptr, *melw = nullptr,
        *melv = nullptr, *dct = nullptr, *twc = nullptr, *tws = nullptr;
  uint16_t *bitrev = nullptr, *melStart = nullptr, *melLen = nullptr, *melOff = nullptr;

  static float *alloc(size_t n) { return (float *)malloc(sizeof(float) * n); }

  // 2. Iterative radix-2 decimation-in-time FFT, in place on re/im (input already bit-reversed).
  //    Stage with block size L: for each block, for j < L/2, butterfly between a = start+j and
  //    b = a+L/2 with W = exp(-j*2*pi*j/L) = twc[j*N/L] - j*tws[j*N/L]:
  //       t = W * x[b];   x[b] = x[a] - t;   x[a] = x[a] + t
  void fft() {
    const int N = c.nfft;
    for (int L = 2; L <= N; L <<= 1) {
      const int half = L >> 1, step = N / L;
      for (int j = 0; j < half; j++) {
        const float wr = twc[j * step], wi = -tws[j * step];
        for (int a = j; a < N; a += L) {
          const int b = a + half;
          const float tr = wr * re[b] - wi * im[b];
          const float ti = wr * im[b] + wi * re[b];
          re[b] = re[a] - tr; im[b] = im[a] - ti;
          re[a] += tr;        im[a] += ti;
        }
      }
    }
  }
};
