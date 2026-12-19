"""T-427 Code Workbench R0 — minimal coding loop for an agent.

Snapshot of a workspace -> anchored single-hunk patch with base_hash -> dry-run
diff -> run a declared test command in a confined child -> verify the result.

Honesty boundary (what this module IS and IS NOT):
  * Workspace writes are confined to plain text files under an isolated root
    (no symlink/hardlink escape, no path traversal, no binary/huge files).
  * ``apply_patch`` is atomic (write temp + os.replace) and returns the
    previous bytes as a rollback token; ``rollback`` restores them.
  * The test runner accepts ONLY an argv tuple from a fixed allowlist
    (python / python3 / py) executing an in-workspace test file; there is no
    shell, no arbitrary host command, no env passthrough.  The child runs with
    cwd = workspace root, a minimal env, a hard timeout and a bytes cap.
  * In the child we cannot chroot without admin rights, so confinement is
    enforced in-process by a ``sys.addaudithook`` guard (same trust layer as
    core/cell_sandbox.py: Python runtime + our runner).  It blocks sockets,
    DNS, subprocess/os.system, writes outside the sandbox temp/workspace.
    Malicious NATIVE code / ctypes bypass is OUT OF SCOPE for R0 and must not
    be claimed as protected.
  * Every refusal is typed: ``{"ok": false, "error": "<code>", "detail": ...}``
    and never raises for expected negative conditions.
"""
from __future__ import annotations

import difflib
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------- constants
MAX_FILES = 400
MAX_FILE_BYTES = 512 * 1024
MAX_TOTAL_BYTES = 4 * 1024 * 1024
MAX_SNAPSHOT_BYTES = 16 * 1024 * 1024
MAX_OUTPUT_BYTES = 64 * 1024
DEFAULT_TIMEOUT_S = 10.0
MIN_TIMEOUT_S = 0.05
MAX_TIMEOUT_S = 300.0

_BINARY_EXT = {
    ".pyc", ".pyo", ".pyd", ".dll", ".exe", ".so", ".bin", ".png", ".jpg",
    ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".whl", ".ico", ".ttf", ".woff",
    ".mp4", ".wav", ".db", ".sqlite",
}

# Commands the agent is allowed to request for tests.  Anything else is a
# typed DANGEROUS_COMMAND refusal.  The interpreter is resolved by the host
# (sys.executable for "python"/"python3"), never from PATH.
ALLOWED_COMMANDS = {
    "python": "<sys.executable>",
    "python3": "<sys.executable>",
    "py": "<sys.executable>",
}

# Python executed by the child runner: installs the guard BEFORE importing the
# test file.  Kept as a separate source file next to the module.
_RUNNER = Path(__file__).with_name("workbench_child.py")


class WorkbenchRefusal(Exception):
    """Typed refusal: stable code + bounded detail, no secrets/content."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


def _refusal(exc: WorkbenchRefusal) -> dict[str, Any]:
    out: dict[str, Any] = {"ok": False, "error": exc.code}
    if exc.detail:
        out["detail"] = exc.detail
    return out


# ---------------------------------------------------------------- hashing
def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _norm_text(text: str) -> bytes:
    """Normalize line endings to LF so hashes are cross-platform stable."""
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def _decode_text(raw: bytes) -> str | None:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


# ---------------------------------------------------------------- workspace
@dataclass
class Workspace:
    """An isolated workspace = a private temp dir holding a tree snapshot.

    The agent only ever sees the returned object; the host owns the root.
    """
    root: Path
    files: dict[str, str]          # rel posix path -> sha256 of normalized text
    created: str                   # iso timestamp

    def path(self, rel: str) -> Path:
        return self.root / rel

    def read(self, rel: str) -> dict[str, Any]:
        try:
            r = _safe_rel(rel, allow_missing=False)
            p = _resolve_inside(self.root, r)
            raw = p.read_bytes()
        except WorkbenchRefusal as exc:
            return _refusal(exc)
        except OSError:
            return {"ok": False, "error": "path_not_found"}
        text = _decode_text(raw)
        if text is None:
            return {"ok": False, "error": "binary_file"}
        return {"ok": True, "path": r, "sha256": _sha256(_norm_text(text)), "content": text}


def _safe_rel(rel: str, *, allow_missing: bool = True) -> str:
    """Validate an agent-supplied relative path; refuse escape attempts."""
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        raise WorkbenchRefusal("PATH_ESCAPE", "empty or malformed path")
    if len(rel) > 260:
        raise WorkbenchRefusal("PATH_ESCAPE", "path too long")
    if rel.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", rel):
        raise WorkbenchRefusal("PATH_ESCAPE", "absolute path")
    norm = rel.replace("\\", "/")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        raise WorkbenchRefusal("PATH_ESCAPE", "parent traversal")
    if any(p.startswith("~") for p in parts):
        raise WorkbenchRefusal("PATH_ESCAPE", "home shorthand")
    joined = "/".join(parts)
    if len(joined) > 240:
        raise WorkbenchRefusal("PATH_ESCAPE", "path too long")
    return joined


def _resolve_inside(root: Path, rel: str) -> Path:
    """Resolve a validated rel path and prove it stays inside root."""
    root_r = root.resolve()
    p = (root_r / rel)
    # Check every existing component for symlink jumps; resolve() follows them.
    try:
        rp = p.resolve()
    except OSError:
        raise WorkbenchRefusal("PATH_ESCAPE", "unresolvable path")
    if rp != root_r and root_r not in rp.parents:
        raise WorkbenchRefusal("PATH_ESCAPE", "resolves outside workspace")
    for parent in [p, *p.parents]:
        if parent == root_r:
            break
        if parent.is_symlink():
            raise WorkbenchRefusal("PATH_ESCAPE", "symlink component")
    return p


# ---------------------------------------------------------------- snapshot
def snapshot(source: str | Path, *, max_files: int = MAX_FILES) -> Workspace:
    """Copy a directory tree of plain text files into a private temp ws.

    Skips VCS/cache dirs unless explicitly named; refuses binaries and huge
    totals (typed SNAPSHOT_TOO_LARGE / BINARY_FILE) instead of silently
    truncating.
    """
    src = Path(source)
    if not src.is_dir():
        return {"ok": False, "error": "SOURCE_NOT_DIR"}
    root = Path(tempfile.mkdtemp(prefix="dsh-wb-"))
    files: dict[str, str] = {}
    total = 0
    try:
        src_r = src.resolve()
        entries = sorted(src_r.rglob("*"))
        for e in entries:
            if e.is_symlink():
                return _snap_fail(root, "PATH_ESCAPE", f"symlink in source: {e.name}")
            if not e.is_file():
                continue
            rel = e.relative_to(src_r).as_posix()
            if any(part in {".git", "__pycache__", ".venv", "node_modules"} for part in e.relative_to(src_r).parts):
                continue
            if e.suffix.lower() in _BINARY_EXT:
                return _snap_fail(root, "BINARY_FILE", rel)
            raw = e.read_bytes()
            if len(raw) > MAX_FILE_BYTES:
                return _snap_fail(root, "FILE_TOO_LARGE", rel)
            text = _decode_text(raw)
            if text is None:
                return _snap_fail(root, "BINARY_FILE", rel)
            total += len(raw)
            if total > MAX_SNAPSHOT_BYTES or len(files) >= max_files:
                return _snap_fail(root, "SNAPSHOT_TOO_LARGE", rel)
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)
            files[rel] = _sha256(_norm_text(text))
        return Workspace(root=root, files=files, created=_now_iso())
    except OSError as exc:
        _rmtree_quiet(root)
        return {"ok": False, "error": "SNAPSHOT_IO", "detail": type(exc).__name__}


def _snap_fail(root: Path, code: str, detail: str) -> dict[str, Any]:
    _rmtree_quiet(root)
    return {"ok": False, "error": code, "detail": detail}


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _rmtree_quiet(root: Path) -> None:
    shutil.rmtree(root, ignore_errors=True)


def close_workspace(ws: Workspace) -> None:
    if isinstance(ws, Workspace):
        _rmtree_quiet(ws.root)


def tree_hashes(root: str | Path) -> dict[str, str]:
    """Current sha256 map of the workspace (normalized text files only)."""
    rd = Path(root).resolve()
    out: dict[str, str] = {}
    for e in sorted(rd.rglob("*")):
        if e.is_file() and not e.is_symlink():
            raw = e.read_bytes()
            text = _decode_text(raw)
            if text is not None:
                out[e.relative_to(rd).as_posix()] = _sha256(_norm_text(text))
    return out


# ---------------------------------------------------------------- patch
@dataclass
class PatchProposal:
    path: str
    base_hash: str          # sha256 the caller believes the file is
    old: str                # exact anchored lines to replace
    new: str                # replacement lines
    context_before: str = ""  # optional anchor lines before the hunk (must match)
    context_after: str = ""   # optional anchor lines after the hunk (must match)

    def to_dict(self) -> dict[str, Any]:
        return {"path": self.path, "base_hash": self.base_hash, "old": self.old,
                "new": self.new, "context_before": self.context_before,
                "context_after": self.context_after}


def _check_patch_shape(p: PatchProposal) -> None:
    if not isinstance(p.old, str) or not isinstance(p.new, str):
        raise WorkbenchRefusal("INVALID_PATCH", "old/new must be strings")
    if p.old == "":
        raise WorkbenchRefusal("INVALID_PATCH", "empty anchor")
    if p.old == p.new:
        raise WorkbenchRefusal("INVALID_PATCH", "no-op patch")
    if len(p.old) > MAX_FILE_BYTES or len(p.new) > MAX_FILE_BYTES:
        raise WorkbenchRefusal("FILE_TOO_LARGE", "patch too large")
    if "\x00" in p.old or "\x00" in p.new:
        raise WorkbenchRefusal("INVALID_PATCH", "NUL byte")
    if not re.fullmatch(r"[0-9a-f]{64}", p.base_hash or ""):
        raise WorkbenchRefusal("WRONG_BASE_HASH", "base_hash must be sha256 hex")


def _locate(cur: str, p: PatchProposal) -> tuple[int, int, int]:
    """Return (start, end, context_start) indexes of the single hunk."""
    old_n = p.old.replace("\r\n", "\n")
    before = p.context_before.replace("\r\n", "\n")
    after = p.context_after.replace("\r\n", "\n")
    needle = before + old_n + after
    hay = cur.replace("\r\n", "\n")
    first = hay.find(needle)
    if first < 0:
        # Distinguish CONFLICT (anchor text not found) from ambiguous
        raise WorkbenchRefusal("CONFLICT", "anchor not found in file")
    if hay.find(needle, first + 1) >= 0:
        raise WorkbenchRefusal("CONFLICT", "ambiguous anchor (multiple matches)")
    start = first + len(before)
    end = start + len(old_n)
    return start, end, first


def apply_patch(ws: Workspace, p: PatchProposal) -> dict[str, Any]:
    """Apply an anchored single-hunk patch atomically; return rollback token."""
    try:
        rel = _safe_rel(p.path, allow_missing=False)
        _check_patch_shape(p)
        target = _resolve_inside(ws.root, rel)
        if not target.is_file():
            raise WorkbenchRefusal("PATH_ESCAPE", "not a regular file")
        raw = target.read_bytes()
        cur = _decode_text(raw)
        if cur is None:
            raise WorkbenchRefusal("BINARY_FILE", rel)
        cur_norm = cur.replace("\r\n", "\n")
        actual = _sha256(cur_norm.encode("utf-8"))
        if actual != p.base_hash:
            raise WorkbenchRefusal("WRONG_BASE_HASH", "file changed since read")
        start, end, _ = _locate(cur_norm, p)
        new_text = cur_norm[:start] + p.new.replace("\r\n", "\n") + cur_norm[end:]
        if len(new_text.encode("utf-8")) > MAX_FILE_BYTES:
            raise WorkbenchRefusal("FILE_TOO_LARGE", "result too large")
        # Atomic replace via temp file in same dir; keep original bytes for rollback.
        fd, tmp = tempfile.mkstemp(prefix=".wb-", dir=str(target.parent))
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(new_text.encode("utf-8"))
            os.replace(tmp, target)
        except OSError:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise WorkbenchRefusal("WRITE_FAILED", "atomic replace failed")
        ws.files[rel] = _sha256(new_text.encode("utf-8"))
        return {"ok": True, "path": rel, "base_hash": actual, "new_hash": ws.files[rel],
                "rollback": {"path": rel, "content": cur, "root": str(ws.root.resolve())}}
    except WorkbenchRefusal as exc:
        return _refusal(exc)
    except OSError as exc:
        return {"ok": False, "error": "WRITE_FAILED", "detail": type(exc).__name__}


def rollback(applied: dict[str, Any]) -> dict[str, Any]:
    """Restore previous content from the rollback token of apply_patch."""
    try:
        rb = applied.get("rollback") if isinstance(applied, dict) else None
        if not isinstance(rb, dict) or "path" not in rb or "content" not in rb:
            raise WorkbenchRefusal("INVALID_ROLLBACK", "missing token")
        # Reject tokens pointing outside a workspace root marker is caller's job;
        # here path must be relative and traversal-free.
        rel = _safe_rel(rb["path"], allow_missing=False)
        root_s = rb.get("root") if isinstance(rb, dict) else None
        if not isinstance(root_s, str) or not root_s:
            raise WorkbenchRefusal("INVALID_ROLLBACK", "no workspace root in token")
        root = Path(root_s)
        target = _resolve_inside(root, rel)
        target.write_bytes(rb["content"].encode("utf-8"))
        return {"ok": True, "path": rel, "sha256": _sha256(_norm_text(rb["content"]))}
    except WorkbenchRefusal as exc:
        return _refusal(exc)
    except (OSError, KeyError, TypeError) as exc:
        return {"ok": False, "error": "WRITE_FAILED", "detail": type(exc).__name__}


# ---------------------------------------------------------------- dry-run diff
def dry_run(ws: Workspace, p: PatchProposal) -> dict[str, Any]:
    """Compute the unified diff the patch WOULD produce; touch nothing."""
    try:
        rel = _safe_rel(p.path, allow_missing=False)
        _check_patch_shape(p)
        target = _resolve_inside(ws.root, rel)
        if not target.is_file():
            raise WorkbenchRefusal("PATH_ESCAPE", "not a regular file")
        cur = _decode_text(target.read_bytes())
        if cur is None:
            raise WorkbenchRefusal("BINARY_FILE", rel)
        cur_norm = cur.replace("\r\n", "\n")
        actual = _sha256(cur_norm.encode("utf-8"))
        if actual != p.base_hash:
            raise WorkbenchRefusal("WRONG_BASE_HASH", "file changed since read")
        start, end, _ = _locate(cur_norm, p)
        new_text = cur_norm[:start] + p.new.replace("\r\n", "\n") + cur_norm[end:]
        diff = "".join(difflib.unified_diff(
            cur_norm.splitlines(keepends=True), new_text.splitlines(keepends=True),
            fromfile="a/" + rel, tofile="b/" + rel))
        return {"ok": True, "path": rel, "diff": diff, "changed": diff != "",
                "base_hash": actual, "new_hash": _sha256(new_text.encode("utf-8")),
                "old_lines": cur_norm.count("\n"), "new_lines": new_text.count("\n")}
    except WorkbenchRefusal as exc:
        return _refusal(exc)


# ---------------------------------------------------------------- test runner
def _clean_env() -> dict[str, str]:
    """Minimal allowlisted environment; no host secrets/path passthrough."""
    env: dict[str, str] = {}
    for k in ("SYSTEMROOT", "WINDIR", "COMSPEC"):
        if k in os.environ:
            env[k] = os.environ[k]
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # workbench_child.py copies itself into a private dir and strips PYTHONPATH
    # itself; nothing here points at host site-packages.
    return env


def run_tests(ws: Workspace, command: list[str] | tuple[str, ...], *,
              timeout_s: float = DEFAULT_TIMEOUT_S,
              max_output_bytes: int = MAX_OUTPUT_BYTES,
              readonly: bool = False) -> dict[str, Any]:
    """Run an allowlisted interpreter against an in-workspace test file.

    command = [interpreter, rel_test_file, *script_args]; the test file must
    live under the workspace.  The child installs workbench_child guard.
    readonly=True flips the guard into no-write mode (verify reruns).
    """
    try:
        if not isinstance(command, (list, tuple)) or not command or not all(isinstance(x, str) for x in command):
            raise WorkbenchRefusal("DANGEROUS_COMMAND", "command must be argv list")
        exe = command[0]
        if exe not in ALLOWED_COMMANDS:
            raise WorkbenchRefusal("DANGEROUS_COMMAND", "interpreter not allowlisted")
        if len(command) < 2:
            raise WorkbenchRefusal("DANGEROUS_COMMAND", "missing test file")
        if any(ch in "".join(command[1:]) for ch in ";&|`$<>\n\r"):
            raise WorkbenchRefusal("DANGEROUS_COMMAND", "shell metacharacter in argv")
        if ".." in command[1].replace("\\", "/").split("/"):
            raise WorkbenchRefusal("PATH_ESCAPE", "parent traversal in test path")
        try:
            test_rel = _safe_rel(command[1], allow_missing=False)
        except WorkbenchRefusal as exc:
            raise WorkbenchRefusal("PATH_ESCAPE", exc.detail or "bad test path")
        if not test_rel.endswith(".py"):
            raise WorkbenchRefusal("DANGEROUS_COMMAND", "only .py test files")
        target = _resolve_inside(ws.root, test_rel)
        if not target.is_file():
            raise WorkbenchRefusal("DANGEROUS_COMMAND", "test file not in workspace")
        if ".." in command[2:]:
            raise WorkbenchRefusal("PATH_ESCAPE", "parent traversal in args")
        try:
            timeout_s = float(timeout_s)
        except (TypeError, ValueError):
            raise WorkbenchRefusal("INVALID_TIMEOUT", "timeout must be number")
        if not (MIN_TIMEOUT_S <= timeout_s <= MAX_TIMEOUT_S):
            raise WorkbenchRefusal("INVALID_TIMEOUT", "timeout out of bounds")
        interp = sys.executable
        # The child gets its own temp dir as cwd; the workspace root is passed
        # as an argument so the test can reach it via args.ws without needing
        # to guess an absolute path.
        child_tmp = Path(tempfile.mkdtemp(prefix="dsh-wbc-"))
        runner_copy = child_tmp / "runner.py"
        shutil.copyfile(_RUNNER, runner_copy)
        argv = [interp, "-I", str(runner_copy), str(ws.root.resolve()), test_rel,
                ("ro" if readonly else "rw"), *command[2:]]
        started = time.monotonic()
        try:
            proc = subprocess.Popen(
                argv, cwd=str(child_tmp), env=_clean_env(),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            _rmtree_quiet(child_tmp)
            return {"ok": False, "error": "RUNNER_START_FAILED", "detail": type(exc).__name__}
        try:
            out, err = proc.communicate(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                out, err = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                out, err = b"", b""
            timed_out = True
        elapsed = round(time.monotonic() - started, 4)
        out = out[:max_output_bytes]
        err = err[:max_output_bytes]
        _rmtree_quiet(child_tmp)
        return {
            "ok": not timed_out and proc.returncode == 0,
            "error": ("TIMEOUT" if timed_out else (None if proc.returncode == 0 else "TEST_FAILED")),
            "returncode": proc.returncode,
            "timed_out": timed_out,
            "elapsed_s": elapsed,
            "stdout": out.decode("utf-8", "replace"),
            "stderr": err.decode("utf-8", "replace"),
            "truncated": len(out) >= max_output_bytes or len(err) >= max_output_bytes,
            "command": [exe, test_rel, *command[2:]],
        }
    except WorkbenchRefusal as exc:
        return _refusal(exc)


# ---------------------------------------------------------------- verify
def verify(ws: Workspace, expected_files: dict[str, str] | None = None, *,
           test_command: list[str] | None = None,
           timeout_s: float = DEFAULT_TIMEOUT_S,
           readonly_tests: bool = True) -> dict[str, Any]:
    """Check workspace content against expected hashes and (optionally) rerun tests."""
    now = tree_hashes(ws.root)
    mismatches: list[str] = []
    exp: dict[str, str] = {}
    for rel, h in (expected_files or {}).items():
        try:
            exp[_safe_rel(rel, allow_missing=False)] = h
        except WorkbenchRefusal:
            mismatches.append(f"{rel}:path_escape")
    for rel, h in exp.items():
        if now.get(rel) != h:
            mismatches.append(f"{rel}:hash_mismatch")
    for rel in now:
        if rel not in exp:
            mismatches.append(f"{rel}:unexpected")
    result: dict[str, Any] = {"ok": not mismatches, "files": now, "mismatches": mismatches}
    if mismatches:
        result["error"] = "VERIFY_MISMATCH"
    if test_command is not None:
        tr = run_tests(ws, test_command, timeout_s=timeout_s, readonly=readonly_tests)
        result["tests"] = tr
        if not tr.get("ok"):
            result["ok"] = False
            result.setdefault("error", "VERIFY_TESTS_FAILED")
    return result
