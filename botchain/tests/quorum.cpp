#include "packet.hpp"
#include "store.hpp"
#include <iostream>

using namespace botchain;
namespace {
int checks = 0;
void expect(bool ok) {
  check(ok, "unexpected result");
  ++checks;
}
template <class F> void reject(F f) {
  try {
    f();
  } catch (const std::exception &) {
    ++checks;
    return;
  }
  throw std::logic_error("expected rejection");
}
struct Temp {
  fs::path dir = secure_dir(fs::temp_directory_path() /
                            ("bc-fleet-" + hex(random_bytes(12))));
  ~Temp() {
    std::error_code ec;
    fs::remove_all(dir, ec);
  }
};

void test() {
  Temp folder;
  const auto &base = folder.dir;
  auto pass = hex(random_bytes(24));
  Network fleet{seconds() - 180, {}};
  for (int i = 0; i < 3; i++) {
    Store db(base / std::to_string(i), i, {});
    db.enroll(pass, true);
    fleet.members.push_back(db.card);
  }
  auto bad = fleet;
  bad.members.push_back(bad.members.front());
  reject([&] { Network::parse(bad.encode()); });
  bad = fleet;
  bad.members[2].primary[0] ^= 1;
  reject([&] { Network::parse(bad.encode()); });
  bad = fleet;
  bad.members[1].transport.back() ^= 1;
  reject([&] { Network::parse(bad.encode()); });
  auto network = base / "approved.bin";
  save(network, fleet.encode());
  auto t = fleet.epoch + 60;
  Block proposed;
  string vote;
  {
    Store a(base / "0", 0, network), b(base / "1", 1, network);
    auto k = a.unlock(pass);
    auto tx = a.payment(address(fleet.id(), b.primary), COIN, ML, k);
    auto foreign = tx;
    foreign.outputs.front().commitment = random_bytes(32);
    foreign.authorize(a.chain->coins, k.ml);
    reject([&] { a.admit(foreign); });
    auto redirected = tx;
    redirected.outputs[1].commitment = b.primary;
    redirected.authorize(a.chain->coins, k.ml);
    reject([&] { a.admit(redirected); });
    expect(a.admit(tx));
    expect(!a.produce(t - 1) && !a.proposal);
    expect(!a.produce(t) && a.proposal);
    expect(a.chain->height == 0 && a.chain->coins.size() == 1);
    proposed = *a.proposal;
    reject([&] { b.commit(proposed, t); });
    vote = b.vote_for(proposed, t);
    expect(vote == b.vote_for(proposed, t));
    reject([&] { a.accept_vote(2, proposed.id(), vote, t); });
    reject([&] { a.accept_vote(3, proposed.id(), vote, t); });
    reject([&] { a.accept_vote(0, proposed.id(), vote, t); });
    auto malformed = proposed;
    malformed.votes.emplace(1, malformed.votes[0]);
    reject([&] { b.commit(malformed, t); });
  }
  {
    Store a(base / "0", 0, {}), b(base / "1", 1, {}), c(base / "2", 2, network);
    expect(a.proposal && a.proposal->id() == proposed.id());
    expect(vote == b.vote_for(proposed, t));
    auto conflict = proposed;
    conflict.at++;
    conflict.votes[0] = a.device->signing.proof(conflict.message(fleet.id()));
    reject([&] { b.vote_for(conflict, t + 1); });
    expect(a.accept_vote(1, proposed.id(), vote, t));
    auto final = Block::parse(load(a.block_file(1)));
    b.commit(final, t);
    c.commit(final, t);
    expect(a.chain->tip == b.chain->tip && a.chain->tip == c.chain->tip);
    expect(b.available(b.primary) == COIN);
    auto pay = b.payment(address(fleet.id(), c.fallback), COIN / 2, ML,
                         b.unlock(pass));
    expect(b.admit(pay, true, 'r'));
  }
  {
    Store b(base / "1", 1, {});
    expect(b.pool.size() == 1 && b.routes.at(b.pool.front().id()) == 'r');
  }
  auto alternate = fleet;
  alternate.epoch++;
  auto changed = base / "other.bin";
  save(changed, alternate.encode());
  reject([&] { Store changed_network(base / "0", 0, changed); });
  string all;
  for (int i = 0; i < 256; ++i)
    all += char(i);
  auto wire = packet_radio::encode("BOT12-3", "UNIT01", all);
  auto packet = packet_radio::decode(wire, true);
  expect(packet.info == all && packet.from == "BOT12-3" &&
         packet.to == "UNIT01");
  reject([&] { packet_radio::encode("BOT12", "BOT12", all); });
  reject([&] { packet_radio::encode("BOT12", "BOT34-16", all); });
  reject([&] { packet_radio::encode("BOT12", "BOT34", all + "a"); });
  wire[1] = 1;
  reject([&] { packet_radio::decode(wire, true); });
}
} // namespace
int main() try {
  test();
  std::cout << checks << " fleet, quorum, restart and KISS checks passed\n";
  return 0;
} catch (const std::exception &e) {
  std::cerr << "Check " << checks + 1 << " failed. " << e.what() << "\n";
  return 1;
}
