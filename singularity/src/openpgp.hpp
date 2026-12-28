#pragma once
// Strict OpenPGP v6 profile. EVP implements every cryptographic primitive.
#include "keys.hpp"
#include <algorithm>
#include <ctime>
#include <openssl/kdf.h>
#include <set>
namespace singularity {
using namespace botchain;
using Byte = unsigned char;
inline string one(unsigned x) {
  check(x < 256);
  return string(1, char(x));
}
inline string be(u64 n, int len = 4) {
  auto a = le(n, len);
  std::reverse(a.begin(), a.end());
  return a;
}
struct Input {
  string_view left;
  Input(const string &s) : left(s) {}
  Input(string &&) = delete;
  string take(size_t n) {
    check(n <= left.size(), "truncated packet");
    string s(left.substr(0, n));
    left.remove_prefix(n);
    return s;
  }
  unsigned num(unsigned n = 1) {
    check(n <= 4);
    unsigned v = 0;
    for (Byte b : take(n))
      v = v * 256 + b;
    return v;
  }
  void end() { check(left.empty(), "trailing packet data"); }
  unsigned length() {
    auto a = num();
    if (a < 192)
      return a;
    if (a == 255)
      return num(4);
    check(a < 224);
    return 192 + ((a - 192) << 8) + num();
  }
  unsigned tag() {
    check(!left.empty());
    return Byte(left[0]) & 63;
  }
  string packet(unsigned t) {
    check(num() == 192 + t, "unexpected packet");
    string s;
    while (!left.empty() && Byte(left[0]) >= 224 && Byte(left[0]) < 255) {
      check(t == 18 || t == 11);
      unsigned p = num() & 31;
      check(p <= 20 && (!s.empty() || p >= 9) &&
            s.size() + (1u << p) <= 1048576);
      s += take(1u << p);
    }
    auto n = length();
    check(n <= 1048576 - s.size());
    return s + take(n);
  }
};
inline string sizecode(size_t n) {
  if (n < 192)
    return one(n);
  if (n < 8384)
    return be(n - 192 + 49152, 2);
  return one(255) + be(n);
}
inline string packet(unsigned tag, const string &s) {
  return one(192 + tag) + sizecode(s.size()) + s;
}
inline string base64(string_view data) {
  check(data.size() <= 1048576);
  string b(4 * ((data.size() + 2) / 3) + 1, 0);
  auto n = EVP_EncodeBlock(writable(b), bytes(data), data.size());
  check(n >= 0);
  b.resize(n);
  return b;
}
inline string unbase64(const string &s) {
  check(!s.empty() && s.size() % 4 == 0 && s.size() <= 1500000,
        "bad base64 length");
  string b(s.size(), 0);
  int n = EVP_DecodeBlock(writable(b), bytes(s), s.size());
  check(n >= 3, "invalid base64");
  b.resize(n - int(s.ends_with("=")) - int(s.ends_with("==")));
  check(base64(b) == s, "noncanonical base64");
  return b;
}
inline string armor(const string &label, const string &data) {
  auto b = base64(data);
  string a = "-----BEGIN PGP " + label + "-----\n\n";
  for (size_t i = 0; i < b.size(); i += 64)
    a += b.substr(i, 64) + "\n";
  return a + "-----END PGP " + label + "-----\n";
}
inline string decode(const string &label, string data) {
  std::erase(data, '\r');
  if (data.ends_with("\n"))
    data.pop_back();
  auto prefix = "-----BEGIN PGP " + label + "-----\n\n",
       end = "\n-----END PGP " + label + "-----";
  check(data.starts_with(prefix) && data.ends_with(end) &&
            data.size() > prefix.size() + end.size(),
        "incorrect armor");
  auto b = data.substr(prefix.size(), data.size() - prefix.size() - end.size());
  std::erase(b, '\n');
  return unbase64(b);
}
inline string digest(const char *kind, string_view s) {
  string h(64, 0);
  size_t n = 0;
  ssl(EVP_Q_digest(nullptr, kind, nullptr, s.data(), s.size(), writable(h),
                   &n));
  h.resize(n);
  return h;
}
struct Algorithm {
  const char *classical, *pq;
  unsigned classical_len, public_len, signature_len;
};
inline Algorithm alg(unsigned id) {
  switch (id) {
  case 30:
    return {"ED25519", "ML-DSA-65", 32, 1952, 3309};
  case 31:
    return {"ED448", "ML-DSA-87", 57, 2592, 4627};
  case 32:
    return {nullptr, "SLH-DSA-SHAKE-128s", 0, 32, 7856};
  case 33:
    return {nullptr, "SLH-DSA-SHAKE-128f", 0, 32, 17088};
  case 34:
    return {nullptr, "SLH-DSA-SHAKE-256s", 0, 64, 29792};
  case 35:
    return {"X25519", "ML-KEM-768", 32, 1184, 1088};
  case 36:
    return {"X448", "ML-KEM-1024", 56, 1568, 1568};
  default:
    throw std::runtime_error("unsupported OpenPGP algorithm");
  }
}
inline Key create(const char *t) {
  return key(EVP_PKEY_Q_keygen(nullptr, nullptr, t));
}
inline string raw(const Key &k) {
  size_t n = 0;
  ssl(EVP_PKEY_get_raw_public_key(k.get(), nullptr, &n));
  check(n <= 4096);
  string s(n, 0);
  ssl(EVP_PKEY_get_raw_public_key(k.get(), writable(s), &n));
  return s;
}
inline Key from_raw(const char *t, const string &s) {
  return key(
      EVP_PKEY_new_raw_public_key_ex(nullptr, t, nullptr, bytes(s), s.size()));
}
inline string signature(const Key &k, const string &d) {
  MD md(EVP_MD_CTX_new(), EVP_MD_CTX_free);
  check(bool(md));
  ssl(EVP_DigestSignInit_ex(md.get(), nullptr, nullptr, nullptr, nullptr,
                            k.get(), nullptr));
  size_t n = 0;
  ssl(EVP_DigestSign(md.get(), nullptr, &n, bytes(d), d.size()));
  check(n <= 30000);
  string s(n, 0);
  ssl(EVP_DigestSign(md.get(), writable(s), &n, bytes(d), d.size()));
  s.resize(n);
  return s;
}
inline bool valid(const Key &k, const string &d, const string &s) {
  MD md(EVP_MD_CTX_new(), EVP_MD_CTX_free);
  check(bool(md));
  ssl(EVP_DigestVerifyInit_ex(md.get(), nullptr, nullptr, nullptr, nullptr,
                              k.get(), nullptr));
  return EVP_DigestVerify(md.get(), bytes(s), s.size(), bytes(d), d.size()) ==
         1;
}
struct Part {
  unsigned id = 0, created = 0;
  Key curve, pq;
  static Part generate(unsigned id) {
    auto a = alg(id);
    return {id, unsigned(time(nullptr)),
            a.classical ? create(a.classical) : Key{}, create(a.pq)};
  }
  string pubkey() const {
    auto data = (curve ? raw(curve) : string()) + raw(pq);
    return one(6) + be(created) + one(id) + be(data.size()) + data;
  }
  string pre() const {
    auto p = pubkey();
    return one(155) + be(p.size()) + p;
  }
  string fp() const { return botchain::hash(pre()); }
  static Part parse(const string &s) {
    Input r(s);
    check(r.num() == 6, "v6 key required");
    Part k;
    k.created = r.num(4);
    k.id = r.num();
    auto a = alg(k.id);
    check(r.num(4) == a.classical_len + a.public_len);
    if (a.classical)
      k.curve = from_raw(a.classical, r.take(a.classical_len));
    k.pq = from_raw(a.pq, r.take(a.public_len));
    r.end();
    check(k.pubkey() == s);
    return k;
  }
  void write_secret(string &s) const {
    s += one(id) + be(created);
    for (auto &k : {curve, pq})
      if (k) {
        auto t = secret(k);
        Wipe w{t};
        s += be(t.size());
        s += t;
      }
  }
  static Part read_secret(Input &r) {
    Part k;
    k.id = r.num();
    k.created = r.num(4);
    auto a = alg(k.id);
    auto read = [&](const char *type) {
      auto b = r.take(r.num(4));
      Wipe w{b};
      auto p = bytes(b);
      auto result = key(d2i_AutoPrivateKey(nullptr, &p, b.size()));
      check(p == bytes(b) + b.size() && EVP_PKEY_is_a(result.get(), type) == 1);
      return result;
    };
    if (a.classical)
      k.curve = read(a.classical);
    k.pq = read(a.pq);
    return k;
  }
};
inline string sub(unsigned t, const string &body) {
  return sizecode(1 + body.size()) + one(t) + body;
}
inline string canonical(string_view s) {
  string r;
  for (size_t i = 0; i < s.size(); ++i) {
    if (s[i] == '\r' || s[i] == '\n') {
      r += "\r\n";
      if (s[i] == '\r' && i + 1 < s.size() && s[i + 1] == '\n')
        ++i;
    } else
      r += s[i];
  }
  return r;
}
inline string signed_digest(unsigned h, const string &salt, const string &data,
                            const string &hdr) {
  check(((h == 8 || h == 12) && salt.size() == 16) ||
            ((h == 10 || h == 14) && salt.size() == 32),
        "unsupported signature hash or salt");
  return digest(h == 12   ? "SHA3-256"
                : h == 14 ? "SHA3-512"
                : h == 10 ? "SHA512"
                          : "SHA256",
                salt + data + hdr + one(6) + one(255) + be(hdr.size()));
}
inline string sign_packet(const Part &k, unsigned t, const string &data,
                          const string &salt, const string &extra = {}) {
  check(k.id >= 30 && k.id <= 34);
  auto attrs = sub(130, be(time(nullptr))) + sub(33, one(6) + k.fp()) + extra;
  auto hdr = one(6) + one(t) + one(k.id) + one(10) + be(attrs.size()) + attrs;
  auto d = signed_digest(10, salt, t == 1 ? canonical(data) : data, hdr);
  auto body = hdr + be(0) + d.substr(0, 2) + one(salt.size()) + salt;
  if (k.curve)
    body += signature(k.curve, d);
  body += signature(k.pq, d);
  return packet(2, body);
}
inline void check_sig(const Part &k, unsigned t, const string &data,
                      const string &sig, const string &expected_salt = {},
                      const string &recipient = {}) {
  Input r(sig);
  check(k.id >= 30 && k.id <= 34 && r.num() == 6 && r.num() == t &&
            r.num() == k.id,
        "wrong signature");
  auto h = r.num();
  auto attrs = r.take(r.num(4)), hdr = sig.substr(0, 8 + attrs.size());
  Input f(attrs);
  std::set<unsigned> seen;
  bool created = false, issuer = false, target = false;
  while (!f.left.empty()) {
    auto data_attr = f.take(f.length());
    Input i(data_attr);
    unsigned id = i.num(), code = id & 127;
    check(seen.insert(code).second);
    if (code == 2) {
      check(i.num(4) >= k.created);
      created = true;
    } else if (code == 33) {
      check(i.take(33) == one(6) + k.fp());
      issuer = true;
    } else if (code == 35) {
      check(!recipient.empty() && i.take(33) == one(6) + recipient);
      target = true;
    } else if (code == 27) {
      auto flags = i.num();
      check(t == 24 ? (flags & 12) != 0 : (flags & 3) == 3);
    } else if (code == 9 || code == 3) {
      check(i.num(4) == 0, "expiring keys unsupported");
    } else if (code == 4 || code == 7 || code == 25)
      i.num();
    else {
      check(!(id & 128), "unsupported critical attribute");
      continue;
    }
    i.end();
  }
  check(issuer && created && (recipient.empty() || target) && r.num(4) == 0,
        "missing signed attributes");
  auto prefix = r.take(2), salt = r.take(r.num());
  if (!expected_salt.empty())
    check(salt == expected_salt);
  auto d = signed_digest(h, salt, t == 1 ? canonical(data) : data, hdr);
  check(prefix == d.substr(0, 2), "digest mismatch");
  bool classical = !k.curve || valid(k.curve, d, r.take(k.id == 30 ? 64 : 114));
  bool pq = valid(k.pq, d, r.take(alg(k.id).signature_len));
  r.end();
  check(classical && pq, "signature rejected");
}
struct Identity {
  Part signer, box;
  static Identity generate(unsigned sign = 30, unsigned kem = 35) {
    check(sign >= 30 && sign <= 34 && (kem == 35 || kem == 36));
    return {Part::generate(sign), Part::generate(kem)};
  }
  string id() const { return hex(signer.fp()); }
  string cert() const {
    auto a = signer.pre();
    auto sig = sign_packet(signer, 31, a, random_bytes(32),
                           sub(155, one(3)) + sub(11, one(9) + one(7)) +
                               sub(21, one(10) + one(8)) + sub(30, one(9)) +
                               sub(39, one(9) + one(3) + one(7) + one(2)));
    auto bind = sign_packet(signer, 24, a + box.pre(), random_bytes(32),
                            sub(155, one(12)));
    return packet(6, signer.pubkey()) + sig + packet(14, box.pubkey()) + bind;
  }
  static Identity parse(const string &wire) {
    Input r(wire);
    auto k = Part::parse(r.packet(6));
    auto a = k.pre();
    check_sig(k, 31, a, r.packet(2));
    if (r.tag() == 13) {
      auto uid = r.packet(13);
      check_sig(k, 19, a + one(180) + be(uid.size()) + uid, r.packet(2));
    }
    auto b = Part::parse(r.packet(14));
    check(b.id == 35 || b.id == 36);
    check_sig(k, 24, a + b.pre(), r.packet(2));
    r.end();
    return {k, b};
  }
  string serialize() const {
    string s;
    s.reserve(48000);
    s += "SGK1";
    signer.write_secret(s);
    box.write_secret(s);
    return s;
  }
  static Identity restore(const string &s) {
    Input r(s);
    check(r.take(4) == "SGK1");
    Identity k{Part::read_secret(r), Part::read_secret(r)};
    r.end();
    check(k.signer.id >= 30 && k.signer.id <= 34 &&
          (k.box.id == 35 || k.box.id == 36));
    return k;
  }
};

using Pctx = std::unique_ptr<EVP_PKEY_CTX, decltype(&EVP_PKEY_CTX_free)>;
inline Pctx context(const Key &k) {
  Pctx c(EVP_PKEY_CTX_new_from_pkey(nullptr, k.get(), nullptr),
         EVP_PKEY_CTX_free);
  check(bool(c));
  return c;
}
inline string dh(const Key &priv, const Key &pubkey) {
  auto c = context(priv);
  ssl(EVP_PKEY_derive_init(c.get()));
  ssl(EVP_PKEY_derive_set_peer(c.get(), pubkey.get()));
  size_t n = 56;
  string s(n, 0);
  ssl(EVP_PKEY_derive(c.get(), writable(s), &n));
  s.resize(n);
  check(!equal(s, string(n, 0)));
  return s;
}
inline string combine(unsigned id, const string &kem, const string &curve,
                      const string &ephem, const string &pk) {
  auto a = alg(id);
  check((id == 35 || id == 36) && kem.size() == 32 &&
        curve.size() == a.classical_len && ephem.size() == curve.size() &&
        pk.size() == curve.size());
  string in;
  in.reserve(256);
  Wipe wipe{in};
  in.append(kem)
      .append(curve)
      .append(ephem)
      .append(pk)
      .append(one(id))
      .append("OpenPGPCompositeKDFv1")
      .append(one(21));
  return digest("SHA3-256", in);
}
using Cipher = std::unique_ptr<EVP_CIPHER_CTX, decltype(&EVP_CIPHER_CTX_free)>;
inline string wrap(bool seal, const string &kek, const string &data) {
  check(kek.size() == 32 && data.size() == (seal ? 32 : 40));
  Cipher c(EVP_CIPHER_CTX_new(), EVP_CIPHER_CTX_free);
  check(bool(c));
  EVP_CIPHER_CTX_set_flags(c.get(), EVP_CIPHER_CTX_FLAG_WRAP_ALLOW);
  ssl(EVP_CipherInit_ex(c.get(), EVP_aes_256_wrap(), nullptr, bytes(kek),
                        nullptr, seal));
  string out(64, 0);
  int n = 0, m = 0;
  ssl(EVP_CipherUpdate(c.get(), writable(out), &n, bytes(data), data.size()));
  ssl(EVP_CipherFinal_ex(c.get(), writable(out) + n, &m));
  check(n + m == (seal ? 40 : 32));
  out.resize(n + m);
  return out;
}
inline string pkesk(const Part &k, const string &session) {
  auto a = alg(k.id);
  auto ephemeral = create(a.classical);
  auto e = raw(ephemeral);
  auto ec = dh(ephemeral, k.curve);
  Wipe wipeEC{ec};
  auto c = context(k.pq);
  ssl(EVP_PKEY_encapsulate_init(c.get(), nullptr));
  size_t n = k.id == 35 ? 1088 : 1568, m = 32;
  string ct(n, 0), ss(m, 0);
  Wipe wipePQ{ss};
  ssl(EVP_PKEY_encapsulate(c.get(), writable(ct), &n, writable(ss), &m));
  check(n == ct.size() && m == ss.size());
  auto kek = combine(k.id, ss, ec, e, raw(k.curve));
  Wipe wipeKek{kek};
  return packet(1, one(6) + one(33) + one(6) + k.fp() + one(k.id) + e + ct +
                       one(40) + wrap(true, kek, session));
}
inline string session_key(const Part &k, const string &body) {
  Input r(body);
  check(r.num() == 6 && r.num() == 33 && r.num() == 6 && r.take(32) == k.fp() &&
            r.num() == k.id,
        "wrong recipient");
  auto a = alg(k.id);
  auto e = r.take(a.classical_len), ct = r.take(k.id == 35 ? 1088 : 1568);
  check(r.num() == 40);
  auto wrapped = r.take(40);
  r.end();
  auto ec = dh(k.curve, from_raw(a.classical, e));
  Wipe wipeEC{ec};
  auto c = context(k.pq);
  ssl(EVP_PKEY_decapsulate_init(c.get(), nullptr));
  size_t n = 32;
  string ss(n, 0);
  Wipe wipePQ{ss};
  ssl(EVP_PKEY_decapsulate(c.get(), writable(ss), &n, bytes(ct), ct.size()));
  check(n == 32);
  auto kek = combine(k.id, ss, ec, e, raw(k.curve));
  Wipe wipeKek{kek};
  return wrap(false, kek, wrapped);
}
inline string derive(const string &session, const string &salt,
                     const string &aad, size_t n) {
  Pctx p(EVP_PKEY_CTX_new_id(EVP_PKEY_HKDF, nullptr), EVP_PKEY_CTX_free);
  check(bool(p));
  ssl(EVP_PKEY_derive_init(p.get()));
  ssl(EVP_PKEY_CTX_set_hkdf_md(p.get(), EVP_sha256()));
  ssl(EVP_PKEY_CTX_set1_hkdf_salt(p.get(), bytes(salt), salt.size()));
  ssl(EVP_PKEY_CTX_set1_hkdf_key(p.get(), bytes(session), session.size()));
  ssl(EVP_PKEY_CTX_add1_hkdf_info(p.get(), bytes(aad), aad.size()));
  string out(n, 0);
  ssl(EVP_PKEY_derive(p.get(), writable(out), &n));
  check(n == out.size());
  return out;
}
inline string chunk(bool seal, unsigned mode, const string &keyiv, u64 seq,
                    const string &aad, string_view data) {
  Cipher c(EVP_CIPHER_CTX_new(), EVP_CIPHER_CTX_free);
  check(bool(c));
  auto iv = keyiv.substr(32) + be(seq, 8);
  ssl(EVP_CipherInit_ex(c.get(),
                        mode == 3 ? EVP_aes_256_gcm() : EVP_aes_256_ocb(),
                        nullptr, nullptr, nullptr, seal));
  ssl(EVP_CIPHER_CTX_ctrl(c.get(), EVP_CTRL_AEAD_SET_IVLEN, iv.size(),
                          nullptr));
  ssl(EVP_CipherInit_ex(c.get(), nullptr, nullptr, bytes(keyiv), bytes(iv),
                        seal));
  string tag(16, 0);
  if (!seal) {
    check(data.size() >= 16);
    tag = data.substr(data.size() - 16);
    data.remove_suffix(16);
    ssl(EVP_CIPHER_CTX_ctrl(c.get(), EVP_CTRL_AEAD_SET_TAG, 16, tag.data()));
  }
  int n = 0, m = 0;
  ssl(EVP_CipherUpdate(c.get(), nullptr, &n, bytes(aad), aad.size()));
  string out(data.size() + 32, 0);
  n = 0;
  if (!data.empty())
    ssl(EVP_CipherUpdate(c.get(), writable(out), &n, bytes(data), data.size()));
  ssl(EVP_CipherFinal_ex(c.get(), writable(out) + n, &m));
  out.resize(n + m);
  if (seal) {
    ssl(EVP_CIPHER_CTX_ctrl(c.get(), EVP_CTRL_AEAD_GET_TAG, 16, tag.data()));
    out += tag;
  }
  return out;
}
inline string seipd(bool seal, const string &session, const string &data,
                    unsigned mode = 3) {
  check(data.size() < 1048576 && (seal || data.size() >= 68));
  auto hdr = seal ? one(2) + one(9) + one(mode) + one(10) : data.substr(0, 4);
  mode = Byte(hdr[2]);
  unsigned power = Byte(hdr[3]);
  check(hdr[0] == 2 && hdr[1] == 9 && (mode == 2 || mode == 3) && power <= 16);
  auto salt = seal ? random_bytes(32) : data.substr(4, 32),
       aad = one(210) + hdr;
  auto keyiv = derive(session, salt, aad, mode == 3 ? 36 : 39);
  Wipe w{keyiv};
  string_view rest = data;
  string out;
  if (seal)
    out = hdr + salt;
  else {
    rest.remove_prefix(36);
    rest.remove_suffix(16);
  }
  size_t limit = (size_t(1) << (6 + power)) + (seal ? 0 : 16);
  u64 seq = 0;
  while (!rest.empty()) {
    auto d = rest.substr(0, limit);
    check(seal || d.size() > 16);
    out += chunk(seal, mode, keyiv, seq++, aad, d);
    rest.remove_prefix(d.size());
  }
  check(seq != 0);
  out += chunk(
      seal, mode, keyiv, seq, aad + be(seal ? data.size() : out.size(), 8),
      seal ? string_view{} : string_view(data).substr(data.size() - 16));
  return out;
}
inline string seal(const Identity &sender, const Identity &recipient,
                   const string &data) {
  auto &s = sender.signer;
  auto salt = random_bytes(32);
  auto ops = packet(4, one(6) + one(0) + one(10) + one(s.id) + one(32) + salt +
                           s.fp() + one(1));
  auto lit = packet(11, "b" + one(0) + be(0) + data);
  auto sig =
      sign_packet(s, 0, data, salt, sub(35, one(6) + recipient.signer.fp()));
  auto session = random_bytes(32);
  Wipe w{session};
  return pkesk(recipient.box, session) +
         packet(18, seipd(true, session, ops + lit + sig));
}
inline string unpack_signed(const Identity &owner, const Identity &sender,
                            const string &inner) {
  Input r(inner);
  auto first = r.packet(4);
  Input op(first);
  check(op.num() == 6);
  auto type = op.num(), hd = op.num();
  check(type <= 1 && op.num() == sender.signer.id);
  auto salt = op.take(op.num());
  check(!salt.empty() && op.take(32) == sender.signer.fp() && op.num() == 1);
  op.end();
  auto literal = r.packet(11);
  Input l(literal);
  auto fmt = l.num();
  check(fmt == 'b' || fmt == 'u' || fmt == 't');
  l.take(l.num());
  l.take(4);
  string body(l.left);
  auto sig = r.packet(2);
  check(sig.size() > 4 && Byte(sig[3]) == hd);
  check_sig(sender.signer, type, body, sig, salt, owner.signer.fp());
  if (!r.left.empty())
    r.packet(21);
  r.end();
  return body;
}
inline string open_message(const Identity &owner, const Identity &sender,
                           const string &wire) {
  Input r(wire);
  auto session = session_key(owner.box, r.packet(1));
  Wipe w{session};
  auto plain = seipd(false, session, r.packet(18));
  r.end();
  return unpack_signed(owner, sender, plain);
}
} // namespace singularity
