#include "receiver.hpp"
#ifdef BYOBOTS_BOTCHAIN
#include "packet.hpp"
#endif
#include <bit>
#include <queue>
namespace byobots {
V legs(const fs::path &root, const string &n, const J &p) {
  static const J cfg = read(root / "assets/kinematics.json");
  V q(12), x;
  auto v = [&](const char *k, int count = 12) { return vec(p.at(k), count); };
  const int order[] = {3, 4, 5, 0, 1, 2, 9, 10, 11, 6, 7, 8};
  if (n == "opencat") {
    const auto &d = cfg.at(n).at(p.at("skill").get<string>());
    int k = p.value("frame", 0), size = d.at(0);
    require(k >= 0 && k < size);
    int idx = (k + 1) * (size == 1 ? 16 : 8) - 4;
    double scale = d.at(3).get<double>() * pi / 180;
    for (int j = 0; j < 4; j++)
      for (int m = 0; m < 2; m++)
        q[3 * j + m + 1] =
            scale * d.at(idx + (j < 2 ? j : 5 - j) + 4 * m).get<double>();
  } else if (n == "doggo") {
    x = v("feet", 8);
    for (int j = 0; j < 4; j++) {
      double a = x[2 * j], b = x[2 * j + 1], r = std::hypot(a, b);
      require(r > .072 && r < .252 && b > 0);
      q[3 * j + 1] = atan2(a, b);
      q[3 * j + 2] = std::acos((.09 * .09 + r * r - .162 * .162) / (.18 * r));
    }
  } else if (n == "minipupper") {
    x = v("counts");
    auto z = v("zero"), k = v("rad_per_count");
    for (int i = 0; i < 12; i++) {
      require(std::abs(k[i]) > 1e-10);
      x[i] = (x[i] - z[i]) * k[i];
    }
  } else if (n == "spotmicro") {
    auto a = v("proportional");
    int i = 0;
    for (auto &d : cfg.at(n)) {
      double val = a.at(d[0].get<int>());
      require(std::abs(val) <= 1);
      q.at(i++) = (d[1].get<double>() + val * d[2].get<double>()) * pi / 180;
    }
  } else if (n == "mjbots") {
    auto a = v("id_radians");
    int i = 0;
    for (int j : cfg.at(n))
      q.at(i++) = a.at(std::abs(j) - 1) * (j > 0 ? 1 : -1);
  } else if (n == "go2") {
    require(p.at("motor_state").size() == 20);
    for (auto &r : p.at("motor_state"))
      x.push_back(r.at("q"));
  } else if (n == "cheetah")
    x = v("q");
  else if (n == "extreme_parkour") {
    if (p.contains("action"))
      x = v("action");
    else {
      q.clear();
      for (auto [k, len] : std::map<string, int>{
               {"proprio", 53}, {"scan", 132}, {"explicit", 9}, {"latent", 29}})
        require(v(k.c_str(), len).size() == unsigned(len));
      for (auto key : {"proprio", "scan", "explicit", "latent"})
        for (double d : p.at(key))
          q.push_back(d);
      for (auto &j : p.at("history"))
        for (double d : vec(j, 53))
          q.push_back(d);
      require(q.size() == 753);
    }
  } else if (n == "champ" || n == "spot" || n == "rex") {
    auto names = p.at("names").get<vector<string>>();
    auto a = v("positions", names.size());
    int i = 0;
    for (string k : cfg.at(n)) {
      require(std::count(names.begin(), names.end(), k) == 1);
      q.at(i++) =
          a.at(std::find(names.begin(), names.end(), k) - names.begin());
    }
  } else if (n == "unitree_mujoco") {
    auto a = v("qpos", 19);
    int i = 0;
    for (int j : cfg.at(n))
      q.at(i++) = a.at(7 + j);
  } else if (n == "open_quad") {
    double a = p.at("stance"), b = p.at("swing_time"), lag = p.at("lag"),
           t = p.at("t");
    require(a > 0 && b > 0);
    double r = std::fmod(t - lag * (a + b), a + b);
    if (r < 0)
      r += a + b;
    return r <= a ? V{0, r / a} : V{1, (r - a) / b};
  } else if (n == "spot_mini_mini") {
    double u = p.at("u"), s = p.at("half_stride"), z = p.at("height");
    require(u >= 0 && u <= 1 && s >= 0 && s <= .12 && z >= 0 && z <= .09);
    double a[] = {-1, -1.4, -1.5, -1.5, -1.5, 0, 0, 0, 1.5, 1.5, 1.4, 1},
           b[] = {0, 0, .9, .9, .9, .9, .9, 1.1, 1.1, 1.1, 0, 0};
    for (int k = 11; k > 0; k--)
      for (int i = 0; i < k; i++) {
        a[i] += u * (a[i + 1] - a[i]);
        b[i] += u * (b[i + 1] - b[i]);
      }
    return {s * a[0], z * b[0]};
  } else if (n == "walk_these_ways" || n == "rl_sar") {
    auto &c = cfg.at("rl_sar");
    bool him = n == "rl_sar";
    auto hist = v("history", him ? 270 : 2100);
    if (him)
      for (double &r : hist)
        r = clip(r, -100, 100);
    auto a =
        vec(evaluate(root, {{"model", him ? "himloco" : "go1"}, {"obs", hist}})
                .at("value"),
            12);
    for (int i = 0; i < 12; i++)
      q[i] = c.at("default_dof_pos")[i].get<double>() +
             c.at("action_scale")[i].get<double>() *
                 (him ? clip(a[i], -100, 100) : a[i]);
  } else
    throw std::runtime_error("unknown gait");
  if (!x.empty() && n != "doggo")
    for (int i = 0; i < 12; i++)
      q[i] = x.at(order[i]);
  return q;
}
using Bytes = vector<unsigned char>;
Bytes bytes(string s) {
  require(s.size() % 2 == 0 && s.size() < 65536);
  Bytes r;
  auto digit = [](char c) -> int {
    if (c >= '0' && c <= '9')
      return c - '0';
    if (c >= 'a' && c <= 'f')
      return c - 'a' + 10;
    if (c >= 'A' && c <= 'F')
      return c - 'A' + 10;
    throw std::runtime_error("hex");
  };
  for (unsigned i = 0; i < s.size(); i += 2)
    r.push_back(digit(s[i]) * 16 + digit(s[i + 1]));
  return r;
}
template <class T> T le(const Bytes &d, int k) {
  std::array<unsigned char, sizeof(T)> a;
  for (unsigned j = 0; j < a.size(); j++)
    a[j] = d.at(k + j);
  return std::bit_cast<T>(a);
}
V xyz(const J &r) { return {r.at("x"), r.at("y"), r.at("z")}; }
J spline(const J &p) {
  int k = p.at("order");
  auto u = vec(p.at("knots"));
  vector<V> a;
  for (auto &t : p.at("pos_pts"))
    a.push_back(xyz(t));
  int n = int(a.size());
  require(k > 0 && k <= 8 && n > k && u.size() == unsigned(n + k + 1) &&
          std::is_sorted(u.begin(), u.end()) && u[k] < u[n]);
  J result = J::array();
  for (int m = 0; m <= 50; m++) {
    double t = u[k] + (u[n] - u[k]) * m / 50;
    int i = k;
    while (i < n - 1 && u[i + 1] <= t)
      i++;
    vector<V> d(a.begin() + i - k, a.begin() + i + 1);
    for (int r = 1; r <= k; r++)
      for (int j = k; j >= r; j--) {
        auto b = j + i - k;
        double width = u[b + k + 1 - r] - u[b];
        require(width > 0);
        double f = (t - u[b]) / width;
        for (int axis = 0; axis < 3; axis++)
          d[j][axis] += (1 - f) * (d[j - 1][axis] - d[j][axis]);
      }
    result.push_back(d[k]);
  }
  return result;
}
// Four-neighbour A* for small local occupancy grids. Retain turns only.
J plan(const J &q) {
  auto g = q.at("grid").get<vector<string>>();
  require(g.size() && g.size() <= 128 && g[0].size() && g[0].size() <= 128);
  int h = g.size(), w = g[0].size();
  for (auto &r : g)
    require(int(r.size()) == w);
  auto index = [&](int x, int y) {
    return x >= 0 && x < w && y >= 0 && y < h && g[y][x] != '#' ? y * w + x
                                                                : -1;
  };
  auto point = [&](const char *k) {
    auto &v = q.at(k);
    return index(v.at(0), v.at(1));
  };
  int s = point("start"), end = point("end");
  require(s >= 0 && end >= 0);
  vector<int> parent(w * h, -1), cost(w * h, 100000);
  using Node = std::pair<int, int>;
  std::priority_queue<Node, vector<Node>, std::greater<Node>> open;
  cost[s] = 0;
  open.push({0, s});
  while (!open.empty()) {
    auto [score, j] = open.top();
    open.pop();
    if (j == end)
      break;
    for (int b : {index(j % w + 1, j / w), index(j % w - 1, j / w),
                  index(j % w, j / w + 1), index(j % w, j / w - 1)}) {
      if (b < 0 || cost[b] <= cost[j] + 1)
        continue;
      cost[b] = cost[j] + 1;
      parent[b] = j;
      open.push(
          {cost[b] + std::abs(b % w - end % w) + std::abs(b / w - end / w), b});
    }
  }
  require(cost[end] < 100000, "no route");
  vector<V> track;
  int last = 0;
  for (int j = end; j != s; j = parent[j]) {
    if (j - parent[j] != last)
      track.push_back({double(j % w - s % w), double(j / w - s / w), 1.5});
    last = j - parent[j];
  }
  track.push_back({0, 0, 1.5});
  std::reverse(track.begin(), track.end());
  return {{"track", track}, {"steps", cost[end]}};
}
J flight(int id, const J &p) {
  J o = J::object(), a = J::array();
  auto &track = o["track"];
  track = J::array();
  auto val = [&](const char *k) { return p.at(k).get<double>(); };
  if (id == 0)
    return {{"type", "FeatureCollection"},
            {"features",
             J::array({J{{"type", "Feature"},
                         {"geometry",
                          {{"type", "LineString"},
                           {"coordinates", p.at("lon_lat_alt")}}},
                         {"properties", {{"name", "Riff simulation"}}}}})}};
  if (id == 1 || id == 2) {
    auto b = bytes(p.at("hex"));
    require(b.size() >= 12 && b[0] == 253 && b[2] == 0 && b[7] == 33 && !b[8] &&
            !b[9] && b.size() == unsigned(12 + b[1]) && b[1] >= 20);
    unsigned short crc = 65535;
    for (size_t i = 1; i <= b.size() - 2; i++) {
      unsigned char t = (i == b.size() - 2 ? 104 : b[i]) ^ (crc & 255);
      t ^= t << 4;
      crc = (crc >> 8) ^ (t << 8) ^ (t << 3) ^ (t >> 4);
    }
    require(crc == le<uint16_t>(b, b.size() - 2), "MAVLink CRC");
    return {{"system", b[5]},
            {"wgs84_lon_lat_relative_m",
             {le<int32_t>(b, 18) / 1e7, le<int32_t>(b, 14) / 1e7,
              le<int32_t>(b, 26) / 1e3}}};
  }
  if (id == 3 || id == 4) {
    auto b = bytes(p.at("hex"));
    require(b.size() == 12 && b[0] == 36 && b[1] == 77 && b[2] == 62 &&
            b[3] == 6 && b[4] == 105 + id);
    int c = 0;
    for (int i = 3; i < 12; i++)
      c ^= b[i];
    require(!c, "MSP CRC");
    if (id == 3)
      return {{"rpy_deg",
               {le<int16_t>(b, 5) * .1, le<int16_t>(b, 7) * .1,
                le<int16_t>(b, 9)}}};
    return {{"m", le<int32_t>(b, 5) * .01}, {"climb", le<int16_t>(b, 9) * .01}};
  }
  if (id == 5) {
    auto b = bytes(p.at("rpyt_payload"));
    require(b.size() == 14);
    return {{"roll", le<float>(b, 0)},
            {"pitch", le<float>(b, 4)},
            {"yaw", le<float>(b, 8)},
            {"raw_thrust", le<uint16_t>(b, 12)}};
  }
  if (id == 6) {
    auto b = bytes(p.at("generic_payload"));
    require(b.size() == 17 && b[0] == 1);
    return {{"world_mps", {le<float>(b, 1), le<float>(b, 5), le<float>(b, 9)}},
            {"yaw_input_dps", le<float>(b, 13)}};
  }
  if (id == 7) {
    auto b = bytes(p.at("hex"));
    require(b.size() == 26 && b[1] == 24 && b[2] == 22);
    unsigned char crc = 0;
    for (int i = 2; i < 25; i++) {
      crc ^= b[i];
      for (int j = 0; j < 8; j++)
        crc = (crc << 1) ^ ((crc & 128) ? 213 : 0);
    }
    require(crc == b[25], "CRSF CRC");
    for (int i = 0; i < 16; i++) {
      int v = 0;
      for (int j = 0; j < 11; j++) {
        int k = i * 11 + j;
        v |= ((b[3 + k / 8] >> (k % 8)) & 1) << j;
      }
      a.push_back(v);
    }
    return {{"channels", a}};
  }
  if (id == 8) {
    auto v = vec(p.at("usb_axes"));
    for (int j : p.value("map", vector<int>{0, 1, 2, 3})) {
      double x = v.at(j);
      require(std::abs(x) <= 1);
      a.push_back(std::abs(x) < .05 ? 0. : x);
    }
    return {{"sticks", a}};
  }
  if (id == 9) {
    auto b = bytes(p.at("rtp_hex"));
    require(b.size() >= 12 && b[0] >> 6 == 2);
    return {{"sequence", 256 * b[2] + b[3]},
            {"marker", bool(b[1] & 128)},
            {"payload_type", b[1] & 127},
            {"udp", 5600}};
  }
  if (id == 10) {
    require(p.at("fileType") == "Plan");
    for (auto &item : p.at("mission").at("items"))
      if (item.at("command") == 16) {
        auto v = item.at("params");
        require(v.size() == 7);
        for (int l = 4; l <= 6; l++)
          require(v.at(l).is_number());
        a.push_back({v[5], v[4], v[6]});
      }
    return {{"wgs84_waypoints", a}};
  }
  if (id == 11)
    return {{"wgs84_lon_lat_relative_m",
             {val("longitude_deg"), val("latitude_deg"),
              val("relative_altitude_m")}}};
  if (id == 12) {
    auto v = vec(p.at("state"), 20);
    return {{"xyz", V(v.begin(), v.begin() + 3)},
            {"xyzw", V(v.begin() + 3, v.begin() + 7)},
            {"velocity", V(v.begin() + 10, v.begin() + 13)},
            {"rpm", V(v.begin() + 16, v.end())}};
  }
  if (id == 13) {
    auto &v = p.at("kinematics_estimated").at("position");
    return {
        {"xyz", {v.at("y_val"), v.at("x_val"), -v.at("z_val").get<double>()}}};
  }
  if (id == 14 || id == 15) {
    track = spline(p);
    o["traj_id"] = p.at("traj_id");
    if (id == 15)
      o["agent"] = p.at("drone_id");
    return o;
  }
  if (id == 16 || id == 27 || id == 33) {
    auto &v = p.at("pose");
    J out = {{"frame", p.at("header").at("frame_id")},
             {"xyz", xyz((id == 16 ? v : v.at("pose")).at("position"))}};
    if (id == 33)
      out["speed_mps"] = p.at("twist").at("twist").at("linear").at("x");
    return out;
  }
  if (id == 17) {
    int i = 0;
    for (auto &r : p.at("records"))
      a.push_back({{"source", r.at("source")},
                   {"idx", i++},
                   {"payload", r.at("sample").dump()}});
    return {{"cypher",
             "UNWIND $rows AS r MERGE (s:Source {name:r.source}) CREATE "
             "(s)-[:OBSERVED]->(:Sample {idx:r.idx, payload:r.payload})"},
            {"parameters", {{"rows", a}}}};
  }
  if (id == 18) {
    auto &v = p.at("carState");
    return {{"speed_mps", v.at("vEgo")},
            {"steering_deg", v.at("steeringAngleDeg")}};
  }
  if (id == 19) {
    auto b = bytes(p.at("hex"));
    require(p.at("id") == 291 && b.size() == 8);
    return {{"LEFT", le<uint16_t>(b, 0) * .01},
            {"RIGHT", le<uint16_t>(b, 2) * .01}};
  }
  if (id == 20) {
    for (auto &v : p.at("points")) {
      track.push_back(xyz(v.at("pose").at("position")));
      a.push_back(v.at("longitudinal_velocity_mps"));
    }
    o["speeds"] = a;
  } else if (id == 21) {
    for (auto &v : p.at("perception_obstacle"))
      a.push_back({{"id", v.at("id")},
                   {"xyz", xyz(v.at("position"))},
                   {"length", v.at("length")},
                   {"width", v.at("width")}});
    return {{"obstacles", a}};
  } else if (id == 22) {
    auto v = xyz(p.at("location"));
    v[1] *= -1;
    return {{"xyz", v},
            {"yaw", -p.at("rotation").at("yaw").get<double>() * pi / 180}};
  } else if (id == 23) {
    int j = 0;
    for (bool ok : p.at("valid")) {
      if (ok)
        track.push_back({p.at("x").at(j), p.at("y").at(j), p.at("z").at(j)});
      j++;
    }
  } else if (id == 24)
    track = p.at("pred_xyz").at(0).at(0).at(0);
  else if (id == 25) {
    for (auto &v : p.at("planning").at("result_planning").at("sdc_traj").at(0))
      track.push_back({v.at(0), v.at(1), 0});
  } else if (id == 26) {
    int j = 0;
    for (double c : p.at("conf")) {
      auto b = vec(p.at("boxes").at(j), 4);
      if (c >= .5 && b[2] > b[0] && b[3] > b[1])
        a.push_back(
            {{"confidence", c}, {"label", p.at("cls").at(j)}, {"xyxy", b}});
      j++;
    }
    return {{"detections", a}};
  } else if (id == 28) {
    for (int i = int(p.at("rx").size()) - 1; i >= 0; i--)
      track.push_back({p.at("rx").at(i), p.at("ry").at(i), 0});
  } else if (id == 29) {
    for (auto &v : p.at("poses"))
      track.push_back(xyz(v.at("pose").at("position")));
  } else if (id == 30)
    return {{"steer", val("user/angle")},
            {"taxi", val("user/throttle")},
            {"mode", p.at("user/mode")}};
  else if (id == 31) {
    int j = p.at("ego_idx");
    return {{"xyz", {p.at("poses_x").at(j), p.at("poses_y").at(j), 0}},
            {"yaw", p.at("poses_theta").at(j)},
            {"contact", p.at("collisions").at(j) != 0}};
  } else if (id == 32) {
    double r = val("radius"), t = val("track") / 2, w = val("wheelbase") / 2;
    require(t > 0 && w > 0 && std::abs(r) > t);
    for (double x : {w, 0., -w})
      for (double y : {t, -t})
        a.push_back(
            {{"steer_rad", std::atan(x / (r - y))},
             {"mps", val("speed") * std::hypot(x, r - y) / std::abs(r)}});
    return {{"wheels", a}};
  } else
    throw std::runtime_error("unknown flight record");
  require(track.size() > 0);
  for (auto &point : track)
    vec(point, 3);
  return o;
}
J skills(const fs::path &root, const J &req) {
  if (req.contains("receiver"))
    return receive(req.at("receiver"));
  if (req.contains("leg"))
    return legs(root, req.at("leg"), req.at("data"));
  if (req.contains("grid"))
    return plan(req);
  if (req.contains("kiss")) {
    auto wire = bytes(req.at("kiss"));
#ifdef BYOBOTS_BOTCHAIN
    auto packet = packet_radio::decode(string(wire.begin(), wire.end()));
    return {{"from",packet.from},{"to",packet.to},{"info",packet.info},{"transmit",false}};
#else
    require(wire.size() > 3 && wire.front() == 192 && wire.back() == 192 &&
            (wire[1] & 15) == 0);
    Bytes d;
    for (size_t i = 2; i + 1 < wire.size(); i++) {
      auto b = wire[i];
      if (b == 219) {
        auto c = wire.at(++i);
        require(c == 220 || c == 221);
        b = c == 220 ? 192 : 219;
      }
      d.push_back(b);
    }
    auto call = [&](int j) {
      string s;
      for (int i = 0; i < 6; i++) {
        auto c = d.at(j + i) >> 1;
        if (c != 32)
          s += char(c);
      }
      int ss = (d.at(j + 6) >> 1) & 15;
      return s + (ss ? "-" + std::to_string(ss) : "");
    };
    int i = 14;
    while (!(d.at(i - 1) & 1))
      i += 7;
    require(d.at(i) == 3 && d.at(i + 1) == 240);
    return {{"from", call(7)},
            {"to", call(0)},
            {"info", string(d.begin() + i + 2, d.end())},
            {"transmit", false}};
#endif
  }
  return flight(req.at("id"), req.at("data"));
}
bool same(const J &x, const J &y) {
  if (x.is_number() && y.is_number())
    return std::abs(x.get<double>() - y.get<double>()) < .0002;
  if (x.is_object() && y.is_object()) {
    for (auto &[k, v] : x.items())
      if (!y.contains(k) || !same(v, y.at(k)))
        return false;
    return x.size() == y.size();
  }
  if (x.is_array() && y.is_array()) {
    if (x.size() != y.size())
      return false;
    int i = 0;
    for (auto &a : x)
      if (!same(a, y.at(i++)))
        return false;
    return true;
  }
  return x == y;
}
J replay(const fs::path &root) {
  J report;
  for (string n : {"flight", "legs"})
    for (auto &f : read(root / "assets" / (n + ".json"))) {
      string key =
          f.contains("leg") ? f.at("leg").get<string>() : f.at("id").dump();
      try {
        J got = skills(root, f), want = f.at("expected");
        if (n == "flight" && key == "17")
          want["parameters"]["rows"][0]["payload"] =
              J::parse(want["parameters"]["rows"][0]["payload"].get<string>())
                  .dump();
        if (!same(want, got))
          throw std::runtime_error("mismatch " + got.dump().substr(0, 200));
        report[n][key] = true;
      } catch (const std::exception &e) {
        report[n][key] = e.what();
      }
    }
  return report;
}
} // namespace byobots
