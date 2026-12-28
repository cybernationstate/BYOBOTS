#include "runtime.hpp"
#include <httplib/httplib.h>
#ifdef BYOBOTS_BOTCHAIN
#include "host.hpp"
#include "station_api.hpp"
#endif
#ifdef _WIN32
#include <shellapi.h>
#endif
namespace byobots {
string token() {
#ifdef BYOBOTS_BOTCHAIN
  return botchain::hex(botchain::random_bytes(20));
#else
  std::random_device r;
  string t;
  for (int i = 0; i < 40; i++)
    t += "0123456789abcdef"[r() & 15];
  return t;
#endif
}
int serve(Hub &hub, J args) {
#ifdef BYOBOTS_BOTCHAIN
  singularity::defaults(args);
#endif
  hub.radio.init(args);
  string bind = args.value("bind", "127.0.0.1"), key = token();
  bool tls = args.contains("cert") && args.contains("key");
  int port = std::stoi(args.value("port", std::to_string(8830 + hub.bot.type)));
  require(port > 1024 && port <= 65535);
  require(tls || bind == "127.0.0.1", "LAN requires --cert and --key");
  std::unique_ptr<httplib::Server> srv;
#ifdef CPPHTTPLIB_OPENSSL_SUPPORT
  if (tls)
    srv = std::make_unique<httplib::SSLServer>(
        args.at("cert").get<string>().c_str(),
        args.at("key").get<string>().c_str());
#else
  require(!tls, "rebuild with OpenSSL support for LAN");
#endif
  if (!srv)
    srv = std::make_unique<httplib::Server>();
  auto &s = *srv;
  require(s.is_valid(), "TLS setup");
  s.new_task_queue = []() { return new httplib::ThreadPool(6); };
  s.set_payload_max_length(524288);
  s.set_read_timeout(3);
  s.set_write_timeout(3);
  auto page = raw(hub.root / "Console.html");
  string base =
      string(tls ? "https://" : "http://") + bind + ":" + std::to_string(port);
#ifdef BYOBOTS_BOTCHAIN
  if(tls && bind!="127.0.0.1"){
    auto *context=static_cast<httplib::SSLServer&>(s).ssl_context();
    require(SSL_CTX_set_min_proto_version(context,TLS1_3_VERSION)==1 &&
            SSL_CTX_set1_groups_list(context,"X25519MLKEM768")==1,
            "Hybrid TLS 1.3 required on this interface");
  }
  botchain::HostAttachment attachment(hub, args, s, page, base, key);
  auto station=singularity::attach(hub,args,s,page,base,key);
#else
  require(bind=="127.0.0.1" && !args.contains("wallet-dir") &&
          !args.contains("station-dir") && !args.contains("sg-kiss-port") &&
          !args.contains("sg-listen") && !args.contains("sg-peer") &&
          !args.contains("allow-data-radio"),
          "rebuild with BYOBOTS_BOTCHAIN and OpenSSL 3.5+");
#endif
  s.set_default_headers({{"Cache-Control", "no-store"},
                         {"X-Frame-Options", "DENY"},
                         {"Referrer-Policy", "no-referrer"},
                         {"X-Content-Type-Options", "nosniff"}});
  s.Get("/", [&](auto &, auto &res) {
    res.set_content(page, "text/html; charset=utf-8");
  });
  auto post = [&](const httplib::Request &req, httplib::Response &res) {
    auto origin = req.get_header_value("Origin");
    if ((!origin.empty() && origin != base) ||
        req.get_header_value("Authorization") != "Bearer " + key) {
      res.status = 403;
      return;
    }
    try {
      string id = req.get_header_value("X-Pilot");
      require(id.size() <= 100);
      if (req.path == "/camera") {
        require(args.contains("camera"), "no JPEG source");
        auto f = fs::path(args.at("camera").get<string>());
        require(fs::file_size(f) < 6000000 &&
                    fs::file_time_type::clock::now() - fs::last_write_time(f) <
                        std::chrono::seconds(2),
                "camera stale");
        string body = raw(f);
        require(body.starts_with("\xff\xd8") && body.ends_with("\xff\xd9"));
        res.set_content(body, "image/jpeg");
        return;
      }
      auto j = J::parse(req.body);
      J r;
      if (req.path == "/mcp") {
        r = mcp(hub, j, "mcp:" + id);
        if (r.is_null()) {
          res.status = 202;
          return;
        }
      } else {
        require(!id.empty() && j.contains("seq"));
        r = hub.call(j, "web:" + id);
      }
      res.set_content(r.dump(), "application/json");
    } catch (std::exception &e) {
      res.status = 400;
      res.set_content(J{{"error", e.what()}}.dump(), "application/json");
    }
  };
  s.Post("/control", post);
  s.Post("/mcp", post);
  s.Post("/camera", post);
  require(s.bind_to_port(bind, port), "cannot bind address and port");
  std::cout << "BYOBOTS | Build Your Own Bots | bench simulator\n"
            << base << "/#" << key << "\nPair key " << key << std::endl;
#ifdef _WIN32
  if (!args.contains("no-open") && bind == "127.0.0.1")
    ShellExecuteA(nullptr, "open", (base + "/#" + key).c_str(), nullptr,
                  nullptr, SW_SHOWNORMAL);
#endif
#ifdef BYOBOTS_BOTCHAIN
  // ROS catches termination signals. Close the paired console and peer sockets
  // when its executor finishes, even if no further HTTP requests arrive.
  std::jthread shutdown([&](std::stop_token done) {
    while (!done.stop_requested()) {
      if (hub.shutdown_requested && s.is_running()) {
        s.stop();
        return;
      }
      std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
  });
#endif
  return s.listen_after_bind() ? 0 : 1;
}
J ask(const J &a) {
  auto get = [](string k) {
    auto v = std::getenv(k.c_str());
    return string(v ? v : "");
  };
  // Read settings as a group. Never combine an old key with a new endpoint.
  const bool current = std::getenv("BYOBOTS_API_ORIGIN") ||
                       std::getenv("BYOBOTS_API_MODEL") || std::getenv("BYOBOTS_API_KEY");
  const string prefix = current ? "BYOBOTS_API_" : "SOTA_API_";
  string url = get(prefix + "ORIGIN"), model = get(prefix + "MODEL"),
         secret = get(prefix + "KEY");
  if (url.empty())
    url = "http://127.0.0.1:8080";
  if (model.empty())
    model = "local";
  require(url.starts_with("http://127.0.0.1:") || url.starts_with("https://"),
          "use https or loopback");
  require(url.find('/', 8) == string::npos && url.find('@') == string::npos &&
          url.find('?') == string::npos && url.find('#') == string::npos &&
          url.find_first_of("\r\n ") == string::npos);
  if (url.starts_with("http://")) {
    auto port = url.substr(17);
    require(!port.empty() &&
            port.find_first_not_of("0123456789") == string::npos);
  }
  httplib::Client c(url);
  c.set_connection_timeout(5);
  c.set_read_timeout(90);
  c.set_follow_location(false);
#ifdef CPPHTTPLIB_OPENSSL_SUPPORT
  c.enable_server_certificate_verification(true);
#endif
  if (!secret.empty())
    c.set_bearer_token_auth(secret);
  J body = {
      {"model", model},
      {"messages", J::array({J{{"role", "user"}, {"content", a.at("ask")}}})},
      {"max_tokens", 384}};
  auto reply = c.Post("/v1/chat/completions", body.dump(), "application/json");
  require(reply && reply->status == 200, "provider unavailable");
  return {
      {"advice",
       J::parse(reply->body).at("choices").at(0).at("message").at("content")},
      {"actuated", false}};
}
} // namespace byobots
