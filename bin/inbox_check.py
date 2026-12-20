"""inbox_check — INBOX-R2 §3.6 conservation gate (T-370), read-only by default.

    python bin/inbox_check.py --check gtd.json [--json] [--now ISO]
    python bin/inbox_check.py --metrics gtd.json

Checks raw -> atoms/fallback -> decisions -> refs -> derived state by code and
prints metrics: orphan (must be 0), undecided_age_max, fallback_share,
needs_context_share.  Never writes the store; `--check` is read-only even
without the explicit flag.  Exit 0 = balanced, 1 = problems found, 2 = usage/IO.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.inbox_r2 import (  # noqa: E402
    DEFAULT_MAX_AGE_S,
    SCHEMA,
    check_conservation,
)


def _load(path: Path) -> tuple[dict | None, str | None, str | None]:
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        return None, None, f"cannot read {path}: {exc}"
    sha = hashlib.sha256(raw_bytes).hexdigest()
    try:
        data = json.loads(raw_bytes.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        return None, sha, f"invalid JSON in {path}: {exc}"
    return data, sha, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inbox R2 conservation gate (read-only)")
    parser.add_argument("--check", metavar="GTD_JSON", required=True,
                        help="path to gtd.json (herness.gtd.r1); read-only")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--now", default=None,
                        help="override current time (RFC3339 with timezone) for deterministic age checks")
    parser.add_argument("--max-age-s", type=float, default=DEFAULT_MAX_AGE_S,
                        help="age threshold for undecided/needs_context (default 24h; a parameter, not policy)")
    parser.add_argument("--ttl-s", type=float, default=None,
                        help="optional freshness T (overrides --max-age-s when given)")
    parser.add_argument("--metrics", metavar="GTD_JSON", default=None,
                        help="only print metrics for a gtd.json (same read-only check)")
    parser.add_argument("--require-envelopes", action="store_true",
                        help="fail legacy files that have no raw_messages envelopes")
    args = parser.parse_args(argv)

    target = Path(args.metrics if args.metrics is not None else args.check)
    data, sha, error = _load(target)
    if error is not None:
        if args.json or args.metrics:
            print(json.dumps({"schema": SCHEMA, "ok": False, "error": error,
                              "sha256": sha}, ensure_ascii=False))
        else:
            print(f"[FAIL] {error}")
        return 2
    report = check_conservation(data, now=args.now, max_age_s=args.max_age_s,
                                ttl_s=args.ttl_s, require_envelopes=args.require_envelopes)
    out = report.as_dict()
    out["schema"] = SCHEMA
    out["file"] = str(target)
    out["sha256"] = sha
    out["read_only"] = True
    if args.json or args.metrics:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        m = report.metrics
        print(f"inbox_check {target} sha256={sha}")
        print(f"schema={data.get('schema')} layout={m.get('layout')} items={m['atoms_total']} "
              f"raws={m['raw_total']} decisions={m['decisions_total']}")
        print(f"orphan={m['orphan']} undecided_age_max={m['undecided_age_max']} "
              f"fallback_share={m['fallback_share']:.3f} needs_context_share={m['needs_context_share']:.3f}")
        if report.problems:
            print(f"[FAIL] {len(report.problems)} problem(s)")
            for problem in report.problems:
                print(f"  [{problem.code}] {problem.ref}: {problem.message}")
        else:
            print("[OK] conservation holds")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
