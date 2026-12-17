#!/usr/bin/env python3
"""T-269 same-host child-start / listener probes around controlled blocks."""
from __future__ import annotations

import json, socket, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

PY = sys.executable
OUT = Path(__file__).with_name('host-probes.jsonl')


def one(cmd):
    t = time.perf_counter()
    p = subprocess.run(cmd, capture_output=True)
    return round((time.perf_counter() - t) * 1000, 1), p.returncode


def listener(port):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.2):
            return True
    except OSError:
        return False


def main():
    lock = Path(r'C:\111\herness-lab\ops\harness.lock')
    rec = {
        'at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'pwsh_no_profile_exit_ms': [one(['pwsh', '-NoProfile', '-Command', 'exit 0'])[0] for _ in range(3)],
        'python_child_ms': [one([PY, '-c', 'pass'])[0] for _ in range(3)],
        'listeners_127_0_0_1': {str(p): listener(p) for p in (8790, 8791, 8792, 8797)},
        'lock_exists': lock.exists(),
    }
    with OUT.open('a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == '__main__':
    main()
