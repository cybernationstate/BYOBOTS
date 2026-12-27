#include "core.hpp"
#include <array>
#include <stdexcept>
using namespace byobots;
static void check(bool ok) {
  if (!ok) throw std::logic_error("articulation or timeout");
}
int main() {
  Bot bot;
  std::array<double, 32> cmd{};
  bot.init(0);
  check(bot.count == 28 && bot.arm(Manual));
  cmd[0] = .63;
  check(bot.command(cmd.data(), 28));
  bot.tick(.02);
  check(bot.out[22] * bot.out[25] < 0 && bot.out[23] > 0 && bot.out[26] == 0);
  check(bot.drive[0] == bot.drive[2] && bot.drive[1] == bot.drive[3]);
  cmd[27] = -.5;
  check(bot.command(cmd.data(), 28));
  bot.tick(.02);
  check(bot.out[22] == 0 && bot.out[27] == -.5);
  bot.init(1);
  check(bot.count == 32 && bot.arm(Manual));
  for (int i = 23; i < 32; ++i) {
    cmd.fill(0);
    cmd[i] = 1;
    check(bot.command(cmd.data(), 32));
    bot.tick(.01);
    for (int j = 23; j < 32; ++j)
      check(bot.out[j] == (i == j ? 1. : 0.));
  }
  for (int i = 0; i < 42; ++i) bot.tick(.01);
  check(bot.mode == Stopped);
  for (auto x : bot.out) check(x == 0);
}
