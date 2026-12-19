"""T-429 host-only minimal search/extract CLI. One operation per run/cell.

    python -B bin/web_search_r0.py search "herness" --mode live --run-id r1 --cell-id c1
    python -B bin/web_search_r0.py open --url https://example.com/ --mode live --run-id r2 --cell-id c1
    python -B bin/web_search_r0.py search "herness" --mode stub --run-id r3 --cell-id c1

Explicit HERNESS_RUN_ID and HERNESS_CELL_ID may replace both flags. State goes
only to --state-root/web-search-r0/<run>/<cell>. Existing run/cell is refused.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.web_search_r0 import (  # noqa: E402
    DEFAULT_ALLOWLIST, DEFAULT_MAX_BYTES, DEFAULT_MAX_CHARS, DEFAULT_TIMEOUT,
    Policy, Refusal, Request, failed_response, process,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="web_search_r0.py", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    search = sub.add_parser("search", help="one public search request")
    search.add_argument("query", help="non-empty query (at most 512 characters)")
    search.add_argument("--engine", choices=("auto", "ddg-html", "bing-rss"), default="auto")
    opn = sub.add_parser("open", help="one directly addressed allowlisted URL (not an index)")
    opn.add_argument("--url", required=True)
    for item in (search, opn):
        item.add_argument("--mode", choices=("live", "stub"), required=True)
        item.add_argument("--run-id", default=None)
        item.add_argument("--cell-id", default=None)
        item.add_argument("--state-root", default=str(ROOT / "runs" / "web-search-r0"))
        item.add_argument("--allow-host", action="append", dest="allow_hosts", default=None,
                          help="repeat exact hostname; replaces defaults when present")
        item.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
        item.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
        item.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        policy = Policy.build(allowlist=DEFAULT_ALLOWLIST if args.allow_hosts is None else args.allow_hosts,
                              max_bytes=args.max_bytes, max_chars=args.max_chars, timeout=args.timeout)
        request = Request(args.state_root, args.run_id, args.cell_id, args.mode, args.command,
                          args.query if args.command == "search" else args.url,
                          getattr(args, "engine", "auto"))
        result = process(request, policy)
    except Refusal as exc:
        print(json.dumps(failed_response(exc), ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
