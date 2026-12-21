#!/usr/bin/env python3
"""K9 checker: composition_preserves для инструментов и мостов."""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def check(chain: dict) -> tuple[bool, str]:
    adjacent = chain.get("adjacent")
    downstream = chain.get("downstream", [])
    steps = chain.get("steps", [])

    if adjacent is None:
        return False, "K9_ADJACENT_REQUIRED"

    adj_dest = adjacent.get("dest")
    for b in downstream:
        if not b.get("proven", False):
            return False, "K9_CHAIN_UNPROVEN"
        if b.get("dest") != adj_dest:
            return False, "K9_DOWNSTREAM_MISSING_DEST"

    has_secret = any(s.get("action") == "readSecret" for s in steps)
    has_net = any(s.get("action") == "sendNet" for s in steps)
    if has_secret and has_net:
        return False, "K9_TAINT_ESCAPE"

    return True, "ok"

def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--input", "-i", required=True, help="JSON-файл с описанием цепочки")
    args = p.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    ok, code = check(data)
    result = {"ok": ok, "code": code, "rc": 0 if ok else 3}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if ok else 3

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
