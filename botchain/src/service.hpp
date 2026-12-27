#pragma once
#include "peer.hpp"
#include "wallet_page.hpp"
#include <optional>

namespace botchain {
struct Order {
  string token, to, policy, route;
  u64 quantity;
  std::chrono::steady_clock::time_point expires;
};
using Time = std::chrono::steady_clock;
struct Service {
  std::mutex guard;
  Store db;
  Peer peer;
  string client, session;
  Time::time_point until{}, retry{};
  std::optional<Order> order;
  explicit Service(const Json &a, int profile, Board board)
      : db(a.at("wallet-dir").get<string>(), profile, a.value("network", "")),
        peer(db, guard) {
    peer.start(a, std::move(board));
  }
  Json status() const {
    Json j = {{"robot", db.robot},
              {"enrolled", !db.encrypted.empty()},
              {"network", "BotChain"}};
    if (db.encrypted.empty())
      return j;
    auto chain = db.chain->genesis.id();
    auto &c = *db.chain;
    j.update({{"chain", hex(chain)},
              {"height", c.height},
              {"tip", hex(c.tip)},
              {"pending", db.pool.size()},
              {"role", db.follower ? "validator" : "proposer"},
              {"members", db.network().members.size()},
              {"quorum", db.network().quorum()},
              {"votes", db.proposal ? db.proposal->votes.size() : 0},
              {"ip", peer.ip.load()},
              {"rf", peer.rf.load()},
              {"internet", peer.internet},
              {"radio", peer.radio},
              {"sessions", peer.sessions.load()},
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
        auto commitment = hash("BotChain/1/lock" + w.program);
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
    if (op == "review") {
      order.reset();
      string policy = j.at("policy"), to = j.at("to");
      u64 value = amount(j.at("amount").get<string>());
      check(policy == "m" || policy == "s", "unknown policy");
      string route = j.value("route", "auto");
      check(route == "auto" ||
                (db.follower && ((route == "internet" && peer.internet) ||
                                 (route == "radio" && !peer.radio.empty()))),
            "route unavailable");
      auto recipient = db.network().owner(destination(db.network().id(), to));
      check(db.available(policy == "m" ? db.primary : db.fallback) >=
                value + FEE,
            "insufficient available balance");
      order = Order{hex(random_bytes(24)),         to, policy, route, value,
                    now + std::chrono::seconds(60)};
      return {{"review", order->token},
              {"to", to},
              {"amount", format(value)},
              {"fee", format(FEE)},
              {"recipient", db.network().members[recipient].robot},
              {"policy", policy},
              {"route", route}};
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
    auto tx =
        db.payment(approved.to, approved.quantity, approved.policy.at(0), keys);
    check(db.admit(tx, true, approved.route.at(0)), "already queued");
    peer.update();
    return {{"txid", hex(tx.id())},
            {"wtxid", hex(tx.wid())},
            {"weight", tx.weight()},
            {"network", "BotChain"}};
  }
};
} // namespace botchain
