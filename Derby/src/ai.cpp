#include "ace.hpp"
#include "common.hpp"
#include <future>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#else
#include <dlfcn.h>
#endif
#define ORT_API_MANUAL_INIT
#include <ort/onnxruntime_cxx_api.h>
namespace byobots {
class Runtime {
  std::unique_ptr<Ort::Env> env;
  Ort::SessionOptions *opts = nullptr;

public:
  explicit Runtime(const fs::path &root) {
#ifdef _WIN32
    auto lib = LoadLibraryW((root / "bin/windows/onnxruntime.dll").c_str());
    auto get = lib ? GetProcAddress(lib, "OrtGetApiBase") : nullptr;
#else
    auto lib = dlopen((root / "bin/linux/libonnxruntime.so").c_str(),
                      RTLD_NOW | RTLD_LOCAL);
    auto get = lib ? dlsym(lib, "OrtGetApiBase") : nullptr;
#endif
    require(get != nullptr,
            "ONNX Runtime unavailable. Check bin and system runtime.");
    auto api =
        reinterpret_cast<const OrtApiBase *(ORT_API_CALL *)()>(get)()->GetApi(
            ORT_API_VERSION);
    require(api != nullptr, "ORT version");
    Ort::InitApi(api);
    env = std::make_unique<Ort::Env>(ORT_LOGGING_LEVEL_WARNING, "byobots");
    opts = new Ort::SessionOptions();
    opts->SetIntraOpNumThreads(1);
    opts->SetInterOpNumThreads(1);
  }
  ~Runtime() { delete opts; }
  V run(const fs::path &f, const J &req, bool demo) {
    Ort::Session s(*env, f.c_str(), *opts);
    auto info = s.GetInputTypeInfo(0);
    auto sh = info.GetTensorTypeAndShapeInfo().GetShape();
    int n = 1;
    for (auto &k : sh) {
      if (k < 0)
        k = 1;
      require(k > 0 && k < 100000 && n < 1000000 / k);
      n *= int(k);
    }
    vector<float> x(n);
    if (req.contains("obs")) {
      auto v = vec(req.at("obs"), n);
      for (int i = 0; i < n; i++) {
        require(std::abs(v[i]) < 1e5);
        x[i] = float(v[i]);
      }
    } else if (demo)
      x = floats(f.parent_path() / "demo.f32", 6400);
    else
      for (int i = 0; i < n; i++)
        x[i] = .025f * float(sin(.017 * i));
    if (demo)
      for (int k = 0; k < 4; k++) {
        double a = 0, b = 0;
        for (int i = 0; i < 1600; i++) {
          double q = x.at(k * 1600 + i);
          require(std::abs(q) < 20);
          a += q;
          b += q * q;
        }
        auto sd = sqrt(b / 1600 - (a / 1600) * (a / 1600));
        require(sd >= .01 && sd <= 5, "reject flat/clipped EEG");
      }
    auto mem = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault);
    auto input = Ort::Value::CreateTensor<float>(mem, x.data(), x.size(),
                                                 sh.data(), sh.size());
    Ort::AllocatorWithDefaultOptions a;
    auto ni = s.GetInputNameAllocated(0, a),
         no = s.GetOutputNameAllocated(0, a);
    const char *in[] = {ni.get()}, *out[] = {no.get()};
    auto y = s.Run(Ort::RunOptions{nullptr}, in, &input, 1, out, 1);
    auto p = y[0].GetTensorData<float>();
    V result(p, p + y[0].GetTensorTypeAndShapeInfo().GetElementCount());
    for (double v : result)
      require(std::isfinite(v), "bad prediction");
    return result;
  }
};
struct Head {
  string name;
  V center, mean;
  vector<V> back;
  int start, rank, off = 672;
  Head(const J &d, string key) : name(key) {
    auto &r = d.at("heads").at(key);
    center = vec(r.at("center"));
    mean = vec(r.at("mean"));
    back = r.at("back").get<vector<V>>();
    start = r.at("slice").at(0);
    rank = r.at("slice").at(1);
    require(rank > 0 && rank <= 4 && start >= 0 && start + rank <= 28 &&
            int(back.size()) == rank && int(center.size()) == rank);
    for (auto &t : back)
      require(t.size() == mean.size());
  }
  V predict(const double *h) const {
    V a = mean;
    for (int j = 0; j < rank; j++)
      for (unsigned i = 0; i < a.size(); i++)
        a[i] += (h[start + j] - center[j]) * back[j][i];
    return a;
  }
};
int cue(const V &y) {
  require(y.size() == 5);
  int top = int(std::max_element(y.begin(), y.end()) - y.begin());
  double e = 0, margin = 1;
  for (int i = 0; i < 5; i++) {
    e += std::pow(y[i] - (i == top), 2);
    if (i != top)
      margin = std::min(margin, y[top] - y[i]);
  }
  return e <= .16 && margin >= .55 ? top : 5;
}
#ifdef BYOBOTS_GGUF
J generate(const fs::path &, const J &);
#endif
J evaluate(const fs::path &root, const J &req) {
  if (req.value("model", "") == "ace")
    return ace_graph(req);
#ifdef BYOBOTS_GGUF
  if (req.value("model", "") == "qwen")
    return generate(root, req);
#endif
  static Runtime rt(root);
  auto base = root / "models", policy = base / "policy";
  string which = req.value("model", "student");
  if (which == "all") {
    J data = J::object();
    std::map<string, std::future<J>> pending;
    for (string n : {"g1_deploy", "g1_moves", "sonic_k1", "microduck", "go1",
                     "himloco", "codance", "student"})
      pending.emplace(
          n, std::async(std::launch::async, [&, n]() {
            auto x = req.value("inputs", J::object()).value(n, J::object());
            x["model"] = n;
            return evaluate(root, x);
          }));
    for (string n : {"qwen", "ace"}) {
      if (!req.contains("inputs") || !req.at("inputs").contains(n))
        continue;
      pending.emplace(n, std::async(std::launch::async, [&, n]() {
                        auto x = req.at("inputs").at(n);
                        x["model"] = n;
                        return evaluate(root, x);
                      }));
    }
    for (auto &[name, work] : pending)
      data[name] = work.get();
    return data;
  }
  if (which == "codance") {
    auto clip = read(root / "assets/clips.json").at("codance");
    return {{"value", clip.at(req.value("frame", 0u) % clip.size())},
            {"type", "reference motion"}};
  }
  if (which != "student") {
    require(which == "g1_deploy" || which == "g1_moves" ||
                which == "sonic_k1" || which == "microduck" || which == "go1" ||
                which == "himloco",
            "unknown model");
    auto p = (which == "go1" || which == "himloco") ? policy : base / "donors";
    return {{"value", rt.run(p / (which + ".onnx"), req, false)},
            {"fixture", !req.contains("obs")}};
  }
  auto h = rt.run(policy / "student.onnx", req, true);
  require(h.size() == 128);
  auto d = read(policy / "heads.json");
  J pred;
  for (string n : d.at("names"))
    pred[n] = Head(d, n).predict(h.data());
  const char *labels[] = {"story", "math", "wave", "sway", "bow", "stop"};
  return {{"predictions", pred},
          {"cue", labels[cue(vec(pred.at("intent")))]},
          {"donor_sessions", 0},
          {"synthetic_calibration", true},
          {"actuation", false}};
}
// Minimize ||K D - R||^2 + 5||B D||^2 + mu||D||^2 by factoring
// (A A^T + mu I) once. A stacks training and protected background keys.
J fit(const fs::path &root, const fs::path &destination) {
  const int N = 300, D = 544, R = 28;
  auto p = root / "models/policy";
  auto cfg = read(p / "heads.json");
  vector<Head> heads;
  int width = 672;
  for (string s : cfg.at("names")) {
    heads.emplace_back(cfg, s);
    heads.back().off = width;
    width += int(heads.back().mean.size());
  }
  auto a = floats(p / "pairs.f32", 520 * width),
       t = floats(p / "targets.f32", 250 * R);
  auto x = [&](int i) { return &a[i * width]; };
  V mat(N * D), L(N * N), delta(R * D), best(R * D);
  double reg = 0;
  for (int i = 0; i < N; i++)
    for (int j = 0; j < D; j++) {
      double v = x(i < 250 ? i : i + 160)[j] * (i < 250 ? 1 : sqrt(.1));
      mat[i * D + j] = v;
      if (i >= 250)
        reg += v * v;
    }
  reg = std::max(.0001, reg * .05 / D);
  auto dot = [](auto a, auto b, int n) {
    double s = 0;
    for (int i = 0; i < n; i++)
      s += a[i] * b[i];
    return s;
  };
  for (int i = 0; i < N; i++)
    for (int j = 0; j <= i; j++) {
      double v =
          dot(&mat[i * D], &mat[j * D], D) - dot(&L[i * N], &L[j * N], j);
      L[i * N + j] = i == j ? sqrt(v + reg) : v / L[j * N + j];
      require(std::isfinite(L[i * N + j]));
    }
  auto project = [&](int i, const V &w) {
    V h(x(i) + D, x(i) + D + 128);
    for (int j = 0; j < R; j++)
      h[j] += dot(x(i), &w[j * D], D);
    return h;
  };
  auto err = [&](const Head &h, int first, int last, const V &w) {
    double cost = 0, total = 0;
    for (int i = first; i < last; i++) {
      auto v = h.predict(project(i, w).data());
      for (unsigned j = 0; j < v.size(); j++) {
        double truth = x(i)[h.off + j];
        cost += std::pow(v[j] - truth, 2);
        total += std::pow(truth - h.mean[j], 2);
      }
    }
    return sqrt(cost / std::max(1e-12, total));
  };
  J report;
  int used = 0;
  bool pass = true;
  for (auto &h : heads) {
    require(h.start == used);
    used += h.rank;
    int stale = 0, round = 0;
    double score = err(h, 250, 310, delta);
    for (; round < 16 && stale < 3; round++) {
      for (int k = h.start; k < h.start + h.rank; k++) {
        V b(N);
        double *w = &delta[k * D];
        for (int i = 0; i < 250; i++)
          b[i] = .8 * (t[i * R + k] + h.center[k - h.start] - x(i)[D + k] -
                       dot(w, x(i), D));
        for (int i = 0; i < N; i++)
          b[i] = (b[i] - dot(&L[i * N], b.data(), i)) / L[i * N + i];
        for (int i = N - 1; i >= 0; i--) {
          for (int j = i + 1; j < N; j++)
            b[i] -= L[j * N + i] * b[j];
          b[i] /= L[i * N + i];
        }
        for (int i = 0; i < N; i++)
          for (int j = 0; j < D; j++)
            w[j] += mat[i * D + j] * b[i];
      }
      double e = err(h, 250, 310, delta);
      stale = e >= score - .002 ? stale + 1 : 0;
      if (e < score) {
        score = e;
        std::copy(delta.begin() + h.start * D, delta.begin() + used * D,
                  best.begin() + h.start * D);
      }
    }
    double before = err(h, 310, 410, V(R * D)), after = err(h, 310, 410, best);
    pass &= after <= .22 && after < .8 * before;
    report[h.name] = {{"before", before},
                      {"held_out", after},
                      {"rounds", round},
                      {"validation", score}};
  }
  double drift = 0, base = 0;
  int hits = 0, falseCues = 0;
  auto &h = heads.back();
  require(h.name == "intent");
  for (int i = 310; i < 520; i++) {
    auto v = project(i, best);
    auto c = cue(h.predict(v.data()));
    if (i < 410)
      hits += c != 5 && x(i)[h.off + c] > .99;
    else if (i < 460)
      falseCues += c != 5;
    else
      for (int k = 0; k < 128; k++) {
        double u = x(i)[D + k];
        base += u * u;
        drift += (u - v[k]) * (u - v[k]);
      }
  }
  double d = sqrt(drift / base);
  pass &= d <= .055 && used == R && hits >= 95 && falseCues == 0;
  report["result"] = {{"feature_budget", used}, {"drift", d},
                      {"correct_of_100", hits}, {"false_cues", falseCues},
                      {"eligible", pass},       {"synthetic", true}};
  if (pass && !destination.empty()) {
    require(!fs::exists(destination), "refuse overwrite");
    vector<float> w(best.begin(), best.end());
    w.resize(128 * D);
    std::ofstream f(destination, std::ios::binary);
    require(bool(f.write((char *)w.data(), w.size() * 4)), "write failed");
  }
  return report;
}
} // namespace byobots
