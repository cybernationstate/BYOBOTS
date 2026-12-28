#pragma once
#include "openpgp.hpp"
#include "route.hpp"
#include <cmath>
#include <optional>
namespace singularity {
struct Contact {
  Identity pub;
  string alias;
};
struct Job {
  string id, to, wire, tag;
  vector<int> paths;
  unsigned path = 0, index = 0;
  bool receipt = false;
  Stamp next{};
  int route() const { return paths.at(path); }
};
inline void validate(const Json &m) {
  string type = m.at("kind");
  auto &v = m.at("body").get_ref<const string &>();
  check(!v.empty(), "empty message");
  if (type == "voice" || type == "file" || type == "video" || type == "sstv" ||
      type == "image") {
    auto b = unbase64(v);
    check(b.size() <= 131072, "128 KiB transfer limit");
    if (type == "voice")
      check(b.size() <= 64000, "8 second limit");
    if (type == "sstv")
      check(b.size() == 320 * 256, "invalid scan");
    if (type == "image")
      check(b.size() == 160 * 120, "invalid picture");
    if (type == "video")
      check(b.size() >= 3072 && b.size() % 3072 == 0 && b.size() <= 32 * 3072,
            "invalid clip");
  } else if (type == "location") {
    check(v.size() <= 128);
    auto data = Json::parse(v);
    double lat = data.at("lat"), lon = data.at("lon");
    check(std::abs(lat) <= 90 && std::abs(lon) <= 180, "invalid position");
  } else {
    static const std::set<string> text = {
        "chat",   "mail", "bulletin", "form",      "weather",
        "report", "log",  "qsl",      "telemetry", "receipt"};
    check(text.contains(type) && v.size() <= 4096,
          "unsupported type or more than 4096 bytes");
  }
}
inline string locator(double lat, double lon) {
  check(std::abs(lat) <= 90 && std::abs(lon) <= 180);
  lon = std::min(359.999999, lon + 180);
  lat = std::min(179.999999, lat + 90);
  return {char('A' + int(lon / 20)),      char('A' + int(lat / 10)),
          char('0' + int(lon / 2) % 10),  char('0' + int(lat) % 10),
          char('a' + int(lon * 12) % 24), char('a' + int(lat * 24) % 24)};
}
// One identity per installation, separate from the wallet. No callbacks into
// robot motion, MCP, shell commands or financial functions.
class Station {
  fs::path dir;
  File lock;
  Transport links;
  std::optional<Identity> me;
  string public_key;
  std::map<string, Contact> contacts;
  Json book = Json::object(), history = Json::array(), totals = Json::array();
  std::set<string> seen;
  std::deque<string> ids;
  std::deque<Job> jobs;
  Assemblies flight;
  std::mutex mutex;
  unsigned drops = 0;
  Stamp next_send{}, next_unlock{};
  std::jthread worker;
  void remember(const string &rid) {
    ids.push_back(rid);
    seen.insert(rid);
    if (ids.size() > 2048) {
      seen.erase(ids.front());
      ids.pop_front();
    }
  }
  void load_private(string raw) {
    Wipe w{raw};
    auto owner = Identity::restore(raw);
    auto cert = owner.cert();
    auto parsed = Identity::parse(cert);
    check(parsed.id() == owner.id() && parsed.box.fp() == owner.box.fp());
    check(open_message(owner, parsed, seal(owner, parsed, "test")) == "test",
          "key check failed");
    public_key = armor("PUBLIC KEY BLOCK", cert);
    me = std::move(owner);
  }
  void load_book() {
    if (fs::exists(dir / "contacts.json"))
      book = Json::parse(load(dir / "contacts.json", 6000000));
    for (auto &[id, entry] : book.items()) {
      auto peer =
          Identity::parse(decode("PUBLIC KEY BLOCK", entry.at("block")));
      check(id == peer.id());
      contacts[id] = {peer, entry.at("name")};
    }
    if (fs::exists(dir / "received.json")) {
      auto j = Json::parse(load(dir / "received.json", 18000000));
      for (auto &x : j.at("ids"))
        remember(x);
      history = j.at("letters");
    }
  }
  Json letter(string to, string type, string text) {
    return {{"kind", type},     {"body", text}, {"time", seconds()},
            {"from", me->id()}, {"to", to},     {"id", hex(random_bytes(16))}};
  }
  string frame(const string &to, const Json &m) {
    return unhex(me->id()) +
           seal(*me, contacts.at(to).pub, "BYOBOTS/S1\n" + m.dump());
  }
  Json read_letter(const string &wire, bool fresh = true) {
    check(me && wire.size() > 32 && wire.size() <= maxWire);
    auto who = hex(wire.substr(0, 32));
    check(contacts.contains(who), "unknown sender");
    auto plain = open_message(*me, contacts.at(who).pub, wire.substr(32));
    check(plain.starts_with("BYOBOTS/S1\n"));
    auto m = Json::parse(plain.substr(11));
    validate(m);
    string id = m.at("id");
    check(id.size() == 32 && unhex(id).size() == 16);
    check(m.at("to") == me->id() && m.at("from") == who, "wrong endpoint");
    auto stamp = m.at("time").get<u64>();
    check(!fresh || (stamp <= seconds() + 600 && stamp + 604800 >= seconds()),
          "stale message");
    return m;
  }
  void enqueue(const Json &m, const string &wire, vector<int> paths, bool ack) {
    check(jobs.size() < 40 && !paths.empty() && wire.size() <= maxWire,
          "station queue or packet limit");
    Job job{m.at("id"), m.at("to"), wire, hash(wire).substr(0, 12), paths, 0,
            0,          ack,        {}};
    if (ack)
      jobs.push_front(std::move(job));
    else
      jobs.push_back(std::move(job));
  }
  void status(const string &id, const string &state) {
    for (auto &s : totals)
      if (s["id"] == id)
        s["state"] = state;
  }
  void accept(const string &wire, int via) {
    auto m = read_letter(wire);
    string id = m.at("id"), from = m.at("from");
    if (m["kind"] == "receipt") {
      for (auto &s : totals)
        if (s.at("id") == m.at("body") && s.at("to") == from) {
          status(s.at("id"), "Delivered · " + string(label(via)));
          std::erase_if(jobs, [&](auto &j) {
            return j.id == m.at("body").get<string>() && j.to == from;
          });
        }
      return;
    }
    auto rid = from + id;
    if (!seen.contains(rid)) {
      auto letters = history;
      if (letters.size() >= 48)
        letters.erase(letters.begin());
      letters.push_back({{"id", id},
                         {"from", from},
                         {"via", label(via)},
                         {"data", base64(wire)}});
      auto pending = ids;
      pending.push_back(rid);
      if (pending.size() > 2048)
        pending.pop_front();
      save(dir / "received.json",
           Json{{"letters", letters}, {"ids", pending}}.dump());
      remember(rid);
      history = std::move(letters);
    }
    if (via >= 0 && links.may_send(via) && jobs.size() < 40) {
      auto ack = letter(from, "receipt", id);
      enqueue(ack, frame(from, ack), {via}, true);
    }
  }
  void poll(Stamp now) {
    for (int via = 0; via < 3; via++)
      try {
        for (int j = 0; j < 32; j++) {
          string s;
          if (!links.read(via, s))
            break;
          if (!me)
            continue;
          auto data = flight.feed(s, via, now);
          if (!data.empty())
            accept(data, via);
        }
      } catch (const std::exception &) {
        drops++;
        ERR_clear_error();
      }
    if (now < next_send)
      return;
    auto it = std::find_if(jobs.begin(), jobs.end(),
                           [&](auto &j) { return now >= j.next; });
    if (it == jobs.end())
      return;
    auto &j = *it;
    auto via = j.route();
    if (j.index < frames(j.wire.size()))
      try {
        links.write(via, fragment(j.wire, j.tag, j.index));
        if (j.index++ == 0 && !j.receipt)
          status(j.id, "Sending · " + string(label(via)));
        next_send = now + (via == Serial ? 458ms : via == KISS ? 80ms : 3ms);
        if (j.index >= frames(j.wire.size())) {
          if (j.receipt) {
            jobs.erase(it);
            return;
          }
          status(j.id, "Awaiting receipt · " + string(label(via)));
          j.next = now + (via == Serial ? 100s : via == KISS ? 55s : 8s);
        }
        return;
      } catch (const std::exception &) {
        drops++;
      }
    if (++j.path >= j.paths.size()) {
      if (!j.receipt)
        status(j.id, "Unconfirmed");
      jobs.erase(it);
    } else {
      j.index = 0;
      j.next = now + 50ms;
    }
  }
  void spin(std::stop_token stop) {
    no_pipe_signal();
    while (!stop.stop_requested()) {
      links.service(stop);
      {
        std::scoped_lock l(mutex);
        try {
          poll(Clock::now());
        } catch (...) {
          drops++;
        }
      }
      std::this_thread::sleep_for(3ms);
    }
  }
  Json snapshot() {
    Json list = Json::array(), mail = Json::array();
    if (me)
      for (auto &[id, c] : contacts)
        list.push_back({{"id", id},
                        {"name", c.alias},
                        {"sign", c.pub.signer.id},
                        {"kem", c.pub.box.id}});
    if (me)
      for (auto &msg : history)
        if (contacts.contains(msg.at("from").get<string>()))
          mail.push_back({{"id", msg.at("id")},
                          {"from", msg.at("from")},
                          {"via", msg.at("via")}});
    Json s = {{"network", "The Singularity"},
              {"created", fs::exists(dir / "station.skey")},
              {"unlocked", bool(me)},
              {"links", links.status()},
              {"drops", drops},
              {"pending", jobs.size()},
              {"sent", totals},
              {"inbox", mail},
              {"contacts", list}};
    if (me)
      s.update(
          {{"id", me->id()}, {"sign", me->signer.id}, {"kem", me->box.id}});
    return s;
  }
  Json activity() {
    Json events = Json::array(), sites = Json::array(),
         channels = Json::object();
    std::set<string> located;
    unsigned skipped = 0;
    for (auto it = history.rbegin(); it != history.rend(); ++it) {
      auto from = it->at("from").get<string>();
      if (!contacts.contains(from))
        continue;
      try {
        auto m = read_letter(unbase64(it->at("data")), false);
        check(m.at("from") == from && m.at("id") == it->at("id"));
        string path = it->at("via");
        Json event = {{"from", from},
                      {"time", m.at("time")},
                      {"kind", m.at("kind")},
                      {"via", path},
                      {"id", m.at("id")}};
        if (m.at("kind") == "location") {
          auto pos = Json::parse(m.at("body").get<string>());
          double lat = pos.at("lat"), lon = pos.at("lon");
          event["grid"] = locator(lat, lon);
          if (located.insert(from).second)
            sites.push_back({{"from", from},
                             {"grid", event.at("grid")},
                             {"time", m.at("time")},
                             {"x", (lon + 180.) / 360.},
                             {"y", (90. - lat) / 180.}});
        }
        channels[path] = channels.value(path, 0u) + 1;
        events.push_back(event);
      } catch (const std::exception &) {
        ++skipped;
        ERR_clear_error();
      }
    }
    return {{"log", events},
            {"sites", sites},
            {"links", channels},
            {"skipped", skipped}};
  }

public:
  Station(fs::path path, byobots::Radio &board, const Json &a)
      : dir(secure_dir(path)),
        lock(::open((dir / "station.lock").c_str(),
                    O_CREAT | O_RDWR | O_NOFOLLOW | O_CLOEXEC, 0600)),
        links(board, a) {
    check(!flock(lock.fd, LOCK_EX | LOCK_NB), "station already running");
    load_book();
    if (fs::exists(dir / "station.skey")) {
      auto data = load(dir / "station.skey");
      Wipe wipe{data};
      if (data.starts_with("SGK1"))
        load_private(std::move(data));
      else
        check(data.starts_with("BCV1"), "unexpected key file");
    }
    worker = std::jthread([this](std::stop_token stop) { spin(stop); });
  }
  Json handle(const Json &q) {
    std::scoped_lock l(mutex);
    string op = q.at("action");
    if (op == "status")
      return snapshot();
    auto path = dir / "station.skey";
    if (op == "generate" || op == "unlock") {
      auto pass = q.value("passphrase", "");
      Wipe wipe{pass};
      if (op == "generate") {
        check(!me && !fs::exists(path), "identity already exists");
        check(!fs::exists(dir / "contacts.json") &&
                  !fs::exists(dir / "received.json"),
              "restore the station identity first");
        auto owner =
            Identity::generate(q.value("sign", 30u), q.value("kem", 35u));
        auto s = owner.serialize();
        Wipe w{s};
        if (pass.empty())
          save(path, s);
        else
          save(path, vault(true, s, pass, "The Singularity/keys/v1"));
        load_private(std::move(s));
      } else {
        check(!me && Clock::now() >= next_unlock, "wait before retrying");
        next_unlock = Clock::now() + 2s;
        load_private(vault(false, load(path), pass, "The Singularity/keys/v1"));
      }
      return snapshot();
    }
    check(bool(me), "create or unlock this station first");
    if (op == "activity")
      return activity();
    if (op == "public")
      return {{"id", me->id()}, {"block", public_key}};
    if (op == "inspect" || op == "trust") {
      auto wire = decode("PUBLIC KEY BLOCK", q.at("block"));
      check(wire.size() <= 100000);
      auto peer = Identity::parse(wire);
      auto id = peer.id();
      check(id != me->id(), "this is your own key");
      if (op == "inspect")
        return {{"id", id}, {"sign", peer.signer.id}, {"kem", peer.box.id}};
      check(q.at("fingerprint") == id && q.value("verified", false),
            "compare the full fingerprint first");
      string alias = q.at("name");
      check(!alias.empty() && alias.size() <= 60 && contacts.size() < 32 &&
                !contacts.contains(id),
            "invalid name or duplicate contact");
      auto next = book;
      next[id] = {{"name", alias}, {"block", armor("PUBLIC KEY BLOCK", wire)}};
      save(dir / "contacts.json", next.dump());
      book = std::move(next);
      contacts[id] = {peer, alias};
      return snapshot();
    }
    if (op == "forget") {
      string id = q.at("to");
      check(contacts.contains(id));
      auto next = book;
      next.erase(id);
      save(dir / "contacts.json", next.dump());
      book = std::move(next);
      contacts.erase(id);
      std::erase_if(jobs, [&](auto &j) {
        if (j.to == id)
          status(j.id, "Cancelled");
        return j.to == id;
      });
      return snapshot();
    }
    if (op == "read") {
      for (auto &item : history)
        if (item["id"] == q.at("id") && item["from"] == q.at("from")) {
          auto m = read_letter(unbase64(item["data"]), false);
          check(m["from"] == item["from"] && m["id"] == item["id"]);
          m["via"] = item["via"];
          if (m["kind"] == "location") {
            auto pos = Json::parse(m["body"].get<string>());
            m["grid"] = locator(pos.at("lat"), pos.at("lon"));
          }
          return m;
        }
      throw std::runtime_error("no such letter");
    }
    if (op == "import") {
      string from = q.at("from");
      check(contacts.contains(from));
      accept(unhex(from) + decode("MESSAGE", q.at("block")), -1);
      return snapshot();
    }
    if (op == "cancel") {
      string id = q.at("id");
      check(std::erase_if(
                jobs, [&](auto &j) { return j.id == id && !j.receipt; }) > 0);
      status(id, "Stopped locally");
      return snapshot();
    }
    check(op == "send" || op == "export", "unknown action");
    string to = q.at("to");
    check(contacts.contains(to) && q.at("kind") != "receipt",
          "choose a trusted contact");
    auto m = letter(to, q.at("kind"), q.at("body"));
    validate(m);
    auto wire = frame(to, m);
    if (op == "export")
      return {{"block", armor("MESSAGE", wire.substr(32))}};
    check(q.value("confirm", false), "approval required");
    auto routes =
        links.order(q.value("route", "auto"), q.value("allowIP", false));
    check(!routes.empty(), "no authorized route available");
    check(jobs.size() < 16, "wait for pending jobs");
    enqueue(m, wire, routes, false);
    if (totals.size() >= 48)
      totals.erase(totals.begin());
    totals.push_back({{"id", m["id"]},
                      {"kind", m["kind"]},
                      {"to", to},
                      {"state", "Queued"},
                      {"bytes", wire.size()}});
    return {{"id", m.at("id")},
            {"first", label(routes.front())},
            {"bytes", wire.size()}};
  }
};
} // namespace singularity
