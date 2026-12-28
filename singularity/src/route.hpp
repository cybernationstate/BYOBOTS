#pragma once
#include "field.hpp"
#include "fragments.hpp"
#include "link.hpp"
#include <arpa/inet.h>
#include <deque>
namespace singularity {
using namespace botchain;
enum Route { Serial, KISS, IP };
inline const char *label(int r) {
  return r == Serial ? "RF-03"
         : r == KISS ? "Local KISS"
         : r == IP   ? "IP fallback"
                     : "Offline";
}
inline sockaddr_in address(string name) {
  auto p = name.find(':');
  check(p != string::npos, "expected IPv4:port");
  auto n = number(name.substr(p + 1));
  check(n > 1024 && n < 65536);
  sockaddr_in a{};
  a.sin_family = AF_INET;
  a.sin_port = htons(n);
  check(inet_pton(AF_INET, name.substr(0, p).c_str(), &a.sin_addr) == 1,
        "numeric IP required");
  auto v = ntohl(a.sin_addr.s_addr);
  check(v > 0 && v < 0xe0000000, "unicast only");
  return a;
}
class Transport {
  byobots::Radio &radio;
  std::unique_ptr<RadioIO> modem;
  std::unique_ptr<File> udp;
  Json kiss;
  Stamp next_try{};
  bool serial, permitted;

public:
  Transport(byobots::Radio &r, const Json &a)
      : radio(r), serial(r.serial >= 0),
        permitted(a.value("allow-data-radio", "") == "yes") {
    {
      std::scoped_lock lock(radio.mutex);
      radio.station_mode = serial;
    }
    if (a.contains("sg-kiss-port")) {
      check(permitted, "authorize a private KISS link first");
      kiss = {{"bot-radio", "kiss"},
              {"kiss-port", a.at("sg-kiss-port")},
              {"kiss-from", a.at("sg-from")},
              {"kiss-to", a.at("sg-to")}};
      auto port = port_of(kiss, "kiss-port");
      packet_radio::encode(kiss.at("kiss-from"), kiss.at("kiss-to"), "test");
      check(a.value("bot-radio", "") != "kiss" ||
                port_of(a, "kiss-port") != port,
            "provide separate KISS ports for validator and station");
    }
    if (a.contains("sg-peer") || a.contains("sg-listen")) {
      check(a.contains("sg-listen") && a.contains("sg-peer"),
            "provide both IP endpoints");
      auto local = address(a.at("sg-listen")), other = address(a.at("sg-peer"));
      udp = std::make_unique<File>(
          ::socket(AF_INET, SOCK_DGRAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0));
      check(
          !::bind(udp->fd, reinterpret_cast<sockaddr *>(&local), sizeof local),
          "UDP bind failed");
      check(!::connect(udp->fd, reinterpret_cast<sockaddr *>(&other),
                       sizeof other),
            "UDP peer failed");
    }
  }
  bool configured(int r) const {
    return r == Serial ? serial
           : r == KISS ? !kiss.empty()
                       : r == IP && bool(udp);
  }
  bool may_send(int r) const { return configured(r) && (r == IP || permitted); }
  Json status() const {
    return {{"board", serial},
            {"enabled", permitted},
            {"kiss", !kiss.empty()},
            {"ip", bool(udp)}};
  }
  vector<int> order(const string &pref, bool last) const {
    check(pref == "auto" || pref == "uart" || pref == "kiss", "invalid path");
    vector<int> links;
    if (pref != "kiss" && may_send(Serial))
      links.push_back(Serial);
    if (pref != "uart" && may_send(KISS))
      links.push_back(KISS);
    if (pref == "auto" && last && udp)
      links.push_back(IP);
    return links;
  }
  void service(std::stop_token stop) {
    if (!modem && !kiss.empty() && Clock::now() >= next_try) {
      next_try = Clock::now() + 3s;
      try {
        modem = std::make_unique<RadioIO>(kiss, Board{}, stop);
      } catch (const std::exception &) {
      }
    }
  }
  bool read(int via, string &s) {
    if (!configured(via))
      return false;
    if (via == Serial) {
      string line;
      if (!radio.station_read(line))
        return false;
      s = unhex(line);
      return true;
    }
    if (via == KISS) {
      try {
        return modem && modem->read(s);
      } catch (...) {
        modem.reset();
        throw;
      }
    }
    char data[257];
    auto n = recv(udp->fd, data, sizeof data, MSG_DONTWAIT);
    if (n <= 0)
      return false;
    s.assign(data, n);
    return true;
  }
  void write(int via, const string &s) {
    check(may_send(via), "link disabled");
    if (via == Serial)
      radio.chain_write(hex(s), true);
    if (via == KISS) {
      check(bool(modem), "local modem offline");
      try {
        modem->write(s);
      } catch (...) {
        modem.reset();
        throw;
      }
    }
    if (via == IP)
      check(send(udp->fd, s.data(), s.size(), MSG_NOSIGNAL) ==
                ssize_t(s.size()),
            "IP offline");
  }
};
} // namespace singularity
