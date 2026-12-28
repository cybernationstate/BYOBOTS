#include "openpgp.hpp"
#include <fstream>
#include <iostream>
using namespace singularity;
template <class F> void reject(F f) {
  try {
    f();
  } catch (const std::exception &) {
    return;
  }
  throw std::runtime_error("bad value accepted");
}
string readfile(const char *p) {
  std::ifstream in(p);
  check(in.good());
  return {std::istreambuf_iterator<char>(in), {}};
}
int main(int argc, char **argv) try {
  if (argc == 4) {
    auto c = Identity::parse(decode("PUBLIC KEY BLOCK", readfile(argv[1])));
    auto f = decode("SIGNATURE", readfile(argv[2]));
    Input sig(f);
    auto body = sig.packet(2);
    sig.end();
    check_sig(c.signer, 1, "Testing\n", body);
    auto wire = decode("MESSAGE", readfile(argv[3]));
    Input msg(wire);
    auto p = msg.packet(1);
    auto kek = combine(
        35,
        unhex(
            "0987fe72ad5ea58e73344f9a2a543f4131d9fdb7cf07474f501430a20f705b4d"),
        unhex(
            "88f3e9a8de1917127b4b758f6e83bd4ce00faaae01bd8b6e412a43a710b26012"),
        p.substr(36, 32), raw(c.box.curve));
    check(hex(kek) ==
          "a4904982f7caa9c9de690afd772d8bfe027a1ad6a5bbda00db68963fe303ae8e");
    auto s = wrap(false, kek, p.substr(p.size() - 40));
    check(hex(s) ==
          "adee68618b302d4bfd7ae3d432bc63a1c1ad7f5fd6e7fd7bdedbb0d0b14a5c9a");
    auto data = seipd(false, s, msg.packet(18));
    msg.end();
    check(unpack_signed(c, c, data) == "Testing\n");
    std::cout << "RFC 9980 A.3 public certificate, signature, combiner, "
                 "unwrap, message and embedded signature OK\n";
    return 0;
  }
  auto a = Identity::generate();
  for (unsigned n = 30; n <= 34; n++) {
    auto b = Identity::generate(n, n % 2 ? 36 : 35);
    auto peer = Identity::parse(
        decode("PUBLIC KEY BLOCK", armor("PUBLIC KEY BLOCK", b.cert())));
    auto owner = Identity::restore(b.serialize());
    check(owner.id() == peer.id());
    auto data = random_bytes(n == 30 ? 131072 : 350),
         mail = seal(a, peer, data);
    check(open_message(owner, a, mail) == data);
    check(open_message(a, peer, seal(owner, a, "ok")) == "ok");
    reject([&] { open_message(a, peer, mail); });
    for (auto off :
         {size_t(12), size_t(123), mail.size() / 2, mail.size() - 1}) {
      auto changed = mail;
      changed[off] ^= 1;
      reject([&] { open_message(owner, a, changed); });
    }
    auto wire = sign_packet(b.signer, 0, "hi", random_bytes(32));
    Input r(wire);
    auto sig = r.packet(2);
    for (auto off : {size_t(1), size_t(alg(n).signature_len) + (n < 32)}) {
      auto changed = sig;
      changed[changed.size() - off] ^= 1;
      reject([&] { check_sig(peer.signer, 0, "hi", changed); });
    }
    std::cout << n << " / " << peer.box.id << " passed\n" << std::flush;
  }
} catch (std::exception &e) {
  std::cerr << e.what() << "\n";
  ERR_print_errors_fp(stderr);
  return 1;
}
