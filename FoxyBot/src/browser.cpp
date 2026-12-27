#include "core.hpp"
byobots::Bot bot;
double frame[32];
extern "C" {
void reset(int t) { bot.init(t); }
int arm(int m) {
  for (double &d : frame)
    d = 0;
  return bot.arm(m);
}
void input(int i, double val) {
  if (i >= 0 && i < 32)
    frame[i] = val;
}
void beat() {
  if (bot.mode == 1)
    bot.command(frame, bot.count);
  else
    bot.beat();
}
void step(double dt) { bot.tick(dt); }
double value(int i) { return bot.value(i); }
}
