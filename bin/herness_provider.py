"""T-141: herness.provider.v1 v0 — read-only law-aware provider sidecar.

    python bin/herness_provider.py serve \
        --cells cells.json --stacks stacks.json \
        --owner-pub owner.pub --provider-key provider.key \
        [--parts-root parts] [--port 8798]

Только loopback; read-only; без /auth, /deed-proof, /run, write, shell, self-mod.
Ключи читаются из файлов только на старте и не печатаются; запросы/тела не
логируются. Это не UI и не ядро. v0 обслуживает только kind=citizen; союзы —
будущая T-146.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from provider.errors import ProviderError  # noqa: E402
from provider.server import create_provider_server  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness.provider.v1 v0 read-only sidecar")
    parser.add_argument("command", choices=("serve",))
    parser.add_argument("--cells", required=True)
    parser.add_argument("--stacks", required=True)
    parser.add_argument("--owner-pub", required=True)
    parser.add_argument("--provider-key", required=True)
    parser.add_argument("--parts-root", default=str(ROOT / "parts"))
    parser.add_argument("--lexspec-root", default=None,
                        help="необязательный pilot-корень lexspec statement (pinned lexcheck остаётся parts/lexspec)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8798)
    args = parser.parse_args(argv)
    try:
        server = create_provider_server(
            args.cells, args.stacks, args.owner_pub, args.provider_key,
            parts_root=args.parts_root, lexspec_root=args.lexspec_root,
            host=args.host, port=args.port)
    except (ProviderError, OSError, ValueError) as error:
        code = getattr(error, "code", "STARTUP_FAILED")
        print(f"FAIL: {code}: {error}", file=sys.stderr)
        return 2
    host, port = server.server_address[:2]
    print(f"herness.provider.v1 listening on http://{host}:{port} (read-only; cells=citizen)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
