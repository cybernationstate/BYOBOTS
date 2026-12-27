#pragma once
#include "store.hpp"
#include <atomic>
#include <condition_variable>
#include <httplib/httplib.h>
#include <mutex>
#include <nlohmann/json.hpp>
#include <thread>

namespace robotdoge {
using Json = nlohmann::json;
inline int port_of(const Json &args, const string &name) {
  auto p = number(args.at(name).get<string>());
  check(p > 1024 && p <= 65535, "invalid port");
  return int(p);
}
// No plaintext or classical-only fallback. OpenSSL implements the hybrid key
// exchange.
inline void transport(SSL_CTX *ctx) {
  check(ctx != nullptr, "bad peer credentials");
  ssl(SSL_CTX_set_min_proto_version(ctx, TLS1_3_VERSION));
  ssl(SSL_CTX_set_max_proto_version(ctx, TLS1_3_VERSION));
  ssl(SSL_CTX_set1_groups_list(ctx, "X25519MLKEM768"));
  SSL_CTX_set_options(ctx, SSL_OP_NO_TICKET);
  SSL_CTX_set_session_cache_mode(ctx, SSL_SESS_CACHE_OFF);
}
inline bool hybrid(const SSL *s) {
  if (!s || SSL_version(s) != TLS1_3_VERSION ||
      SSL_get_verify_result(s) != X509_V_OK || !SSL_get0_peer_certificate(s))
    return false;
  const char *name = SSL_get0_group_name(const_cast<SSL *>(s));
  return name && string_view(name) == "X25519MLKEM768";
}
struct Peer {
  Store &db;
  std::mutex &guard;
  std::unique_ptr<httplib::SSLServer> listener;
  std::unique_ptr<httplib::SSLClient> client;
  std::thread incoming;
  std::jthread loop;
  std::atomic<bool> healthy{false};
  std::atomic<u64> height{0};
  std::atomic<unsigned> pending{0};
  explicit Peer(Store &d, std::mutex &lock) : db(d), guard(lock) {}
  void update() {
    height = db.chain ? db.chain->height : 0;
    pending = db.pool.size();
  }
  void start(const Json &a) {
    update();
    if (a.contains("peer-port") || db.follower) {
      auto ca = a.at("peer-ca").get<string>(),
           cert = a.at("peer-cert").get<string>(),
           keypath = a.at("peer-key").get<string>();
      auto port = port_of(a, "peer-port");
      if (db.follower) {
        auto host = a.at("peer-host").get<string>();
        check(!host.empty() && host.size() <= 253);
        client =
            std::make_unique<httplib::SSLClient>(host, port, cert, keypath);
        transport(client->ssl_context());
        client->set_ca_cert_path(ca);
        client->enable_server_certificate_verification(true);
        client->enable_server_hostname_verification(true);
        client->set_server_certificate_verifier([](SSL *s) {
          return hybrid(s) ? httplib::SSLVerifierResponse::NoDecisionMade
                           : httplib::SSLVerifierResponse::CertificateRejected;
        });
        client->set_follow_location(false);
        client->set_connection_timeout(3);
        client->set_read_timeout(5);
        client->set_write_timeout(5);
      } else {
        listener = std::make_unique<httplib::SSLServer>(
            cert.c_str(), keypath.c_str(), ca.c_str());
        transport(listener->ssl_context());
        ssl(SSL_CTX_load_verify_locations(listener->ssl_context(), ca.c_str(),
                                          nullptr));
        SSL_CTX_set_verify(listener->ssl_context(),
                           SSL_VERIFY_PEER | SSL_VERIFY_FAIL_IF_NO_PEER_CERT,
                           nullptr);
        listener->set_payload_max_length(180000);
        listener->set_read_timeout(5);
        listener->set_write_timeout(5);
        listener->new_task_queue = []() { return new httplib::ThreadPool(3); };
        listener->Get(R"(/rd1/block/([0-9]{1,12}))",
                      [this](const httplib::Request &q, httplib::Response &s) {
                        try {
                          check(hybrid(q.ssl));
                          auto n = number(q.matches[1].str());
                          check(n > 0);
                          std::lock_guard l(guard);
                          check(db.chain != nullptr && !db.encrypted.empty());
                          check(q.get_header_value("X-Chain") ==
                                hex(db.chain->genesis.id()));
                          if (n > db.chain->height) {
                            s.status = 204;
                            return;
                          }
                          s.set_content(load(db.block_file(n), WEIGHT),
                                        "application/octet-stream");
                        } catch (...) {
                          s.status = 400;
                        }
                      });
        listener->Post("/rd1/transaction",
                       [this](const httplib::Request &q, httplib::Response &s) {
                         try {
                           check(hybrid(q.ssl));
                           auto t = Tx::parse(q.body);
                           std::lock_guard l(guard);
                           check(!db.encrypted.empty());
                           db.admit(t);
                           update();
                           s.set_content(hex(t.id()), "text/plain");
                         } catch (...) {
                           s.status = 400;
                         }
                       });
        check(listener->bind_to_port(a.value("peer-bind", "127.0.0.1"), port),
              "peer bind failed");
        incoming = std::thread([this] { listener->listen_after_bind(); });
        listener->wait_until_ready();
      }
    }
    loop = std::jthread([this](std::stop_token stop) {
      while (!stop.stop_requested()) {
        try {
          if (client)
            poll();
          else {
            std::lock_guard l(guard);
            if (!db.encrypted.empty())
              db.produce(seconds());
            update();
          }
          healthy = true;
        } catch (...) {
          healthy = false;
        }
        for (int i = 0; i < 10 && !stop.stop_requested(); i++)
          std::this_thread::sleep_for(std::chrono::milliseconds(100));
      }
    });
  }
  void poll() {
    // Never hold the robot motion mutex or wallet mutex over the network.
    for (int i = 0; i < 16; i++) {
      string chain;
      u64 next;
      {
        std::lock_guard l(guard);
        if (db.encrypted.empty())
          return;
        chain = hex(db.chain->genesis.id());
        next = db.chain->height + 1;
      }
      string data;
      auto res =
          client->Get("/rd1/block/" + std::to_string(next),
                      {{"X-Chain", chain}}, [&](const char *p, size_t n) {
                        if (n > WEIGHT - data.size())
                          return false;
                        data.append(p, n);
                        return true;
                      });
      check(bool(res), "peer unavailable");
      if (res->status == 204)
        break;
      check(res->status == 200, "peer mismatch");
      auto b = Block::parse(data);
      {
        std::lock_guard l(guard);
        db.commit(b, seconds());
        update();
      }
    }
    vector<Tx> queue;
    {
      std::lock_guard l(guard);
      queue = db.pool;
    }
    for (const auto &t : queue) {
      auto res = client->Post("/rd1/transaction", t.wire(),
                              "application/octet-stream");
      check(res && res->status == 200 && res->body == hex(t.id()),
            "pending submit failed");
    }
  }
  ~Peer() {
    if (loop.joinable()) {
      loop.request_stop();
      loop.join();
    }
    if (listener)
      listener->stop();
    if (incoming.joinable())
      incoming.join();
  }
};
} // namespace robotdoge
