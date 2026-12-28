#include "openpgp.hpp"
#include "store.hpp"
#include <iostream>
#include <unistd.h>
using namespace singularity;
constexpr const char *domain = "The Singularity/keys/v1";
static string input() {
  string d;
  char b[8192];
  while (std::cin.read(b, sizeof b) || std::cin.gcount()) {
    check(d.size() + std::cin.gcount() <= 524288, "512 KiB input limit");
    d.append(b, std::cin.gcount());
  }
  check(std::cin.eof());
  return d;
}
static string password(const char *prompt) {
  check(isatty(STDERR_FILENO) && access("/dev/tty", R_OK) == 0,
        "interactive terminal required");
  char *p = getpass(prompt);
  check(p && *p, "passphrase required");
  string s(p);
  OPENSSL_cleanse(p, s.size());
  return s;
}
static Identity local(const fs::path &d) {
  auto s = load(d / "station.skey");
  Wipe w{s};
  if (s.starts_with("BCV1")) {
    auto pw = password("Station passphrase: ");
    Wipe clear{pw};
    s = vault(false, s, pw, domain);
  }
  return Identity::restore(s);
}
static Identity contact(const char *path) {
  return Identity::parse(decode("PUBLIC KEY BLOCK", load(path, 160000)));
}
static void put_new(fs::path p, const string &s) {
  File out(::open(p.c_str(),
                  O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600));
  for (size_t n = 0; n < s.size();) {
    auto m = ::write(out.fd, s.data() + n, s.size() - n);
    check(m > 0);
    n += m;
  }
  check(fsync(out.fd) == 0);
}
int main(int argc, char **argv) try {
  if (argc < 3) {
    std::cerr << "byobots-pgp init | public | sign | protect DIR\nbyobots-pgp "
                 "inspect PUBLIC.asc\nbyobots-pgp verify PUBLIC.asc "
                 "SIGNATURE.asc\nbyobots-pgp seal | open DIR "
                 "PEER.asc\nbyobots-pgp backup | restore DIR BACKUP_FILE\nUse "
                 "stdin/stdout for documents. Keep keys outside source.\n";
    return argc == 2 && string(argv[1]) == "--help" ? 0 : 2;
  }
  string cmd = argv[1];
  if (cmd == "inspect" && argc == 3) {
    auto k = contact(argv[2]);
    std::cout << k.id() << "  signature " << k.signer.id << "  encryption "
              << k.box.id << "\n";
    return 0;
  }
  if (cmd == "verify" && argc == 4) {
    auto k = contact(argv[2]);
    auto s = decode("SIGNATURE", load(argv[3]));
    Input r(s);
    auto b = r.packet(2);
    r.end();
    check(b.size() > 2 && Byte(b[1]) <= 1);
    check_sig(k.signer, Byte(b[1]), input(), b);
    std::cout << "Verified " << k.id() << "\n";
    return 0;
  }
  auto d = secure_dir(argv[2]);
  File lock(::open((d / "station.lock").c_str(),
                   O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0600));
  check(!flock(lock.fd, LOCK_EX | LOCK_NB), "stop this station first");
  auto path = d / "station.skey";
  if (cmd == "restore" && argc == 4) {
    check(!fs::exists(path), "existing identity");
    auto blob = load(argv[3]);
    auto pw = password("Backup passphrase: ");
    Wipe w{pw};
    auto s = vault(false, blob, pw, domain);
    Wipe clear{s};
    auto k = Identity::restore(s);
    auto c = Identity::parse(k.cert());
    check(open_message(k, c, seal(k, c, "test")) == "test");
    put_new(path, blob);
    std::cout << "Restored " << k.id() << "\n";
    return 0;
  }
  if (cmd == "init" && argc == 3) {
    check(!fs::exists(path) && !fs::exists(d / "contacts.json") &&
              !fs::exists(d / "received.json"),
          "existing station");
    auto k = Identity::generate();
    auto raw = k.serialize();
    Wipe clear{raw};
    put_new(path, raw);
    std::cout << armor("PUBLIC KEY BLOCK", k.cert());
    return 0;
  }
  auto me = local(d);
  if (cmd == "public" && argc == 3)
    std::cout << armor("PUBLIC KEY BLOCK", me.cert());
  else if (cmd == "sign" && argc == 3)
    std::cout << armor("SIGNATURE",
                       sign_packet(me.signer, 0, input(), random_bytes(32)));
  else if (cmd == "seal" && argc == 4)
    std::cout << armor("MESSAGE", seal(me, contact(argv[3]), input()));
  else if (cmd == "open" && argc == 4) {
    auto b = open_message(me, contact(argv[3]), decode("MESSAGE", input()));
    std::cout.write(b.data(), b.size());
  } else if ((cmd == "backup" && argc == 4) ||
             (cmd == "protect" && argc == 3)) {
    auto pw = password("New passphrase: ");
    Wipe w{pw};
    auto again = password("Confirm passphrase: ");
    Wipe clean{again};
    check(equal(pw, again), "passphrases differ");
    auto raw = me.serialize();
    Wipe clear{raw};
    auto blob = vault(true, raw, pw, domain);
    if (cmd == "protect")
      save(path, blob);
    else
      put_new(argv[3], blob);
  } else
    throw std::runtime_error("see --help");
  check(std::cout.good());
} catch (const std::exception &e) {
  std::cerr << "BYOBOTS | " << e.what() << "\n";
  return 1;
}
