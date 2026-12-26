// The slow part of frontend/src/pitch.ts: one hop of the result of a convolution. Compiled to chordmaker/models/swiftf0.wasm, which only needs doing again if this changes:
//     pip install ziglang
//     python -m ziglang cc --target=wasm32-freestanding -mcpu=baseline+simd128 -O3 -nostdlib -Wl,--no-entry -Wl,--import-memory -Wl,--strip-all -o chordmaker/models/swiftf0.wasm tools/pitch.c
#include <wasm_simd128.h>

// `in` are the hops around, one for each step of the kernel in time, or null. Each channel takes `wide` numbers, and its first bin is at `edge`.
__attribute__((export_name("convolve")))
void convolve(float *out, const float *const *in, const float *weights, const float *offsets, int from, int to, int tall, int length, int apart, int bins, int wide, int edge) {
  for (int o = 0; o < to; o++) {
    float *start = out + o * wide + edge;
    for (int i = 0; i < bins; i += 4) wasm_v128_store(start + i, wasm_f32x4_splat(offsets[o]));
    for (int t = 0; t < length; t++) {
      if (!in[t]) continue;
      for (int c = 0; c < from; c++) {
        const float *w = weights + ((o * from + c) * tall) * length + t;
        const float *x = in[t] + c * wide + edge - tall / 2 * apart;
        for (int i = 0; i < bins; i += 4) {
          v128_t sum = wasm_v128_load(start + i);
          for (int k = 0; k < tall; k++) sum = wasm_f32x4_add(sum, wasm_f32x4_mul(wasm_f32x4_splat(w[k * length]), wasm_v128_load(x + i + k * apart)));
          wasm_v128_store(start + i, sum);
        }
      }
    }
    for (int i = bins; i & 3; i++) start[i] = 0; // the last four can go past the end
  }
}
