// features_host.cpp -- run the board's features.h on the laptop, for testing.
// Mission 3, team 7.  Build (mission3_check.py does this for you):
//   g++ -O2 -std=gnu++17 -I../doorbell_board_starter features_host.cpp -o features_host
// Usage:
//   features_host <in.f32> <out.f32> fs win hop nfft mels mfcc
// Reads float32 samples (already dequantised, like the board's pushSamples), frames
// them exactly like the sketch does, and writes float32 features, one frame after another.
// Prints the average time per frame on THIS laptop (not the board) to stderr.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "features.h"

int main(int argc, char **argv) {
  if (argc != 9) { fprintf(stderr, "usage: in out fs win hop nfft mels mfcc\n"); return 2; }
  FeatCfg c;
  c.fs = atoi(argv[3]); c.win = atoi(argv[4]); c.hop = atoi(argv[5]);
  c.nfft = atoi(argv[6]); c.mels = atoi(argv[7]); c.mfcc = atoi(argv[8]);
  FeaturePipeline fp;
  if (!fp.begin(c)) { fprintf(stderr, "bad feature settings\n"); return 1; }

  FILE *fi = fopen(argv[1], "rb");
  if (!fi) { fprintf(stderr, "cannot open %s\n", argv[1]); return 1; }
  std::vector<float> x;
  float v;
  while (fread(&v, 4, 1, fi) == 1) x.push_back(v);
  fclose(fi);

  std::vector<float> out(fp.outSize());
  FILE *fo = fopen(argv[2], "wb");
  long frames = 0;
  double total_us = 0;
  for (size_t s = 0; s + c.win <= x.size(); s += c.hop) {   // same framing as the sketch
    auto t0 = std::chrono::high_resolution_clock::now();
    fp.compute(&x[s], out.data());
    auto t1 = std::chrono::high_resolution_clock::now();
    total_us += std::chrono::duration<double, std::micro>(t1 - t0).count();
    fwrite(out.data(), 4, out.size(), fo);
    frames++;
  }
  fclose(fo);
  fprintf(stderr, "frames=%ld laptop_us_per_frame=%.1f\n", frames, frames ? total_us / frames : 0.0);
  return 0;
}
