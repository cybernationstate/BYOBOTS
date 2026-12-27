#pragma once
#include "device.hpp"
#include <cerrno>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <optional>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

namespace botchain {
namespace fs = std::filesystem;
struct File {
  int fd;
  explicit File(int n) : fd(n) { check(n >= 0, "private state unavailable"); }
  File(const File &) = delete;
  ~File() { close(fd); }
};
inline string load(const fs::path &f, size_t cap = 100000) {
  File desc(open(f.c_str(), O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK));
  struct stat st{};
  check(fstat(desc.fd, &st) == 0 && S_ISREG(st.st_mode) &&
            u64(st.st_size) <= cap,
        "bad state file");
  string data(st.st_size, 0);
  size_t pos = 0;
  while (pos < data.size()) {
    auto n = read(desc.fd, data.data() + pos, data.size() - pos);
    check(n > 0, "read failed");
    pos += n;
  }
  return data;
}
inline void save(const fs::path &file, string_view data) {
  auto tmp = file.string() + "." + hex(random_bytes(8)) + ".part";
  File out(open(tmp.c_str(),
                O_CREAT | O_WRONLY | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600));
  try {
    while (!data.empty()) {
      auto n = write(out.fd, data.data(), data.size());
      check(n > 0, "write failed");
      data.remove_prefix(n);
    }
    check(fsync(out.fd) == 0 && rename(tmp.c_str(), file.c_str()) == 0,
          "commit failed");
    File parent(
        open(file.parent_path().c_str(), O_DIRECTORY | O_RDONLY | O_CLOEXEC));
    check(fsync(parent.fd) == 0, "directory sync failed");
  } catch (...) {
    unlink(tmp.c_str());
    throw;
  }
}
inline fs::path secure_dir(const fs::path &dir) {
  check(dir.is_absolute(), "use an absolute wallet directory");
  if (mkdir(dir.c_str(), 0700) != 0)
    check(errno == EEXIST, "cannot create state directory");
  struct stat s{};
  check(!lstat(dir.c_str(), &s) && S_ISDIR(s.st_mode) &&
            s.st_uid == geteuid() && !(s.st_mode & 077),
        "owner-only directory required (0700)");
  return fs::canonical(dir);
}
struct VaultKeys {
  Pair ml, slh;
  string encode() const {
    string b;
    b.reserve(64000);
    ml.append_secret(b);
    slh.append_secret(b);
    return b;
  }
  static VaultKeys decode(string s) {
    Wipe w{s};
    Reader r{s};
    VaultKeys k{Pair::restore(r, ML), Pair::restore(r, SLH)};
    r.done();
    return k;
  }
};
struct Store {
  fs::path dir;
  File process;
  string robot, code, encrypted, primary, fallback;
  Card card;
  std::unique_ptr<Chain> chain;
  std::unique_ptr<Device> device;
  vector<Tx> pool;
  std::map<string, char> routes;
  std::set<string> busy;
  std::optional<Block> proposal;
  unsigned index = 0;
  bool follower = false;
  u64 last = 0;
  const Network &network() const {
    check(bool(chain), "install the approved genesis file");
    return chain->genesis;
  }
  Store(const fs::path &root, int profile, const fs::path &join)
      : dir(secure_dir(root)),
        process(open((dir / "lock").c_str(),
                     O_CREAT | O_RDWR | O_CLOEXEC | O_NOFOLLOW, 0600)) {
    check(!flock(process.fd, LOCK_EX | LOCK_NB), "wallet directory in use");
    check(profile >= 0 && profile <= 2, "unknown product");
    if (!fs::exists(dir / "identity")) {
      check(!fs::exists(dir / "wallet.bcv") && join.empty(),
            "enroll this robot first");
      save(dir / "identity",
           std::to_string(profile) + "-" + hex(random_bytes(16)));
    }
    robot = load(dir / "identity");
    check(robot.size() == 34 &&
              robot.starts_with(std::to_string(profile) + "-"),
          "wrong robot profile");
    if (fs::exists(dir / "wallet.bcv")) {
      auto file = load(dir / "wallet.bcv");
      Wipe wipe{file};
      Reader r{file};
      check(r.get(4) == "BCW1");
      card = Card::parse(r.part(6600));
      check(card.robot == robot, "wrong robot");
      primary = card.primary;
      fallback = card.reserve;
      encrypted = r.part(70000);
      device = std::make_unique<Device>(Device::restore(r.part(20000), card));
      r.done();
      if (!fs::exists(dir / "robot.card"))
        save(dir / "robot.card", card.encode());
      check(load(dir / "robot.card") == card.encode(), "card mismatch");
      auto path = dir / "network.bin";
      check(!join.empty() || fs::exists(path),
            "enrolled robot needs --network");
      auto bytes = load(join.empty() ? path : join, 128000);
      if (fs::exists(path))
        check(load(path, 128000) == bytes, "network change refused");
      attach(Network::parse(bytes));
      recover();
      if (!fs::exists(path))
        save(path, bytes);
    } else {
      check(join.empty() && !fs::exists(dir / "network.bin") &&
                !fs::exists(dir / "robot.card"),
            "missing enrolled wallet");
    }
    code = hex(random_bytes(16));
    save(dir / "owner.code", code + "\n");
  }
  void attach(Network g) {
    index = g.owner(primary);
    check(g.members[index].encode() == card.encode(),
          "robot not on this BotChain");
    for (auto &c : g.members)
      decode_cert(c.transport);
    follower = index != 0;
    chain = std::make_unique<Chain>(std::move(g));
    last = chain->at;
  }
  string aad() const { return "BotChain-wallet/1" + hash(card.encode()); }
  void enroll(string_view password, bool provision = false) {
    check(encrypted.empty() && !fs::exists(dir / "wallet.bcv"),
          "already enrolled");
    VaultKeys keys{Pair::make(), Pair::make(SLH)};
    primary = lock(keys.ml);
    fallback = lock(keys.slh);
    device = std::make_unique<Device>(Device::create());
    card = device->card(robot, primary, fallback);
    auto plain = keys.encode();
    Wipe w{plain};
    auto cipher = vault(true, plain, password, aad());
    auto file = "BCW1" + field(card.encode()) + field(cipher);
    Wipe wipe{file};
    file.reserve(98000);
    auto online = device->encode();
    Wipe guard{online};
    file += le(online.size(), 4);
    file += online;
    save(dir / "wallet.bcv", file);
    encrypted = cipher;
    save(dir / "robot.card", card.encode());
    if (!provision) {
      attach(Network{seconds(), {card}});
      save(dir / "network.bin", network().encode());
    }
  }
  VaultKeys unlock(string_view password) const {
    check(!encrypted.empty(), "create a wallet first");
    auto k = VaultKeys::decode(vault(false, encrypted, password, aad()));
    check(lock(k.ml) == primary && lock(k.slh) == fallback, "key mismatch");
    return k;
  }
  fs::path block_file(u64 h) const {
    return dir / ("block-" + std::to_string(h) + ".bin");
  }
  void recover() {
    size_t blocks = 0;
    for (auto &x : fs::directory_iterator(dir)) {
      auto f = x.path().filename().string();
      if (f.starts_with("block-") && f.ends_with(".bin"))
        ++blocks;
    }
    for (size_t i = 1; i <= blocks; i++)
      chain->connect(Block::parse(load(block_file(i), WEIGHT)), seconds());
    last = chain->at;
    if (fs::exists(dir / "pending.bin")) {
      auto p = load(dir / "pending.bin", WEIGHT);
      Reader r{p};
      while (!r.v.empty()) {
        auto route = r.get(1)[0];
        auto tx = Tx::parse(r.part(180000));
        if (std::all_of(tx.inputs.begin(), tx.inputs.end(),
                        [&](auto &i) { return chain->coins.contains(i); }))
          admit(tx, false, route);
      }
    }
    if (!follower && fs::exists(dir / "proposal.bin")) {
      auto b = Block::parse(load(dir / "proposal.bin", WEIGHT));
      if (b.height > chain->height) {
        chain->preview(b, seconds(), false);
        proposal = std::move(b);
      }
    }
  }
  string serialize_pool(const vector<Tx> &items) {
    string p;
    for (auto &t : items)
      p += routes.at(t.id()) + field(t.wire());
    return p;
  }
  bool admit(const Tx &tx, bool write = true, char route = 'a') {
    check(route == 'a' || route == 'i' || route == 'r',
          "invalid submission route");
    auto id = tx.id();
    for (auto &t : pool)
      if (t.id() == id) {
        check(t.wid() == tx.wid(), "conflicting witness");
        return false;
      }
    for (auto &i : tx.inputs)
      check(!busy.contains(i), "input reserved");
    network().validate(tx, chain->coins);
    size_t base = 121, total = 121 + network().members.size() * 2525;
    for (auto &t : pool) {
      base += t.base().size() + 4;
      total += t.wire().size() + 4;
    }
    check(pool.size() < 1200 &&
              room(base + 4 + tx.base().size(), total + 4 + tx.wire().size()),
          "pending block full");
    auto next = pool;
    next.push_back(tx);
    routes[id] = route;
    try {
      if (write)
        save(dir / "pending.bin", serialize_pool(next));
    } catch (...) {
      routes.erase(id);
      throw;
    }
    pool.swap(next);
    for (auto &i : tx.inputs)
      busy.insert(i);
    return true;
  }
  void commit(const Block &b, u64 now) {
    auto next = *chain;
    next.connect(b, now);
    vector<Tx> waiting;
    std::set<string> active;
    for (auto &t : pool)
      if (std::all_of(t.inputs.begin(), t.inputs.end(),
                      [&](auto &i) { return next.coins.contains(i); })) {
        waiting.push_back(t);
        for (auto &i : t.inputs)
          active.insert(i);
      }
    check(!fs::exists(block_file(next.height)), "block already exists");
    save(block_file(next.height), b.wire());
    last = b.at;
    *chain = std::move(next);
    busy.swap(active);
    pool.swap(waiting);
    std::set<string> remain;
    for (auto &t : pool)
      remain.insert(t.id());
    std::erase_if(routes,
                  [&](auto &item) { return !remain.contains(item.first); });
    proposal.reset();
    save(dir / "pending.bin", serialize_pool(pool));
  }
  // Write the vote to disk before releasing it. Across restarts an honest
  // validator will only vote for the same header at this height.
  string sign_once(const Block &b) {
    auto file = dir / "vote.bin";
    if (fs::exists(file)) {
      auto old = load(file, 2700);
      Reader r{old};
      auto height = r.num();
      auto id = r.get(32), proof = r.part(2520);
      r.done();
      check(height <= b.height, "vote rollback");
      if (height == b.height) {
        check(id == b.id(), "conflicting proposal");
        chain->verify_vote(b, index, proof);
        return proof;
      }
    }
    auto proof = device->signing.proof(b.message(network().id()));
    save(file, le(b.height) + b.id() + field(proof));
    return proof;
  }
  string vote_for(const Block &b, u64 now) {
    check(follower && b.votes.size() == 1);
    chain->preview(b, now, false);
    return sign_once(b);
  }
  bool accept_vote(unsigned peer, const string &id, const string &proof,
                   u64 now) {
    check(!follower && peer != 0);
    if (!proposal || proposal->id() != id)
      return false;
    chain->verify_vote(*proposal, peer, proof);
    proposal->votes.emplace(peer, proof);
    if (proposal->votes.size() < network().quorum())
      return false;
    auto ready = *proposal;
    commit(ready, now);
    return true;
  }
  bool produce(u64 now) {
    if (follower || !chain || pool.empty() || now < last + SPACING)
      return false;
    if (!proposal) {
      Block b{chain->height + 1, now, chain->tip, pool, {}};
      // Store the leader's signed proposal before it becomes visible to peers.
      b.votes.emplace(0, device->signing.proof(b.message(network().id())));
      chain->preview(b, now, false);
      save(dir / "proposal.bin", b.wire());
      proposal = std::move(b);
    }
    if (proposal->votes.size() < network().quorum())
      return false;
    auto ready = *proposal;
    commit(ready, now);
    return true;
  }

  u64 available(const string &commitment) const {
    u64 total = 0;
    for (auto &[key, out] : chain->coins)
      if (commitment == out.commitment && !busy.contains(key))
        total += out.value;
    return total;
  }
  Tx payment(const string &to, u64 value, char scheme,
             const VaultKeys &keys) const {
    check(scheme == ML || scheme == SLH, "select a funded policy");
    check(value && value <= SUPPLY - FEE, "invalid amount");
    const Pair &k = scheme == ML ? keys.ml : keys.slh;
    auto from = lock(k);
    Tx tx;
    tx.chain = chain->genesis.id();
    tx.outputs.push_back({value, destination(tx.chain, to)});
    network().owner(tx.outputs[0].commitment);
    u64 cost = value + FEE, total = 0;
    vector<std::pair<u64, string>> candidates;
    for (auto &[i, o] : chain->coins)
      if (o.commitment == from && !busy.contains(i))
        candidates.emplace_back(o.value, i);
    std::sort(candidates.rbegin(), candidates.rend());
    for (auto &[v, i] : candidates) {
      tx.inputs.push_back(i);
      total += v;
      if (total >= cost || tx.inputs.size() == MAX_INPUTS)
        break;
    }
    check(total >= cost, "insufficient unlocked outputs in this policy");
    if (total > cost)
      tx.outputs.push_back({total - cost, from});
    tx.authorize(chain->coins, k);
    return tx;
  }
};
} // namespace botchain
