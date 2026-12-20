"""T-544 local checkpoint JSONL CLI (unwired). Verify/head/append via explicit --file.

Examples:
  python bin/journal_checkpoint_cli.py verify log.jsonl [--json]
  python bin/journal_checkpoint_cli.py head log.jsonl [--json]
  python bin/journal_checkpoint_cli.py append log.jsonl --digest SHA256_HEX --seq N [--at LABEL]
Never prints event content; caller supplies SHA-256 hex of the event (not raw),
and no HMAC key is accepted/logged by this CLI. Unkeyed chain only; untrusted
head/verify cannot prove absence of whole-file rewrite without external witness.
Exit: 0 successful action, 1 invalid/tampered log/append failure, 2 bad args.
"""
from __future__ import annotations
import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.journal_checkpoint import CheckpointError, CheckpointLog, _HEX


def _published(value: dict, *, typed: bool) -> None:
    if typed: print(json.dumps(value, ensure_ascii=False, sort_keys=True))
    elif not value.get("ok"): print(f"FAIL {value['error']['code']}", file=sys.stderr)
    elif "event_digest" in value: print(f"seq={value['seq']} root={value['root']}")
    else: print(f"ok count={value['count']} last_seq={value['last_seq']}")


def _fail(code: str, message: str, typed: bool) -> int:
    _published({"ok": False, "error": {"code": code, "message": message[:200]}}, typed=typed)
    return 2 if code == "bad-input" else 1


def run_verify(file, *, seq=None, root=None) -> dict:
    log = CheckpointLog(file)
    rows = log.rows()
    ok = log.verify(expected_seq=seq, expected_root=root)
    if not ok:
        raise CheckpointError("checkpoint chain invalid or expected head mismatch")
    return {"ok": True, "count": len(rows), "last_seq": rows[-1].seq if rows else 0,
            "last_root": rows[-1].root if rows else None}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Local offline journal checkpoint helper")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("verify", "head"):
        q = sub.add_parser(name); q.add_argument("file", help="explicit checkpoint JSONL path")
        q.add_argument("--json", action="store_true")
    a = sub.choices["verify"]; a.add_argument("--expect-seq", type=int); a.add_argument("--expect-root")
    q = sub.add_parser("append"); q.add_argument("file"); q.add_argument("--json", action="store_true")
    q.add_argument("--digest", required=True, help="lowercase SHA-256 digest of an event; never raw event")
    q.add_argument("--seq", required=True, type=int, help="positive, contiguous next sequence")
    q.add_argument("--at", default="cli")
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    typed = "--json" in raw_argv
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            args = p.parse_args(raw_argv)
    except SystemExit as exc:
        if exc.code:
            text_error = err.getvalue()
            if "unrecognized arguments" in text_error:
                return _fail("bad-input", "unrecognized argument (value not echoed)", typed)
            # Do not reflect arbitrary invocation values into diagnostics; argv
            # is caller data and may contain a mistyped secret or path.
            return _fail("bad-input", "invalid arguments; see usage", typed)
        return 0
    try:
        if args.command == "verify":
            try: out = run_verify(args.file, seq=args.expect_seq, root=args.expect_root)
            except CheckpointError as exc: return _fail("checkpoint-invalid", str(exc), args.json)
        elif args.command == "head":
            try:
                rows = CheckpointLog(args.file).rows()
                if not CheckpointLog(args.file).verify(): raise CheckpointError("checkpoint chain invalid")
                cp = rows[-1] if rows else None
                out = {"ok": True, "head": cp.as_dict() if cp is not None else None}
            except CheckpointError as exc: return _fail("checkpoint-invalid", str(exc), args.json)
        else:
            if not isinstance(args.digest, str) or not _HEX.fullmatch(args.digest): return _fail("bad-input", "--digest must be 64 lowercase hex chars", args.json)
            if args.seq < 1: return _fail("bad-input", "--seq must be positive", args.json)
            try:
                cp = CheckpointLog(args.file).append(args.digest, seq=args.seq, at=args.at)
                out = {"ok": True, "event_digest": cp.event_digest, "seq": cp.seq, "root": cp.root, "at": cp.at}
            except CheckpointError as exc: return _fail("append-refused", str(exc), args.json)
        _published(out, typed=True)
        return 0
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        return _fail("io-or-input-error", str(exc), getattr(args, "json", False))


if __name__ == "__main__":
    raise SystemExit(main())
