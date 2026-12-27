#pragma once
#include "ledger.hpp"
#include <cerrno>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

namespace robotdoge {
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
  std::unique_ptr<Chain> chain;
  std::unique_ptr<Pair> producer;
  vector<Tx> pool;
  std::set<string> busy;
  bool follower;
  u64 last;
  Store(const fs::path &root, int profile, const fs::path &join)
      : dir(secure_dir(root)),
        process(open((dir / "lock").c_str(),
                     O_CREAT | O_RDWR | O_CLOEXEC | O_NOFOLLOW, 0600)),
        follower(!join.empty()), last(seconds()) {
    check(!flock(process.fd, LOCK_EX | LOCK_NB), "wallet directory in use");
    check(profile >= 0 && profile <= 2, "unknown product");
    if (!fs::exists(dir / "identity")) {
      check(!fs::exists(dir / "wallet.rdv"), "lost robot identity");
      save(dir / "identity",
           std::to_string(profile) + "-" + hex(random_bytes(16)));
    }
    robot = load(dir / "identity");
    check(robot.size() == 34 &&
              robot.starts_with(std::to_string(profile) + "-"),
          "wrong robot profile");
    if (follower) {
      auto g = Network::parse(load(join));
      chain = std::make_unique<Chain>(g);
    }
    if (fs::exists(dir / "wallet.rdv")) {
      auto file = load(dir / "wallet.rdv");
      Reader r{file};
      check(r.get(4) == "RDW1");
      auto g = Network::parse(r.part(2000));
      primary = r.get(32);
      fallback = r.get(32);
      encrypted = r.part(80000);
      if (follower) {
        check(chain->genesis.id() == g.id() && r.num(1) == 0,
              "wrong joined network");
      } else {
        check(r.num(1) == 1, "restart using the original join file");
        // Block producer is online. It cannot unlock the spending keys.
        auto k = Pair::restore(r, ML);
        check(k.program() == g.producer && primary == g.initial,
              "wrong authority");
        producer = std::make_unique<Pair>(k);
        chain = std::make_unique<Chain>(g);
      }
      r.done();
      erase(file);
      recover();
    }
    code = hex(random_bytes(16));
    save(dir / "owner.code", code + "\n");
  }
  string aad() const {
    return "RobotDoge-wallet/1" + robot + chain->genesis.id() + primary +
           fallback;
  }
  void enroll(string_view password) {
    check(encrypted.empty() && !fs::exists(dir / "wallet.rdv"),
          "already enrolled");
    VaultKeys keys{Pair::make(), Pair::make(SLH)};
    primary = lock(keys.ml);
    fallback = lock(keys.slh);
    if (!follower) {
      producer = std::make_unique<Pair>(Pair::make());
      chain = std::make_unique<Chain>(Network{primary, producer->program()});
    }
    string plain = keys.encode();
    Wipe w{plain};
    auto cipher = vault(true, plain, password, aad());
    string file = "RDW1" + field(chain->genesis.encode()) + primary + fallback +
                  field(cipher) + char(!follower);
    Wipe clean{file};
    file.reserve(98000);
    if (producer)
      producer->append_secret(file);
    save(dir / "wallet.rdv", file);
    encrypted = cipher;
    save(dir / "network.bin", chain->genesis.encode());
  }
  VaultKeys unlock(string_view password) const {
    check(!encrypted.empty(), "wallet not created");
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
    if (chain->height)
      last = chain->at;
    if (fs::exists(dir / "pending.bin")) {
      auto p = load(dir / "pending.bin", WEIGHT);
      Reader r{p};
      while (!r.v.empty()) {
        auto tx = Tx::parse(r.part(180000));
        // A crash between block and mempool writes may leave a confirmed spend
        // here.
        if (std::all_of(tx.inputs.begin(), tx.inputs.end(),
                        [&](auto &i) { return chain->coins.contains(i); }))
          admit(tx, false);
      }
    }
    if (!fs::exists(dir / "network.bin"))
      save(dir / "network.bin", chain->genesis.encode());
    check(load(dir / "network.bin") == chain->genesis.encode(),
          "network file mismatch");
  }
  static string serialize_pool(const vector<Tx> &items) {
    string p;
    for (auto &t : items)
      p += field(t.wire());
    return p;
  }
  bool admit(const Tx &tx, bool write = true) {
    check(chain != nullptr);
    auto id = tx.id();
    for (auto &t : pool)
      if (t.id() == id) {
        check(t.wid() == tx.wid(), "conflicting witness");
        return false;
      }
    for (auto &i : tx.inputs)
      check(!busy.contains(i), "input reserved");
    tx.validate(chain->genesis.id(), chain->coins);
    size_t base = 124, total = 2644;
    for (auto &t : pool) {
      base += t.base().size() + 4;
      total += t.wire().size() + 4;
    }
    check(pool.size() < 1200 &&
              room(base + 4 + tx.base().size(), total + 4 + tx.wire().size()),
          "pending block full");
    auto next = pool;
    next.push_back(tx);
    if (write)
      save(dir / "pending.bin", serialize_pool(next));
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
        active.insert(t.inputs.begin(), t.inputs.end());
      }
    check(!fs::exists(block_file(next.height)), "block already exists");
    save(block_file(next.height), b.wire());
    *chain = std::move(next);
    last = b.at;
    busy.swap(active);
    pool.swap(waiting);
    save(dir / "pending.bin", serialize_pool(pool));
  }
  bool produce(u64 now) {
    if (!producer || pool.empty() || now < last + SPACING)
      return false;
    Block b{chain->height + 1, now, chain->tip, pool, {}};
    b.proof = producer->proof(b.message(chain->genesis.id()));
    commit(b, now);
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
} // namespace robotdoge
