#pragma once
#include "common.hpp"
#ifndef _WIN32
#include <fcntl.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <termios.h>
#include <unistd.h>
#endif
namespace byobots {
inline string randomHex() {
  std::random_device rd;
  string s;
  for (int i = 0; i < 40; i++)
    s += "0123456789abcdef"[rd() & 15];
  return s;
}
// One offline bearer voucher per load. Never drives a pin. Only the paired
// operator who issued it can redeem it, while manually holding a low hover.
struct Prize {
  string code, pilot, packet;
  bool used = false, verified = false;
  double expires = 0, steady = 0;
  bool inside(const Bot &b) const {
    if (b.type != 2 || b.mode != Manual || b.age > .24 || b.z < .4 ||
        b.z > 1.0 || b.x * b.x + b.y * b.y > .09 || absd(b.roll) > .04 ||
        absd(b.pitch) > .04)
      return false;
    for (int i = 0; i < b.count; i++)
      if (i != 4 && i != 5 && absd(b.in[i]) > .001)
        return false;
    return true;
  }
  void step(const Bot &b, double dt, bool playing) {
    steady = !playing && inside(b) && dt > 0 && dt <= .1 ? steady + dt : 0;
    if (b.time >= expires) {
      code.clear();
      verified = false;
    }
  }
  void cancel() {
    code.clear();
    verified = false;
    steady = 0;
  }
  J act(const Bot &b, const string &owner, const string &who, const J &j,
        bool playing) {
    require(who.starts_with("web:") && b.type == 2, "Riff operator only");
    auto a = j.at("action");
    if (a == "issue") {
      require(b.z == 0 && !playing && b.mode != Patrol &&
                  (owner.empty() || who == owner),
              "load on ground only");
      string p = j.at("packet");
      require(p == "confetti" || p == "gift" || p == "prize", "unknown packet");
      packet = p;
      verified = false;
      used = false;
      pilot = who;
      expires = b.time + 300;
      code = "RIFF3." + packet + "." + randomHex();
      return {{"code", code}, {"ttl", 300}};
    }
    require(who == pilot && !used && b.time < expires && !code.empty() &&
                j.at("code") == code,
            "unknown, spent or expired ticket");
    if (a == "verify") {
      verified = true;
      return {{"verified", true}, {"packet", packet}};
    }
    require(a == "release" && verified && owner == who &&
                j.value("clear", false) && !playing && steady >= .8 &&
                inside(b),
            "require a verified ticket, clear mat and steady manual hover at "
            "origin");
    used = true;
    cancel();
    return {{"released", true},
            {"hardware", false},
            {"packet", packet},
            {"altitude", b.z}};
  }
};
// Plain printable peer traffic only. No input frame is interpreted as a tool,
// command, tuning request or a claim. Receiver control is separate from UART.
struct Radio {
  J rows, inbox = J::array();
  string draft, buf, last;
  int serial = -1, port = 0, vfo[2] = {1, 1}, which = 0;
  bool overflow = false;
  std::mutex mutex;
  std::chrono::steady_clock::time_point sent{};
  ~Radio() {
#ifndef _WIN32
    if (serial != -1)
      close(serial);
#endif
  }
  void init(const J &a) {
#ifndef _WIN32
    if (a.contains("modem")) {
      serial = open(a.at("modem").get<string>().c_str(),
                    O_RDWR | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);
      termios t{};
      require(serial >= 0 && tcgetattr(serial, &t) == 0,
              "open local 3V3 modem UART");
      cfmakeraw(&t);
      cfsetspeed(&t, B9600);
      t.c_cflag |= CLOCAL | CREAD;
      t.c_cflag &= ~(CSTOPB | PARENB | CRTSCTS);
      require(tcsetattr(serial, TCSANOW, &t) == 0);
    }
    if (a.contains("rx-port")) {
      port = std::stoi(a.at("rx-port").get<string>());
      require(port > 1024 && port < 65536);
    }
#else
    require(!a.contains("modem") && !a.contains("rx-port"),
            "serial bench requires Linux");
#endif
  }
  void append(const string &msg) {
    if (inbox.size() >= 16)
      inbox.erase(inbox.begin());
    inbox.push_back(msg);
  }
  // The two data services share a single, synchronized reader.
  std::vector<string> station_rx;
  bool station_mode = false;
  bool station_read(string &line) {
    std::scoped_lock l(mutex);
    poll();
    if(station_rx.empty())return false;
    line=std::move(station_rx.front());
    station_rx.erase(station_rx.begin());
    return true;
  }
  std::vector<string> chain_rx;
  bool chain_mode = false;
  bool chain_read(string &line) {
    std::scoped_lock l(mutex);
    poll();
    if (chain_rx.empty()) return false;
    line = std::move(chain_rx.front());
    chain_rx.erase(chain_rx.begin());
    return true;
  }
  void chain_write(const string &payload, bool station=false) {
#ifndef _WIN32
    std::scoped_lock l(mutex);
    require((station?station_mode:chain_mode) && serial>=0 && payload.size()<=460 && payload.find_first_not_of("0123456789abcdef")==string::npos);
    string frame=(station?"SG1|":"BX1|")+payload+"\n";
    size_t pos=0;
    auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(1);
    while(pos<frame.size()){
      auto n=::write(serial,frame.data()+pos,frame.size()-pos);
      if(n>0)pos+=size_t(n);
      else if(n<0 && (errno==EINTR||errno==EAGAIN) && std::chrono::steady_clock::now()<deadline)
        std::this_thread::sleep_for(std::chrono::milliseconds(3));
      else throw std::runtime_error("board write failed");
    }
#endif
  }
  void poll() {
#ifndef _WIN32
    if (serial >= 0) {
      char data[1024];
      int n = ::read(serial, data, sizeof data);
      for (int i = 0; i < n; i++) {
        char c = data[i];
        if (c == '\n') {
          if (!overflow && chain_mode && buf.starts_with("BX1|") && buf.size()>4 && chain_rx.size()<64)
            chain_rx.push_back(buf.substr(4));
          if (!overflow && station_mode && buf.starts_with("SG1|") && buf.size()>4 && station_rx.size()<64)
            station_rx.push_back(buf.substr(4));
          buf.clear();
          overflow = false;
        } else if (c != '\r') {
          if (c < 32 || c > 126 || buf.size() >= (station_mode || chain_mode ? 464u : 70u))
            overflow = true;
          else
            buf += c;
        }
      }
    }
#endif
  }
  void recall(long long hz) {
#ifndef _WIN32
    if (!port)
      return;
    struct Socket {
      int fd;
      ~Socket() {
        if (fd >= 0)
          close(fd);
      }
    } s{socket(AF_INET, SOCK_STREAM, 0)};
    sockaddr_in to{};
    to.sin_family = AF_INET;
    to.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    to.sin_port = htons(port);
    timeval tv{0, 500000};
    require(s.fd >= 0);
    setsockopt(s.fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    setsockopt(s.fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);
    require(connect(s.fd, (sockaddr *)&to, sizeof to) == 0,
            "RX service unavailable");
    string cmd = "F " + std::to_string(hz) + "\nf\n";
    require(::send(s.fd, cmd.data(), cmd.size(), 0) == (int)cmd.size());
    string reply;
    char c;
    while (reply.size() < 100 &&
           std::count(reply.begin(), reply.end(), '\n') < 2 &&
           recv(s.fd, &c, 1, 0) == 1)
      reply += c;
    require(reply == "RPRT 0\n" + std::to_string(hz) + "\n",
            "RX frequency not confirmed");
#endif
  }
  J act(const fs::path &root, const J &j, const string &who) {
    std::scoped_lock l(mutex);
    if (rows.is_null())
      rows = read(root / "assets/channels.json");
    poll();
    bool operatorUI = who.starts_with("web:");
    string a = j.value("action", "status");
    if (a == "select" || a == "lookup") {
      int n = j.at("memory");
      require(n > 0 && size_t(n) <= rows.size(), "bad memory");
      auto &r = rows.at(n - 1);
      require(r[0] == n);
      if (a == "lookup")
        return r;
      int slot = j.value("vfo", 0);
      require(operatorUI && slot >= 0 && slot < 2, "operator recall only");
      require(r[6].get<long long>() > 0);
      recall(r[6]);
      which = slot;
      vfo[which] = n;
    } else if (a == "draft" || a == "send") {
      string msg = j.at("message");
      require(!msg.empty() && msg.size() <= 64 &&
                  std::all_of(msg.begin(), msg.end(),
                              [](unsigned char c) {
                                return c >= 32 && c <= 126 && c != '+';
                              }),
              "use up to 64 printable ASCII bytes without +");
      if (a == "draft")
        draft = msg;
      else {
        require(operatorUI && j.value("confirm", false),
                "paired operator confirmation required");
        auto now = std::chrono::steady_clock::now();
        require(now - sent >= std::chrono::seconds(1), "wait a second");
        sent = now;
        require(serial<0,"Use The Singularity for encrypted data");
        append("LOOP | "+msg);
        last = msg;
        if (msg == draft)
          draft.clear();
      }
    } else
      require(a == "status", "bad radio action");
    return {{"count", rows.size()},
            {"slot", which},
            {"vfo", {vfo[0], vfo[1]}},
            {"receiver", port != 0},
            {"modem", serial >= 0},
            {"draft", draft},
            {"last", last},
            {"inbox", inbox}};
  }
};
} // namespace byobots
