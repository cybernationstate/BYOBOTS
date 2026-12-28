#pragma once
#include "packet.hpp"
#include "store.hpp"
#include <arpa/inet.h>
#include <atomic>
#include <chrono>
#include <functional>
#include <mutex>
#include <netdb.h>
#include <nlohmann/json.hpp>
#include <openssl/ssl.h>
#include <poll.h>
#include <signal.h>
#include <sys/socket.h>
#include <thread>

namespace botchain {
using Json = nlohmann::json;
using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;

inline int port_of(const Json &args, const string &name) {
  auto p = number(args.at(name).get<string>());
  check(p > 1024 && p <= 65535, "invalid port");
  return int(p);
}
inline void no_pipe_signal() {
  sigset_t s;
  sigemptyset(&s);
  sigaddset(&s, SIGPIPE);
  check(pthread_sigmask(SIG_BLOCK, &s, nullptr) == 0);
}
inline bool ready(int fd, short events, int timeout) {
  pollfd p{fd, events, 0};
  int n = poll(&p, 1, timeout);
  if (n < 0 && errno == EINTR)
    return false;
  check(n >= 0 && !(p.revents & (POLLERR | POLLNVAL)), "disconnected socket");
  return n > 0;
}
inline sockaddr_in endpoint(const string &host, int port) {
  addrinfo hints{}, *list = nullptr;
  hints.ai_family = AF_INET;
  hints.ai_socktype = SOCK_STREAM;
  check(!host.empty() && getaddrinfo(host.c_str(), nullptr, &hints, &list) == 0,
        "peer lookup failed");
  auto addr = *reinterpret_cast<sockaddr_in *>(list->ai_addr);
  freeaddrinfo(list);
  addr.sin_port = htons(port);
  return addr;
}
inline int tcp_open(const sockaddr_in &addr, bool listen_here,
                    std::stop_token done = {}) {
  int fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
  check(fd >= 0);
  try {
    auto a = reinterpret_cast<const sockaddr *>(&addr);
    if (listen_here) {
      int v = 1;
      setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &v, sizeof v);
      check(!bind(fd, a, sizeof addr) && !listen(fd, 16), "peer bind failed");
    } else if (connect(fd, a, sizeof addr)) {
      check(errno == EINPROGRESS);
      for (int i = 0; i < 40 && !done.stop_requested(); i++)
        if (ready(fd, POLLOUT, 100)) {
          int err = 0;
          socklen_t n = sizeof err;
          check(getsockopt(fd, SOL_SOCKET, SO_ERROR, &err, &n) == 0 &&
                err == 0);
          return fd;
        }
      throw std::runtime_error("connect timeout");
    }
    return fd;
  } catch (...) {
    ::close(fd);
    throw;
  }
}
struct Board {
  std::function<bool(string &)> read;
  std::function<void(const string &)> write;
};
struct RadioIO {
  Board board;
  std::unique_ptr<File> tnc;
  string from, to, partial, cache;
  bool started = false;
  RadioIO(const Json &a, Board b, std::stop_token stop) : board(std::move(b)) {
    if (a.at("bot-radio") == "kiss") {
      from = a.at("kiss-from");
      to = a.at("kiss-to");
      packet_radio::encode(from, to, "check");
      tnc = std::make_unique<File>(tcp_open(
          endpoint("127.0.0.1", port_of(a, "kiss-port")), false, stop));
    } else
      check(bool(board.read) && bool(board.write), "board absent");
  }
  bool read(string &data) {
    if (!tnc) {
      string line;
      if (!board.read(line))
        return false;
      try {
        data = unhex(line);
        return true;
      } catch (...) {
        return false;
      }
    }
    if (cache.empty()) {
      char buf[4096];
      auto n = ::recv(tnc->fd, buf, sizeof buf, MSG_DONTWAIT);
      if (n < 0 && (errno == EAGAIN || errno == EINTR))
        return false;
      check(n > 0, "KISS disconnected");
      cache.assign(buf, n);
    }
    for (size_t i = 0; i < cache.size(); i++) {
      auto c = uint8_t(cache[i]);
      if (c == 192) {
        auto wire = std::move(partial);
        partial.assign(1, char(192));
        started = true;
        if (wire.size() > 1) {
          try {
            auto p = packet_radio::decode(wire + char(192), true);
            if (p.from == to && p.to == from) {
              data = std::move(p.info);
              cache.erase(0, i + 1);
              return true;
            }
          } catch (const std::exception &) {
          }
        }
      } else if (started) {
        if (partial.size() >= 600) {
          partial.clear();
          started = false;
        } else
          partial += char(c);
      }
    }
    cache.clear();
    return false;
  }
  void write(const string &data) {
    if (!tnc) {
      board.write(hex(data));
      return;
    }
    auto wire = packet_radio::encode(from, to, data);
    size_t pos = 0;
    while (pos < wire.size()) {
      check(ready(tnc->fd, POLLOUT, 500), "KISS busy");
      auto n =
          ::send(tnc->fd, wire.data() + pos, wire.size() - pos, MSG_NOSIGNAL);
      check(n > 0);
      pos += n;
    }
  }
};
// A reliable ordered stream for OpenSSL over either packet bearer. The
// truncated digest only detects line noise. TLS authenticates all content.
struct AirStream {
  File local, remote;
  std::jthread bridge;
  static std::array<int, 2> sockets() {
    std::array<int, 2> p;
    check(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0,
                     p.data()) == 0);
    return p;
  }
  AirStream(const Json &args, Board board, bool client,
            std::array<int, 2> p = sockets())
      : local(p[0]), remote(p[1]),
        bridge([this, args, board, client](std::stop_token stop) {
          try {
            no_pipe_signal();
            RadioIO io(args, board, stop);
            pump(stop, io, client);
          } catch (...) {
          }
          shutdown(remote.fd, SHUT_RDWR);
        }) {}
  void pump(std::stop_token stop, RadioIO &io, bool client) {
    string epoch = client ? random_bytes(8) : "";
    bool active = false;
    u64 tx = 1, rx = 1;
    string current;
    int attempts = 0;
    auto deadline = Clock::now();
    auto emit = [&](char type, u64 seq, const string &bytes) {
      auto packet = "BC1" + string(1, type) + epoch + le(seq, 4) + bytes;
      io.write(packet + hash(packet).substr(0, 8));
    };
    while (!stop.stop_requested()) {
      string raw;
      if (io.read(raw)) {
        if (raw.size() < 24 || raw.size() > 204 || !raw.starts_with("BC1") ||
            hash(raw.substr(0, raw.size() - 8)).substr(0, 8) !=
                raw.substr(raw.size() - 8))
          continue;
        string id = raw.substr(4, 8);
        char type = raw[3];
        Reader r{string_view(raw).substr(12, 4)};
        u64 seq = r.num(4);
        auto data = raw.substr(16, raw.size() - 24);
        if (type == 'H' && !client && !seq && data.empty()) {
          if (active && epoch != id)
            return;
          epoch = id;
          active = true;
          emit('R', 0, {});
          continue;
        }
        if (epoch != id)
          continue;
        if (client && type == 'R' && !seq && !active) {
          active = true;
          attempts = 0;
          continue;
        }
        if (!active)
          continue;
        if (type == 'A' && seq == tx && !current.empty() && data.empty()) {
          current.clear();
          tx++;
          attempts = 0;
        }
        if (type == 'D' && seq && !data.empty()) {
          if (seq == rx) {
            size_t pos = 0;
            while (pos < data.size()) {
              if (stop.stop_requested())
                return;
              if (!ready(remote.fd, POLLOUT, 80))
                continue;
              auto n = send(remote.fd, data.data() + pos, data.size() - pos,
                            MSG_NOSIGNAL);
              check(n > 0);
              pos += n;
            }
            rx++;
          }
          if (seq < rx)
            emit('A', seq, {});
        }
      }
      if (active && current.empty()) {
        char data[180];
        auto n = recv(remote.fd, data, sizeof data, MSG_DONTWAIT);
        if (n == 0)
          return;
        if (n > 0) {
          current.assign(data, n);
          deadline = Clock::now();
        } else
          check(errno == EAGAIN || errno == EINTR);
      }
      if (((!active && client) || !current.empty()) &&
          Clock::now() >= deadline) {
        check(++attempts <= 12, "packet timeout");
        emit(active ? 'D' : 'H', active ? tx : 0, current);
        deadline = Clock::now() + 1800ms;
      }
      std::this_thread::sleep_for(3ms);
    }
  }
};

struct TLS {
  std::unique_ptr<SSL_CTX, decltype(&SSL_CTX_free)> ctx{
      SSL_CTX_new(TLS_method()), SSL_CTX_free};
  vector<string> pins;
  unsigned mine;
  TLS(const Store &db) : mine(db.index) {
    auto x = ctx.get();
    check(x != nullptr);
    ssl(SSL_CTX_set_min_proto_version(x, TLS1_3_VERSION));
    ssl(SSL_CTX_set_max_proto_version(x, TLS1_3_VERSION));
    ssl(SSL_CTX_set1_groups_list(x, "X25519MLKEM768"));
    SSL_CTX_set_options(x, SSL_OP_NO_TICKET);
    SSL_CTX_set_session_cache_mode(x, SSL_SESS_CACHE_OFF);
    SSL_CTX_set_verify(x, SSL_VERIFY_PEER | SSL_VERIFY_FAIL_IF_NO_PEER_CERT,
                       nullptr);
    for (auto &c : db.network().members) {
      auto cert = decode_cert(c.transport);
      ssl(X509_STORE_add_cert(SSL_CTX_get_cert_store(x), cert.get()));
      pins.push_back(c.transport);
    }
    ssl(SSL_CTX_use_certificate(x, decode_cert(db.card.transport).get()));
    ssl(SSL_CTX_use_PrivateKey(x, db.device->transport.get()));
    ssl(SSL_CTX_check_private_key(x));
  }
};
struct Session {
  int fd;
  std::stop_token stop;
  std::unique_ptr<SSL, decltype(&SSL_free)> handle;
  unsigned peer;
  void wait(int rc, Clock::time_point start) {
    auto err = SSL_get_error(handle.get(), rc);
    check(err == SSL_ERROR_WANT_READ || err == SSL_ERROR_WANT_WRITE,
          "peer connection failed");
    while (!stop.stop_requested() && Clock::now() - start < 45s)
      if (ready(fd, err == SSL_ERROR_WANT_READ ? POLLIN : POLLOUT, 100))
        return;
    throw std::runtime_error("peer timeout");
  }
  Session(const TLS &tls, int fd, std::stop_token done, bool client)
      : fd(fd), stop(done), handle(SSL_new(tls.ctx.get()), SSL_free) {
    auto p = handle.get();
    check(p != nullptr);
    ssl(SSL_set_fd(p, fd));
    auto start = Clock::now();
    for (;;) {
      ERR_clear_error();
      int n = client ? SSL_connect(p) : SSL_accept(p);
      if (n == 1)
        break;
      wait(n, start);
    }
    auto group = SSL_get0_group_name(p);
    check(group && string_view(group) == "X25519MLKEM768" &&
              SSL_version(p) == TLS1_3_VERSION &&
              SSL_get_verify_result(p) == X509_V_OK &&
              SSL_get0_peer_certificate(p),
          "hybrid peer authentication failed");
    auto cert = der(SSL_get0_peer_certificate(p));
    auto it = std::find(tls.pins.begin(), tls.pins.end(), cert);
    check(it != tls.pins.end(), "unregistered transport");
    peer = unsigned(it - tls.pins.begin());
    check(peer != tls.mine && ((peer == 0) == client), "wrong peer role");
  }
  void send_packet(const string &data) {
    check(data.size() <= WEIGHT + 1024);
    auto frame = field(data);
    for (size_t pos = 0; pos < frame.size();) {
      auto start = Clock::now();
      for (;;) {
        ERR_clear_error();
        int n = SSL_write(handle.get(), frame.data() + pos,
                          int(std::min<size_t>(4096, frame.size() - pos)));
        if (n > 0) {
          pos += n;
          break;
        }
        wait(n, start);
      }
    }
  }
  string take(size_t len) {
    string out(len, 0);
    size_t pos = 0;
    auto start = Clock::now();
    while (pos < len) {
      ERR_clear_error();
      int n = SSL_read(handle.get(), out.data() + pos, int(len - pos));
      if (n > 0) {
        pos += n;
        start = Clock::now();
      } else
        wait(n, start);
    }
    return out;
  }
  string receive(size_t limit) {
    auto sz = take(4);
    Reader r{sz};
    auto n = r.num(4);
    check(n > 0 && n <= limit);
    return take(n);
  }
};
} // namespace botchain
