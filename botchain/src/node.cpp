#include "board.hpp"
#include <csignal>
#include <iostream>

namespace bc = botchain;
namespace {
volatile std::sig_atomic_t quitting = 0;
void signal_stop(int) { quitting = 1; }
int profile(const std::string &name) {
  if (name == "Derby")
    return 0;
  if (name == "FoxyBot")
    return 1;
  if (name == "Riff-Deck")
    return 2;
  throw std::runtime_error("expected Derby, FoxyBot or Riff-Deck");
}
void read_pass(std::string &pw) {
  bool tty = isatty(0);
  termios t{};
  if (tty) {
    bc::check(tcgetattr(0, &t) == 0);
    auto copy = t;
    copy.c_lflag &= ~ECHO;
    bc::check(tcsetattr(0, TCSAFLUSH, &copy) == 0);
    std::cerr << "New wallet passphrase (12–256 bytes) ";
  }
  bool ok = bool(std::getline(std::cin, pw));
  if (tty) {
    tcsetattr(0, TCSAFLUSH, &t);
    std::cerr << "\n";
  }
  bc::check(ok, "passphrase required on stdin");
}
} // namespace
int main(int argc, char **argv) try {
  using namespace bc;
  umask(0077);
  string cmd = argc > 1 ? argv[1] : "";
  if (cmd == "enroll" && argc == 4) {
    Store db(argv[3], profile(argv[2]), {});
    string password;
    Wipe clean{password};
    read_pass(password);
    db.enroll(password, true);
    std::cout << hex(hash(db.card.encode())) << "  robot.card\n";
    return 0;
  }
  if (cmd == "genesis" && argc >= 4) {
    check(!fs::exists(argv[2]), "choose a new genesis path");
    Network g{seconds(), {}};
    for (int i = 3; i < argc; i++) {
      auto c = Card::parse(load(argv[i], 6600));
      decode_cert(c.transport);
      g.members.push_back(c);
    }
    auto network = Network::parse(g.encode());
    save(argv[2], network.encode());
    std::cout << "BotChain " << hex(network.id()) << "  quorum "
              << network.quorum() << "/" << network.members.size() << "\n";
    return 0;
  }
  if ((cmd == "verify" || cmd == "balances") && argc == 4) {
    auto g = Network::parse(load(argv[2], 128000));
    Chain chain(g);
    fs::path dir = argv[3];
    size_t n = 0;
    for (auto &x : fs::directory_iterator(dir)) {
      auto name = x.path().filename().string();
      if (name.starts_with("block-") && name.ends_with(".bin"))
        ++n;
    }
    u64 count = 0, total = 0;
    for (size_t i = 1; i <= n; ++i) {
      auto b = Block::parse(
          load(dir / ("block-" + std::to_string(i) + ".bin"), WEIGHT));
      chain.connect(b, seconds());
      count += b.txs.size();
    }
    for (auto &[_, o] : chain.coins)
      total += o.value;
    check(total + count * FEE == SUPPLY, "supply mismatch");
    if (cmd == "balances") {
      Json balances = Json::array();
      for (const auto &card : g.members) {
        u64 primary = 0, reserve = 0;
        for (const auto &[_, coin] : chain.coins) {
          if (coin.commitment == card.primary)
            primary += coin.value;
          if (coin.commitment == card.reserve)
            reserve += coin.value;
        }
        balances.push_back(Json{{"robot", card.robot},
                                {"primary", address(g.id(), card.primary)},
                                {"reserve", address(g.id(), card.reserve)},
                                {"primaryConfirmed", format(primary)},
                                {"reserveConfirmed", format(reserve)}});
      }
      std::cout << balances.dump() << "\n";
      return 0;
    }
    std::cout << Json{{"chain", hex(g.id())},     {"height", n},
                      {"tip", hex(chain.tip)},    {"transactions", count},
                      {"BotCoin", format(total)}, {"quorum", g.quorum()}}
                     .dump()
              << "\n";
    return 0;
  }
  if (cmd == "run" && argc >= 4 && argc % 2 == 0) {
    Json args = Json::object();
    for (int i = 4; i < argc; i += 2) {
      string key = argv[i];
      check(key.starts_with("--"));
      args[key.substr(2)] = argv[i + 1];
    }
    Store db(argv[3], profile(argv[2]), args.value("network", ""));
    check(bool(db.chain), "enroll the robot and provide its network");
    byobots::Radio radio;
    if(!args.contains("modem") && fs::exists("/dev/byobots-rf03"))args["modem"]="/dev/byobots-rf03";
    if(!args.contains("bot-radio") && args.contains("modem") && args.value("allow-data-radio","")=="yes")args["bot-radio"]="uart";
    radio.init(args);
    std::mutex guard;
    Peer peer(db, guard);
    peer.start(args, onboard(radio, args));
    std::signal(SIGINT, signal_stop);
    std::signal(SIGTERM, signal_stop);
    std::cout << "BotChain validator ready" << std::endl;
    while (!quitting)
      std::this_thread::sleep_for(100ms);
    return 0;
  }
  std::cerr << "botchaind enroll MODEL ABSOLUTE_STATE_DIR\n"
            << "botchaind genesis NEW_NETWORK_FILE CARD [CARD ...]\n"
            << "botchaind run MODEL ABSOLUTE_STATE_DIR [--network FILE] [peer "
               "options]\n"
            << "botchaind verify NETWORK_FILE BLOCK_DIR\n"
            << "botchaind balances NETWORK_FILE BLOCK_DIR\n";
  return cmd == "--help" ? 0 : 2;
} catch (const std::exception &e) {
  std::cerr << "BotChain error. " << e.what() << "\n";
  return 1;
}
