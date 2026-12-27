#pragma once
#include "keys.hpp"
#include <algorithm>
#include <charconv>
#include <ctime>
#include <map>
#include <set>

namespace botchain {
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
  return hash("BotChain/1/lock" + k.program());
}
inline string address(const string &chain, const string &commitment) {
  check(chain.size() == 32 && commitment.size() == 32);
  auto data = "botc1-" + hex(chain.substr(0, 8)) + "-" + hex(commitment);
  return data + "-" + hex(hash(data).substr(0, 5));
}
inline string destination(const string &chain, const string &s) {
  check(s.size() == 98, "expected a BotChain address");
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
    string s = "BCT1" + chain + le(inputs.size(), 1);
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
    check(r.get(4) == "BCT1");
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
    return "BotChain/1/all" + base() + le(n, 4) + prev.wire();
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
      check(hash("BotChain/1/lock" + w.program) == prev.commitment,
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
  void apply_checked(Coins &coins) const {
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

// One signed enrollment card per robot. The operator selects a fixed set of
// cards out of band. A peer cannot add its own addresses to a live network.
constexpr size_t MAX_ROBOTS = 16;
struct Card {
  string robot, primary, reserve, validator, transport, proof;
  string body() const {
    return "BCC1" + robot + primary + reserve + field(validator) +
           field(transport);
  }
  string encode() const { return body() + field(proof); }
  static Card parse(string_view raw) {
    Reader r{raw};
    check(r.get(4) == "BCC1");
    Card c{r.get(34),    r.get(32),    r.get(32),
           r.part(1700), r.part(2048), r.part(2520)};
    r.done();
    check(c.robot[0] >= '0' && c.robot[0] <= '2' && c.robot[1] == '-');
    check(unhex(c.robot.substr(2)).size() == 16 && !c.transport.empty());
    auto key = Pair::parse(c.validator);
    check(key.type == ML);
    key.validate("BotChain/1/enroll" + c.body(), c.proof);
    return c;
  }
};

struct Network {
  u64 epoch;
  vector<Card> members;
  size_t quorum() const { return members.size() / 2 + 1; }
  string encode() const {
    check(!members.empty() && members.size() <= MAX_ROBOTS);
    auto out = "BCG1" + le(epoch) + le(members.size(), 1);
    for (auto &c : members)
      out += field(c.encode());
    return out;
  }
  string id() const { return hash(encode()); }
  size_t owner(const string &out) const {
    for (size_t n = 0; n < members.size(); ++n) {
      auto &m = members[n];
      if (out == m.primary || out == m.reserve)
        return n;
    }
    throw std::runtime_error("recipient is not an enrolled robot");
  }
  void validate(const Tx &t, const Coins &coins) const {
    t.validate(id(), coins);
    auto sender = owner(coins.at(t.inputs.at(0)).commitment);
    for (auto &in : t.inputs)
      check(owner(coins.at(in).commitment) == sender, "mixed robots");
    for (auto &out : t.outputs)
      owner(out.commitment);
    if (t.outputs.size() == 2)
      check(owner(t.outputs[1].commitment) == sender,
            "change belongs to a different robot");
  }
  static Network parse(string_view raw) {
    Reader r{raw};
    check(r.get(4) == "BCG1", "incorrect network version");
    Network g{r.num(), {}};
    auto n = r.num(1);
    check(n > 0 && n <= MAX_ROBOTS && g.epoch > 0 && g.epoch <= seconds() + 5);
    std::set<string> ids, keys, certs, addresses;
    for (size_t i = 0; i < n; ++i) {
      auto c = Card::parse(r.part(6600));
      check(ids.insert(c.robot).second && addresses.insert(c.primary).second &&
                addresses.insert(c.reserve).second &&
                certs.insert(c.transport).second &&
                keys.insert(c.validator).second,
            "duplicate member or wallet");
      g.members.push_back(std::move(c));
    }
    r.done();
    return g;
  }
};

struct Block {
  u64 height = 0, at = 0;
  string previous;
  vector<Tx> txs;
  // The block ID commits to the contents. Different valid quorum subsets
  // for the same contents must give the same successor pointer.
  std::map<unsigned, string> votes;
  string header() const {
    check(previous.size() == 32 && !txs.empty() && txs.size() <= 1200);
    string ids, wids;
    for (auto &t : txs) {
      ids += t.id();
      wids += t.wid();
    }
    return "BCB1" + le(height) + le(at) + previous + le(txs.size(), 4) +
           hash(ids) + hash(wids);
  }
  string message(const string &chain) const {
    return "BotChain/1/block" + chain + header();
  }
  string id() const { return hash(header()); }
  string wire() const {
    auto out = header() + le(votes.size(), 1);
    for (auto &[i, p] : votes)
      out += le(i, 1) + field(p);
    for (auto &t : txs)
      out += field(t.wire());
    return out;
  }
  size_t base_size() const {
    size_t n = header().size() + 1;
    for (auto &t : txs)
      n += 4 + t.base().size();
    return n;
  }
  static Block parse(string_view raw) {
    check(raw.size() <= WEIGHT);
    Reader r{raw};
    check(r.get(4) == "BCB1");
    Block b;
    b.height = r.num();
    b.at = r.num();
    b.previous = r.get(32);
    auto n = r.num(4);
    check(n > 0 && n <= 1200);
    r.get(64);
    auto count = r.num(1);
    check(count > 0 && count <= MAX_ROBOTS);
    for (size_t j = 0; j < count; j++) {
      auto idx = r.num(1);
      check(idx < MAX_ROBOTS && b.votes.emplace(idx, r.part(2520)).second);
    }
    for (size_t j = 0; j < n; j++)
      b.txs.push_back(Tx::parse(r.part(180000)));
    r.done();
    check(b.wire() == raw, "block commitment or vote order mismatch");
    return b;
  }
};
struct Chain {
  Network genesis;
  Coins coins;
  string tip;
  u64 height = 0, at;
  explicit Chain(Network g)
      : genesis(Network::parse(g.encode())), tip(genesis.id()),
        at(genesis.epoch) {
    coins.emplace(tip + le(0, 4),
                  Output{SUPPLY, genesis.members.front().primary});
  }
  void verify_vote(const Block &b, unsigned index, const string &proof) const {
    check(index < genesis.members.size(), "unregistered validator");
    Pair::parse(genesis.members[index].validator)
        .validate(b.message(genesis.id()), proof);
  }
  Coins preview(const Block &b, u64 now, bool finalized) const {
    check(b.previous == tip && b.height == height + 1, "out of sequence");
    check(b.at >= at + SPACING && b.at <= now + 5, "bad timestamp");
    check(room(b.base_size(), b.wire().size()), "block too heavy");
    check(b.votes.contains(0) &&
              (!finalized || b.votes.size() >= genesis.quorum()),
          "quorum missing");
    for (auto &[i, p] : b.votes)
      verify_vote(b, i, p);
    auto next = coins;
    for (auto &t : b.txs) {
      genesis.validate(t, next);
      t.apply_checked(next);
    }
    return next;
  }
  void connect(const Block &b, u64 now) {
    auto next = preview(b, now, true);
    coins.swap(next);
    tip = b.id();
    height = b.height;
    at = b.at;
  }
};
} // namespace botchain
