"""T-429 host-only minimal search/open CLI; stub and live are explicit and labelled.

    py -B bin/wsr0_search.py search "query" --mode live --run-id r1 --cell-id c1
    py -B bin/wsr0_search.py open --url https://public.example/ --mode live --run-id r2 --cell-id c1
    py -B bin/wsr0_search.py search "example" --mode stub --run-id r3 --cell-id c1

Each run/cell is fresh and gets its own journal. The default state root is
runs/web-search-r0; set --state-root to isolate another experiment.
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
from herness_search.wsr0 import (  # noqa: E402
    DEFAULT_ALLOWLIST, DEFAULT_MAX_BYTES, DEFAULT_MAX_CHARS, DEFAULT_MAX_REDIRECTS,
    DEFAULT_TIMEOUT, Policy, Refusal, Request, failed_response, process,
)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    search = sub.add_parser("search", help="one public search request")
    search.add_argument("query")
    search.add_argument("--engine", choices=("auto", "ddg-html", "bing-rss"), default="auto")
    opn = sub.add_parser("open", help="one direct allowlisted URL; no search index")
    opn.add_argument("--url", required=True)
    for item in (search, opn):
        item.add_argument("--mode", choices=("live", "stub"), required=True)
        item.add_argument("--run-id", default=None)
        item.add_argument("--cell-id", default=None)
        item.add_argument("--state-root", default=str(ROOT / "runs" / "web-search-r0"))
        item.add_argument("--allow-host", action="append", dest="allow_hosts", default=None)
        item.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
        item.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
        item.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
        item.add_argument("--max-redirects", type=int, default=DEFAULT_MAX_REDIRECTS)
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        policy = Policy.build(
            allowlist=DEFAULT_ALLOWLIST if args.allow_hosts is None else args.allow_hosts,
            max_bytes=args.max_bytes, max_chars=args.max_chars, timeout=args.timeout,
            max_redirects=args.max_redirects)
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
