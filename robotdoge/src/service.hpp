#pragma once
#include "peer.hpp"
#include "wallet_page.hpp"
#include <optional>

namespace robotdoge {
// Only a second, unmodified regtest wallet can be reached here. No arbitrary
// RPC.
struct Core {
  fs::path dir;
  int port;
  Json rpc(string method, Json params = Json::array()) const {
    auto cookie = load(dir / "core/regtest/.cookie", 256);
    Wipe clean{cookie};
    check(cookie.starts_with("__cookie__:") && cookie.size() == 75,
          "regtest cookie unavailable");
    httplib::Client local("127.0.0.1", port);
    local.set_basic_auth("__cookie__", cookie.substr(11));
    local.set_connection_timeout(2);
    local.set_read_timeout(6);
    local.set_follow_location(false);
    auto reply = local.Post("/",
                            Json{{"jsonrpc", "1.0"},
                                 {"id", "robot"},
                                 {"method", method},
                                 {"params", params}}
                                .dump(),
                            "application/json");
    check(reply && reply->status == 200, "regtest RPC failed");
    auto data = Json::parse(reply->body);
    check(data.at("error").is_null(), "regtest RPC error");
    return data.at("result");
  }
  void guard() const {
    check(port && rpc("getblockchaininfo").at("chain") == "regtest" &&
              rpc("getblockhash", {0}) == "3d2160a3b5dc4a9d62e7e66a295f70313ac8"
                                          "08440ef7400d6c0772171ce973a5",
          "regtest only");
  }
  Json summary() const {
    guard();
    auto file = dir / "regtest.address";
    if (!fs::exists(file))
      save(file, rpc("getnewaddress").get<string>());
    auto a = load(file, 128);
    check(rpc("validateaddress", {a}).value("ismine", false),
          "unexpected regtest wallet");
    return {{"address", a},
            {"balance", rpc("getbalance")},
            {"blocks", rpc("getblockcount")}};
  }
  void valid(const string &dest) const {
    guard();
    check(dest.size() <= 64 &&
              rpc("validateaddress", {dest}).at("isvalid") == true,
          "invalid regtest address");
  }
  string send(const string &to, u64 value) const {
    valid(to);
    return rpc("sendtoaddress", {to, format(value)}).get<string>();
  }
};

struct Order {
  string token, to, policy;
  u64 quantity;
  std::chrono::steady_clock::time_point expires;
};
using Time = std::chrono::steady_clock;
struct Service {
  std::mutex guard;
  Store db;
  Peer peer;
  Core core;
  string client, session;
  Time::time_point until{}, retry{};
  std::optional<Order> order;
  explicit Service(const Json &a, int profile)
      : db(a.at("wallet-dir").get<string>(), profile,
           a.value("wallet-join", "")),
        peer(db, guard),
        core{db.dir, a.contains("core-port") ? port_of(a, "core-port") : 0} {
    peer.start(a);
  }
  Json status() const {
    Json j = {{"robot", db.robot},
              {"enrolled", !db.encrypted.empty()},
              {"core", bool(core.port)},
              {"network", "RobotDoge test"}};
    if (db.encrypted.empty())
      return j;
    auto chain = db.chain->genesis.id();
    auto &c = *db.chain;
    j.update({{"chain", hex(chain)},
              {"height", c.height},
              {"tip", hex(c.tip)},
              {"pending", db.pool.size()},
              {"role", db.follower ? "replica" : "producer"},
              {"healthy", peer.healthy.load()},
              {"address", address(chain, db.primary)},
              {"reserve", address(chain, db.fallback)},
              {"balance", format(db.available(db.primary))},
              {"backupBalance", format(db.available(db.fallback))},
              {"fee", format(FEE)}});
    auto history = Json::array();
    auto record = [&](const Tx &t, u64 height) {
      u64 received = 0;
      bool sent = false;
      for (auto &o : t.outputs)
        if (o.commitment == db.primary || o.commitment == db.fallback)
          received += o.value;
      for (auto &w : t.signatures) {
        auto commitment = hash("RobotDoge-PQ/1/lock" + w.program);
        sent |= commitment == db.primary || commitment == db.fallback;
      }
      if ((sent || received) && history.size() < 12)
        history.push_back(
            {{"id", hex(t.id())},
             {"height", height},
             {"sent", sent},
             {"value", format(sent ? t.outputs.front().value : received)},
             {"weight", t.weight()}});
    };
    for (auto &t : db.pool)
      record(t, 0);
    for (u64 h = c.height; h && h + 11 >= c.height && history.size() < 12;
         --h) {
      auto b = Block::parse(load(db.block_file(h), WEIGHT));
      for (auto &t : b.txs)
        record(t, h);
    }
    j["history"] = history;
    return j;
  }
  Json handle(const string &pilot, Json &j) {
    std::scoped_lock l(guard);
    string op = j.at("action");
    auto now = Time::now();
    check(!pilot.empty() && pilot.size() < 100);
    if (op == "pair") {
      auto &attempt = j.at("owner").get_ref<string &>();
      Wipe clean{attempt};
      if (!equal(db.code, attempt))
        throw std::runtime_error("owner code rejected");
      client = pilot;
      session = hex(random_bytes(32));
      until = now + std::chrono::minutes(5);
      order.reset();
      auto r = status();
      r["session"] = session;
      return r;
    }
    check(!session.empty() && client == pilot && now < until &&
              equal(session, j.at("session").get_ref<const string &>()),
          "pair this wallet again");
    check(j.at("robot") == db.robot, "robot mismatch");
    if (op == "lock") {
      erase(session);
      session.clear();
      client.clear();
      order.reset();
      return {{"locked", true}};
    }
    if (op == "status")
      return status();
    if (op == "create") {
      auto &pw = j.at("passphrase").get_ref<string &>();
      Wipe clean{pw};
      db.enroll(pw);
      peer.update();
      return status();
    }
    check(!db.encrypted.empty(), "create a wallet first");
    if (op == "regtest")
      return core.summary();
    if (op == "review") {
      order.reset();
      string policy = j.at("policy"), to = j.at("to");
      u64 value = amount(j.at("amount").get<string>());
      check(policy == "m" || policy == "s" || policy == "core",
            "unknown policy");
      if (policy == "core")
        core.valid(to);
      else {
        destination(db.chain->genesis.id(), to);
        check(db.available(policy == "m" ? db.primary : db.fallback) >=
                  value + FEE,
              "insufficient available balance");
      }
      order = Order{hex(random_bytes(24)), to, policy, value,
                    now + std::chrono::seconds(60)};
      return {{"review", order->token},
              {"to", to},
              {"amount", format(value)},
              {"fee", policy == "core" ? "Core regtest fee" : format(FEE)},
              {"policy", policy}};
    }
    check(op == "confirm" && order && order->expires > now &&
              equal(order->token, j.at("review").get_ref<const string &>()),
          "review expired or spent");
    Order approved = *order;
    order.reset();
    check(now >= retry, "please wait before unlocking");
    retry = now + std::chrono::seconds(2);
    auto &pw = j.at("passphrase").get_ref<string &>();
    Wipe clean{pw};
    auto keys = db.unlock(pw);
    retry = Time::time_point{};
    if (approved.policy == "core")
      return {{"txid", core.send(approved.to, approved.quantity)},
              {"network", "Dogecoin regtest"}};
    auto tx =
        db.payment(approved.to, approved.quantity, approved.policy.at(0), keys);
    check(db.admit(tx), "already queued");
    peer.update();
    return {{"txid", hex(tx.id())},
            {"wtxid", hex(tx.wid())},
            {"weight", tx.weight()},
            {"network", "RobotDoge test"}};
  }
};
} // namespace robotdoge
