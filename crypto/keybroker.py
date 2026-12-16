"""T-138: key broker prototype — owner root → wrapped per-project DEK → scoped grants.

Прототип in-memory/temp: key-room/TPM/HSM/VBS/SEV не реализованы (см. docs).
Сырые ключи не пишутся в audit/ошибки/логи; конверты X25519+HKDF+AES-256-GCM.
TCP-сервер — только loopback, без TLS (не production). Это не гарантия
«невозможно сломать»: компромисс процесса/ядра/памяти остаётся в модели угроз.
"""
from __future__ import annotations

import base64
import json
import os
import secrets
import socket
import socketserver
import threading
import time
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from .primitives import (
    aes_gcm_decrypt, aes_gcm_encrypt, argon2id, ed25519_sign, ed25519_verify, hkdf,
    unwrap_for_recipient, wrap_for_recipient, x25519_priv_from_bytes, x25519_priv_bytes,
)


SCHEMA_APPROVAL = "herness.key-approval.v1"


class KeyBrokerError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def derive_owner_root(passphrase: bytes, salt: bytes, *, time_cost: int = 2,
                      memory_kib: int = 65536, parallelism: int = 1) -> bytes:
    """Argon2id (libargon2) → 32-байтный owner root. Root не печатать/не логировать."""
    return argon2id(passphrase, salt, time_cost=time_cost, memory_kib=memory_kib,
                    parallelism=parallelism, length=32)


def make_owner_approval(owner_priv: Ed25519PrivateKey, payload: dict) -> dict:
    body = {"schema": SCHEMA_APPROVAL, "payload": payload}
    sig = ed25519_sign(owner_priv, _canon(body))
    return {"schema": SCHEMA_APPROVAL, "payload": payload, "sig": _b64(sig)}


def _approval_payload(project_id: str, subject: str, scope: list[str], ttl_seconds: int,
                      nonce: str, *, approval_id: str | None = None,
                      target_project: str | None = None, expires_at: int | None = None) -> dict:
    return {"approval_id": approval_id or ("ap-" + secrets.token_hex(8)),
            "project_id": project_id, "subject": subject, "scope": list(scope),
            "ttl_seconds": int(ttl_seconds), "nonce": nonce,
            "target_project": target_project,
            "expires_at": int(expires_at if expires_at is not None else time.time() + 300)}


def approve_subkey(owner_priv: Ed25519PrivateKey, *, project_id: str, subject: str,
                   scope: list[str], ttl_seconds: int, nonce: str,
                   target_project: str | None = None, expires_at: int | None = None,
                   approval_id: str | None = None) -> dict:
    """Удобный helper: owner подписывает approval; приватный ключ не покидает caller."""
    payload = _approval_payload(project_id, subject, scope, ttl_seconds, nonce,
                                approval_id=approval_id, target_project=target_project,
                                expires_at=expires_at)
    return make_owner_approval(owner_priv, payload)


class KeyBroker:
    def __init__(self, owner_root: bytes, owner_pub: Ed25519PublicKey, *, now=time.time):
        if len(owner_root) != 32:
            raise ValueError("owner_root должен быть 32 байта")
        self._root = bytes(owner_root)
        self._owner_pub = owner_pub
        self._now = now
        self._projects: dict[str, dict] = {}
        self._grants: dict[str, dict] = {}
        self._seen_nonces: set[str] = set()
        self._seq = 0
        self._audit: list[dict] = []

    def __repr__(self) -> str:
        return "KeyBroker(<redacted>)"

    # ---- audit: только metadata, никогда ключи/конверты/approval ----
    def _audit_event(self, event: str, **fields) -> None:
        self._seq += 1
        rec = {"seq": self._seq, "event": event}
        for key in ("project_id", "key_id", "version", "grant_id", "subject", "reason"):
            if key in fields and fields[key] is not None:
                rec[key] = fields[key]
        self._audit.append(rec)

    def audit_events(self) -> list[dict]:
        return [dict(x) for x in self._audit]

    def _wrap_aad(self, project_id: str, version: int, key_id: str) -> bytes:
        return _canon({"schema": "herness.key-wrap.v1", "project_id": project_id,
                       "version": version, "key_id": key_id})

    def _kek(self, project_id: str, version: int, key_id: str, salt: bytes) -> bytes:
        return hkdf(self._root, salt=salt,
                    info=("herness/keybroker/dek-wrap/v1|" + project_id + "|"
                          + str(version) + "|" + key_id).encode())

    def create_project(self, project_id: str) -> dict:
        if not isinstance(project_id, str) or not project_id:
            raise KeyBrokerError("bad_project_id")
        if project_id in self._projects:
            raise KeyBrokerError("project_exists")
        key_id = "dek-" + secrets.token_hex(8)
        version = 1
        salt = os.urandom(16)
        dek = os.urandom(32)
        wrapped = aes_gcm_encrypt(self._kek(project_id, version, key_id, salt), dek,
                                  self._wrap_aad(project_id, version, key_id))
        self._projects[project_id] = {"project_id": project_id, "key_id": key_id,
                                      "version": version, "salt": salt, "wrapped": wrapped,
                                      "active": True}
        self._audit_event("project_created", project_id=project_id, key_id=key_id, version=version)
        return {"project_id": project_id, "key_id": key_id, "version": version,
                "status": "active"}

    def project_status(self, project_id: str) -> dict:
        p = self._projects.get(project_id)
        if not p:
            raise KeyBrokerError("no_project")
        return {"project_id": p["project_id"], "key_id": p["key_id"],
                "version": p["version"], "active": bool(p["active"])}

    def _current_dek(self, project_id: str) -> tuple[bytes, dict]:
        p = self._projects.get(project_id)
        if not p or not p["active"]:
            raise KeyBrokerError("no_active_project")
        try:
            dek = aes_gcm_decrypt(self._kek(project_id, p["version"], p["key_id"], p["salt"]),
                                  p["wrapped"], self._wrap_aad(project_id, p["version"], p["key_id"]))
        except Exception as exc:
            raise KeyBrokerError("dek_unwrap_failed") from exc
        if len(dek) != 32:
            raise KeyBrokerError("dek_bad_length")
        return dek, p

    def rotate_project(self, project_id: str) -> dict:
        p = self._projects.get(project_id)
        if not p:
            raise KeyBrokerError("no_project")
        version = p["version"] + 1
        key_id = "dek-" + secrets.token_hex(8)
        salt = os.urandom(16)
        dek = os.urandom(32)
        wrapped = aes_gcm_encrypt(self._kek(project_id, version, key_id, salt), dek,
                                  self._wrap_aad(project_id, version, key_id))
        p.update({"key_id": key_id, "version": version, "salt": salt,
                  "wrapped": wrapped, "active": True})
        # старые grants становятся недействительными через version check
        self._audit_event("project_rotated", project_id=project_id, key_id=key_id, version=version)
        return {"project_id": project_id, "key_id": key_id, "version": version,
                "status": "active"}

    def _verify_approval(self, approval: dict, *, project_id: str, subject: str,
                         scope: list[str], ttl_seconds: int, nonce: str,
                         target_project: str | None, now: float) -> dict:
        if not isinstance(approval, dict) or approval.get("schema") != SCHEMA_APPROVAL:
            raise KeyBrokerError("approval_required")
        payload = approval.get("payload")
        if not isinstance(payload, dict):
            raise KeyBrokerError("bad_approval")
        try:
            sig = base64.b64decode(str(approval.get("sig", "")), validate=True)
        except Exception as exc:
            raise KeyBrokerError("bad_approval") from exc
        if not ed25519_verify(self._owner_pub, _canon({"schema": SCHEMA_APPROVAL, "payload": payload}), sig):
            raise KeyBrokerError("bad_owner_signature")
        if payload.get("expires_at", 0) <= now:
            raise KeyBrokerError("approval_expired")
        if payload.get("project_id") != project_id or payload.get("subject") != subject:
            raise KeyBrokerError("approval_mismatch")
        if payload.get("scope") != list(scope) or payload.get("ttl_seconds") != int(ttl_seconds):
            raise KeyBrokerError("approval_mismatch")
        if payload.get("nonce") != nonce or payload.get("target_project") != target_project:
            raise KeyBrokerError("approval_mismatch")
        return payload

    def issue_subkey(self, project_id: str, subject: str, scope: list[str], *,
                     ttl_seconds: int, nonce: str, approval: dict,
                     recipient_pub: bytes, target_project: str | None = None,
                     now: float | None = None) -> dict:
        """Owner approval → деривация subkey из project DEK → envelope получателю.

        Возвращаются только grant metadata + X25519-AES-GCM envelope; сырой subkey
        и DEK не возвращаются. Повтор nonce — отказ. target_project — cross-main
        делегирование (grant привязан к version/key_id исходного проекта).
        """
        now = self._now() if now is None else now
        if not isinstance(scope, list) or not all(isinstance(x, str) and x for x in scope):
            raise KeyBrokerError("bad_scope")
        if not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
            raise KeyBrokerError("bad_ttl")
        if nonce in self._seen_nonces:
            raise KeyBrokerError("replay")
        payload = self._verify_approval(approval, project_id=project_id, subject=subject,
                                        scope=scope, ttl_seconds=ttl_seconds, nonce=nonce,
                                        target_project=target_project, now=now)
        dek, p = self._current_dek(project_id)
        if target_project is not None:
            if target_project == project_id or target_project not in self._projects:
                raise KeyBrokerError("bad_target_project")
        grant_id = "grant-" + secrets.token_hex(8)
        expires_at = int(min(now + ttl_seconds, payload["expires_at"]))
        grant = {"grant_id": grant_id, "project_id": project_id, "target_project": target_project,
                 "subject": subject, "scope": list(scope), "key_id": p["key_id"],
                 "version": p["version"], "expires_at": expires_at,
                 "approval_id": payload.get("approval_id"), "revoked": False}
        salt = os.urandom(16)
        subkey = hkdf(dek, salt=salt,
                      info=("herness/subkey/v1|" + project_id + "|" + p["key_id"] + "|"
                            + str(p["version"]) + "|" + subject + "|"
                            + ",".join(scope) + "|" + grant_id + "|" + nonce).encode())
        envelope = wrap_for_recipient(subkey, recipient_pub, aad=_canon(grant))
        self._grants[grant_id] = grant
        self._seen_nonces.add(nonce)
        event = "cross_main_delegated" if target_project else "subkey_issued"
        self._audit_event(event, project_id=project_id, key_id=p["key_id"], version=p["version"],
                          grant_id=grant_id, subject=subject)
        return {"grant_id": grant_id, "grant": dict(grant), "envelope": envelope,
                "algorithm": "x25519-hkdf-aes256gcm"}

    def use_grant(self, grant_id: str, envelope: dict, recipient_priv,
                  *, now: float | None = None, expected_scope: str | None = None,
                  expected_project: str | None = None) -> bytes:
        """Проверяет grant/отзыв/срок/версию и локально расшифровывает subkey.

        Возвращает subkey вызывающему in-process (не логируется). Отзыв после
        выдачи не стирает уже полученный ключ — ротация/короткий TTL обязательны.
        """
        now = self._now() if now is None else now
        g = self._grants.get(grant_id)
        if not g or g.get("revoked"):
            raise KeyBrokerError("revoked_or_unknown")
        if now >= g["expires_at"]:
            raise KeyBrokerError("expired")
        p = self._projects.get(g["project_id"])
        if not p or not p["active"] or p["version"] != g["version"] or p["key_id"] != g["key_id"]:
            raise KeyBrokerError("project_rotated_or_inactive")
        if expected_scope is not None and expected_scope not in g["scope"]:
            raise KeyBrokerError("scope_denied")
        if expected_project is not None and expected_project != g["project_id"]:
            raise KeyBrokerError("cross_project_denied")
        try:
            subkey = unwrap_for_recipient(recipient_priv, envelope, aad=_canon(g))
        except Exception as exc:
            raise KeyBrokerError("grant_unwrap_failed") from exc
        if len(subkey) != 32:
            raise KeyBrokerError("grant_bad_key")
        self._audit_event("grant_used", project_id=g["project_id"], grant_id=grant_id,
                          subject=g["subject"])
        return subkey

    def revoke_grant(self, grant_id: str, reason: str = "owner_revoke") -> dict:
        g = self._grants.get(grant_id)
        if not g:
            raise KeyBrokerError("unknown_grant")
        g["revoked"] = True
        self._audit_event("grant_revoked", project_id=g["project_id"], grant_id=grant_id,
                          subject=g["subject"], reason=reason)
        return {"grant_id": grant_id, "revoked": True}


class _BrokerHandler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            line = self.rfile.readline(65536)
            req = json.loads(line.decode("utf-8"))
            out = _dispatch_tcp(self.server.broker, req)
        except Exception:
            out = {"ok": False, "error": "bad_request"}
        try:
            self.wfile.write((json.dumps(out, ensure_ascii=False) + "\n").encode("utf-8"))
        except Exception:
            pass


def _dispatch_tcp(broker: KeyBroker, req: dict) -> dict:
    op = req.get("op")
    try:
        if op == "health":
            return {"ok": True, "service": "herness.keybroker.v0", "transport": "loopback-only"}
        if op == "status":
            return {"ok": True, **broker.project_status(req.get("project_id", ""))}
        if op == "issue_subkey":
            recipient_pub = base64.b64decode(req["recipient_pub"], validate=True)
            res = broker.issue_subkey(
                req["project_id"], req["subject"], req.get("scope", []),
                ttl_seconds=int(req["ttl_seconds"]), nonce=req["nonce"],
                approval=req["approval"], recipient_pub=recipient_pub,
                target_project=req.get("target_project"))
            env = res["envelope"]
            env = {"v": env["v"], "alg": env["alg"],
                   "ephemeral_pub": base64.b64encode(env["ephemeral_pub"]).decode(),
                   "nonce": base64.b64encode(env["nonce"]).decode(),
                   "ciphertext": base64.b64encode(env["ciphertext"]).decode()}
            return {"ok": True, "grant_id": res["grant_id"], "grant": res["grant"],
                    "envelope": env, "algorithm": res["algorithm"]}
        if op == "revoke_grant":
            return {"ok": True, **broker.revoke_grant(req["grant_id"], req.get("reason", "owner_revoke"))}
        return {"ok": False, "error": "unsupported_op"}
    except KeyBrokerError as exc:
        return {"ok": False, "error": exc.code}
    except Exception:
        return {"ok": False, "error": "bad_request"}


class BrokerTCPServer:
    """Loopback-only JSON-lines TCP (без TLS) для issue/revoke; ключи — только envelopes.

    Не production: нет TLS/аутентификации транспорта; защита — owner-signed approval
    и локальность. Key-room/сеть/LLM-изоляция — организационная мера, не этот класс.
    """

    def __init__(self, broker: KeyBroker, host: str = "127.0.0.1", port: int = 0):
        if host not in ("127.0.0.1", "localhost"):
            raise ValueError("only loopback")
        self._server = socketserver.ThreadingTCPServer((host, port), _BrokerHandler)
        self._server.daemon_threads = True
        self._server.broker = broker
        self.host, self.port = self._server.server_address[:2]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def close(self):
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def request(self, obj: dict) -> dict:
        with socket.create_connection((self.host, self.port), timeout=10) as sock:
            sock.sendall((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
            data = b""
            while not data.endswith(b"\n"):
                chunk = sock.recv(65536)
                if not chunk:
                    break
                data += chunk
            return json.loads(data.decode("utf-8"))


def decode_envelope(env: dict) -> dict:
    return {"v": env["v"], "alg": env["alg"],
            "ephemeral_pub": base64.b64decode(env["ephemeral_pub"]),
            "nonce": base64.b64decode(env["nonce"]),
            "ciphertext": base64.b64decode(env["ciphertext"])}
