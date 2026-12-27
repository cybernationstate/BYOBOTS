#include <algorithm>
#include <cmath>

namespace {
const double l1 = std::hypot(.048, .161), l2 = std::hypot(.04576, .226);
const double hip = std::atan2(.048, .161), shin = std::atan2(.04576, .226);
} // namespace
extern "C" int foxybot_solve(int front, double dx, double dz, double *q) {
  if (!q || std::abs(front) != 1 || !std::isfinite(dx) || !std::isfinite(dz) ||
      std::abs(dx) > .060 || dz < 0 || dz > .08)
    return 0;
  const double x = front * .09376 + dx, down = .387 - dz;
  const double c = (x * x + down * down - l1 * l1 - l2 * l2) / (2 * l1 * l2);
  if (c > 1.00000001 || c < -1.00000001)
    return 0;
  const double knee = -front * std::acos(std::clamp(c, -1., 1.));
  const double thigh =
      std::atan2(x, down) -
      std::atan2(l2 * std::sin(knee), l1 + l2 * std::cos(knee));
  q[0] = 0;
  q[1] = front * hip - thigh;
  q[2] = front * (shin - hip) - knee;
  return std::abs(q[1]) < .95 && std::abs(q[2]) < 1.5;
}
extern "C" int foxybot_fk(int front, const double *q, double *out) {
  if (!q || !out || std::abs(front) != 1 || q[0] != 0 || !std::isfinite(q[1]) ||
      !std::isfinite(q[2]))
    return 0;
  const double a = front * hip - q[1], b = front * shin - q[1] - q[2];
  out[0] = l1 * std::sin(a) + l2 * std::sin(b) - front * .09376;
  out[1] = .387 - l1 * std::cos(a) - l2 * std::cos(b);
  return 1;
}
