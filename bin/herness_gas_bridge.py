"""T-140: CLI for herness-gas-bridge P1 (loopback sidecar + offline verifier).

No GAS/GOS network calls, no `/auth`, no `/deed` signing oracle, no `/run`.
Keys are read from files and never printed; use temp forge-home for P1.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gas_bridge.bridge import (  # noqa: E402
    BridgeError,
    GasBridge,
    load_bridge_keys,
    verify_artifact,
    verify_deed,
)
from gas_bridge.server import create_bridge_server  # noqa: E402
from provider.crypto import load_public_key  # noqa: E402


def _serve(args) -> int:
    owner_pub, node_key = load_bridge_keys(args.owner_pub, args.node_key)
    bridge = GasBridge(
        node_private_key=node_key,
        owner_public_key=owner_pub,
        project=args.project,
        cells=args.cell,
        forge_home=args.forge_home,
        max_calls=args.max_calls,
        max_timeout_s=args.max_timeout,
        max_ttl_s=args.max_ttl,
        audit_path=args.audit,
    )
    server = create_bridge_server(bridge, host=args.host, port=args.port)
    host, port = server.server_address[:2]
    print(f"herness-gas-bridge P1 listening on http://{host}:{port} (loopback, read-only)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def _verify(args) -> int:
    pub = load_public_key(Path(args.node_pub).read_text(encoding="utf-8"))
    artifact = None
    deed = None
    if args.artifact:
        artifact = json.loads(Path(args.artifact).read_text(encoding="utf-8"))
    if args.deed:
        deed = json.loads(Path(args.deed).read_text(encoding="utf-8"))
    artifact_ok = verify_artifact(artifact, pub) if artifact is not None else None
    deed_ok = verify_deed(deed, pub, artifact=artifact) if deed is not None else None
    ok = all(x is not False for x in (artifact_ok, deed_ok))
    print(json.dumps({"artifact_ok": artifact_ok, "deed_ok": deed_ok, "ok": ok}, ensure_ascii=False))
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness-gass-bridge P1 (read-only, loopback)")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="run loopback bridge sidecar")
    serve.add_argument("--project", required=True)
    serve.add_argument("--cell", action="append", required=True, help="allowed approved cell-forge id (repeatable)")
    serve.add_argument("--forge-home", required=True, help="temp cell-forge ui-home (never active root/UI)")
    serve.add_argument("--owner-pub", required=True)
    serve.add_argument("--node-key", required=True)
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8797)
    serve.add_argument("--audit", default=None)
    serve.add_argument("--max-calls", type=int, default=8)
    serve.add_argument("--max-timeout", type=float, default=10.0)
    serve.add_argument("--max-ttl", type=float, default=3600.0)
    verify = sub.add_parser("verify", help="offline verify artifact/deed with node pubkey")
    verify.add_argument("--node-pub", required=True)
    verify.add_argument("--artifact", default=None)
    verify.add_argument("--deed", default=None)
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            return _serve(args)
        return _verify(args)
    except (BridgeError, OSError, ValueError, KeyError) as error:
        print(f"REFUSED: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
