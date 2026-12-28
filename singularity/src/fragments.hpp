#pragma once
#include "keys.hpp"
#include <chrono>
#include <map>
namespace singularity {
using namespace botchain;
using Stamp = std::chrono::steady_clock::time_point;
constexpr size_t piece = 192, maxWire = 262144, stripe = 8;
inline size_t pieces(size_t n) { return (n + piece - 1) / piece; }
inline size_t frames(size_t n) {
  return pieces(n) + (pieces(n) + stripe - 1) / stripe;
}
// Repair one lost piece per group on ciphertext. Never authorize a delivery
// based on the short fragment ID.
inline void xor_piece(string &s, string_view v) {
  for (size_t i = 0; i < v.size(); ++i)
    s[i] ^= v[i];
}
inline string fragment(string_view wire, string_view tag, unsigned seq) {
  size_t start = (seq / (stripe + 1)) * stripe,
         end = std::min(pieces(wire.size()), start + stripe),
         ix = start + seq % (stripe + 1);
  check(ix <= end && start < end && tag.size() == 12 && wire.size() <= maxWire);
  if (ix < end)
    return "SN1" + string(tag) + le(ix, 2) + le(wire.size(), 4) +
           string(wire.substr(ix * piece, piece));
  string repair(piece, 0);
  for (size_t i = start; i < end; ++i)
    xor_piece(repair, wire.substr(i * piece, piece));
  return "SR1" + string(tag) + le(start, 2) + le(wire.size(), 4) + repair;
}
struct Assemblies {
  struct Partial {
    Stamp until;
    string wire;
    vector<bool> received;
    size_t count = 0;
    std::map<size_t, string> repair;
    void insert(size_t ix, string_view data) {
      if (received[ix])
        return;
      auto n = std::min(piece, wire.size() - ix * piece);
      wire.replace(ix * piece, n, data.substr(0, n));
      received[ix] = true;
      ++count;
    }
    void recover(size_t start) {
      auto it = repair.find(start);
      if (it == repair.end())
        return;
      auto missing = received.size(),
           end = std::min(received.size(), start + stripe);
      for (auto i = start; i < end; i++)
        if (!received[i]) {
          if (missing != received.size())
            return;
          missing = i;
        }
      if (missing != received.size()) {
        auto &s = it->second;
        for (auto i = start; i < end; i++)
          if (i != missing)
            xor_piece(s, string_view(wire).substr(i * piece, piece));
        insert(missing, s);
      }
      repair.erase(it);
    }
  };
  std::map<string, Partial> entries;
  std::map<string, Stamp> recent;
  string feed(const string &chunk, int via, Stamp now) {
    bool repair = chunk.starts_with("SR1");
    if (chunk.size() <= 21 || chunk.size() > piece + 21 ||
        (!repair && !chunk.starts_with("SN1")))
      return {};
    Reader r{string_view(chunk).substr(3)};
    auto h = r.get(12), key = h + char(via);
    size_t ix = r.num(2), n = r.num(4);
    if (!n || n > maxWire || ix >= pieces(n))
      return {};
    auto start = ix - ix % stripe;
    if (repair ? (ix != start || r.v.size() != piece)
               : r.v.size() != std::min(piece, n - ix * piece))
      return {};
    std::erase_if(entries, [&](auto &i) { return now >= i.second.until; });
    std::erase_if(recent, [&](auto &i) { return now >= i.second; });
    if (!entries.contains(key)) {
      if (entries.size() >= 10 || (repair && recent.contains(key)))
        return {};
      entries.emplace(key, Partial{now + std::chrono::minutes(20),
                                   string(n, 0),
                                   vector<bool>(pieces(n), false),
                                   0,
                                   {}});
    }
    auto &a = entries.at(key);
    if (a.wire.size() != n)
      return {};
    if (repair)
      a.repair.try_emplace(start, r.v);
    else
      a.insert(ix, r.v);
    a.recover(start);
    if (a.count != a.received.size())
      return {};
    auto all = std::move(a.wire);
    entries.erase(key);
    if (hash(all).substr(0, 12) != h)
      return {};
    if (recent.size() >= 32)
      recent.erase(recent.begin());
    recent[key] = now + std::chrono::seconds(5);
    return all;
  }
};
} // namespace singularity
