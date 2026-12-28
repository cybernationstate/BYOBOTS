#pragma once
// Shared Local KISS / AX.25 UI codec. Port 0 and direct UI frames on the
// BotChain bearer. Decode-only skill accepts configured digipeater paths.
#include <cstdint>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
namespace packet_radio {
using std::string;
using std::string_view;
inline void expect(bool ok) {
  if (!ok)
    throw std::runtime_error("invalid KISS/AX.25 packet");
}
struct Packet {
  string from, to, info;
};
inline string station(string name, bool end, bool command) {
  auto sep = name.find('-');
  int ssid = 0;
  if (sep != string::npos) {
    auto part = name.substr(sep + 1);
    name.resize(sep);
    expect(part.size() >= 1 && part.size() <= 2);
    for (char c : part) {
      expect(c >= '0' && c <= '9');
      ssid = 10 * ssid + (c - '0');
    }
    expect(ssid > 0 && ssid <= 15 && part == std::to_string(ssid));
  }
  expect(!name.empty() && name.size() <= 6);
  for (char c : name)
    expect((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'));
  name.resize(6, ' ');
  for (char &c : name)
    c = char(c << 1);
  return name + char(0x60 | (ssid << 1) | int(end) | (command ? 128 : 0));
}
inline string encode(const string &from, const string &to, string_view data) {
  expect(data.size() <= 256 && from != to);
  string out(1, char(192));
  out += char(0);
  auto payload = station(to, false, true) + station(from, true, false) +
                 "\x03\xf0" + string(data);
  for (unsigned char c : payload) {
    if (c == 192)
      out += "\xdb\xdc";
    else if (c == 219)
      out += "\xdb\xdd";
    else
      out += char(c);
  }
  return out + char(192);
}
inline Packet decode(string_view wire, bool direct = false) {
  expect(wire.size() >= 20 && wire.size() <= 2048 &&
         uint8_t(wire.front()) == 192 && uint8_t(wire.back()) == 192 &&
         (direct ? wire[1] == 0 : (wire[1] & 15) == 0));
  string d;
  for (size_t i = 2; i + 1 < wire.size(); i++) {
    unsigned char b = wire[i];
    expect(b != 192);
    if (b == 219) {
      auto c = uint8_t(wire[++i]);
      expect(c == 220 || c == 221);
      b = c == 220 ? 192 : 219;
    }
    d += char(b);
  }
  auto call = [&](size_t j) {
    string s;
    for (int i = 0; i < 6; i++) {
      auto c = uint8_t(d.at(j + i)) >> 1;
      if (c != 32)
        s += char(c);
    }
    int ss = (uint8_t(d.at(j + 6)) >> 1) & 15;
    return s + (ss ? "-" + std::to_string(ss) : "");
  };
  size_t pos = 14;
  while (!(d.at(pos - 1) & 1)) {
    pos += 7;
    expect(pos <= 70);
  }
  expect(d.at(pos) == 3 && uint8_t(d.at(pos + 1)) == 240);
  Packet p{call(7), call(0), d.substr(pos + 2)};
  if (direct)
    expect(pos == 14 && p.info.size() <= 256 &&
           d.substr(0, 14) ==
               station(p.to, false, true) + station(p.from, true, false));
  return p;
}
} // namespace packet_radio
