#include "runtime.hpp"
#include <atomic>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#endif
using namespace byobots;
fs::path base() {
#ifdef _WIN32
  wchar_t file[32768];
  auto len = GetModuleFileNameW(nullptr, file, 32768);
  require(len > 0 && len < 32768);
  auto p = fs::path(file).parent_path();
#elif defined(__linux__)
  auto p = fs::canonical("/proc/self/exe").parent_path();
#else
  auto p = fs::current_path();
#endif
  for (int k = 0; k < 4; k++, p = p.parent_path())
    if (fs::exists(p / "product.json"))
      return p;
  return fs::current_path();
}
J selftest(Hub &hub) {
  J report;
  for (int t = 0; t < 4; t++) {
    Bot b;
    b.init(t);
    require(!b.arm(2));
    b.arm(1);
    V x(b.count);
    x[0] = x[3] = .5;
    require(b.command(x.data(), b.count));
    for (int i = 0; i < 29; i++)
      b.tick(.01);
    require(b.y > 0);
    for (int i = 0; i < 14; i++)
      b.tick(.01);
    require(!b.mode);
    require(!b.command(x.data(), b.count));
    b.arm(1);
    require(b.arm(2) && !b.command(x.data(), b.count));
    for (int i = 0; i < 150; i++) {
      b.beat();
      b.tick(.01);
    }
    require(b.mode == 2);
    b.arm(1);
    x[0] = std::numeric_limits<double>::quiet_NaN();
    require(!b.command(x.data(), b.count) && !b.mode);
  }
  for (auto &[id, d] : hub.deck.items()) {
    hub.call({{"op", "manual"}}, "t");
    hub.call({{"op", "pattern"}, {"id", id}}, "t");
    int steps = 0;
    for (auto &row : d.at("frames")) {
      for (auto x : vec(row, hub.bot.count))
        require(std::abs(x) <= 1);
      steps++;
    }
    require(steps > 0);
    while (!hub.playing.empty()) {
      hub.call({{"op", "heartbeat"}}, "t");
      hub.tick(.04);
      require(--steps > -3000);
    }
  }
  hub.call({{"op", "patrol"}}, "t");
  bool refused = false;
  try {
    hub.call({{"op", "pattern"}, {"id", hub.deck.begin().key()}}, "t");
  } catch (...) {
    refused = true;
  }
  require(refused);
  hub.stop();
  auto path = skills(
      hub.root,
      {{"grid", {"...", "##.", "..."}}, {"start", {0, 0}}, {"end", {0, 2}}});
  require(path.at("steps") == 6);
  report["profiles"] = 4;
  report["patterns"] = hub.deck.size();
  report["arbitration"] = "passed";
  report["astar_steps"] = 6;
  return report;
}
int main(int argc, char **argv) try {
  J a = J::object();
  for (int i = 1; i < argc; i++) {
    string k = argv[i];
    require(k.starts_with("--"), "expected --option");
    k.erase(0, 2);
    if (i + 1 < argc && !string(argv[i + 1]).starts_with("--"))
      a[k] = argv[++i];
    else
      a[k] = true;
  }
  if (a.contains("help")) {
    std::cout << "BYOBOTS 4 | Build Your Own Bots\n  --self-test --replay --infer NAME [--input "
                 "file.json] --fit [--output new.f32] --job job.json --mcp "
                 "--ask TEXT --profile 0..3 --port PORT --bind IP --cert PEM "
                 "--key PEM --camera latest.jpg --modem TTY --rx-port PORT --no-open\n"
                 "Linux station: --station-dir PATH --modem TTY --allow-data-radio yes [--sg-kiss-port N --sg-from ID --sg-to ID] [--sg-listen IP:PORT --sg-peer IP:PORT]\n"
                 "Optional Linux test wallet: --wallet-dir /absolute/private/path [--network FILE] [--bot-radio uart|kiss]\n";
    return 0;
  }
  auto root =
      a.contains("root") ? fs::absolute(a.at("root").get<string>()) : base();
  int type = a.contains("profile")
                 ? std::stoi(a.at("profile").get<string>())
                 : read(root / "product.json").at("profile").get<int>();
  Hub hub(root, type);
  auto emit = [](J r) { std::cout << r.dump(2) << std::endl; };
  if (a.contains("self-test"))
    emit(selftest(hub));
  else if (a.contains("replay")) {
    auto r = replay(root);
    emit(r);
    for (auto &t : r)
      for (auto &x : t)
        if (x != true)
          return 4;
  } else if (a.contains("fit")) {
    auto r = fit(root, a.value("output", ""));
    emit(r);
    if (!r.at("result").at("eligible").get<bool>())
      return 5;
  } else if (a.contains("job"))
    emit(hub.call(read(a.at("job").get<string>()), "cli"));
  else if (a.contains("infer")) {
    auto j =
        a.contains("input") ? read(a.at("input").get<string>()) : J::object();
    j["model"] = a.at("infer");
    emit(evaluate(root, j));
  } else if (a.contains("ask"))
    emit(ask(a));
  else {
    std::atomic_bool running{true};
    std::thread timer([&]() {
      using namespace std::chrono;
      auto t = steady_clock::now();
      while (running) {
        std::this_thread::sleep_for(milliseconds(10));
        auto n = steady_clock::now();
        hub.tick(duration<double>(n - t).count());
        t = n;
      }
    });
    struct Join {
      std::atomic_bool &r;
      std::thread &t;
      ~Join() {
        r = false;
        t.join();
      }
    } join{running, timer};
    if (a.contains("mcp")) {
      string line;
      while (std::getline(std::cin, line)) {
        try {
          require(line.size() < 524288);
          auto r = mcp(hub, J::parse(line), "stdio");
          if (!r.is_null())
            std::cout << r.dump() << std::endl;
        } catch (...) {
          std::cout
              << R"({"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"parse error"}})"
              << std::endl;
        }
      }
    } else
      return serve(hub, a);
  }
  return 0;
} catch (const std::exception &e) {
  std::cerr << "BYOBOTS | " << e.what() << std::endl;
  return 2;
}
