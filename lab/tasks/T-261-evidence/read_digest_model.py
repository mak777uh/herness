#!/usr/bin/env python3
"""T-261 independent model of loopmod::tool_read_in line window/hash loop.

The formatting, READ_OUTPUT check order and hasher.update-before-fit are modeled
independently in Python; no loopmod/main/accept/gates files are edited. Run from
repo root or directly: python lab/tasks/T-261-evidence/read_digest_model.py.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
READ_OUTPUT = 8 * 1024


class TailReadError(Exception):
    pass


def _line_chunks(data: bytes, error_line: int | None):
    """Yield (1-based line number, raw bytes) like BufRead::read_until(b'\\n')."""
    pos = 0
    line_no = 0
    while pos < len(data):
        if error_line is not None and line_no + 1 == error_line:
            raise TailReadError(f"injected read error at line {line_no + 1}")
        line_no += 1
        nl = data.find(b"\n", pos)
        if nl < 0:
            chunk = data[pos:]
            pos = len(data)
        else:
            chunk = data[pos:nl + 1]
            pos = nl + 1
        yield line_no, chunk


def read_model(data: bytes, from_line: int = 1, error_line: int | None = None) -> dict:
    """Mirror loopmod current order: hasher.update before size check, then break."""
    out_len = 0
    hasher = hashlib.sha256()
    total = 0
    next_line = from_line
    stopped = False
    shown_first = None
    shown_last = None
    error = None
    if from_line < 1:
        from_line = 1
    try:
        for total_line, chunk in _line_chunks(data, error_line):
            total = total_line
            hasher.update(chunk)  # current loop: update BEFORE size check / break
            if total < from_line:
                continue
            raw = chunk.decode("utf-8")
            line = raw[:-1] if raw.endswith("\n") else raw
            line = line[:-1] if line.endswith("\r") else line
            rendered = f"{total}: {line}\n".encode("utf-8")
            if out_len + len(rendered) > READ_OUTPUT:
                if out_len == 0:
                    return {
                        "ok": False,
                        "error": "K4_RESOURCE_LIMIT: first line longer than READ_OUTPUT",
                        "total_seen": total,
                        "shown_range": None,
                        "next_line": None,
                        "digest": hasher.hexdigest(),
                        "digest_scope": "prefix_including_unshown_line",
                        "complete": False,
                    }
                stopped = True
                next_line = total
                break
            out_len += len(rendered)
            if shown_first is None:
                shown_first = total
            shown_last = total
            next_line = total + 1
    except TailReadError as exc:
        error = str(exc)
    if error is not None:
        return {
            "ok": False,
            "error": error,
            "total_seen": total,
            "shown_range": [shown_first, shown_last] if shown_first is not None else None,
            "next_line": None,
            "digest": None,
            "digest_scope": "none_on_error",
            "complete": False,
        }
    if out_len == 0:
        return {
            "ok": True,
            "message_kind": "empty_or_start_past_eof",
            "total_seen": total,
            "shown_range": None,
            "next_line": from_line,
            "digest": None,
            "digest_scope": "none",
            "complete": False,
        }
    return {
        "ok": True,
        "message_kind": "truncated" if stopped else "claims_file_read_in_full",
        "total_seen": total,
        "shown_range": [shown_first, shown_last],
        "next_line": next_line,
        "digest": hasher.hexdigest(),
        "digest_scope": f"lines:1..{total}" if stopped else f"lines:1..{total}",
        "complete": not stopped,
    }


def digest16(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def main() -> int:
    task_ev = Path(__file__).resolve().parent
    not_claimed = (REPO / "NOT-CLAIMED.md").read_bytes()
    lines = not_claimed.splitlines(keepends=True)
    sizes = [len(x) for x in lines]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    loopmod_sha = hashlib.sha256((REPO / "core-rs/src/loopmod.rs").read_bytes()).hexdigest()
    actual = {}
    for start in (1, 36, 43):
        actual[f"NOT-CLAIMED from {start}"] = read_model(not_claimed, start)
    # Third invisible line relative to visible 1..35 is line 38.
    changed = list(lines)
    changed[37] = changed[37] + b" [third-invisible-change]"
    third = b"".join(changed)
    changed_model = read_model(third, 1)
    # Boundary cases requested by the audit.
    no_trailing_lf = not_claimed[:-1] if not_claimed.endswith(b"\n") else not_claimed
    crlf = not_claimed.replace(b"\n", b"\r\n")
    synth_long_first = b"x" * 9000 + b"\n"
    synth_long_after = b"a\nb\n" + b"x" * 9000 + b"\n"
    cases = {
        "actual_not_claimed": {
            "bytes": len(not_claimed),
            "lines": len(lines),
            "sha256": hashlib.sha256(not_claimed).hexdigest(),
            "line_lengths": sizes,
            "runs": {str(k): v for k, v in actual.items()},
            "full_file_digest16": digest16(not_claimed),
            "prefix35_36_43_44": [digest16(b"".join(lines[:n])) for n in (35, 36, 42, 43, 44)],
        },
        "third_invisible_line_changed": {
            "changed_line": 38,
            "changed_sha256": hashlib.sha256(third).hexdigest(),
            "changed_full_digest16": digest16(third),
            "run_from_1": changed_model,
            "note": "same visible 1..35 and same digest16 as original while full file differs",
        },
        "no_trailing_lf": {
            "bytes": len(no_trailing_lf),
            "sha256": hashlib.sha256(no_trailing_lf).hexdigest(),
            "run_from_1": read_model(no_trailing_lf, 1),
            "full_digest16": digest16(no_trailing_lf),
        },
        "crlf": {
            "bytes": len(crlf),
            "sha256": hashlib.sha256(crlf).hexdigest(),
            "run_from_1": read_model(crlf, 1),
            "full_digest16": digest16(crlf),
        },
        "empty": {
            "bytes": 0,
            "sha256": hashlib.sha256(b"").hexdigest(),
            "run_from_1": read_model(b"", 1),
        },
        "tail_read_error_before_fit": {
            "run_from_1_error_line_20": read_model(not_claimed, 1, error_line=20),
        },
        "tail_read_error_after_break": {
            "run_from_1_error_line_37": read_model(not_claimed, 1, error_line=37),
            "note": "current loop breaks at line 36 and never detects error at 37",
        },
        "long_line_first": {
            "run_from_1": read_model(synth_long_first, 1),
        },
        "long_line_after_prefix": {
            "run_from_1": read_model(synth_long_after, 1),
        },
        "different_start_2": {
            "run_from_2": read_model(not_claimed, 2),
        },
    }
    out = {
        "schema": "t261-read-digest-model-v1",
        "head": head,
        "loopmod_sha256": loopmod_sha,
        "read_output": READ_OUTPUT,
        "model": "independent Python model of loopmod read loop; no loopmod/main/accept/gates edits",
        "model_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "not_claimed_file": "NOT-CLAIMED.md",
        "actual": actual,
        "cases": cases,
        "red_facts": {
            "visible_1_35_digest_covers_1_36": actual["NOT-CLAIMED from 1"]["digest"][:16],
            "visible_36_42_digest_covers_1_43": actual["NOT-CLAIMED from 36"]["digest"][:16],
            "visible_43_44_digest_covers_1_44": actual["NOT-CLAIMED from 43"]["digest"][:16],
            "audit_expected_1_35": "82e8b3baec99cd15",
            "audit_expected_36_42": "155cd9638849edb9",
            "audit_expected_43_44": "cfc9b03cbe0dc30f",
            "matches_audit": (
                actual["NOT-CLAIMED from 1"]["digest"][:16] == "82e8b3baec99cd15"
                and actual["NOT-CLAIMED from 36"]["digest"][:16] == "155cd9638849edb9"
                and actual["NOT-CLAIMED from 43"]["digest"][:16] == "cfc9b03cbe0dc30f"
            ),
            "third_invisible_same_digest": changed_model["digest"] == actual["NOT-CLAIMED from 1"]["digest"],
            "tail_error_after_break_returns": cases["tail_read_error_after_break"]["run_from_1_error_line_37"],
        },
    }
    (task_ev / "RED-read-digest.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out["red_facts"], ensure_ascii=False, indent=1))
    for start in (1, 36, 43):
        r=actual[f"NOT-CLAIMED from {start}"]
        print("from",start,"shown",r.get("shown_range"),"total",r.get("total_seen"),"next",r.get("next_line"),"digest",r.get("digest","")[:16],"kind",r.get("message_kind"))
    print("third_changed_same_digest", out["red_facts"]["third_invisible_same_digest"], "full", out["cases"]["third_invisible_line_changed"]["changed_full_digest16"])
    for k in ("no_trailing_lf","crlf","empty","long_line_first","long_line_after_prefix"):
        z=cases[k].get("run_from_1") or cases[k].get("run_from_2")
        print(k, {x:z.get(x) for x in ("ok","error","message_kind","shown_range","next_line","total_seen")}, (z.get("digest") or "")[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
