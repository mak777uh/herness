"""T-521 opt-in CLI over core.network_bridge; no runtime wiring or new authority.

--allow-live AND HERNESS_WEB_SMOKE=1 are both required for live. A caller-supplied
fake results JSONL selects an explicit offline adapter; it never falls back to sockets.
`--allow-host` values are exact hosts; other request/response checks stay in core.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.network_bridge import (  # noqa: E402
    BridgeRequest, HttpFetchBackend, NetworkBridge,
)


class FixtureError(ValueError):
    """Explicit fake data is not a valid deterministic test transport."""


class FixtureBackend:
    name = "fixture"

    def __init__(self, path: str):
        self.source = Path(path)
        # Read fixture eagerly: no network and invalid fixture fails before dispatch.
        rows = []
        with self.source.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    if not isinstance(r, dict) or not isinstance(r.get("url"), str):
                        raise FixtureError("fixture requires object rows with url")
                    rows.append(r)
        self.rows = rows

    def fetch(self, url: str, *, max_bytes: int, timeout: float):
        for r in self.rows:
            if r["url"] == url:
                out = dict(r)
                if type(out.get("ok")) is not bool or type(out.get("status")) is not int:
                    raise FixtureError("fixture requires typed bool ok and int status")
                out["truncated"] = bool(out.get("truncated", False))
                return out
        raise FixtureError("fixture response not found for requested url")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Explicit opt-in network fetch bridge CLI")
    p.add_argument("--allow-host", action="append", default=[], help="exact hostname; repeat for multiple hosts")
    p.add_argument("--url", required=True)
    p.add_argument("--agent-id", required=True)
    p.add_argument("--task-id", required=True)
    p.add_argument("--capability", required=True)
    p.add_argument("--max-bytes", type=int, default=200_000)
    p.add_argument("--timeout", type=float, default=20.0)
    p.add_argument("--stub-json", help="JSONL fake transport file for offline tests (no sockets)")
    p.add_argument("--allow-live", action="store_true")
    p.add_argument("--json", action="store_true")
    return p


def build_request(a: argparse.Namespace) -> BridgeRequest:
    return BridgeRequest(op="fetch", agent_id=a.agent_id, task_id=a.task_id,
                         capability=a.capability, url=a.url, max_bytes=a.max_bytes,
                         timeout=a.timeout)


def emit(result: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    elif result.get("ok"):
        print(f"OK {result.get('status')} {result.get('url')} {len(result.get('text',''))} bytes")
    else:
        print(f"REFUSED {result.get('error_kind')}: {result.get('error')}", file=sys.stderr)


def run(args: argparse.Namespace, *, backend=None, environ: dict | None = None) -> tuple[int, dict]:
    req = build_request(args)
    live = bool(args.allow_live) and (environ if environ is not None else os.environ).get("HERNESS_WEB_SMOKE") == "1"
    # --stub-json never gets overridden by enable flags; an explicit offline
    # adapter must be the sole data source and must fail closed on errors.
    if backend is None and args.stub_json:
        try:
            backend = FixtureBackend(args.stub_json)
        except (OSError, UnicodeError, ValueError) as exc:
            return 2, {"ok": False, "kind": "refused", "error_kind": "bad-fixture", "error": f"fixture: {type(exc).__name__}", "backend": "fixture", "data_only": True}
    if backend is None and not live:
        mode = "offline" if args.stub_json else "live-disabled"
        return 2, {"ok": False, "kind": "refused", "error_kind": "live-disabled", "error": "live fetch requires --allow-live AND HERNESS_WEB_SMOKE=1", "backend": mode, "data_only": True}
    bridge = NetworkBridge(allowlist=set(args.allow_host), backend=backend or HttpFetchBackend())
    response = bridge.handle(req).to_dict()
    if response.get("ok"):
        return 0, response
    return 1, response


def main(argv=None, *, backend=None, environ=None) -> int:
    try:
        args = parser().parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)
    code, result = run(args, backend=backend, environ=environ)
    emit(result, args.json)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
