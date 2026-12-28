#pragma once
#include "field.hpp"
#include "peer.hpp"
namespace botchain {
inline Board onboard(byobots::Radio &r, const Json &args) {
  if (args.value("bot-radio", "") != "uart")
    return {};
  check(r.serial >= 0, "RF-03 needs a configured --modem UART");
  std::scoped_lock lock(r.mutex);
  r.chain_mode = true;
  return {[&r](string &s) { return r.chain_read(s); },
          [&r](const string &s) { r.chain_write(s); }};
}
} // namespace botchain
