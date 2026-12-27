#pragma once
#include "common.hpp"
#include <complex>
namespace byobots {
// Finite, receive-only SDR bench. Input is complex baseband after sampling.
// The frequency plan describes the legacy high-side path, not U1's 2.4 GHz PLL.
inline J receive(const J &p) {
  using C = std::complex<double>;
  const string mode = p.value("mode", "USB"), agc = p.value("agc", "slow");
  bool cw = mode == "CW", fm = mode == "NBFM", lower = mode == "LSB";
  require(cw || fm || lower || mode == "USB", "invalid demodulation");
  require(agc == "slow" || agc == "fast" || agc == "off");
  int width = fm ? 15000 : p.value("width", cw ? 500 : 2400);
  require(fm || width == 2400 || width == 1800 || width == 500 || width == 250);
  double shift = p.value("pbt", 0.), rit = p.value("rit", 0.),
         notch = p.value("notch", 0.);
  long long rf = p.value("hz", 14200000LL);
  require(rf > 0 && rf < 10000000000LL && absd(shift) <= 1500 &&
          absd(rit) <= 9900 && notch >= 0 && notch <= 8000);
  bool fixture = !p.contains("iq");
  V iq;
  const double fs = 48000, omega = 2 * pi / fs;
  if (fixture) {
    for (int i = 0; i < 4800; i++) {
      double phi = omega * i * (cw ? 0 : lower ? -1000 : 1000);
      if (fm)
        phi = 2.2 * sin(omega * i * 1000);
      iq.push_back(.32 * cos(phi));
      iq.push_back(.32 * sin(phi));
    }
  } else
    iq = vec(p.at("iq"));
  require(iq.size() >= 512 && iq.size() <= 32768 && iq.size() % 2 == 0);
  double center = (fm || cw ? 0 : lower ? -1500 : 1500) + shift;
  double fc = width * .5;
  double alpha = 1 - std::exp(-omega * fc / 0.435), level = 0, energy = 0,
         peak = 0;
  double decay = std::exp(-1. / (fs * (agc == "fast" ? .03 : .35))),
         scale = p.value("pad", false) ? .1 : 1.;
  C poles[4]{}, prev{};
  double x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  V out;
  out.reserve(iq.size() / 2);
  int blank = 0;
  for (size_t k = 0; k < iq.size(); k += 2) {
    double t = omega * (k / 2);
    C sig(iq[k], iq[k + 1]);
    require(std::abs(sig) < 100);
    if (p.value("blanker", true) && std::abs(sig) > 1.5) {
      sig = {};
      blank++;
    }
    sig *= scale * std::polar(1., -t * (rit + center));
    for (auto &z : poles) {
      z += alpha * (sig - z);
      sig = z;
    }
    double a =
        fm ? std::arg(sig * std::conj(prev)) / .33
           : (sig * std::polar(1., t * (center + (cw ? 700 : 0)))).real();
    prev = sig;
    if (notch > 0) {
      double cs = 2 * cos(omega * notch), r = .994;
      double y = a - cs * x1 + x2 + r * cs * y1 - r * r * y2;
      x2 = x1;
      x1 = a;
      y2 = y1;
      y1 = y;
      a = y;
    }
    level = std::max(absd(a), level * decay);
    a = clip(a * (agc == "off" ? 1 : .72 / std::max(.025, level)));
    energy += a * a;
    peak = std::max(peak, absd(a));
    if (p.value("samples", false))
      out.push_back(a);
  }
  long long bfo = 9000000 + (mode == "USB" ? 3000 : cw ? 700 : 0);
  return {{"fixture", fixture},
          {"rf_hz", rf},
          {"high_side_hz", rf + (long long)rit + bfo},
          {"nominal_pbt_lo", 15301000 + shift},
          {"width", width},
          {"rate", 48000},
          {"blanked", blank},
          {"peak", peak},
          {"rms", std::sqrt(2 * energy / iq.size())},
          {"samples", out},
          {"tx", false}};
}
} // namespace byobots
