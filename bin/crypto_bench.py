"""T-138: honest microbenchmarks for crypto/key-hierarchy lab prototype.

    python3 bin/crypto_bench.py --json-out lab/tasks/T-138-bench.json

Один хост/WSL, без pinning/частоты; p95 — квантиль по отсортированным samples
(ближайший индекс). PQ через OpenSSL CLI включает процесс/временные файлы — это
не скорость библиотеки. Никаких ключей/секретов в выводе. Не production-замер.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from crypto.keybroker import KeyBroker, approve_subkey  # noqa: E402
from crypto.primitives import (  # noqa: E402
    HybridSignatures, aes_gcm_decrypt, aes_gcm_encrypt, argon2id, argon2id_available,
    hkdf, hybrid_kem_decapsulate_with_public, hybrid_kem_encapsulate_wrap,
    hybrid_kem_keygen, pq_kem_available, pq_sig_available, unwrap_for_recipient,
    wrap_for_recipient, x25519_keypair, x25519_pub_bytes, xchacha_decrypt,
    xchacha_encrypt,
)


def _stats(samples_ns: list[int]) -> dict:
    s = sorted(samples_ns)
    p95 = s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]
    return {"n": len(s), "median_ms": round(statistics.median(s) / 1e6, 4),
            "p95_ms": round(p95 / 1e6, 4), "min_ms": round(s[0] / 1e6, 4)}


def _timed(fn, reps: int):
    ss = []
    for _ in range(reps):
        t0 = time.perf_counter_ns()
        fn()
        ss.append(time.perf_counter_ns() - t0)
    return _stats(ss)


def _aead_bench(size: int, reps: int) -> dict:
    key = os.urandom(32)
    msg = os.urandom(size)
    out = {"bytes": size}
    try:
        encs = []
        for _ in range(reps):
            t0 = time.perf_counter_ns()
            r = aes_gcm_encrypt(key, msg, b"bench")
            encs.append(time.perf_counter_ns() - t0)
        out["aes_256_gcm_encrypt"] = _stats(encs)
        r = aes_gcm_encrypt(key, msg, b"bench")
        decs = []
        for _ in range(reps):
            t0 = time.perf_counter_ns()
            aes_gcm_decrypt(key, r, b"bench")
            decs.append(time.perf_counter_ns() - t0)
        out["aes_256_gcm_decrypt"] = _stats(decs)
        out["aes_256_gcm_encrypt_mb_s"] = round(size / (1e6 * out["aes_256_gcm_encrypt"]["median_ms"] / 1000), 2) if out["aes_256_gcm_encrypt"]["median_ms"] else None
    except Exception as exc:
        out["aes_error"] = type(exc).__name__
    try:
        xenc = []
        for _ in range(reps):
            t0 = time.perf_counter_ns()
            x = xchacha_encrypt(key, msg, b"bench")
            xenc.append(time.perf_counter_ns() - t0)
        out["xchacha20_poly1305_encrypt"] = _stats(xenc)
        xdecs = []
        for _ in range(reps):
            t0 = time.perf_counter_ns()
            xchacha_decrypt(key, x, b"bench")
            xdecs.append(time.perf_counter_ns() - t0)
        out["xchacha20_poly1305_decrypt"] = _stats(xdecs)
        out["xchacha20_poly1305_encrypt_mb_s"] = round(size / (1e6 * out["xchacha20_poly1305_encrypt"]["median_ms"] / 1000), 2) if out["xchacha20_poly1305_encrypt"]["median_ms"] else None
    except Exception as exc:
        out["xchacha_error"] = type(exc).__name__
    return out


def _startup(expr: str) -> dict:
    samples = []
    for _ in range(5):
        t0 = time.perf_counter_ns()
        subprocess.run([sys.executable, "-c", expr], capture_output=True, timeout=30)
        samples.append(time.perf_counter_ns() - t0)
    return _stats(samples)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out", default="")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    t_start = time.time()
    out = {"schema": "herness.crypto-bench.v1", "task": "T-138",
           "env": {"platform": platform.platform(), "python": sys.version.split()[0],
                   "machine": platform.machine(), "cpu_count": os.cpu_count(),
                   "cryptography": __import__("cryptography").__version__,
                   "openssl": subprocess.run(["openssl", "version"], capture_output=True,
                                             text=True).stdout.strip(),
                   "argon2_available": argon2id_available(), "pq_kem": pq_kem_available(),
                   "pq_sig": pq_sig_available(),
                   "note": "one host/WSL, no pinning; PQ via OpenSSL CLI includes process/tempfile; not production"},
           "aead": {}}
    for size, reps in ((64, 1000 if args.quick else 3000), (4096, 400 if args.quick else 1500),
                       (1024 * 1024, 15 if args.quick else 60)):
        out["aead"][str(size)] = _aead_bench(size, reps)
    key = os.urandom(32)
    r = wrap_for_recipient(b"x" * 32, x25519_pub_bytes(x25519_keypair()[1]), b"bench")
    priv = x25519_keypair()[0]
    # benchmark wrap/unwrap on valid recipient
    rpriv, rpub = x25519_keypair()
    rpub_b = x25519_pub_bytes(rpub)
    out["wrap_unwrap"] = {
        "wrap_x25519_hkdf_aesgcm": _timed(lambda: wrap_for_recipient(b"x" * 32, rpub_b, b"g"), 300 if not args.quick else 100),
        "unwrap_x25519_hkdf_aesgcm": _timed(lambda: unwrap_for_recipient(rpriv, wrap_for_recipient(b"x" * 32, rpub_b, b"g"), b"g"), 100 if not args.quick else 30),
        "note": "unwrap sample включает wrap внутри пары; вычитать wrap отдельно нельзя — отчет честный по паре",
    }
    ikm = os.urandom(32)
    out["hkdf"] = {"hkdf_sha256_32": _timed(lambda: hkdf(ikm, b"salt", b"info", 32), 1000 if not args.quick else 200)}
    if argon2id_available():
        out["argon2id_64mib_t2_p1"] = _timed(
            lambda: argon2id(b"bench-pass", b"bench-salt", time_cost=2, memory_kib=65536, parallelism=1),
            3)
    else:
        out["argon2id_64mib_t2_p1"] = {"skipped": "libargon2 unavailable"}
    out["startup"] = {
        "python_baseline": _startup("pass"),
        "python_import_cryptography": _startup("import cryptography"),
        "python_import_crypto_primitives": _startup("import crypto.primitives"),
    }
    # key broker: create_project, issue_subkey, use_grant (all temp/in-memory; keys not output)
    owner = Ed25519PrivateKey.generate()
    broker = KeyBroker(os.urandom(32), owner.public_key())
    broker.create_project("bench:p")
    kpriv, kpub = x25519_keypair()
    kpub_b = x25519_pub_bytes(kpub)
    def issue_once(i):
        n = f"bench-nonce-{i}"
        ap_obj = approve_subkey(owner, project_id="bench:p", subject="agent:bench",
                                scope=["read:archive"], ttl_seconds=600, nonce=n)
        g = broker.issue_subkey("bench:p", "agent:bench", ["read:archive"], ttl_seconds=600,
                                nonce=n, approval=ap_obj, recipient_pub=kpub_b)
        broker.use_grant(g["grant_id"], g["envelope"], kpriv)
    out["keybroker_issue_use_pair"] = _timed(lambda: issue_once(time.monotonic_ns()), 50 if args.quick else 100)
    out["keybroker_note"] = "issue+use pair включает Ed25519 approval verify, X25519 wrap/unwrap/HKDF/AES; in-memory/temp, не CPU-сертификация"
    if pq_kem_available():
        kp = hybrid_kem_keygen()
        def kem_once():
            ct = hybrid_kem_encapsulate_wrap(kp["public"])
            hybrid_kem_decapsulate_with_public(kp["private"], ct, kp["public"]["mlkem768"])
        out["pq_hybrid_kem_x25519_mlkem768_encap_decap"] = _timed(kem_once, 5)
        out["pq_hybrid_kem_note"] = "OpenSSL 3.5 CLI subprocess + temp PEM/ct/ss; включает process/tempfile overhead, не throughput библиотеки"
    if pq_sig_available():
        sk = HybridSignatures.keygen()
        def hs_once():
            sig = HybridSignatures.sign(sk["private"], b"bench-message")
            HybridSignatures.verify(sk["public"], b"bench-message", sig)
        out["pq_hybrid_sign_verify_ed25519_mldsa65"] = _timed(hs_once, 5)
        out["pq_hybrid_sign_note"] = "OpenSSL CLI subprocess + temp files; включает overhead, не throughput библиотеки"
    out["elapsed_s"] = round(time.time() - t_start, 2)
    out["boundary"] = ("microbenchmark on one host/WSL; no pinning/frequency lock; p95 nearest-rank; "
                       "not certification/FIPS/HSM; PQ CLI timings include process startup; no keys included")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
