"""T-138: crypto/key-hierarchy tests — vetted primitives, broker, negative paths.

Запуск: python3 tests/crypto_cases.py (WSL: cryptography + libsodium + libargon2 +
OpenSSL 3.5.5 для PQ). Отсутствующие библиотеки → явный SKIP соответствующей группы,
не PASS-подмена. Ключи тестовые/эфемерные; логи не содержат ключей; active data
не используется. Это не сертификация/FIPS/HSM и не «невозможно сломать».
"""
from __future__ import annotations

import copy
import hashlib
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import cryptography  # noqa: F401
except Exception as exc:  # Windows dev без cryptography
    print(f"T-138: SKIP (нет cryptography: {type(exc).__name__})")
    raise SystemExit(0)

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from crypto.keybroker import (  # noqa: E402
    BrokerTCPServer, KeyBroker, KeyBrokerError, approve_subkey, decode_envelope,
    derive_owner_root,
)
from crypto.primitives import (  # noqa: E402
    HybridSignatures, PrimitiveUnavailable, aes_gcm_decrypt, aes_gcm_encrypt,
    argon2id, argon2id_available, ed25519_keypair, ed25519_sign, ed25519_verify,
    hkdf, hybrid_kem_encapsulate_wrap, hybrid_kem_decapsulate_with_public,
    hybrid_kem_keygen, pq_kem_available, pq_sig_available, unwrap_for_recipient,
    wrap_for_recipient, x25519_keypair, x25519_pub_bytes, xchacha_decrypt,
    xchacha_encrypt,
)

CASES: list[tuple[str, bool, str]] = []
SKIPS: list[str] = []


def check(name: str, cond, detail: str = "") -> None:
    CASES.append((name, bool(cond), detail))


def skip(name: str, why: str) -> None:
    SKIPS.append(f"{name}: {why}")


def expect_code(fn, code: str) -> bool:
    try:
        fn()
        return False
    except KeyBrokerError as exc:
        return exc.code == code
    except Exception:
        return False


def main() -> int:
    # ---------------- primitive positive/KAT/negative ----------------
    key = os.urandom(32)
    rec = aes_gcm_encrypt(key, b"herness-at-rest", b"project:p1:v1")
    check("AES-256-GCM: roundtrip + wrong AAD/ключ/шифртекст → fail",
          aes_gcm_decrypt(key, rec, b"project:p1:v1") == b"herness-at-rest")
    try:
        aes_gcm_decrypt(key, rec, b"wrong")
        aad_fail = False
    except Exception:
        aad_fail = True
    try:
        aes_gcm_decrypt(os.urandom(32), rec, b"project:p1:v1")
        key_fail = False
    except Exception:
        key_fail = True
    bad_rec = copy.deepcopy(rec)
    bad_rec["ciphertext"] = bad_rec["ciphertext"][:-1] + bytes([bad_rec["ciphertext"][-1] ^ 1])
    try:
        aes_gcm_decrypt(key, bad_rec, b"project:p1:v1")
        ct_fail = False
    except Exception:
        ct_fail = True
    check("AEAD negative: неверный AAD/ключ/тег отвергаются", aad_fail and key_fail and ct_fail)

    # RFC 5869 Test Case 1
    ikm = b"\x0b" * 22
    salt = bytes(range(0x0d))
    info = bytes(range(0xf0, 0xfa))
    # Проверяем официальный OKM (L=42) — HKDF-SHA256 RFC5869 TC1.
    okm = hkdf(ikm, salt, info, 42)
    expected_okm = bytes.fromhex(
        "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf"
        "34007208d5b887185865")
    check("HKDF-SHA256: RFC 5869 test case 1 OKM (42 байта)", okm == expected_okm)

    if argon2id_available():
        digest = argon2id(b"password", b"somesalt", time_cost=2, memory_kib=65536, parallelism=1)
        check("Argon2id: known vector password/somesalt → 09316115…13cf7",
              digest.hex() == "09316115d5cf24ed5a15a31a3ba326e5cf32edc24702987c02b6566f61913cf7")
        check("Argon2id: разные salt/password → разные ключи",
              argon2id(b"password", b"somesalt", time_cost=2, memory_kib=65536, parallelism=1)
              != argon2id(b"password", b"somesal2", time_cost=2, memory_kib=65536, parallelism=1))
    else:
        skip("Argon2id", "libargon2 недоступна")

    try:
        xr = xchacha_encrypt(key, b"herness-xchacha", b"aad")
        x_ok = xchacha_decrypt(key, xr, b"aad") == b"herness-xchacha"
        x_bad = copy.deepcopy(xr)
        x_bad["ciphertext"] = x_bad["ciphertext"][:-1] + bytes([x_bad["ciphertext"][-1] ^ 1])
        try:
            xchacha_decrypt(key, x_bad, b"aad")
            xtam = False
        except Exception:
            xtam = True
        try:
            xchacha_decrypt(key, xr, b"wrong")
            xaad = False
        except Exception:
            xaad = True
        check("XChaCha20-Poly1305 (libsodium): roundtrip; tamper/AAD → fail", x_ok and xtam and xaad)
    except PrimitiveUnavailable as exc:
        skip("XChaCha20-Poly1305", str(exc))

    epriv, epub = ed25519_keypair()
    sig = ed25519_sign(epriv, b"capability")
    check("Ed25519: sign/verify + tamper message/sig → fail",
          ed25519_verify(epub, b"capability", sig)
          and not ed25519_verify(epub, b"capability2", sig)
          and not ed25519_verify(epub, b"capability", sig + b"x"))

    rpriv, rpub = x25519_keypair()
    pub = x25519_pub_bytes(rpub)
    env = wrap_for_recipient(b"subkey-material-32-bytes-0000000", pub, b"grant-a")
    check("X25519 key wrap: unwrap recipient + wrong AAD/recipient → fail",
          unwrap_for_recipient(rpriv, env, b"grant-a") == b"subkey-material-32-bytes-0000000")
    try:
        unwrap_for_recipient(rpriv, env, b"grant-b")
        aad_fail = False
    except Exception:
        aad_fail = True
    other_priv, _ = x25519_keypair()
    try:
        unwrap_for_recipient(other_priv, env, b"grant-a")
        other_fail = False
    except Exception:
        other_fail = True
    check("key wrap negative: неверный AAD/получатель отвергаются", aad_fail and other_fail)

    if pq_kem_available():
        kp = hybrid_kem_keygen()
        ct = hybrid_kem_encapsulate_wrap(kp["public"])
        ss = hybrid_kem_decapsulate_with_public(kp["private"], ct, kp["public"]["mlkem768"])
        check("PQ hybrid KEM (X25519+ML-KEM-768): shared key совпадает; ct 1088 байт",
              ss == ct["key"] and len(ct["mlkem768_ciphertext"]) == 1088)
        bad_ct = copy.deepcopy(ct)
        bad_ct["mlkem768_ciphertext"] = bad_ct["mlkem768_ciphertext"][:-1] + bytes(
            [bad_ct["mlkem768_ciphertext"][-1] ^ 1])
        try:
            bad_ss = hybrid_kem_decapsulate_with_public(kp["private"], bad_ct, kp["public"]["mlkem768"])
            tampered_rejected = bad_ss != ct["key"]
        except Exception:
            tampered_rejected = True
        bad_x = copy.deepcopy(ct)
        bad_x["x25519_ephemeral"] = bad_x["x25519_ephemeral"][:-1] + bytes([bad_x["x25519_ephemeral"][-1] ^ 1])
        try:
            bad_x_ss = hybrid_kem_decapsulate_with_public(kp["private"], bad_x, kp["public"]["mlkem768"])
            x_rejected = bad_x_ss != ct["key"]
        except Exception:
            x_rejected = True
        check("PQ hybrid KEM negative: tamper ML-KEM ciphertext/X25519 ephemeral → другой ключ/отказ",
              tampered_rejected and x_rejected)
    else:
        skip("PQ hybrid KEM", "OpenSSL ML-KEM-768 недоступен")

    if pq_sig_available():
        sk = HybridSignatures.keygen()
        hsig = HybridSignatures.sign(sk["private"], b"hybrid-message")
        check("PQ hybrid signatures (Ed25519+ML-DSA-65): positive; tamper message/Ed25519/ML-DSA → fail",
              HybridSignatures.verify(sk["public"], b"hybrid-message", hsig)
              and not HybridSignatures.verify(sk["public"], b"other", hsig))
        bad_e = copy.deepcopy(hsig)
        bad_e["ed25519"] = bad_e["ed25519"][:-1] + bytes([bad_e["ed25519"][-1] ^ 1])
        bad_m = copy.deepcopy(hsig)
        bad_m["ml_dsa_65"] = bad_m["ml_dsa_65"][:-1] + bytes([bad_m["ml_dsa_65"][-1] ^ 1])
        check("PQ hybrid signature negative: подмена любого компонента → fail",
              not HybridSignatures.verify(sk["public"], b"hybrid-message", bad_e)
              and not HybridSignatures.verify(sk["public"], b"hybrid-message", bad_m))
    else:
        skip("PQ hybrid signatures", "OpenSSL ML-DSA-65 недоступен")

    # ---------------- broker hierarchical flow ----------------
    owner = Ed25519PrivateKey.generate()
    owner_pub = owner.public_key()
    root = derive_owner_root(b"test-passphrase", b"test-salt-16bytes") if argon2id_available() else os.urandom(32)
    broker = KeyBroker(root, owner_pub)
    p1 = broker.create_project("project:p1")
    p2 = broker.create_project("project:p2")
    check("broker: per-project DEK создан (p1/p2 различны), сырой DEK не возвращён",
          p1["key_id"] != p2["key_id"] and "dek" not in p1 and "key" not in p1)
    check("broker: audit project_created без raw/конвертов; repr redacted",
          all(e["event"] == "project_created" for e in broker.audit_events())
          and "redacted" in repr(broker))

    aprev, apub = x25519_keypair()
    apub_b = x25519_pub_bytes(apub)
    nonce = "grant-nonce-001"
    approval = approve_subkey(owner, project_id="project:p1", subject="agent:main",
                              scope=["read:archive"], ttl_seconds=60, nonce=nonce)
    issued = broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                 ttl_seconds=60, nonce=nonce, approval=approval,
                                 recipient_pub=apub_b)
    check("broker: owner-approved grant → только grant+envelope (algorithm), без raw/subkey",
          set(issued) == {"grant_id", "grant", "envelope", "algorithm"}
          and issued["algorithm"] == "x25519-hkdf-aes256gcm"
          and "subkey" not in str(issued).lower() and "secret" not in str(issued).lower())
    subkey = broker.use_grant(issued["grant_id"], issued["envelope"], aprev)
    check("broker: recipient unwraps scoped subkey (32 байта); grant_used audit",
          len(subkey) == 32 and any(e["event"] == "grant_used" for e in broker.audit_events()))
    audit_text = str(broker.audit_events())
    check("broker: audit не содержит raw subkey/DEK/envelope (нет секретов)",
          all("ephemeral_pub" not in str(e) and "ciphertext" not in str(e)
              and "wrapped" not in str(e).lower()
              and "salt" not in str(e).lower() for e in broker.audit_events())
          and hashlib.sha256(subkey).hexdigest()[:12] not in audit_text)

    # negative approvals/limits
    check("broker negative: нет approval → approval_required",
          expect_code(lambda: broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                                 ttl_seconds=60, nonce="n-no-app", approval={},
                                                 recipient_pub=apub_b), "approval_required"))
    bad_owner = Ed25519PrivateKey.generate()
    bad_sig_approval = approve_subkey(bad_owner, project_id="project:p1", subject="agent:main",
                                      scope=["read:archive"], ttl_seconds=60, nonce="n-bad-owner")
    check("broker negative: approval подписан чужим ключом → bad_owner_signature",
          expect_code(lambda: broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                                 ttl_seconds=60, nonce="n-bad-owner",
                                                 approval=bad_sig_approval,
                                                 recipient_pub=apub_b), "bad_owner_signature"))
    wrong_scope = approve_subkey(owner, project_id="project:p1", subject="agent:main",
                                 scope=["read:archive"], ttl_seconds=60, nonce="n-scope")
    check("broker negative: approval scope mismatch → approval_mismatch",
          expect_code(lambda: broker.issue_subkey("project:p1", "agent:main", ["write:archive"],
                                                 ttl_seconds=60, nonce="n-scope",
                                                 approval=wrong_scope, recipient_pub=apub_b),
                      "approval_mismatch"))
    expired_ap = approve_subkey(owner, project_id="project:p1", subject="agent:main",
                                scope=["read:archive"], ttl_seconds=60, nonce="n-expired",
                                expires_at=int(time.time()) - 10)
    check("broker negative: просроченный approval → approval_expired",
          expect_code(lambda: broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                                 ttl_seconds=60, nonce="n-expired",
                                                 approval=expired_ap, recipient_pub=apub_b),
                      "approval_expired"))
    check("broker negative: replay nonce → replay",
          expect_code(lambda: broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                                 ttl_seconds=60, nonce=nonce,
                                                 approval=approval, recipient_pub=apub_b), "replay"))
    other_rpriv, other_rpub = x25519_keypair()
    bad_env = copy.deepcopy(issued["envelope"])
    bad_env["ciphertext"] = bad_env["ciphertext"][:-1] + bytes([bad_env["ciphertext"][-1] ^ 1])
    check("broker negative: tampered envelope / wrong recipient → grant_unwrap_failed",
          expect_code(lambda: broker.use_grant(issued["grant_id"], bad_env, aprev), "grant_unwrap_failed")
          and expect_code(lambda: broker.use_grant(issued["grant_id"], issued["envelope"], other_rpriv),
                          "grant_unwrap_failed"))
    check("broker negative: неверный scope → scope_denied; неверный project → cross_project_denied",
          expect_code(lambda: broker.use_grant(issued["grant_id"], issued["envelope"], aprev,
                                               expected_scope="write:archive"), "scope_denied")
          and expect_code(lambda: broker.use_grant(issued["grant_id"], issued["envelope"], aprev,
                                                    expected_project="project:p2"), "cross_project_denied"))

    # cross-main delegation (project:p1 → project:p2) via wrapped grant; no raw keys
    xpriv, xpub = x25519_keypair()
    cp_approval = approve_subkey(owner, project_id="project:p1", subject="agent:p2-main",
                                 scope=["delegate:project:p2"], ttl_seconds=60,
                                 nonce="cross-001", target_project="project:p2")
    cross = broker.issue_subkey("project:p1", "agent:p2-main", ["delegate:project:p2"],
                                ttl_seconds=60, nonce="cross-001", approval=cp_approval,
                                recipient_pub=x25519_pub_bytes(xpub), target_project="project:p2")
    cross_key = broker.use_grant(cross["grant_id"], cross["envelope"], xpriv,
                                  expected_project="project:p1")
    check("cross-main delegation: owner approval + target_project → envelope; grant/use ok",
          len(cross_key) == 32 and cross["grant"]["target_project"] == "project:p2"
          and any(e["event"] == "cross_main_delegated" for e in broker.audit_events())
          and "delegate:project:p2" in cross["grant"]["scope"])
    bad_target_ap = approve_subkey(owner, project_id="project:p1", subject="agent:main",
                                   scope=["read:archive"], ttl_seconds=60, nonce="cross-bad",
                                   target_project="project:nope")
    check("cross-main negative: target_project несуществующий → bad_target_project",
          expect_code(lambda: broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                                 ttl_seconds=60, nonce="cross-bad",
                                                 approval=bad_target_ap, recipient_pub=apub_b,
                                                 target_project="project:nope"), "bad_target_project"))

    # revoke / rotate / expiry
    broker.revoke_grant(issued["grant_id"])
    check("revocation: use after revoke → revoked_or_unknown",
          expect_code(lambda: broker.use_grant(issued["grant_id"], issued["envelope"], aprev),
                      "revoked_or_unknown"))
    broker.rotate_project("project:p1")
    check("rotation: old grant после rotate → project_rotated_or_inactive",
          expect_code(lambda: broker.use_grant(cross["grant_id"], cross["envelope"], xpriv),
                      "project_rotated_or_inactive"))
    new_ap = approve_subkey(owner, project_id="project:p1", subject="agent:main",
                            scope=["read:archive"], ttl_seconds=60, nonce="after-rotate")
    new_issue = broker.issue_subkey("project:p1", "agent:main", ["read:archive"],
                                    ttl_seconds=60, nonce="after-rotate", approval=new_ap,
                                    recipient_pub=apub_b)
    check("rotation: новый grant работает с новой версией ключа; v2",
          broker.project_status("project:p1")["version"] == 2
          and len(broker.use_grant(new_issue["grant_id"], new_issue["envelope"], aprev)) == 32)
    expired_grant_ap = approve_subkey(owner, project_id="project:p2", subject="agent:main",
                                      scope=["read:archive"], ttl_seconds=1, nonce="ttl-1")
    short = broker.issue_subkey("project:p2", "agent:main", ["read:archive"], ttl_seconds=1,
                                nonce="ttl-1", approval=expired_grant_ap, recipient_pub=apub_b)
    check("grant negative: истёкший TTL → expired",
          expect_code(lambda: broker.use_grant(short["grant_id"], short["envelope"], aprev,
                                               now=time.time() + 5), "expired"))

    # ---------------- loopback TCP: envelope only, no raw key ----------------
    srv = BrokerTCPServer(broker).start()
    try:
        health = srv.request({"op": "health"})
        ap2 = approve_subkey(owner, project_id="project:p2", subject="agent:tcp",
                             scope=["read:archive"], ttl_seconds=60, nonce="tcp-001")
        resp = srv.request({"op": "issue_subkey", "project_id": "project:p2",
                            "subject": "agent:tcp", "scope": ["read:archive"], "ttl_seconds": 60,
                            "nonce": "tcp-001", "approval": ap2,
                            "recipient_pub": __import__("base64").b64encode(apub_b).decode()})
        tcp_key = broker.use_grant(resp["grant_id"], decode_envelope(resp["envelope"]), aprev)
        check("TCP loopback broker: health + issue_subkey → envelope; client unwrap; no raw key в ответе",
              health.get("ok") and resp.get("ok") and len(tcp_key) == 32
              and "subkey" not in str(resp).lower() and "ephemeral_pub" in resp["envelope"])
    finally:
        srv.close()

    # ---------------- docs presence / claims boundary ----------------
    docs = ROOT / "docs" / "CRYPTO-DESIGN.md"
    adr = ROOT / "docs" / "ADR-0068-crypto-hierarchy.md"
    check("docs/CRYPTO-DESIGN.md + ADR-0068 существуют; есть threat model/hierarchy/PQ/границы",
          docs.is_file() and adr.is_file()
          and "модель угроз" in docs.read_text(encoding="utf-8").lower()
          and "ML-KEM-768" in docs.read_text(encoding="utf-8")
          and "невозможно сломать" in docs.read_text(encoding="utf-8").lower())

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    for item in SKIPS:
        print(f"[SKIP] {item}")
    print(f"\nT-138: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}; skips: {len(SKIPS)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
