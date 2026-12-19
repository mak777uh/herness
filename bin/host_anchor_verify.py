#!/usr/bin/env python3
"""host_anchor_verify — standalone host-side verifier for T-402/T-309.

This file is intentionally self-contained (stdlib + cryptography Ed25519; no
imports from the agent-writable repository) so a host can install/copy it to a
directory outside the agent write closure.  `verify_anchor` also requires the
verifier file, owner public key and anchor ledger to be outside `agent_root`.

Anchor cryptography (never a self-hash signature):
  anchor_id = sha256(canonical_json(checkpoint without anchor_id/signature))
  signature = Ed25519(owner_key, b"herness-anchor-v1\\0" + anchor_id_ascii)
  merkle leaf = sha256(b"herness.hsj3.leaf.v1\\0" + u64_le(i) + u64_le(len(raw)) + raw)
  merkle root = sha256(b"herness.hsj3.root.v1\\0" + u64_le(n) + concat(leaves in seq order))

The journal is untrusted agent data.  Any invalid prefix, mismatch, missing
prereg digest, missing signature or non-current anchor is fail-closed with a
typed error code; CRC validity alone is never accepted as authenticity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

try:  # local Windows runtime has PyNaCl; CI/Linux may have cryptography.
    from nacl.signing import VerifyKey as _NaclVerifyKey  # type: ignore[import-not-found]
    from nacl.signing import SigningKey as _NaclSigningKey  # type: ignore[import-not-found]
    from nacl.exceptions import BadSignatureError as _NaclBadSignature  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - environment-dependent
    _NaclVerifyKey = None
    _NaclSigningKey = None
    _NaclBadSignature = Exception
try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (  # type: ignore[import-not-found]
        Ed25519PublicKey as _CryptoPublicKey,
        Ed25519PrivateKey as _CryptoPrivateKey,
    )
except ImportError:  # pragma: no cover - environment-dependent
    _CryptoPublicKey = None
    _CryptoPrivateKey = None

if _NaclVerifyKey is None and _CryptoPublicKey is None:
    raise SystemExit("host_anchor_verify requires PyNaCl or cryptography for Ed25519")

ANCHOR_SCHEMA = "herness.anchor-checkpoint.v1"
EVIDENCE_SCHEMA = "herness.evidence.v1"
ANCHOR_DOMAIN = b"herness-anchor-v1\0"
LEAF_DOMAIN = b"herness.hsj3.leaf.v1\0"
ROOT_DOMAIN = b"herness.hsj3.root.v1\0"
MERKLE_ALGORITHM = "sha256-domain-separated-v1"
HSJ3_MAGIC = b"HSJ3"
HSJ3_VERSION = 3
DATA = 1
COMMIT = 2
HSJ3_HEADER = 8
HSJ3_RECORD_HEADER = 17
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
HEX8 = re.compile(r"[0-9a-f]{8}\Z")
UTC_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
TOOL_STATUSES = ("ok", "fail", "N-A", "MissingData", "VOID")
ANCHOR_REQUIRED = {
    "schema", "anchor_seq", "anchor_id", "prev_anchor_digest", "run_id",
    "journal_seq", "journal_byte_length", "journal_header_sha256",
    "journal_chain_head_crc", "merkle_algorithm", "leaf_count", "merkle_root",
    "anchor_epoch", "created_at", "signer_key_id", "signature", "status",
    "reason", "prereg_digests", "verifier_sha256",
}


class HostAnchorError(ValueError):
    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def refuse(code: str, detail: str) -> HostAnchorError:
    return HostAnchorError(code, detail)


def canonical(value) -> bytes:
    if not isinstance(value, (dict, list, str, int, bool, type(None))):
        raise refuse("ANCHOR_INVALID", f"неподдерживаемый тип canonical JSON: {type(value).__name__}")
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _is_hex64(value: object) -> bool:
    return isinstance(value, str) and bool(HEX64.fullmatch(value))


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class _PublicKey:
    """Small Ed25519 verify adapter: PyNaCl preferred, cryptography fallback."""

    def __init__(self, raw: bytes):
        if _NaclVerifyKey is not None:
            self._nacl = _NaclVerifyKey(raw)
            self._crypto = None
        else:
            self._nacl = None
            self._crypto = _CryptoPublicKey.from_public_bytes(raw)

    def verify(self, signature: bytes, message: bytes) -> None:
        if self._nacl is not None:
            try:
                self._nacl.verify(message, signature)
            except _NaclBadSignature as exc:
                raise ValueError(str(exc)) from exc
        else:
            self._crypto.verify(signature, message)


def public_key_from_bytes(raw: bytes) -> _PublicKey:
    if not isinstance(raw, bytes) or len(raw) != 32:
        raise refuse("OWNER_KEY_INVALID", "Ed25519 public key должен быть 32 байта")
    try:
        return _PublicKey(raw)
    except Exception as exc:  # noqa: BLE001
        raise refuse("OWNER_KEY_INVALID", f"неверный Ed25519 public key: {exc}") from exc


class _SigningKey:
    """Small Ed25519 sign adapter: PyNaCl preferred, cryptography fallback."""

    def __init__(self, seed: bytes):
        if len(seed) != 32:
            raise refuse("OWNER_KEY_INVALID", "owner seed должен быть 32 байта")
        if _NaclSigningKey is not None:
            self._nacl = _NaclSigningKey(seed)
            self._crypto = None
            self.public = bytes(self._nacl.verify_key)
        else:
            self._nacl = None
            self._crypto = _CryptoPrivateKey.from_private_bytes(seed)
            pub = self._crypto.public_key()
            try:
                self.public = pub.public_bytes_raw()
            except AttributeError:  # cryptography < 41
                from cryptography.hazmat.primitives import serialization
                self.public = pub.public_bytes(serialization.Encoding.Raw,
                                               serialization.PublicFormat.Raw)

    def sign(self, message: bytes) -> bytes:
        if self._nacl is not None:
            return self._nacl.sign(message).signature
        return self._crypto.sign(message)


def signing_key_from_seed(raw: bytes) -> _SigningKey:
    try:
        return _SigningKey(raw)
    except HostAnchorError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise refuse("OWNER_KEY_INVALID", f"неверный Ed25519 seed: {exc}") from exc


def load_owner_public(path: str | Path) -> tuple[_PublicKey, bytes, str]:
    try:
        text = Path(path).read_text(encoding="ascii").strip()
    except (OSError, UnicodeError) as exc:
        raise refuse("OWNER_KEY_INVALID", f"owner public key не читается: {exc}") from exc
    if text.startswith("ed25519:"):
        text = text.split(":", 1)[1].strip()
    try:
        raw = bytes.fromhex(text)
    except ValueError as exc:
        raise refuse("OWNER_KEY_INVALID", f"owner public key не hex: {exc}") from exc
    key = public_key_from_bytes(raw)
    return key, raw, "owner-ed25519-v1:" + _sha_bytes(raw)


# ---------------------------------------------------------------- HSJ3 parsing

@dataclass(frozen=True)
class Hsj3Record:
    seq: int
    kind: int
    crc: int
    payload: bytes
    raw: bytes


@dataclass(frozen=True)
class Hsj3Journal:
    prefix: bytes
    records: list[Hsj3Record]
    tail: bytes


def parse_hsj3(data: bytes) -> Hsj3Journal:
    """Parse the valid HSJ3 prefix; remaining bytes are a torn/unknown tail."""
    if len(data) < HSJ3_HEADER or data[:4] != HSJ3_MAGIC:
        raise refuse("JOURNAL_INVALID", "нет заголовка HSJ3")
    version = int.from_bytes(data[4:8], "little")
    if version != HSJ3_VERSION:
        raise refuse("JOURNAL_INVALID", f"версия {version} не поддерживается (нужен HSJ3)")
    pos = HSJ3_HEADER
    expected_seq = 1
    prev_crc = b"\x00\x00\x00\x00"
    records: list[Hsj3Record] = []
    while pos < len(data):
        if len(data) - pos < HSJ3_RECORD_HEADER:
            break
        length = int.from_bytes(data[pos:pos + 4], "little")
        seq = int.from_bytes(data[pos + 4:pos + 12], "little")
        crc = int.from_bytes(data[pos + 12:pos + 16], "little")
        kind = data[pos + 16]
        if length > 64 * 1024 * 1024:
            break
        end = pos + HSJ3_RECORD_HEADER + length
        if end > len(data):
            break
        payload = data[pos + HSJ3_RECORD_HEADER:end]
        digest = hashlib.sha256(
            data[pos:pos + 12] + prev_crc + bytes([kind]) + payload).digest()
        expected_crc = int.from_bytes(digest[:4], "little")
        if expected_crc != crc or seq != expected_seq or kind not in (DATA, COMMIT):
            break
        raw = data[pos:end]
        try:
            payload.decode("utf-8")
        except UnicodeDecodeError:
            break
        records.append(Hsj3Record(seq=seq, kind=kind, crc=crc, payload=payload, raw=raw))
        expected_seq += 1
        prev_crc = crc.to_bytes(4, "little")
        pos = end
    return Hsj3Journal(prefix=data[:pos], records=records, tail=data[pos:])


def merkle_leaves(records: list[Hsj3Record]) -> list[bytes]:
    leaves = []
    for index, record in enumerate(records):
        h = hashlib.sha256()
        h.update(LEAF_DOMAIN)
        h.update(struct.pack("<Q", index))
        h.update(struct.pack("<Q", len(record.raw)))
        h.update(record.raw)
        leaves.append(h.digest())
    return leaves


def merkle_root(leaves: list[bytes]) -> str:
    h = hashlib.sha256()
    h.update(ROOT_DOMAIN)
    h.update(struct.pack("<Q", len(leaves)))
    for leaf in leaves:
        h.update(leaf)
    return h.hexdigest()


def journal_metrics(journal: Hsj3Journal) -> dict:
    leaves = merkle_leaves(journal.records)
    last = journal.records[-1] if journal.records else None
    return {
        "journal_seq": last.seq if last else 0,
        "journal_byte_length": len(journal.prefix),
        "journal_header_sha256": _sha_bytes(journal.prefix),
        "journal_chain_head_crc": (f"{last.crc:08x}" if last else "00000000"),
        "merkle_algorithm": MERKLE_ALGORITHM,
        "leaf_count": len(journal.records),
        "merkle_root": merkle_root(leaves),
    }


def validate_prereg_digests(value: object) -> list[dict]:
    if not isinstance(value, list) or not value:
        raise refuse("PREREG_MISSING", "prereg_digests должен быть непустым списком")
    names: set[str] = set()
    out = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {"name", "sha256"}:
            raise refuse("ANCHOR_INVALID", "prereg_digests: ожидался {name,sha256}")
        name, digest = item.get("name"), item.get("sha256")
        if not isinstance(name, str) or not name.strip() or "/" in name or "\\" in name:
            raise refuse("ANCHOR_INVALID", "prereg_digests: недопустимое name")
        if not _is_hex64(digest):
            raise refuse("ANCHOR_INVALID", f"prereg_digests[{name}]: sha256 не hex64")
        if name in names:
            raise refuse("ANCHOR_INVALID", f"prereg_digests: повтор name {name}")
        names.add(name)
        out.append({"name": name, "sha256": digest})
    return sorted(out, key=lambda x: x["name"])


def checkpoint_unsigned(cp: dict) -> dict:
    return {k: v for k, v in cp.items() if k not in ("anchor_id", "signature")}


def checkpoint_id(cp: dict) -> str:
    return _sha_bytes(canonical(checkpoint_unsigned(cp)))


def signing_message(anchor_id: str) -> bytes:
    return ANCHOR_DOMAIN + anchor_id.encode("ascii")


def _decode_signature(value: object) -> bytes:
    if not isinstance(value, str) or not value.startswith("ed25519:"):
        raise refuse("ANCHOR_INVALID", "signature должна быть ed25519:<hex/base64>")
    payload = value.split(":", 1)[1].strip()
    try:
        raw = bytes.fromhex(payload)
        if len(raw) == 64:
            return raw
    except ValueError:
        pass
    import base64
    try:
        raw = base64.b64decode(payload, validate=True)
    except Exception as exc:  # noqa: BLE001
        raise refuse("ANCHOR_INVALID", f"signature не декодируется: {exc}") from exc
    if len(raw) != 64:
        raise refuse("ANCHOR_INVALID", "Ed25519 signature должна быть 64 байта")
    return raw


def validate_checkpoint(cp: object, owner_key: _PublicKey,
                        signer_key_id: str) -> None:
    if not isinstance(cp, dict) or cp.get("schema") != ANCHOR_SCHEMA:
        raise refuse("ANCHOR_INVALID", "неверная schema checkpoint")
    missing = sorted(ANCHOR_REQUIRED - set(cp))
    if missing:
        raise refuse("ANCHOR_INVALID", f"нет полей checkpoint: {missing}")
    unknown = sorted(set(cp) - ANCHOR_REQUIRED)
    if unknown:
        raise refuse("ANCHOR_INVALID", f"неизвестные поля checkpoint: {unknown}")
    if cp.get("status") != "signed":
        raise refuse("ANCHOR_PENDING", f"статус checkpoint {cp.get('status')!r} — не signed")
    for key in ("anchor_seq", "journal_seq", "journal_byte_length", "leaf_count", "anchor_epoch"):
        if not isinstance(cp.get(key), int) or isinstance(cp.get(key), bool) or cp[key] < 0:
            raise refuse("ANCHOR_INVALID", f"{key}: целое >= 0")
    if cp["anchor_seq"] < 1 or cp["anchor_epoch"] < 1:
        raise refuse("ANCHOR_INVALID", "anchor_seq/anchor_epoch должны быть >= 1")
    if cp.get("merkle_algorithm") != MERKLE_ALGORITHM:
        raise refuse("ANCHOR_INVALID", "неверный merkle_algorithm")
    for key in ("anchor_id", "journal_header_sha256", "merkle_root", "verifier_sha256"):
        if not _is_hex64(cp.get(key)):
            raise refuse("ANCHOR_INVALID", f"{key}: ожидался hex64")
    if not HEX8.fullmatch(str(cp.get("journal_chain_head_crc", ""))):
        raise refuse("ANCHOR_INVALID", "journal_chain_head_crc: ожидался hex8")
    if cp.get("prev_anchor_digest") is not None and not _is_hex64(cp.get("prev_anchor_digest")):
        raise refuse("ANCHOR_INVALID", "prev_anchor_digest: null или hex64")
    if not isinstance(cp.get("created_at"), str) or not UTC_RE.fullmatch(cp["created_at"]):
        raise refuse("ANCHOR_INVALID", "created_at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ")
    if not isinstance(cp.get("run_id"), str) or not cp["run_id"].strip():
        raise refuse("ANCHOR_INVALID", "run_id пустой")
    if cp.get("signer_key_id") != signer_key_id:
        raise refuse("ANCHOR_INVALID", "signer_key_id не совпадает с pinned owner public key")
    if not isinstance(cp.get("reason"), str):
        raise refuse("ANCHOR_INVALID", "reason должен быть строкой")
    validate_prereg_digests(cp.get("prereg_digests"))
    computed = checkpoint_id(cp)
    if computed != cp["anchor_id"]:
        raise refuse("ANCHOR_INVALID", "anchor_id не совпадает с canonical checkpoint без подписи")
    signature = _decode_signature(cp.get("signature"))
    try:
        owner_key.verify(signature, signing_message(cp["anchor_id"]))
    except Exception as exc:  # noqa: BLE001
        raise refuse("ANCHOR_INVALID", f"Ed25519 signature неверна: {exc}") from exc


def load_anchor_ledger(path: str | Path, owner_key: _PublicKey,
                       signer_key_id: str) -> list[dict]:
    p = Path(path)
    try:
        raw_lines = p.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise refuse("ANCHOR_MISSING", f"anchor ledger не читается: {exc}") from exc
    lines = [line for line in raw_lines if line.strip()]
    if not lines:
        raise refuse("ANCHOR_MISSING", "anchor ledger пуст")
    anchors: list[dict] = []
    seen_ids: set[str] = set()
    for index, line in enumerate(lines, 1):
        try:
            cp = json.loads(line)
        except json.JSONDecodeError as exc:
            raise refuse("ANCHOR_INVALID", f"ledger:{index}: не JSON: {exc}") from exc
        validate_checkpoint(cp, owner_key, signer_key_id)
        expected_seq = index
        if cp["anchor_seq"] != expected_seq:
            raise refuse("ANCHOR_INVALID", f"ledger:{index}: anchor_seq {cp['anchor_seq']} != {expected_seq}")
        if index == 1:
            if cp["prev_anchor_digest"] is not None:
                raise refuse("ANCHOR_INVALID", "первый anchor должен иметь prev_anchor_digest=null")
        else:
            prev = anchors[-1]
            if cp["prev_anchor_digest"] != prev["anchor_id"]:
                raise refuse("ANCHOR_INVALID", f"ledger:{index}: разрыв prev_anchor_digest")
            if cp["anchor_epoch"] < prev["anchor_epoch"]:
                raise refuse("ANCHOR_INVALID", "anchor_epoch уменьшился")
        if cp["anchor_id"] in seen_ids:
            raise refuse("ANCHOR_INVALID", "повтор anchor_id")
        seen_ids.add(cp["anchor_id"])
        anchors.append(cp)
    return anchors


# ------------------------------------------------------------ pre/post evidence

def _require_sha64(value: object, name: str) -> str:
    if not _is_hex64(value):
        raise refuse("EVIDENCE_INVALID", f"{name}: ожидался hex64")
    return str(value)


def evidence_digest(evidence: dict) -> str:
    return _sha_bytes(canonical(evidence))


def evidence_payload(evidence: dict) -> bytes:
    return b"evidence " + canonical(evidence)


def build_pre_evidence(op_id: str, run_id: str, *, args_digest: str,
                       base_hash: str, pre_workspace_digest: str,
                       cell_id: str = "", tool: str = "", effect_class: str = "ws_write",
                       workspace_root: str = "", policy_decision_id: str = "",
                       wall_time_ms: int = 0) -> dict:
    if not isinstance(op_id, str) or not op_id.strip():
        raise refuse("EVIDENCE_INVALID", "op_id пустой")
    if not isinstance(run_id, str) or not run_id.strip():
        raise refuse("EVIDENCE_INVALID", "run_id пустой")
    _require_sha64(args_digest, "args_digest")
    _require_sha64(base_hash, "base_hash")
    _require_sha64(pre_workspace_digest, "pre_workspace_digest")
    return {
        "schema": EVIDENCE_SCHEMA, "event": "op/pre", "op_id": op_id,
        "run_id": run_id, "cell_id": cell_id, "tool": tool,
        "args_digest": args_digest, "effect_class": effect_class,
        "workspace_root": workspace_root, "base_hash": base_hash,
        "pre_workspace_digest": pre_workspace_digest,
        "policy_decision_id": policy_decision_id, "wall_time_ms": int(wall_time_ms),
    }


def build_post_evidence(pre: dict, pre_seq: int, *, post_workspace_digest: str,
                        new_base_hash: str, changed_paths: Iterable[str] = (),
                        diff_summary_bytes: int = 0, diff_artifact: str = "",
                        tool_status: str = "ok") -> dict:
    if pre.get("schema") != EVIDENCE_SCHEMA or pre.get("event") != "op/pre":
        raise refuse("EVIDENCE_INVALID", "post требует pre evidence")
    if not isinstance(pre_seq, int) or isinstance(pre_seq, bool) or pre_seq < 1:
        raise refuse("EVIDENCE_INVALID", "pre_seq: целое >= 1")
    _require_sha64(post_workspace_digest, "post_workspace_digest")
    _require_sha64(new_base_hash, "new_base_hash")
    if tool_status not in TOOL_STATUSES:
        raise refuse("EVIDENCE_INVALID", f"tool_status: ожидалось одно из {TOOL_STATUSES}")
    post = {
        "schema": EVIDENCE_SCHEMA, "event": "op/post", "op_id": pre["op_id"],
        "run_id": pre["run_id"], "cell_id": pre.get("cell_id", ""),
        "tool": pre.get("tool", ""), "effect_class": pre.get("effect_class", ""),
        "pre_seq": pre_seq, "pre_evidence_digest": evidence_digest(pre),
        "post_workspace_digest": post_workspace_digest, "new_base_hash": new_base_hash,
        "changed_paths": list(changed_paths), "diff_summary_bytes": int(diff_summary_bytes),
        "diff_artifact": diff_artifact, "tool_status": tool_status,
    }
    post["post_hash"] = _sha_bytes(canonical(post))
    return post


def _parse_evidence_payload(record: Hsj3Record) -> dict | None:
    if record.kind != DATA or not record.payload.startswith(b"evidence "):
        return None
    raw = record.payload[len(b"evidence "):]
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise refuse("EVIDENCE_INVALID", f"evidence запись {record.seq}: не JSON: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema") != EVIDENCE_SCHEMA:
        raise refuse("EVIDENCE_INVALID", f"evidence запись {record.seq}: неверная schema")
    if raw != canonical(value):
        raise refuse("EVIDENCE_INVALID", f"evidence запись {record.seq}: payload не canonical JSON")
    return value


def verify_evidence_pairs(records: list[Hsj3Record]) -> list[tuple[str, str]]:
    """Validate T-309 pre/post evidence pairs if any evidence records exist."""
    pres: dict[str, tuple[Hsj3Record, dict]] = {}
    posts: dict[str, tuple[Hsj3Record, dict]] = {}
    problems: list[tuple[str, str]] = []
    for record in records:
        ev = _parse_evidence_payload(record)
        if ev is None:
            continue
        op_id = ev.get("op_id")
        if not isinstance(op_id, str) or not op_id:
            raise refuse("EVIDENCE_INVALID", f"evidence запись {record.seq}: пустой op_id")
        event = ev.get("event")
        if event == "op/pre":
            if op_id in pres:
                problems.append(("EVIDENCE_SEQUENCE", f"повтор op/pre для {op_id}"))
            pres[op_id] = (record, ev)
        elif event == "op/post":
            if op_id in posts:
                problems.append(("EVIDENCE_SEQUENCE", f"повтор op/post для {op_id}"))
            posts[op_id] = (record, ev)
        else:
            problems.append(("EVIDENCE_INVALID", f"неизвестный event {event!r}"))
    for op_id, (pre_rec, pre) in pres.items():
        if op_id not in posts:
            problems.append(("EVIDENCE_INCOMPLETE", f"{op_id}: pre без post"))
            continue
        post_rec, post = posts[op_id]
        if post_rec.seq <= pre_rec.seq:
            problems.append(("EVIDENCE_SEQUENCE", f"{op_id}: post раньше pre"))
        if post.get("pre_seq") != pre_rec.seq:
            problems.append(("EVIDENCE_PAIR_INVALID", f"{op_id}: pre_seq не совпадает"))
        if post.get("pre_evidence_digest") != evidence_digest(pre):
            problems.append(("EVIDENCE_PAIR_INVALID", f"{op_id}: pre_evidence_digest не совпадает"))
        expected_hash = _sha_bytes(canonical({k: v for k, v in post.items() if k != "post_hash"}))
        if post.get("post_hash") != expected_hash:
            problems.append(("EVIDENCE_HASH_MISMATCH", f"{op_id}: post_hash не совпадает"))
        if post.get("tool_status") not in TOOL_STATUSES:
            problems.append(("EVIDENCE_INVALID", f"{op_id}: tool_status"))
    for op_id in posts:
        if op_id not in pres:
            problems.append(("EVIDENCE_SEQUENCE", f"{op_id}: post без pre"))
    return problems


# --------------------------------------------------------------- host ledger

def append_hsj3_data(journal_path: str | Path, payload: bytes) -> dict:
    p = Path(journal_path)
    if p.exists():
        data = p.read_bytes()
        j = parse_hsj3(data)
        if j.tail:
            raise refuse("JOURNAL_INCOMPLETE", "нельзя дописывать evidence в журнал с оборванным/невалидным хвостом")
    else:
        # Round 45 fix: new journal file had valid header only in memory; the file was
        # opened "ab" and got just a frame without HSJ3 header, unreadable on reload.
        data = HSJ3_MAGIC + struct.pack("<I", HSJ3_VERSION)
        j = parse_hsj3(data)
    seq = (j.records[-1].seq if j.records else 0) + 1
    prev_crc = (j.records[-1].crc.to_bytes(4, "little") if j.records else b"\x00\x00\x00\x00")
    head = struct.pack("<I", len(payload)) + struct.pack("<Q", seq)
    crc = int.from_bytes(hashlib.sha256(head + prev_crc + bytes([DATA]) + payload).digest()[:4], "little")
    frame = head + struct.pack("<I", crc) + bytes([DATA]) + payload
    new_file = not p.exists()
    with p.open("ab") as fh:
        if new_file:
            fh.write(HSJ3_MAGIC + struct.pack("<I", HSJ3_VERSION))
        fh.write(frame)
        fh.flush()
        import os
        os.fsync(fh.fileno())
    return {"seq": seq, "crc": f"{crc:08x}", "raw_bytes": len(frame)}


def append_pre_evidence(journal_path: str | Path, **kwargs) -> dict:
    ev = build_pre_evidence(**kwargs)
    rec = append_hsj3_data(journal_path, evidence_payload(ev))
    return {"seq": rec["seq"], "digest": evidence_digest(ev), "evidence": ev}


def append_post_evidence(journal_path: str | Path, pre_result: dict, **kwargs) -> dict:
    pre = pre_result.get("evidence") if isinstance(pre_result, dict) else pre_result
    seq = pre_result.get("seq") if isinstance(pre_result, dict) else None
    if not isinstance(pre, dict) or not isinstance(seq, int):
        raise refuse("EVIDENCE_INVALID", "post требует результат append_pre_evidence")
    ev = build_post_evidence(pre, seq, **kwargs)
    rec = append_hsj3_data(journal_path, evidence_payload(ev))
    return {"seq": rec["seq"], "digest": evidence_digest(ev), "evidence": ev}


# ------------------------------------------------------------------ verifier

def verify_anchor(journal_path: str | Path, ledger_path: str | Path,
                  owner_pub_path: str | Path, prereg_files: dict[str, str | Path] | None = None,
                  *, agent_root: str | Path | None = None,
                  verifier_path: str | Path | None = None) -> dict:
    journal_path = Path(journal_path)
    ledger_path = Path(ledger_path)
    owner_pub_path = Path(owner_pub_path)
    vpath = Path(verifier_path) if verifier_path is not None else Path(__file__)
    if agent_root is None:
        raise refuse("AGENT_ROOT_REQUIRED", "укажите agent-writable root для проверки границы verify/trust")
    root = Path(agent_root)
    if _inside(vpath, root):
        raise refuse("VERIFIER_INSIDE_AGENT_WRITABLE",
                     "verifier-скрипт лежит внутри agent-writable root; запусти host-копию вне репозитория")
    if _inside(owner_pub_path, root):
        raise refuse("TRUST_INSIDE_AGENT_WRITABLE", "owner public key внутри agent-writable root")
    if _inside(ledger_path, root):
        raise refuse("TRUST_INSIDE_AGENT_WRITABLE", "anchor ledger внутри agent-writable root")
    owner_key, _raw, signer_id = load_owner_public(owner_pub_path)
    anchors = load_anchor_ledger(ledger_path, owner_key, signer_id)
    latest = anchors[-1]
    # The signed checkpoint pins the exact external verifier code.
    try:
        verifier_sha = _sha_bytes(vpath.read_bytes())
    except OSError as exc:
        raise refuse("VERIFIER_HASH_MISMATCH", f"verifier не читается: {exc}") from exc
    if latest["verifier_sha256"] != verifier_sha:
        raise refuse("VERIFIER_HASH_MISMATCH",
                     f"sha256 verifier {verifier_sha} != pinned {latest['verifier_sha256']}")
    # Prereg digests are part of the signed head; check the presented files.
    prereg_files = {str(k): Path(v) for k, v in (prereg_files or {}).items()}
    for item in latest["prereg_digests"]:
        name = item["name"]
        if name not in prereg_files:
            raise refuse("PREREG_MISSING", f"нет prereg {name} для сверки подписанного digest")
        try:
            actual = _sha_bytes(prereg_files[name].read_bytes())
        except OSError as exc:
            raise refuse("PREREG_MISSING", f"prereg {name} не читается: {exc}") from exc
        if actual != item["sha256"]:
            raise refuse("PREREG_MISMATCH", f"prereg {name}: {actual} != {item['sha256']}")
    # Journal is untrusted bytes; compare its valid HSJ3 prefix to the latest signed head.
    try:
        journal_data = journal_path.read_bytes()
    except OSError as exc:
        raise refuse("JOURNAL_INVALID", f"journal не читается: {exc}") from exc
    journal = parse_hsj3(journal_data)
    anchored_len = latest["journal_byte_length"]
    if len(journal.prefix) < anchored_len:
        if journal.tail:
            raise refuse("ANCHOR_MISMATCH", "валидный HSJ3-префикс короче anchor и есть невалидный хвост")
        raise refuse("ROLLBACK_DETECTED", "journal — валидный префикс короче последнего anchor")
    if len(journal.prefix) > anchored_len:
        raise refuse("ANCHOR_PENDING", "journal длиннее последнего signed anchor; новые записи не заякорены")
    if journal.tail:
        raise refuse("ANCHOR_PENDING", f"у journal есть невалидный/незаякоренный хвост {len(journal.tail)} байт")
    prefix = journal.prefix
    if _sha_bytes(prefix) != latest["journal_header_sha256"]:
        raise refuse("ANCHOR_MISMATCH", "sha256 HSJ3 prefix не совпадает с signed anchor")
    metrics = journal_metrics(journal)
    for key in ("journal_seq", "journal_byte_length", "journal_header_sha256",
                "journal_chain_head_crc", "leaf_count", "merkle_root"):
        if metrics[key] != latest[key]:
            raise refuse("ANCHOR_MISMATCH", f"journal {key}: {metrics[key]} != anchor {latest[key]}")
    for code, detail in verify_evidence_pairs(journal.records):
        raise refuse(code, detail)
    return {
        "ok": True, "code": "ANCHORED", "anchor_seq": latest["anchor_seq"],
        "anchor_id": latest["anchor_id"], "anchor_epoch": latest["anchor_epoch"],
        "journal_seq": latest["journal_seq"], "journal_byte_length": anchored_len,
        "leaf_count": latest["leaf_count"], "merkle_root": latest["merkle_root"],
        "signer_key_id": signer_id, "verifier_sha256": verifier_sha,
        "anchors_in_ledger": len(anchors), "prereg_digests": latest["prereg_digests"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-402 standalone host anchor verifier")
    parser.add_argument("--journal", required=True)
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--owner-pub", required=True)
    parser.add_argument("--prereg", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--agent-root", required=True,
                        help="agent-writable root; verifier/key/ledger must be outside it")
    parser.add_argument("--verifier", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    preregs: dict[str, str] = {}
    for item in args.prereg:
        if "=" not in item:
            print("PREREG_INVALID: ожидалось NAME=PATH", file=sys.stderr)
            return 1
        name, path = item.split("=", 1)
        preregs[name] = path
    try:
        report = verify_anchor(
            args.journal, args.ledger, args.owner_pub, preregs,
            agent_root=args.agent_root, verifier_path=args.verifier or __file__,
        )
    except HostAnchorError as exc:
        payload = {"ok": False, "code": exc.code, "detail": exc.detail}
        print(json.dumps(payload, ensure_ascii=False) if args.json else f"FAIL {exc.code}: {exc.detail}")
        return 1
    except Exception as exc:  # noqa: BLE001 — fail-closed host verifier
        payload = {"ok": False, "code": "VERIFIER_ERROR", "detail": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(payload, ensure_ascii=False) if args.json else f"FAIL VERIFIER_ERROR: {exc}")
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"ANCHORED seq={report['anchor_seq']} journal_seq={report['journal_seq']} "
              f"root={report['merkle_root']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
