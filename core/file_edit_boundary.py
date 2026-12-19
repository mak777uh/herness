"""T-475 / ORCA adoption P0: scratch-edit containment boundary (pure fs checks, no network, no writes).

Idea from stablyai/orca `src/main/acp/requests/acp-scratch-edit-approval.ts` (MIT, T-470) — clean-room:
auto-edit/write allowed ONLY when every target resolves strictly inside the workspace root,
is not a protected name (.git, .ssh, .env, *.pem, *.key, credentials*, secrets, id_rsa…),
and does not escape via '..', absolute paths, symlinks or NTFS junctions.

resolve(path, root, *, must_exist=False, operation='edit') -> Decision(allowed, code, canonical_path)
  codes: ok | absolute-not-relative | traversal | protected-path | outside-root |
         symlink-escape | junction-escape | not-exists | parent-escape | bad-input

Rules:
  * `path` must be RELATIVE to root (absolute → absolute-not-relative). No '..' segment (traversal).
  * root is canonicalized (realpath); candidate = join(root, path).
  * Every existing ancestor is resolved with realpath; the final realpath must be
    under root (symlink/junction escaping outside root → symlink-escape/junction-escape).
  * Protected segments checked on BOTH the logical relative path and the resolved path
    (case-insensitive): any segment .git/.ssh/.env or names starting credentials/secrets,
    or files ending .pem/.key or id_rsa/id_ed25519.
  * must_exist=False allows a not-yet-existing leaf file (parent must exist and be inside).
  * no filesystem writes are performed; purely inspection. No runtime wiring.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA = "herness.file-edit-boundary.v1"
PROTECTED_DIRS = frozenset({".git", ".ssh"})
PROTECTED_FILES = frozenset({".env", ".env.local", ".env.production", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials", "credentials.json", "secrets", "secrets.json"})
PROTECTED_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore", ".jks")


@dataclass
class Decision:
    allowed: bool
    code: str
    canonical_path: str = ""
    detail: str = ""
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": SCHEMA, "allowed": self.allowed, "code": self.code,
                "canonical_path": self.canonical_path, "detail": self.detail}


def _is_protected_segment(seg: str) -> bool:
    low = seg.lower()
    if low in PROTECTED_DIRS or low in PROTECTED_FILES:
        return True
    if low.startswith(".env.") or low.startswith("credentials") or low.startswith("secrets"):
        return True
    if low.endswith(PROTECTED_SUFFIXES):
        return True
    return False


def _under_root(path: str, root_real: str) -> bool:
    try:
        p = Path(path)
        r = Path(root_real)
        return p == r or r in p.parents
    except Exception:  # noqa: BLE001
        return False


def _is_reparse(st: os.stat_result) -> bool:
    return bool(getattr(st, "st_file_attributes", 0) & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def _link_kind(p: Path) -> str:
    try:
        if p.is_symlink():
            return "symlink"
        if hasattr(p, "is_junction") and p.is_junction():
            return "junction"
    except OSError:
        pass
    try:
        st = os.lstat(p)
        if _is_reparse(st):
            return "junction"
    except OSError:
        pass
    return ""


def resolve(root: str | os.PathLike[str], rel_path: str, *, must_exist: bool = False) -> Decision:
    if root is None or rel_path is None or not str(rel_path).strip():
        return Decision(False, "bad-input", detail="root and relative path are required")
    try:
        root_p = Path(root)
        if not root_p.exists() or not root_p.is_dir():
            return Decision(False, "bad-input", detail="workspace root does not exist")
        root_real = os.path.realpath(str(root_p))
    except OSError as exc:
        return Decision(False, "bad-input", detail=str(exc)[:120])
    raw = str(rel_path).replace(chr(92), "/")
    # absolute path (drive letter or leading slash)
    if os.path.isabs(rel_path) or (len(raw) > 1 and raw[1] == ":" and raw[0].isalpha()) or raw.startswith("/"):
        return Decision(False, "absolute-not-relative", detail="path must be relative to workspace root")
    parts = [p for p in raw.split("/") if p not in ("", ".")]
    if any(p == ".." for p in raw.split("/")):
        return Decision(False, "traversal", detail="'..' segments are not allowed")
    if not parts:
        return Decision(False, "bad-input", detail="empty path")
    # protected on logical path
    for seg in parts:
        if _is_protected_segment(seg):
            return Decision(False, "protected-path", canonical_path=os.path.join(root_real, *parts), detail=f"protected segment: {seg}")
    candidate = root_real
    # walk each component; detect symlink/junction escapes
    for i, seg in enumerate(parts):
        prev = Path(candidate)
        nxt = prev / seg
        kind = _link_kind(nxt)
        if kind == "symlink":
            real = os.path.realpath(str(nxt))
            if not _under_root(real, root_real):
                return Decision(False, "symlink-escape", canonical_path=real, detail=f"symlink escapes root at {seg}")
            candidate = real
        elif kind == "junction":
            real = os.path.realpath(str(nxt))
            if not _under_root(real, root_real):
                return Decision(False, "junction-escape", canonical_path=real, detail=f"junction escapes root at {seg}")
            candidate = real
        else:
            if nxt.exists():
                candidate = os.path.realpath(str(nxt))
                if not _under_root(candidate, root_real):
                    return Decision(False, "outside-root", canonical_path=candidate, detail="resolved path outside root")
            else:
                if i < len(parts) - 1:
                    # intermediate dir does not exist
                    if must_exist:
                        return Decision(False, "not-exists", canonical_path=os.path.join(str(prev), seg), detail="parent directory does not exist")
                    candidate = os.path.realpath(str(prev)) + os.sep + os.sep.join(parts[i:])
                    # remaining parts cannot contain links (none exist); still check protected already done
                    break
                else:
                    candidate = os.path.join(os.path.realpath(str(prev)), seg)
                    if must_exist:
                        return Decision(False, "not-exists", canonical_path=candidate, detail="file does not exist")
                    break
        if not _under_root(candidate, root_real):
            return Decision(False, "parent-escape", canonical_path=candidate, detail="component outside root")
    # protected check on resolved canonical path relative to root
    try:
        rel = os.path.relpath(candidate, root_real).replace(chr(92), "/")
        for seg in rel.split("/"):
            if _is_protected_segment(seg):
                return Decision(False, "protected-path", canonical_path=candidate, detail=f"resolved protected segment: {seg}")
    except ValueError:
        return Decision(False, "outside-root", canonical_path=candidate, detail="cannot compute relative path")
    if not _under_root(candidate, root_real):
        return Decision(False, "outside-root", canonical_path=candidate, detail="resolved path outside root")
    if must_exist and not os.path.exists(candidate):
        return Decision(False, "not-exists", canonical_path=candidate, detail="target does not exist")
    return Decision(True, "ok", canonical_path=candidate, detail="inside workspace root")


def is_allowed(root: str | os.PathLike[str], rel_path: str, *, must_exist: bool = False) -> bool:
    return resolve(root, rel_path, must_exist=must_exist).allowed
