#pragma once
#include "field.hpp"
#include <atomic>
namespace byobots {
struct Hub {
  fs::path root;
  std::atomic<bool> shutdown_requested{false};
  // Public liveness only. The control API and ROS never handle wallet keys.
  std::atomic<bool> ledger_enabled{false}, ledger_ok{false};
  std::atomic<uint64_t> ledger_height{0};
  std::atomic<unsigned> ledger_pending{0};
  std::mutex lock;
  Bot bot;
  Prize prize;
  Radio radio;
  J deck;
  string owner, playing;
  double started = 0;
  long long seq = -1;
  explicit Hub(fs::path folder, int type) : root(folder) {
    bot.init(type);
    require(type >= 0 && type < 4);
    deck = read(root / "assets/deck.json").at(type);
  }
  void stop() {
    playing.clear();
    if (!owner.empty())
      prize.cancel();
    owner.clear();
    seq = -1;
    bot.arm(0);
  }
  void tick(double dt) {
    std::scoped_lock l(lock);
    if (!playing.empty() && bot.mode == Manual) {
      auto &d = deck.at(playing);
      auto &fr = d.at("frames");
      int j = int((bot.time - started) * d.at("fps").get<double>());
      if (j >= int(fr.size())) {
        playing.clear();
        bot.clear();
      } else
        for (int i = 0; i < bot.count; i++)
          bot.in[i] = fr.at(j).at(i).get<double>();
    }
    bot.tick(dt);
    prize.step(bot, dt, !playing.empty());
    if (!bot.mode)
      stop();
  }
  J snapshot() {
    auto j = state(bot);
    j["pattern"] = playing;
    return j;
  }
  J call(const J &j, const string &who) {
    string op = j.at("op");
    if (op == "radio")
      return radio.act(root, j, who);
    if (op == "infer")
      return evaluate(root, j);
    if (op == "cue") {
      auto q = j;
      q["model"] = "student";
      auto result = evaluate(root, q);
      auto label = result.at("cue").get<string>();
      if (!j.value("preview", false))
        return result;
      if (bot.type == 1 && label == "wave")
        label = "paw";
      if (bot.type == 1 && label == "sway")
        label = "bittle-vtF";
      if (!deck.contains(label)) {
        result["preview"] = "no mapped motion";
        return result;
      }
      J cmd = {{"op", "pattern"}, {"id", label}};
      if (j.contains("seq"))
        cmd["seq"] = j.at("seq");
      result["simulator"] = call(cmd, who);
      return result;
    }
    if (op == "catalog") {
      J a = J::array();
      for (auto &[id, v] : deck.items())
        a.push_back(
            {{"id", id},
             {"name", v.at("name")},
             {"source", v.at("source")},
             {"seconds", v.at("frames").size() / v.at("fps").get<double>()}});
      return a;
    }
    if (op == "skill")
      return skills(root, j);
    std::scoped_lock l(lock);
    if (op == "prize")
      return prize.act(bot, owner, who, j, !playing.empty());
    if (op == "state")
      return snapshot();
    if (op == "stop") {
      stop();
      return snapshot();
    }
    require(owner.empty() || owner == who, "another pilot");
    auto order = j.value("seq", seq + 1);
    require(order > seq, "stale packet");
    if (op == "manual") {
      playing.clear();
      owner = who;
      bot.arm(1);
    } else {
      require(owner == who && bot.mode != 0, "select manual first");
      if (op == "patrol") {
        playing.clear();
        require(bot.arm(2));
      } else if (op == "heartbeat") {
        if (bot.mode == 2)
          bot.beat();
        else if (!playing.empty())
          bot.age = 0;
        else
          require(bot.command(bot.in, bot.count));
      } else if (op == "path") {
        require(bot.mode == 1);
        J points =
            j.contains("track") ? j.at("track") : skills(root, j).at("track");
        require(points.is_array() && points.size() && points.size() <= 64);
        auto b = bot;
        b.ng = 0;
        for (auto &p : points) {
          auto a = vec(p, 3);
          require(b.waypoint(a[0], a[1], a[2]));
        }
        bot = b;
        playing.clear();
        bot.arm(2);
      } else {
        require(bot.mode == 1, "autopilot owns motion");
        if (op == "pattern") {
          string id = j.at("id");
          require(deck.contains(id), "unknown pattern");
          bot.clear();
          playing = id;
          started = bot.time;
          bot.age = 0;
        } else if (op == "frame") {
          auto a = vec(j.at("axes"), bot.count);
          playing.clear();
          require(bot.command(a.data(), a.size()));
        } else
          throw std::runtime_error("unknown operation");
      }
    }
    seq = order;
    return snapshot();
  }
};
inline J mcp(Hub &hub, const J &q, const string &pilot) {
  auto id = q.value("id", J(nullptr));
  J result;
  try {
    string method = q.at("method");
    if (method == "initialize") {
      string ver = q.at("params").value("protocolVersion", "2025-06-18");
      if (ver != "2024-11-05" && ver != "2025-03-26" && ver != "2025-11-25")
        ver = "2025-06-18";
      result = {{"protocolVersion", ver},
                {"serverInfo", {{"name", "byobots"}, {"version", "4.0.0"}}},
                {"capabilities", {{"tools", J::object()}}}};
    } else if (method == "ping")
      result = J::object();
    else if (method == "tools/list") {
      J a = J::array();
      for (string s :
           {"state", "catalog", "manual", "frame", "pattern", "patrol", "path",
            "heartbeat", "stop", "infer", "cue", "skill", "radio"}) {
        J schema = {{"type", "object"}, {"properties", J::object()}};
        if (s == "frame") {
          schema["properties"]["axes"] = {
              {"type", "array"},
              {"items", {{"type", "number"}, {"minimum", -1}, {"maximum", 1}}}};
          schema["required"] = {"axes"};
        }
        if (s == "pattern") {
          schema["properties"]["id"] = {{"type", "string"}};
          schema["required"] = {"id"};
        }
        if (s == "infer") {
          for (string k : {"model", "prompt", "caption"})
            schema["properties"][k] = {{"type", "string"}};
        }
        if (s == "cue")
          schema["properties"]["preview"] = {{"type", "boolean"}};
        if (s == "infer" || s == "cue")
          schema["properties"]["obs"] = {{"type", "array"},
                                         {"items", {{"type", "number"}}}};
        if (s == "path")
          schema["properties"]["track"] = {
              {"type", "array"},
              {"items", {{"type", "array"}, {"items", {{"type", "number"}}}}}};
        if (s == "radio") {
          schema["properties"]["action"] = {
              {"type", "string"}, {"enum", {"status", "lookup", "draft"}}};
          schema["properties"]["memory"] = {{"type", "integer"}};
          schema["properties"]["message"] = {{"type", "string"},
                                             {"maxLength", 64}};
        }
        if (s == "skill") {
          schema["properties"]["id"] = {{"type", "integer"}};
          schema["properties"]["data"] = {{"type", "object"}};
        }
        a.push_back({{"name", s},
                     {"description",
                      "BYOBOTS simulator / " + s +
                          ". Manual first. Send a fresh frame or heartbeat "
                          "every 100 ms. Stop releases control."},
                     {"inputSchema", schema}});
      }
      result["tools"] = a;
    } else if (method == "tools/call") {
      auto p = q.at("params");
      J j = p.value("arguments", J::object());
      j["op"] = p.at("name");
      string body;
      try {
        body = hub.call(j, pilot).dump();
      } catch (std::exception &e) {
        result["isError"] = true;
        body = e.what();
      }
      result["content"] = J::array({J{{"type", "text"}, {"text", body}}});
    } else if (method.starts_with("notifications/"))
      return nullptr;
    else
      throw std::runtime_error("unknown method");
    return {{"jsonrpc", "2.0"}, {"id", id}, {"result", result}};
  } catch (std::exception &e) {
    return {{"jsonrpc", "2.0"},
            {"id", id},
            {"error", {{"code", -32601}, {"message", e.what()}}}};
  }
}
int serve(Hub &, const J &);
J ask(const J &);
} // namespace byobots
