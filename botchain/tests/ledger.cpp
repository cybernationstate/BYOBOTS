#include "store.hpp"
#include <iostream>
using namespace botchain;
namespace {
int tests = 0;
void expect(bool ok) {
  check(ok, "unexpected result");
  ++tests;
}
template <class F> void rejects(F f) {
  try {
    f();
  } catch (const std::exception &) {
    ++tests;
    return;
  }
  throw std::logic_error("invalid case accepted");
}
struct Temporary {
  fs::path dir =
      fs::temp_directory_path() / ("botchain-" + hex(random_bytes(16)));
  ~Temporary() {
    std::error_code error;
    fs::remove_all(dir, error);
  }
};
void test() {
  expect(amount("2.35000001") == 235000001);
  expect(amount("0.00000001") == 1);
  for (auto s : {"-1", "+1", "1.0e3", "1.123456789", "00", "2.", "0", "1000",
                 "NaN", "9999999999999999999999"})
    rejects([&] { amount(s); });
  expect(room(1000000, 1000000));
  expect(room(100, 3999700));
  expect(!room(100, 3999701));
  expect(!room(1000001, 1000001));
  Temporary tmp;
  auto password = hex(random_bytes(22));
  auto oldcode = string{};
  auto previous = string{};
  u64 now = seconds();
  {
    Store leader(tmp.dir, 1, {});
    rejects([&] { Store also(tmp.dir, 1, {}); });
    leader.enroll(password);
    expect(load(tmp.dir / "wallet.bcv").find(password) == string::npos);
    // Backdate a private genesis before signing any test transactions.
    auto origin = leader.network();
    origin.epoch = seconds() - 120;
    leader.attach(origin);
    save(tmp.dir / "network.bin", origin.encode());
    oldcode = leader.code;
    auto k = leader.unlock(password);
    rejects([&] { leader.unlock("incorrect passphrase"); });
    auto bad = leader.encrypted;
    bad.back() ^= 1;
    rejects([&] { vault(false, bad, password, leader.aad()); });
    rejects(
        [&] { vault(false, leader.encrypted, password, "not-this-robot"); });
    auto &chain = *leader.chain;
    auto id = chain.genesis.id();
    auto addr = address(id, leader.fallback);
    expect(destination(id, addr) == leader.fallback);
    rejects([&] { destination(string(32, 0), addr); });
    rejects([&] { destination(id, addr + "1"); });
    rejects([&] { leader.payment(addr, 1, SLH, k); });
    Tx tx = leader.payment(addr, 3 * COIN, ML, k);
    expect(tx.outputs.size() == 2 && tx.outputs[0].wire().size() == 42);
    expect(tx.base().find(pub(k.ml.pq)) == string::npos);
    expect(tx.weight() ==
           4 * tx.base().size() + (tx.wire().size() - tx.base().size()));
    expect(Tx::parse(tx.wire()).wid() == tx.wid());
    rejects([&] { Tx::parse(tx.wire() + " "); });
    rejects([&] { Tx::parse(tx.wire().substr(0, 80)); });
    for (int what = 0; what < 9; what++) {
      auto other = tx;
      auto &w = other.signatures[0];
      switch (what) {
      case 0:
        w.proof[10] ^= 1;
        break; // classical side is mandatory
      case 1:
        w.proof.back() ^= 1;
        break; // and so is the PQ side
      case 2:
        w.proof.clear();
        break;
      case 3:
        other.outputs[0].value++;
        break;
      case 4:
        other.outputs[0].commitment = leader.primary;
        break;
      case 5:
        other.chain[0] ^= 1;
        break;
      case 6:
        w.program = k.slh.program();
        break;
      case 7:
        other.inputs.push_back(tx.inputs[0]);
        other.authorize(chain.coins, k.ml);
        break;
      case 8:
        w.program[0] = SLH;
        break;
      }
      if (what < 2)
        expect(other.id() == tx.id() && other.wid() != tx.wid());
      rejects([&] { leader.admit(other); });
    }
    expect(leader.admit(tx));
    expect(!leader.admit(tx));
    expect(!leader.produce(leader.last + 59));
    rejects([&] { leader.payment(addr, 100, ML, k); });
    // Use an injected clock only in this in-process test.
    now = leader.last + 60;
    expect(leader.produce(now));
    expect(leader.available(leader.fallback) == 3 * COIN);
    rejects([&] { leader.admit(tx); });
    auto block = Block::parse(load(leader.block_file(1)));
    auto blank = Chain(chain.genesis);
    auto corrupt = block;
    corrupt.votes.at(0).back() ^= 1;
    rejects([&] { blank.connect(corrupt, now); });
    corrupt = block;
    corrupt.txs[0].signatures[0].proof.back() ^= 1;
    rejects([&] { blank.connect(corrupt, now); });
    expect(blank.height == 0 && blank.coins.size() == 1);
    blank.connect(block, now);
    rejects([&] { blank.connect(block, now); });
    auto slh = leader.payment(address(id, leader.primary), COIN, SLH, k);
    expect(Pair::parse(slh.signatures[0].program).type == SLH);
    expect(slh.weight() > tx.weight());
    auto altered = slh;
    altered.signatures[0].proof.back() ^= 1;
    rejects([&] { leader.admit(altered); });
    leader.admit(slh);
    previous = chain.tip;
    std::cout << "Hybrid ML: " << tx.base().size() << " base, "
              << tx.wire().size() << " bytes, " << tx.weight()
              << " WU. Hybrid SLH: " << slh.weight() << " WU\n";
  }
  rejects([&] { Store mismatch(tmp.dir, 0, {}); });
  {
    Store restarted(tmp.dir, 1, {});
    expect(restarted.chain->tip == previous && restarted.pool.size() == 1 &&
           restarted.code != oldcode);
    expect(restarted.produce(now + 60));
    expect(restarted.available(restarted.fallback) == 2 * COIN - FEE);
    expect(restarted.available(restarted.primary) == 998 * COIN - FEE);
  }
  auto b = load(tmp.dir / "block-1.bin");
  b.back() ^= 1;
  save(tmp.dir / "block-1.bin", b);
  rejects([&] { Store broken(tmp.dir, 1, {}); });
}
} // namespace
int main() try {
  test();
  std::cout << tests << " checks passed\n";
  return 0;
} catch (const std::exception &e) {
  std::cerr << e.what() << " after " << tests << " checks\n";
  return 1;
}
