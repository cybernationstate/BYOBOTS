#pragma once
#include "board.hpp"
#include "runtime.hpp"
#include "service.hpp"

namespace botchain {
// A separate route keeps spending and enrollment out of ROS, control and MCP
// dispatch. The wallet lock never blocks the 10 ms motion clock.
class HostAttachment {
  std::unique_ptr<Service> wallet;
  std::jthread telemetry;

public:
  HostAttachment(byobots::Hub &hub, const Json &args, httplib::Server &server,
                 string &html, const string &base, const string &key) {
    if (!args.contains("wallet-dir"))
      return;
    check(hub.bot.type == byobots::read(hub.root / "product.json").at("profile"),
          "wallet profile mismatch");
    auto storage = fs::weakly_canonical(args.at("wallet-dir").get<string>());
    auto rel =
        storage.lexically_relative(fs::canonical(hub.root).parent_path());
    check(!rel.empty() && *rel.begin() == "..",
          "keep wallet state outside the checkout");
    wallet =
        std::make_unique<Service>(args, hub.bot.type, onboard(hub.radio, args));
    auto at = html.rfind("</body>");
    check(at != string::npos, "missing console body");
    html.insert(at, mobile);
    server.Post("/wallet", [this, base, key](const httplib::Request &req,
                                             httplib::Response &res) {
      if (req.body.size() > 4096 || req.get_header_value("Origin") != base ||
          !equal(req.get_header_value("Authorization"), "Bearer " + key) ||
          req.get_header_value("Content-Type") != "application/json") {
        res.status = 403;
        return;
      }
      try {
        auto body = Json::parse(req.body);
        auto reply = wallet->handle(req.get_header_value("X-Pilot"), body);
        res.set_content(reply.dump(), "application/json");
      } catch (const std::runtime_error &e) {
        res.status = 400;
        res.set_content(Json{{"error", e.what()}}.dump(), "application/json");
      } catch (...) {
        res.status = 400;
        res.set_content(R"({"error":"Invalid wallet request"})",
                        "application/json");
      }
    });
    telemetry = std::jthread([this, &hub](std::stop_token done) {
      hub.ledger_enabled = true;
      while (!done.stop_requested()) {
        hub.ledger_height = wallet->peer.height.load();
        hub.ledger_pending = wallet->peer.pending.load();
        hub.ledger_ok = wallet->peer.healthy.load();
        std::this_thread::sleep_for(std::chrono::milliseconds(200));
      }
      hub.ledger_enabled = false;
    });
  }
};
} // namespace botchain
