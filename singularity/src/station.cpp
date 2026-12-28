#include "station.hpp"
#include "station_api.hpp"
#include "station_page.hpp"
namespace singularity {
void defaults(Json &a) {
  if (!a.contains("modem") && fs::exists("/dev/byobots-rf03"))
    a["modem"] = "/dev/byobots-rf03";
  if (a.contains("modem") && a.contains("wallet-dir") &&
      a.contains("network") && a.value("allow-data-radio", "") == "yes" &&
      !a.contains("bot-radio"))
    a["bot-radio"] = "uart";
}
static fs::path state(byobots::Hub &hub, const Json &a) {
  fs::path dir;
  if (a.contains("station-dir"))
    dir = a.at("station-dir").get<string>();
  else if (a.contains("wallet-dir"))
    dir = fs::path(a.at("wallet-dir").get<string>()) / "station";
  else {
    auto home = getenv("HOME"), xdg = getenv("XDG_DATA_HOME");
    check(home || (xdg && *xdg), "provide --station-dir");
    auto base = xdg && *xdg ? fs::path(xdg) : fs::path(home) / ".local/share";
    auto product = hub.bot.type == 0   ? "Derby"
                   : hub.bot.type == 1 ? "FoxyBot"
                   : hub.bot.type == 2 ? "Riff-Deck"
                                       : "Custom";
    dir = base / "byobots" / "stations" / product;
  }
  check(dir.is_absolute(), "absolute station directory required");
  auto rel = fs::weakly_canonical(dir).lexically_relative(
      fs::canonical(hub.root).parent_path());
  check(!rel.empty() && *rel.begin() == "..", "keep keys outside project");
  fs::create_directories(dir.parent_path());
  return dir;
}
std::shared_ptr<void> attach(byobots::Hub &hub, const Json &a,
                             httplib::Server &srv, string &page,
                             const string &base, const string &token) {
  auto service = std::make_shared<Station>(state(hub, a), hub.radio, a);
  auto pos = page.rfind("</body>");
  check(pos != string::npos);
  page.insert(pos, station_page);
  srv.Post("/station", [service, token, base](const httplib::Request &r,
                                              httplib::Response &res) {
    auto pilot = r.get_header_value("X-Pilot");
    if (pilot.empty() || pilot.size() > 100 || r.body.size() > 400000 ||
        r.get_header_value("Origin") != base ||
        r.get_header_value("Content-Type") != "application/json" ||
        !equal(r.get_header_value("Authorization"), "Bearer " + token)) {
      res.status = 403;
      return;
    }
    try {
      auto q = Json::parse(r.body);
      check(q.is_object());
      res.set_content(service->handle(q).dump(), "application/json");
    } catch (const std::exception &e) {
      ERR_clear_error();
      res.status = 400;
      auto message = dynamic_cast<const std::runtime_error *>(&e)
                         ? e.what()
                         : "Invalid station request";
      res.set_content(Json{{"error", message}}.dump(
                          -1, ' ', false, Json::error_handler_t::replace),
                      "application/json");
    }
  });
  return service;
}
} // namespace singularity
