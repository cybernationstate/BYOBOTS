#pragma once
// Private development network. All cryptographic operations use OpenSSL 3.5
// EVP.
#include <array>
#include <cstdint>
#include <limits>
#include <memory>
#include <openssl/crypto.h>
#include <openssl/err.h>
#include <openssl/evp.h>
#include <openssl/rand.h>
#include <openssl/x509.h>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace robotdoge {
using std::string;
using std::string_view;
using std::vector;
using u64 = std::uint64_t;
inline void check(bool ok, const char *reason = "invalid record") {
  if (!ok)
    throw std::runtime_error(reason);
}
inline void ssl(int ok) { check(ok == 1, "cryptography operation failed"); }
inline void erase(string &s) {
  if (!s.empty())
    OPENSSL_cleanse(s.data(), s.size());
}
struct Wipe {
  string &s;
  ~Wipe() { erase(s); }
};
inline bool equal(string_view a, string_view b) {
  return a.size() == b.size() &&
         CRYPTO_memcmp(a.data(), b.data(), a.size()) == 0;
}
inline auto bytes(string_view v) {
  return reinterpret_cast<const unsigned char *>(v.data());
}
inline auto writable(string &s) {
  return reinterpret_cast<unsigned char *>(s.data());
}
inline string random_bytes(size_t n) {
  string s(n, 0);
  ssl(RAND_priv_bytes_ex(nullptr, writable(s), n, 0));
  return s;
}
inline string hash(string_view b) {
  string h(32, 0);
  size_t n = 0;
  ssl(EVP_Q_digest(nullptr, "SHA256", nullptr, b.data(), b.size(), writable(h),
                   &n));
  check(n == 32);
  return h;
}
inline string hex(string_view b) {
  constexpr char alphabet[] = "0123456789abcdef";
  string s;
  s.reserve(2 * b.size());
  for (unsigned char v : b) {
    s += alphabet[v >> 4];
    s += alphabet[v & 15];
  }
  return s;
}
inline string unhex(string_view b) {
  auto digit = [](char c) {
    if (c >= '0' && c <= '9')
      return c - '0';
    check(c >= 'a' && c <= 'f', "invalid hex");
    return 10 + c - 'a';
  };
  check(b.size() % 2 == 0);
  string s;
  s.reserve(b.size() / 2);
  for (size_t i = 0; i < b.size(); i += 2)
    s += char(16 * digit(b[i]) + digit(b[i + 1]));
  return s;
}
// Fixed-width little-endian framing. Every read checks remaining bytes first.
inline string le(u64 n, int size = 8) {
  string s;
  for (int i = 0; i < size; ++i) {
    s += char(n & 255);
    n >>= 8;
  }
  check(!n);
  return s;
}
inline string field(string_view s) { return le(s.size(), 4) + string(s); }
struct Reader {
  string_view v;
  string get(size_t n) {
    check(n <= v.size(), "truncated record");
    string q(v.substr(0, n));
    v.remove_prefix(n);
    return q;
  }
  u64 num(int size = 8) {
    auto s = get(size);
    u64 n = 0;
    for (int i = size - 1; i >= 0; --i)
      n = (n << 8) | static_cast<unsigned char>(s[i]);
    return n;
  }
  string part(size_t limit) {
    auto n = num(4);
    check(n <= limit, "field too long");
    return get(n);
  }
  void done() { check(v.empty(), "trailing data"); }
};
using Key = std::shared_ptr<EVP_PKEY>;
inline Key key(EVP_PKEY *p) {
  check(p != nullptr, "key unavailable");
  return Key(p, EVP_PKEY_free);
}
constexpr char ML = 'm', SLH = 's', EC = 'e';
inline const char *kind(char c) {
  if (c == ML)
    return "ML-DSA-44";
  if (c == SLH)
    return "SLH-DSA-SHA2-128s";
  check(c == EC, "unknown scheme");
  return "EC";
}
inline void verify_type(const Key &k, char t) {
  check(EVP_PKEY_is_a(k.get(), kind(t)) == 1, "wrong signature type");
  if (t == EC) {
    char group[64]{};
    ssl(EVP_PKEY_get_group_name(k.get(), group, sizeof(group), nullptr));
    check(string_view(group) == "secp256k1", "wrong curve");
  }
}
inline Key generate(char t) {
  auto k = key(t == EC ? EVP_PKEY_Q_keygen(nullptr, nullptr, "EC", "secp256k1")
                       : EVP_PKEY_Q_keygen(nullptr, nullptr, kind(t)));
  verify_type(k, t);
  return k;
}
inline string pub(const Key &k) {
  int n = i2d_PUBKEY(k.get(), nullptr);
  check(n > 0 && n <= 1500);
  string s(n, 0);
  auto p = writable(s);
  check(i2d_PUBKEY(k.get(), &p) == n);
  return s;
}
inline Key read_pub(const string &data, char t) {
  auto p = bytes(data);
  auto k = key(d2i_PUBKEY(nullptr, &p, data.size()));
  check(p == bytes(data) + data.size() && pub(k) == data, "noncanonical key");
  verify_type(k, t);
  return k;
}
inline string secret(const Key &k) {
  std::unique_ptr<PKCS8_PRIV_KEY_INFO, decltype(&PKCS8_PRIV_KEY_INFO_free)>
      info(EVP_PKEY2PKCS8(k.get()), PKCS8_PRIV_KEY_INFO_free);
  check(bool(info));
  int n = i2d_PKCS8_PRIV_KEY_INFO(info.get(), nullptr);
  check(n > 0 && n < 16384);
  string s(n, 0);
  auto p = writable(s);
  check(i2d_PKCS8_PRIV_KEY_INFO(info.get(), &p) == n);
  return s;
}
inline Key open_key(string s, char t) {
  Wipe wipe{s};
  auto p = bytes(s);
  auto k = key(d2i_AutoPrivateKey(nullptr, &p, s.size()));
  check(p == bytes(s) + s.size());
  verify_type(k, t);
  return k;
}
using MD = std::unique_ptr<EVP_MD_CTX, decltype(&EVP_MD_CTX_free)>;
inline string sign(const Key &k, char t, string_view message) {
  verify_type(k, t);
  MD ctx(EVP_MD_CTX_new(), EVP_MD_CTX_free);
  check(bool(ctx));
  ssl(EVP_DigestSignInit_ex(ctx.get(), nullptr, t == EC ? "SHA256" : nullptr,
                            nullptr, nullptr, k.get(), nullptr));
  size_t n = EVP_PKEY_get_size(k.get());
  check(n > 0 && n <= 8000);
  string s(n, 0);
  ssl(EVP_DigestSign(ctx.get(), writable(s), &n, bytes(message),
                     message.size()));
  s.resize(n);
  return s;
}
inline void verify(const Key &k, char t, string_view message, string_view sig) {
  verify_type(k, t);
  if (t == ML)
    check(sig.size() == 2420, "bad ML-DSA length");
  if (t == SLH)
    check(sig.size() == 7856, "bad SLH-DSA length");
  if (t == EC)
    check(!sig.empty() && sig.size() <= 72, "bad ECDSA length");
  MD ctx(EVP_MD_CTX_new(), EVP_MD_CTX_free);
  check(bool(ctx));
  ssl(EVP_DigestVerifyInit_ex(ctx.get(), nullptr, t == EC ? "SHA256" : nullptr,
                              nullptr, nullptr, k.get(), nullptr));
  check(EVP_DigestVerify(ctx.get(), bytes(sig), sig.size(), bytes(message),
                         message.size()) == 1,
        "signature rejected");
}
struct Pair {
  Key classical, pq;
  char type;
  static Pair make(char t = ML) {
    check(t == ML || t == SLH);
    return {generate(EC), generate(t), t};
  }
  string program() const {
    // Fixed script template. 0xac CHECKSIG, 0xc1 CHECKSIGPQVERIFY (private
    // network only).
    return string(1, type) + field(pub(classical)) + char(0xac) +
           field(pub(pq)) + char(0xc1);
  }
  static Pair parse(const string &s) {
    Reader r{s};
    char t = r.get(1)[0];
    check(t == ML || t == SLH);
    auto a = read_pub(r.part(128), EC);
    check(r.num(1) == 0xac);
    auto b = read_pub(r.part(1500), t);
    check(r.num(1) == 0xc1);
    r.done();
    return {a, b, t};
  }
  string proof(string_view msg) const {
    return field(sign(classical, EC, msg)) + field(sign(pq, type, msg));
  }
  void validate(string_view msg, string_view witness) const {
    Reader r{witness};
    auto a = r.part(72), b = r.part(7856);
    r.done();
    verify(classical, EC, msg, a);
    verify(pq, type, msg, b);
  }
  void append_secret(string &buf) const {
    for (auto &k : {classical, pq}) {
      auto item = secret(k);
      Wipe w{item};
      buf += le(item.size(), 4);
      buf += item;
    }
  }
  static Pair restore(Reader &r, char t) {
    return {open_key(r.part(16384), EC), open_key(r.part(16384), t), t};
  }
};

// Authenticated, versioned storage for spend keys only. AAD binds robot and
// network.
inline string vault(bool seal, string_view data, string_view password,
                    string_view aad) {
  check(password.size() >= 12 && password.size() <= 256,
        "use 12 to 256 passphrase bytes");
  check(data.size() < 100000 && (seal || data.size() > 48), "invalid wallet");
  string head = seal ? "RDV1" + random_bytes(28) : string(data.substr(0, 32));
  check(head.starts_with("RDV1"));
  string aes(32, 0);
  Wipe wipe{aes};
  ssl(EVP_PBE_scrypt(password.data(), password.size(), bytes(head) + 4, 16,
                     65536, 8, 1, 96 * 1024 * 1024, writable(aes), 32));
  using Ctx = std::unique_ptr<EVP_CIPHER_CTX, decltype(&EVP_CIPHER_CTX_free)>;
  Ctx ctx(EVP_CIPHER_CTX_new(), EVP_CIPHER_CTX_free);
  check(bool(ctx));
  ssl(EVP_CipherInit_ex(ctx.get(), EVP_aes_256_gcm(), nullptr, bytes(aes),
                        bytes(head) + 20, seal));
  int n = 0;
  ssl(EVP_CipherUpdate(ctx.get(), nullptr, &n, bytes(aad), aad.size()));
  string tag(16, 0);
  if (!seal) {
    tag = string(data.substr(data.size() - 16));
    data = data.substr(32, data.size() - 48);
    ssl(EVP_CIPHER_CTX_ctrl(ctx.get(), EVP_CTRL_GCM_SET_TAG, 16, tag.data()));
  }
  string out(data.size() + 16, 0);
  ssl(EVP_CipherUpdate(ctx.get(), writable(out), &n, bytes(data), data.size()));
  int last = 0;
  if (EVP_CipherFinal_ex(ctx.get(), writable(out) + n, &last) != 1) {
    erase(out);
    throw std::runtime_error("unlock failed");
  }
  out.resize(n + last);
  if (!seal)
    return out;
  ssl(EVP_CIPHER_CTX_ctrl(ctx.get(), EVP_CTRL_GCM_GET_TAG, 16, tag.data()));
  return head + out + tag;
}
} // namespace robotdoge
