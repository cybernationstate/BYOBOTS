#pragma once
#ifndef __wasm__
#include <cmath>
#endif
// Units: metres, seconds, radians. Inputs are normalized, positive yaw turns
// right. A fixed-memory control node. Each instance owns its command lease and
// state. Freestanding code is shared with the offline WebAssembly build.
namespace byobots {
constexpr double pi = 3.141592653589793;
inline double clip(double x, double l = -1, double h = 1) {
  return x < l ? l : x > h ? h : x;
}
inline double absd(double x) { return x < 0 ? -x : x; }
#ifdef __wasm__
extern "C" double sin(double)
    __attribute__((import_module("env"), import_name("sin")));
extern "C" double cos(double)
    __attribute__((import_module("env"), import_name("cos")));
extern "C" double atan2(double, double)
    __attribute__((import_module("env"), import_name("atan2")));
#else
using std::atan2;
using std::cos;
using std::sin;
#endif
inline double wrap(double a) { return atan2(sin(a), cos(a)); }
enum Mode { Stopped, Manual, Patrol };
struct Bot {
  int type = 0, count = 0, mode = 0, goal = 0, ng = 0;
  double in[32]{}, out[32]{}, drive[12]{}, point[64][3]{};
  double x = 0, y = 0, z = 0, yaw = 0, pitch = 0, roll = 0, time = 0, phase = 0,
         age = 0;
  void clear() {
    for (double &q : in)
      q = 0;
    for (double &q : out)
      q = 0;
    for (double &q : drive)
      q = 0;
  }
  void init(int t) {
    type = t;
    count = t == 0 ? 28 : t == 1 ? 32 : t == 2 ? 16 : 10;
    x = y = z = yaw = pitch = roll = time = phase = age = 0;
    mode = Stopped;
    clear();
    ng = goal = 0;
    waypoint(0, 2, 1.5);
    waypoint(2, 2, 2);
    waypoint(2, 0, 1.5);
    waypoint(0, 0, 1);
  }
  bool waypoint(double a, double b, double h) {
    if (ng >= 64 || !(absd(a) <= 50 && absd(b) <= 50 && h >= 0 && h <= 12))
      return false;
    point[ng][0] = a;
    point[ng][1] = b;
    point[ng++][2] = h;
    return true;
  }
  bool arm(int m) {
    if (m < 0 || m > 2 || (m == 2 && (!ng || mode == 0)))
      return false;
    clear();
    mode = m;
    age = 0;
    goal = 0;
    return true;
  }
  bool command(const double *a, int n) {
    if (mode != Manual || n != count)
      return false;
    for (int i = 0; i < n; i++)
      if (!(a[i] >= -1 && a[i] <= 1)) {
        arm(0);
        return false;
      }
    for (int i = 0; i < n; i++)
      in[i] = a[i];
    age = 0;
    return true;
  }
  void beat() {
    if (mode == Patrol)
      age = 0;
  }
  void tick(double dt) {
    if (!(dt > 0 && dt <= .1)) {
      arm(0);
      return;
    }
    time += dt;
    if (mode == Stopped)
      return;
    age += dt;
    if (age > .40) {
      arm(0);
      return;
    }
    if (mode == Patrol) {
      double dx = point[goal][0] - x, dy = point[goal][1] - y,
             dz = point[goal][2] - z;
      double err = wrap(atan2(dx, dy) - yaw),
             dist = __builtin_sqrt(dx * dx + dy * dy);
      bool flying = type >= 2;
      if (dist < .14 && (!flying || absd(dz) < .19))
        goal = (goal + 1) % ng;
      in[0] = clip(dist, 0, .73) * clip(cos(err) * 1.7, 0, 1);
      in[2] = clip(err * 1.5);
      in[3] = flying ? clip(1.8 * dz) : 0;
      if (flying && z < .4)
        in[0] = 0;
      if (type == 0) {
        in[4] = .42 * sin(2 * time);
        in[7] = .5 * sin(time * 4);
        in[12] = -in[7];
      }
      if (type == 1) {
        in[4] = .3 * in[2];
        in[6] = .65 * sin(5 * time);
      }
      if (type == 2)
        in[5] = -.28;
    }
    for (int i = 0; i < count; i++)
      out[i] = in[i];
    double f = in[0], r = in[1], w = in[2], u = in[3], speed = 1;
    if (type == 0) {
      speed = .82;
      r = u = 0;
      for (int j = 0; j < 4; j++)
        drive[j] =
            in[21] > .5 ? in[j + 17] : clip(f + (j % 2 ? -1 : 1) * .55 * w);
      f = (drive[0] + drive[1] + drive[2] + drive[3]) * .25;
      w = clip((drive[0] - drive[1] + drive[2] - drive[3]) / .55 * .25);
      roll = in[1] * .15;
      pitch = in[3] * .21;
      // Each drive channel is one truck with two coaxial wheels. A stride
      // carries the skate forward. Knee lift tucks the foot and yaw steers it.
      // Explicit footwork takes priority over the cruise cycle.
      bool choreography = false;
      for (int i = 22; i < 28; ++i)
        choreography |= in[i] != 0;
      const double pace = clip(absd(f) + .38 * absd(w), 0, 1);
      phase = wrap(phase + dt * (3.2 + 5.5 * pace));
      for (int side = 0; side < 2; ++side) {
        int i = 22 + 3 * side;
        const double a = phase + side * pi;
        if (!choreography) {
          out[i] = .58 * f * sin(a);
          out[i + 1] = .64 * pace * clip(cos(a), 0, 1);
          out[i + 2] = .43 * w + .22 * pace * sin(a);
        }
      }
    } else if (type == 1) {
      // Independent trim around each of the nine roots, from left to right.
      // Sweep and lift move the common fan carrier.
      for (int i = 0; i < 9; ++i)
        out[23 + i] = clip(in[23 + i] + .12 * in[6] * sin(4 * time - .45 * i));
      speed = .72;
      double stride = clip(absd(f) + absd(r) + absd(w), 0, 1);
      phase += dt * (3.7 + stride * 6.3);
      roll = .25 * in[7];
      pitch = .32 * in[8];
      for (int j = 0; j < 4; j++) {
        double a = phase + ((j == 0 || j == 3) ? 0 : pi), side = j % 2 ? 1 : -1,
               end = j < 2 ? 1 : -1;
        double lift = clip(sin(a), 0, 1) * stride;
        double h =
            .6 * in[3] + .32 * end * in[8] + .30 * side * in[7] - .6 * lift;
        double bias = in[22] > .5 ? 0 : 1;
        out[10 + 3 * j] =
            clip(in[10 + 3 * j] + bias * .44 * (r + end * w) * cos(a));
        out[11 + 3 * j] =
            clip(in[11 + 3 * j] +
                 bias * (.49 * (f - side * .4 * w) * cos(a) - .38 * h));
        out[12 + 3 * j] = clip(in[12 + 3 * j] + bias * .87 * h);
      }
      if (in[22] > .5)
        f = r = w = 0;
      z = clip(.10 * in[3] - .025 * in[9], -.12, .12);
      u = 0;
    } else if (type == 2) {
      speed = 2.6;
      if (in[15] > .5)
        u = -.55;
      double df = 0, dr = 0, dw = 0, du = 0;
      for (int j = 0; j < 8; j++) {
        double a = (j + .5) * pi / 4, d = j % 2 ? -1 : 1, q = .16 * in[6 + j];
        double power = .5 + .21 * u - .09 * cos(a) * f - .09 * sin(a) * r +
                       .07 * d * w + q;
        drive[j] = clip(power, 0, 1);
        du += q;
        df -= cos(a) * q;
        dr -= sin(a) * q;
        dw += d * q;
      }
      f = clip(f + df);
      r = clip(r + dr);
      w = clip(w + dw);
      u = clip(u + .6 * du);
      if (z <= .001 && u <= 0) {
        f = r = w = u = 0;
        for (auto &d : drive)
          d = 0;
      }
      pitch += (f * .37 - pitch) * dt * 6;
      roll += (r * .37 - roll) * dt * 6;
    } else {
      roll = in[4];
      pitch = in[5];
      speed = .6;
      for (int j = 0; j < 4; j++)
        drive[j] =
            clip((j < 2 ? f + (j ? 1 : -1) * w : u + (j == 2 ? 1 : -1) * r) +
                 in[6 + j]);
      f = (drive[0] + drive[1]) / 2;
      u = (drive[2] + drive[3]) / 2;
      w = (drive[1] - drive[0]) / 2;
      r = (drive[3] - drive[2]) / 2;
    }
    yaw = wrap(yaw + dt * 1.55 * w);
    x = clip(x + dt * speed * (f * sin(yaw) + r * cos(yaw)), -50, 50);
    y = clip(y + dt * speed * (f * cos(yaw) - r * sin(yaw)), -50, 50);
    if (type >= 2)
      z = clip(z + dt * u * 1.35, 0, 12);
  }
  double value(int k) const {
    switch (k) {
    case 0:
      return x;
    case 1:
      return y;
    case 2:
      return z;
    case 3:
      return yaw;
    case 4:
      return pitch;
    case 5:
      return roll;
    case 6:
      return mode;
    case 7:
      return time;
    case 8:
      return age;
    case 9:
      return goal;
    }
    if (k >= 10 && k < 42)
      return out[k - 10];
    return k >= 42 && k < 54 ? drive[k - 42] : 0;
  }
};
} // namespace byobots
