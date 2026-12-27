#pragma once
#include "core.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <numeric>
#include <random>
#include <thread>
#include <vector>
namespace byobots {
using J = nlohmann::json;
namespace fs = std::filesystem;
using std::string;
using std::vector;
using V = vector<double>;
inline void require(bool test, const string &what = "invalid input") {
  if (!test)
    throw std::runtime_error(what);
}
inline J read(const fs::path &p) {
  std::ifstream f(p);
  require(f.good(), p.string());
  return J::parse(f);
}
inline string raw(const fs::path &p) {
  std::ifstream f(p, std::ios::binary);
  require(f.good(), p.string());
  return {std::istreambuf_iterator<char>(f), {}};
}
inline vector<float> floats(const fs::path &p, size_t n) {
  require(fs::file_size(p) == n * 4, "incorrect tensor size " + p.string());
  std::ifstream f(p, std::ios::binary);
  vector<float> a(n);
  require(bool(f.read((char *)a.data(), n * 4)));
  for (float v : a)
    require(std::isfinite(v), "nonfinite tensor");
  return a;
}
inline V vec(const J &a, size_t n = 0) {
  require(a.is_array() && (!n || a.size() == n));
  V v = a.get<V>();
  for (auto x : v)
    require(std::isfinite(x));
  return v;
}
inline J state(const Bot &b) {
  V v;
  for (int k = 0; k < 54; k++)
    v.push_back(b.value(k));
  return {{"mode", b.mode}, {"profile", b.type}, {"v", v}, {"hardware", false}};
}
J evaluate(const fs::path &, const J &);
J fit(const fs::path &, const fs::path &);
J skills(const fs::path &, const J &);
J replay(const fs::path &);
J route(const fs::path &, const J &);
} // namespace byobots
