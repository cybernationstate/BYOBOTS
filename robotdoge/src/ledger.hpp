#pragma once
#include "keys.hpp"
#include <algorithm>
#include <charconv>
#include <ctime>
#include <map>
#include <set>

namespace robotdoge {
constexpr u64 COIN = 100000000, SUPPLY = 1000 * COIN, FEE = 1000;
constexpr size_t WEIGHT = 4000000, BASE = 1000000, MAX_INPUTS = 16;
constexpr u64 SPACING = 60;
inline u64 seconds() { return std::time(nullptr); }
inline u64 number(string_view s) {
  u64 x = 0;
  auto [p, ec] = std::from_chars(s.data(), s.data() + s.size(), x);
  check(!s.empty() && ec == std::errc{} && p == s.end() &&
            std::to_string(x) == s,
        "invalid integer");
  return x;
}
inline u64 amount(string_view s) {
  auto dot = s.find('.');
  auto whole = number(s.substr(0, dot));
  check(whole <= 1000, "amount too large");
  u64 x = whole * COIN;
  if (dot != string_view::npos) {
    auto cents = s.substr(dot + 1);
    check(!cents.empty() && cents.size() <= 8, "up to eight decimals");
    u64 k = COIN;
    for (char c : cents) {
      check(c >= '0' && c <= '9', "invalid amount");
      k /= 10;
      x += (c - '0') * k;
    }
  }
  check(x > 0 && x <= SUPPLY - FEE, "amount out of range");
  return x;
}
inline string format(u64 x) {
  return std::to_string(x / COIN) + "." +
         std::to_string(COIN + x % COIN).substr(1);
}
inline string lock(const Pair &k) {
  // 32 byte key commitment. No raw keys in the output.
  return hash("RobotDoge-PQ/1/lock" + k.program());
}
inline string address(const string &chain, const string &commitment) {
  check(chain.size() == 32 && commitment.size() == 32);
  auto data = "rdpq1-" + hex(chain.substr(0, 8)) + "-" + hex(commitment);
  return data + "-" + hex(hash(data).substr(0, 5));
}
inline string destination(const string &chain, const string &s) {
  check(s.size() == 98, "expected a RobotDoge test address");
  string out = unhex(s.substr(23, 64));
  check(s == address(chain, out), "wrong network or address checksum");
  return out;
}
struct Output {
  u64 value;
  string commitment;
  string wire() const {
    check(commitment.size() == 32 && value > 0 && value <= SUPPLY);
    return le(value) + char(0x52) + char(0x20) + commitment;
  }
  static Output read(Reader &r) {
    auto v = r.num();
    check(r.num(1) == 0x52 && r.num(1) == 32);
    return {v, r.get(32)};
  }
};
using Coins = std::map<string, Output>;
struct Witness {
  string program, proof;
};
struct Tx {
  string chain;
  vector<string> inputs;
  vector<Output> outputs;
  vector<Witness> signatures;
  string base() const {
    check(chain.size() == 32 && inputs.size() > 0 &&
          inputs.size() <= MAX_INPUTS && outputs.size() > 0 &&
          outputs.size() <= 2);
    string s = "RDT1" + chain + le(inputs.size(), 1);
    for (auto &i : inputs) {
      check(i.size() == 36);
      s += i;
    }
    s += le(outputs.size(), 1);
    for (auto &o : outputs)
      s += o.wire();
    return s;
  }
  string id() const { return hash(base()); }
  string wire() const {
    string s = base();
    check(signatures.size() == inputs.size(), "missing witness");
    for (auto &w : signatures)
      s += field(w.program) + field(w.proof);
    return s;
  }
  string wid() const { return hash(wire()); }
  size_t weight() const { return 3 * base().size() + wire().size(); }
  static Tx parse(string_view wire) {
    check(wire.size() <= 180000);
    Reader r{wire};
    check(r.get(4) == "RDT1");
    Tx t;
    t.chain = r.get(32);
    size_t n = r.num(1);
    check(n > 0 && n <= MAX_INPUTS);
    for (size_t i = 0; i < n; ++i)
      t.inputs.push_back(r.get(36));
    size_t count = r.num(1);
    check(count == 1 || count == 2);
    for (size_t i = 0; i < count; ++i)
      t.outputs.push_back(Output::read(r));
    for (size_t i = 0; i < n; ++i)
      t.signatures.push_back({r.part(1700), r.part(7960)});
    r.done();
    check(t.wire() == wire);
    return t;
  }
  string preimage(size_t n, const Output &prev) const {
    return "RobotDoge-PQ/1/all" + base() + le(n, 4) + prev.wire();
  }
  void authorize(const Coins &coins, const Pair &keys) {
    signatures.clear();
    for (size_t i = 0; i < inputs.size(); i++)
      signatures.push_back(
          {keys.program(), keys.proof(preimage(i, coins.at(inputs[i])))});
  }
  void validate(const string &network, const Coins &coins) const {
    check(chain == network, "wrong ledger");
    check(weight() <= WEIGHT);
    std::set<string> used;
    u64 sum = 0;
    for (size_t i = 0; i < inputs.size(); i++) {
      const auto &in = inputs[i];
      check(used.insert(in).second && coins.contains(in),
            "spent, unknown or duplicate input");
      auto &prev = coins.at(in);
      auto &w = signatures.at(i);
      check(hash("RobotDoge-PQ/1/lock" + w.program) == prev.commitment,
            "wrong witness program");
      auto keys = Pair::parse(w.program);
      keys.validate(preimage(i, prev), w.proof);
      check(prev.value <= SUPPLY - sum);
      sum += prev.value;
    }
    for (auto &o : outputs) {
      check(o.value <= sum, "unbalanced spend");
      sum -= o.value;
    }
    check(sum == FEE, "wrong fee");
  }
  void apply(const string &network, Coins &coins) const {
    validate(network, coins);
    for (auto &i : inputs)
      coins.erase(i);
    string txid = id();
    for (size_t j = 0; j < outputs.size(); ++j)
      check(coins.emplace(txid + le(j, 4), outputs[j]).second,
            "duplicate output");
  }
};
inline bool room(size_t base, size_t total) {
  return base <= BASE && total <= WEIGHT && 3 * base + total <= WEIGHT;
}
struct Network {
  string initial, producer; // trusted out-of-band genesis commitment
  string encode() const {
    check(initial.size() == 32);
    return "RDG1" + initial + field(producer);
  }
  string id() const { return hash(encode()); }
  static Network parse(string_view raw) {
    Reader r{raw};
    check(r.get(4) == "RDG1");
    Network g{r.get(32), r.part(1700)};
    r.done();
    check(Pair::parse(g.producer).type == ML, "validator policy");
    return g;
  }
};
struct Block {
  u64 height = 0, at = 0;
  string previous;
  vector<Tx> txs;
  string proof;
  string header() const {
    check(previous.size() == 32 && !txs.empty() && txs.size() <= 1200);
    string ids, wids;
    for (const auto &t : txs) {
      ids += t.id();
      wids += t.wid();
    }
    return "RDB1" + le(height) + le(at) + previous + le(txs.size(), 4) +
           hash(ids) + hash(wids);
  }
  string message(const string &chain) const {
    return "RobotDoge-PQ/1/block" + chain + header();
  }
  string id() const { return hash(header()); }
  string wire() const {
    auto out = header() + field(proof);
    for (auto &t : txs)
      out += field(t.wire());
    return out;
  }
  size_t base_size() const {
    size_t s = header().size() + 4;
    for (auto &t : txs)
      s += 4 + t.base().size();
    return s;
  }
  static Block parse(string_view raw) {
    check(raw.size() <= WEIGHT);
    Reader r{raw};
    check(r.get(4) == "RDB1");
    Block b;
    b.height = r.num();
    b.at = r.num();
    b.previous = r.get(32);
    auto n = r.num(4);
    check(n > 0 && n <= 1200);
    r.get(64);
    b.proof = r.part(2520);
    for (size_t i = 0; i < n; ++i)
      b.txs.push_back(Tx::parse(r.part(180000)));
    r.done();
    check(b.wire() == raw, "block commitment mismatch");
    return b;
  }
};
struct Chain {
  Network genesis;
  Coins coins;
  string tip;
  u64 height = 0, at = 0;
  explicit Chain(Network g) : genesis(std::move(g)), tip(genesis.id()) {
    coins.emplace(tip + le(0, 4), Output{SUPPLY, genesis.initial});
  }
  void connect(const Block &b, u64 now) {
    check(b.previous == tip && b.height == height + 1, "out of sequence");
    check(b.at >= at + SPACING && b.at <= now + 5, "bad timestamp");
    check(room(b.base_size(), b.wire().size()), "block too heavy");
    auto authority = Pair::parse(genesis.producer);
    check(authority.type == ML);
    authority.validate(b.message(genesis.id()), b.proof);
    auto next = coins;
    for (auto &t : b.txs)
      t.apply(genesis.id(), next);
    coins.swap(next);
    tip = b.id();
    height = b.height;
    at = b.at;
  }
};
} // namespace robotdoge
