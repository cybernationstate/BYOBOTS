// Standalone WebAssembly image codec and Martin M1 audio export.
// Import only the math sine function. No maps, camera upload or remote scripts.
using u8 = unsigned char;
using u32 = unsigned;
using u64 = unsigned long long;
constexpr u32 pixels = 320 * 256, rate = 96000;
static u8 rgba[pixels * 4], indexed[pixels], audio[rate * 6];
static u32 written, random_state;
static u64 elapsed_ns, total;
static double phase;
extern "C" {
__attribute__((import_module("math"), import_name("sin"))) double sine(double);
u8 *rgba_ptr() { return rgba; }
u8 *index_ptr() { return indexed; }
u8 *audio_ptr() { return audio; }
int pack(u32 n) {
  if (n > pixels)
    return 0;
  for (u32 i = 0; i < n; i++)
    indexed[i] = (rgba[4 * i] & 224) | ((rgba[4 * i + 1] >> 3) & 28) |
                 (rgba[4 * i + 2] >> 6);
  return n;
}
int unpack(u32 n) {
  if (n > pixels)
    return 0;
  for (u32 i = 0; i < n; i++) {
    auto v = indexed[i];
    rgba[4 * i] = (v >> 5) * 255 / 7;
    rgba[4 * i + 1] = ((v >> 2) & 7) * 255 / 7;
    rgba[4 * i + 2] = (v & 3) * 85;
    rgba[4 * i + 3] = 255;
  }
  return n;
}
static double noise() {
  random_state = 1664525u * random_state + 1013904223u;
  return double(random_state) / 4294967296.;
}
static void tone(double hz, u64 ns) {
  elapsed_ns += ns;
  u64 until = (elapsed_ns * rate + 500000000ull) / 1000000000ull;
  constexpr double tau = 6.2831853071795864769;
  while (total < until) {
    double s = .66 * sine(phase);
    phase += tau * hz / rate;
    if (phase >= tau)
      phase -= tau;
    auto q = u32(int(s * 8388607. + noise() - noise()));
    for (int ch = 0; ch < 2; ++ch) {
      audio[written++] = u8(q);
      audio[written++] = u8(q >> 8);
      audio[written++] = u8(q >> 16);
    }
    total++;
  }
}
u32 leader() {
  phase = 0;
  elapsed_ns = total = 0;
  written = 0;
  random_state = 339;
  tone(1900, 300000000);
  tone(1200, 10000000);
  tone(1900, 300000000);
  tone(1200, 30000000);
  // Seven LSB-first bits of VIS 44 and an even parity bit.
  for (int i = 0; i < 8; i++)
    tone((172 >> i) & 1 ? 1100 : 1300, 30000000);
  tone(1200, 30000000);
  return written;
}
u32 scan(u32 row) {
  if (row >= 256)
    return 0;
  written = 0;
  tone(1200, 4862000);
  tone(1500, 572000);
  for (int c = 1; c <= 3; c++) {
    for (int x = 0; x < 320; x++)
      tone(1500. + 800. * rgba[(row * 320 + x) * 4 + c % 3] / 255., 457600);
    tone(1500, 572000);
  }
  return written;
}
}
