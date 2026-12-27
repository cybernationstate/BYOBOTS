#pragma once
#include "ledger.hpp"
#include <openssl/pem.h>

namespace botchain {
using Cert = std::shared_ptr<X509>;
inline string der(X509 *cert) {
  int n = i2d_X509(cert, nullptr);
  check(n > 0 && n <= 2048);
  string data(n, 0);
  auto p = writable(data);
  check(i2d_X509(cert, &p) == n);
  return data;
}
inline Cert decode_cert(const string &data) {
  auto p = bytes(data);
  Cert cert(d2i_X509(nullptr, &p, data.size()), X509_free);
  check(cert && p == bytes(data) + data.size() && der(cert.get()) == data,
        "bad robot certificate");
  check(EVP_PKEY_is_a(X509_get0_pubkey(cert.get()), "ED25519") == 1,
        "wrong transport key");
  ssl(X509_verify(cert.get(), X509_get0_pubkey(cert.get())));
  return cert;
}
inline string self_signed(EVP_PKEY *k, const string &robot) {
  Cert c(X509_new(), X509_free);
  check(bool(c));
  auto x = c.get();
  ssl(X509_set_version(x, 2));
  auto serial = random_bytes(8);
  Reader r{serial};
  ssl(ASN1_INTEGER_set_uint64(X509_get_serialNumber(x), r.num() | 1));
  check(X509_gmtime_adj(X509_getm_notBefore(x), -300) &&
        X509_gmtime_adj(X509_getm_notAfter(x), 86400L * 730));
  ssl(X509_set_pubkey(x, k));
  auto subject = X509_get_subject_name(x);
  ssl(X509_NAME_add_entry_by_txt(subject, "CN", MBSTRING_ASC, bytes(robot),
                                 robot.size(), -1, 0));
  ssl(X509_set_issuer_name(x, subject));
  check(X509_sign(x, k, nullptr) > 0);
  return der(x);
}
struct Device {
  Pair signing;
  Key transport;
  static Device create() {
    return {Pair::make(), key(EVP_PKEY_Q_keygen(nullptr, nullptr, "ED25519"))};
  }
  Card card(const string &robot, const string &primary,
            const string &reserve) const {
    Card c{robot,
           primary,
           reserve,
           signing.program(),
           self_signed(transport.get(), robot),
           {}};
    c.proof = signing.proof("BotChain/1/enroll" + c.body());
    return c;
  }
  string encode() const {
    string s = "BCD1";
    s.reserve(20000);
    signing.append_secret(s);
    auto t = secret(transport);
    Wipe wipe{t};
    s += le(t.size(), 4);
    s += t;
    return s;
  }
  static Device restore(string data, const Card &c) {
    Wipe erase_data{data};
    Reader r{data};
    check(r.get(4) == "BCD1");
    auto k = Pair::restore(r, ML);
    check(k.program() == c.validator);
    auto t = r.part(2048);
    Wipe wipe{t};
    auto p = bytes(t);
    auto tls = key(d2i_AutoPrivateKey(nullptr, &p, t.size()));
    check(p == bytes(t) + t.size());
    ssl(X509_check_private_key(decode_cert(c.transport).get(), tls.get()));
    r.done();
    return {k, tls};
  }
};
} // namespace botchain
