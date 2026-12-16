"""T-138: обёртки над проверенными библиотеками (не самописная криптография).

AES-256-GCM / HKDF / Ed25519 / X25519 — Python cryptography; XChaCha20-Poly1305 —
libsodium через ctypes; Argon2id — libargon2 через ctypes; ML-KEM-768 / ML-DSA-65 —
OpenSSL 3.5 CLI (pkeyutl/genpkey), только если доступны. Private keys не логируются,
не печатаются и не сохраняются вне tempfile (удаляются). Это lab-прототип, не
production/FIPS/HSM/PQ-сертификация.
"""
from __future__ import annotations

import base64
import ctypes
import ctypes.util
import functools
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


class PrimitiveUnavailable(RuntimeError):
    """Нужная проверенная библиотека/алгоритм недоступны в этом окружении."""


def _need(condition: bool, what: str) -> None:
    if not condition:
        raise PrimitiveUnavailable(what)


# --- AEAD ---

def aes_gcm_encrypt(key: bytes, plaintext: bytes, aad: bytes = b"") -> dict:
    _need(len(key) == 32, "AES-256-GCM: нужен 32-байтный ключ")
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad or None)
    return {"alg": "aes-256-gcm", "nonce": nonce, "ciphertext": ciphertext}


def aes_gcm_decrypt(key: bytes, record: dict, aad: bytes = b"") -> bytes:
    if record.get("alg") != "aes-256-gcm":
        raise ValueError("неверный алгоритм")
    return AESGCM(key).decrypt(record["nonce"], record["ciphertext"], aad or None)


@functools.lru_cache(maxsize=1)
def _sodium():
    name = ctypes.util.find_library("sodium") or "libsodium.so.23"
    try:
        lib = ctypes.CDLL(name)
    except OSError as exc:
        raise PrimitiveUnavailable("libsodium не найдена") from exc
    for fn in ("crypto_aead_xchacha20poly1305_ietf_encrypt",
               "crypto_aead_xchacha20poly1305_ietf_decrypt"):
        if not hasattr(lib, fn):
            raise PrimitiveUnavailable("libsodium: нет xchacha20poly1305")
    lib.crypto_aead_xchacha20poly1305_ietf_encrypt.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulonglong), ctypes.c_void_p,
        ctypes.c_ulonglong, ctypes.c_void_p, ctypes.c_ulonglong,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    lib.crypto_aead_xchacha20poly1305_ietf_encrypt.restype = ctypes.c_int
    lib.crypto_aead_xchacha20poly1305_ietf_decrypt.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulonglong), ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_ulonglong, ctypes.c_void_p, ctypes.c_ulonglong,
        ctypes.c_void_p, ctypes.c_void_p]
    lib.crypto_aead_xchacha20poly1305_ietf_decrypt.restype = ctypes.c_int
    return lib


def xchacha_encrypt(key: bytes, plaintext: bytes, aad: bytes = b"") -> dict:
    _need(len(key) == 32, "XChaCha20-Poly1305: нужен 32-байтный ключ")
    lib = _sodium()
    nonce = os.urandom(24)
    out = ctypes.create_string_buffer(len(plaintext) + 16)
    out_len = ctypes.c_ulonglong(0)
    ad = aad or b""
    rc = lib.crypto_aead_xchacha20poly1305_ietf_encrypt(
        out, ctypes.byref(out_len), plaintext, ctypes.c_ulonglong(len(plaintext)),
        ad, ctypes.c_ulonglong(len(ad)), None, nonce, key)
    if rc != 0:
        raise RuntimeError("libsodium encrypt failed")
    return {"alg": "xchacha20-poly1305", "nonce": nonce, "ciphertext": out.raw[:out_len.value]}


def xchacha_decrypt(key: bytes, record: dict, aad: bytes = b"") -> bytes:
    if record.get("alg") != "xchacha20-poly1305":
        raise ValueError("неверный алгоритм")
    lib = _sodium()
    c = record["ciphertext"]
    out = ctypes.create_string_buffer(max(0, len(c) - 16))
    out_len = ctypes.c_ulonglong(0)
    ad = aad or b""
    rc = lib.crypto_aead_xchacha20poly1305_ietf_decrypt(
        out, ctypes.byref(out_len), None, c, ctypes.c_ulonglong(len(c)),
        ad, ctypes.c_ulonglong(len(ad)), record["nonce"], key)
    if rc != 0:
        raise ValueError("XChaCha20-Poly1305: authentication failed")
    return out.raw[:out_len.value]


# --- KDF ---

def hkdf(ikm: bytes, salt: bytes, info: bytes, length: int = 32) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt or None,
                info=info).derive(ikm)


@functools.lru_cache(maxsize=1)
def _argon2_lib():
    name = ctypes.util.find_library("argon2") or "libargon2.so.1"
    try:
        lib = ctypes.CDLL(name)
    except OSError as exc:
        raise PrimitiveUnavailable("libargon2 не найдена") from exc
    if not hasattr(lib, "argon2id_hash_raw"):
        raise PrimitiveUnavailable("libargon2: нет argon2id_hash_raw")
    lib.argon2id_hash_raw.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
                                      ctypes.c_void_p, ctypes.c_size_t,
                                      ctypes.c_void_p, ctypes.c_size_t,
                                      ctypes.c_void_p, ctypes.c_size_t]
    lib.argon2id_hash_raw.restype = ctypes.c_int
    return lib


def argon2id(password: bytes, salt: bytes, *, time_cost: int = 2,
             memory_kib: int = 65536, parallelism: int = 1, length: int = 32) -> bytes:
    _need(len(salt) >= 8, "Argon2id: salt >= 8 байт")
    lib = _argon2_lib()
    out = ctypes.create_string_buffer(length)
    rc = lib.argon2id_hash_raw(time_cost, memory_kib, parallelism,
                               password, len(password), salt, len(salt), out, length)
    if rc != 0:
        raise RuntimeError(f"Argon2id failed (code {rc})")
    return out.raw


def argon2id_available() -> bool:
    try:
        _argon2_lib()
        return True
    except PrimitiveUnavailable:
        return False


# --- Ed25519 (T-141 capability primitive; выбран и для owner approvals) ---

def ed25519_keypair():
    priv = Ed25519PrivateKey.generate()
    return priv, priv.public_key()


def ed25519_sign(priv: Ed25519PrivateKey, message: bytes) -> bytes:
    return priv.sign(message)


def ed25519_verify(pub: Ed25519PublicKey, message: bytes, signature: bytes) -> bool:
    try:
        pub.verify(signature, message)
        return True
    except Exception:
        return False


# --- X25519 key wrapping (не сырые ключи в API/логах) ---

def x25519_keypair():
    priv = X25519PrivateKey.generate()
    return priv, priv.public_key()


def x25519_pub_bytes(pub: X25519PublicKey) -> bytes:
    return pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def x25519_priv_from_bytes(data: bytes) -> X25519PrivateKey:
    return X25519PrivateKey.from_private_bytes(data)


def x25519_priv_bytes(priv: X25519PrivateKey) -> bytes:
    return priv.private_bytes(serialization.Encoding.Raw,
                              serialization.PrivateFormat.Raw,
                              serialization.NoEncryption())


def wrap_for_recipient(plaintext_key: bytes, recipient_pub: bytes, aad: bytes = b"") -> dict:
    """X25519 ECDH → HKDF-SHA256 → AES-256-GCM; возвращается только конверт."""
    recipient = X25519PublicKey.from_public_bytes(recipient_pub)
    eph_priv, eph_pub = x25519_keypair()
    shared = eph_priv.exchange(recipient)
    ep = x25519_pub_bytes(eph_pub)
    key = hkdf(shared, salt=ep + recipient_pub, info=b"herness/keywrap/x25519-hkdf/v1")
    rec = aes_gcm_encrypt(key, plaintext_key, aad)
    return {"v": 1, "alg": "x25519-hkdf-aes256gcm", "ephemeral_pub": ep,
            "nonce": rec["nonce"], "ciphertext": rec["ciphertext"]}


def unwrap_for_recipient(recipient_priv: X25519PrivateKey, envelope: dict,
                         aad: bytes = b"") -> bytes:
    if envelope.get("alg") != "x25519-hkdf-aes256gcm":
        raise ValueError("неверный формат конверта")
    ep = envelope["ephemeral_pub"]
    eph_pub = X25519PublicKey.from_public_bytes(ep)
    shared = recipient_priv.exchange(eph_pub)
    recipient_pub = x25519_pub_bytes(recipient_priv.public_key())
    key = hkdf(shared, salt=ep + recipient_pub, info=b"herness/keywrap/x25519-hkdf/v1")
    return aes_gcm_decrypt(key, {"alg": "aes-256-gcm", "nonce": envelope["nonce"],
                                 "ciphertext": envelope["ciphertext"]}, aad)


# --- PQ primitives via OpenSSL 3.5 CLI (vetted implementation; no own ML-KEM/ML-DSA) ---

def _openssl(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["openssl", *args], cwd=cwd, capture_output=True, timeout=60)


def openssl_has(alg: str, list_arg: str) -> bool:
    try:
        out = subprocess.run(["openssl", "list", list_arg], capture_output=True,
                             text=True, timeout=15)
        return out.returncode == 0 and alg in out.stdout
    except Exception:
        return False


def pq_kem_available() -> bool:
    return openssl_has("ML-KEM-768", "-kem-algorithms")


def pq_sig_available() -> bool:
    return openssl_has("ML-DSA-65", "-signature-algorithms")


class MLKEM768:
    """OpenSSL 3.5 ML-KEM-768 (FIPS 203). Private key — PEM bytes только в памяти."""

    @staticmethod
    def keygen() -> dict:
        _need(pq_kem_available(), "OpenSSL ML-KEM-768 недоступен")
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            p = d / "priv.pem"
            pub = d / "pub.pem"
            os.chmod(d, 0o700)
            r = _openssl("genpkey", "-algorithm", "ML-KEM-768", "-out", str(p), cwd=d)
            if r.returncode != 0:
                raise RuntimeError("ML-KEM keygen failed")
            r = _openssl("pkey", "-in", str(p), "-pubout", "-out", str(pub), cwd=d)
            if r.returncode != 0:
                raise RuntimeError("ML-KEM public key failed")
            return {"private": p.read_bytes(), "public": pub.read_bytes()}

    @staticmethod
    def encapsulate(public_pem: bytes) -> dict:
        _need(pq_kem_available(), "OpenSSL ML-KEM-768 недоступен")
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            os.chmod(d, 0o700)
            pub = d / "pub.pem"
            ct = d / "ct.bin"
            ss = d / "ss.bin"
            pub.write_bytes(public_pem)
            r = _openssl("pkeyutl", "-encap", "-inkey", str(pub), "-pubin",
                         "-out", str(ct), "-secret", str(ss), cwd=d)
            if r.returncode != 0:
                raise RuntimeError("ML-KEM encapsulate failed")
            return {"ciphertext": ct.read_bytes(), "shared_secret": ss.read_bytes()}

    @staticmethod
    def decapsulate(private_pem: bytes, ciphertext: bytes) -> bytes:
        _need(pq_kem_available(), "OpenSSL ML-KEM-768 недоступен")
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            os.chmod(d, 0o700)
            priv = d / "priv.pem"
            ct = d / "ct.bin"
            ss = d / "ss.bin"
            priv.write_bytes(private_pem)
            ct.write_bytes(ciphertext)
            r = _openssl("pkeyutl", "-decap", "-inkey", str(priv),
                         "-in", str(ct), "-out", str(ss), cwd=d)
            if r.returncode != 0:
                raise ValueError("ML-KEM decapsulate failed")
            return ss.read_bytes()


def hybrid_kem_keygen() -> dict:
    """X25519 + ML-KEM-768; public пригоден для передачи, private — только память."""
    x_priv, x_pub = x25519_keypair()
    ml = MLKEM768.keygen()
    return {"private": {"x25519": x_priv, "mlkem768": ml["private"]},
            "public": {"x25519": x25519_pub_bytes(x_pub), "mlkem768": ml["public"]}}


def _hybrid_key(x_ss: bytes, ml_ss: bytes, transcript: bytes) -> bytes:
    salt = hashlib.sha256(transcript).digest()
    return hkdf(x_ss + ml_ss, salt=salt, info=b"herness/hybrid-kem/x25519-mlkem768/v1")


def hybrid_kem_encapsulate(public: dict) -> dict:
    x_priv, x_pub = x25519_keypair()
    x_ss = x_priv.exchange(X25519PublicKey.from_public_bytes(public["x25519"]))
    ml = MLKEM768.encapsulate(public["mlkem768"])
    transcript = (x25519_pub_bytes(x_pub) + public["x25519"] + public["mlkem768"]
                  + ml["ciphertext"])
    return {"x25519_ephemeral": x25519_pub_bytes(x_pub),
            "mlkem768_ciphertext": ml["ciphertext"],
            "key": _hybrid_key(x_ss, ml["shared_secret"], transcript)}


def hybrid_kem_decapsulate_with_public(private: dict, ciphertext: dict, mlkem_public_pem: bytes) -> bytes:
    x_priv = private["x25519"]
    x_ss = x_priv.exchange(X25519PublicKey.from_public_bytes(ciphertext["x25519_ephemeral"]))
    ml_ss = MLKEM768.decapsulate(private["mlkem768"], ciphertext["mlkem768_ciphertext"])
    transcript = (ciphertext["x25519_ephemeral"] + x25519_pub_bytes(x_priv.public_key())
                  + mlkem_public_pem + ciphertext["mlkem768_ciphertext"])
    return _hybrid_key(x_ss, ml_ss, transcript)


def hybrid_kem_encapsulate_wrap(public: dict) -> dict:
    """Как encapsulate, но конверт содержит mlkem pub для decap transcript."""
    enc = hybrid_kem_encapsulate(public)
    enc["mlkem768_public"] = public["mlkem768"]
    return enc


class MLDSA65:
    @staticmethod
    def keygen() -> dict:
        _need(pq_sig_available(), "OpenSSL ML-DSA-65 недоступен")
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            os.chmod(d, 0o700)
            priv = d / "priv.pem"
            pub = d / "pub.pem"
            r = _openssl("genpkey", "-algorithm", "ML-DSA-65", "-out", str(priv), cwd=d)
            if r.returncode != 0:
                raise RuntimeError("ML-DSA keygen failed")
            r = _openssl("pkey", "-in", str(priv), "-pubout", "-out", str(pub), cwd=d)
            if r.returncode != 0:
                raise RuntimeError("ML-DSA public key failed")
            return {"private": priv.read_bytes(), "public": pub.read_bytes()}

    @staticmethod
    def sign(private_pem: bytes, message: bytes) -> bytes:
        _need(pq_sig_available(), "OpenSSL ML-DSA-65 недоступен")
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            os.chmod(d, 0o700)
            priv = d / "priv.pem"
            msg = d / "msg.bin"
            sig = d / "sig.bin"
            priv.write_bytes(private_pem)
            msg.write_bytes(message)
            r = _openssl("pkeyutl", "-sign", "-rawin", "-inkey", str(priv),
                         "-in", str(msg), "-out", str(sig), cwd=d)
            if r.returncode != 0:
                raise RuntimeError("ML-DSA sign failed")
            return sig.read_bytes()

    @staticmethod
    def verify(public_pem: bytes, message: bytes, signature: bytes) -> bool:
        if not pq_sig_available():
            return False
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            os.chmod(d, 0o700)
            pub = d / "pub.pem"
            msg = d / "msg.bin"
            sig = d / "sig.bin"
            pub.write_bytes(public_pem)
            msg.write_bytes(message)
            sig.write_bytes(signature)
            r = _openssl("pkeyutl", "-verify", "-pubin", "-inkey", str(pub), "-rawin",
                         "-in", str(msg), "-sigfile", str(sig), cwd=d)
            return r.returncode == 0


class HybridSignatures:
    """Ed25519 + ML-DSA-65: verify only if both verify (conservative hybrid)."""

    @staticmethod
    def keygen() -> dict:
        epriv, epub = ed25519_keypair()
        ml = MLDSA65.keygen()
        return {"private": {"ed25519": epriv, "ml_dsa_65": ml["private"]},
                "public": {"ed25519": epub.public_bytes(serialization.Encoding.Raw,
                                                       serialization.PublicFormat.Raw),
                           "ml_dsa_65": ml["public"]}}

    @staticmethod
    def sign(private: dict, message: bytes) -> dict:
        return {"alg": "ed25519+ml-dsa-65",
                "ed25519": ed25519_sign(private["ed25519"], message),
                "ml_dsa_65": MLDSA65.sign(private["ml_dsa_65"], message)}

    @staticmethod
    def verify(public: dict, message: bytes, signature: dict) -> bool:
        if signature.get("alg") != "ed25519+ml-dsa-65":
            return False
        try:
            ep = Ed25519PublicKey.from_public_bytes(public["ed25519"])
            ed_ok = ed25519_verify(ep, message, signature["ed25519"])
            ml_ok = MLDSA65.verify(public["ml_dsa_65"], message, signature["ml_dsa_65"])
            return bool(ed_ok and ml_ok)
        except Exception:
            return False


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def unb64(text: str) -> bytes:
    return base64.b64decode(text)
