#include "fragments.hpp"
#include <iostream>
using namespace singularity;
int main() {
  auto now = std::chrono::steady_clock::now();
  for (size_t n : {1, 191, 192, 193, 1344, 1536, 1537, 16000, 262144}) {
    auto message = random_bytes(n), tag = hash(message).substr(0, 12);
    vector<string> packets;
    for (unsigned i = 0; i < frames(n); i++)
      packets.push_back(fragment(message, tag, i));
    for (unsigned gap = 0; gap < 9; gap++) {
      Assemblies a;
      string output;
      for (auto &p : packets) {
        Reader r{string_view(p).substr(15)};
        if (p.starts_with("SN1") && r.num(2) % 8 == gap)
          continue;
        auto result = a.feed(p, 0, now);
        if (!result.empty()) {
          check(output.empty());
          output = result;
        }
      }
      check(output == message && a.entries.empty());
    }
    Assemblies b;
    string out;
    for (auto it = packets.rbegin(); it != packets.rend(); ++it) {
      if (it->starts_with("SR1"))
        continue;
      auto s = b.feed(*it, 0, now);
      if (s.empty())
        check(b.feed(*it, 0, now).empty());
      else
        out = s;
    }
    check(out == message);
    if (n > 1536) {
      Assemblies c;
      for (unsigned j = 2; j < packets.size(); ++j)
        check(c.feed(packets[j], 1, now).empty());
      check(c.feed(packets[0], 0, now).empty());
      check(c.feed(packets[0], 1, now) == message);
      Assemblies d;
      packets[8].back() ^= 1;
      for (size_t i = 1; i < packets.size(); i++)
        check(d.feed(packets[i], 0, now).empty());
    }
  }
  std::cout << "Erasure recovery, corrupt, duplicate, split-link and "
               "incomplete frames passed\n";
}
