"""T-189: stream start without a Python subprocess; JSONL contract remains."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def main() -> int:
    src = (ROOT / "core-rs" / "accept-run.ps1").read_text(encoding="utf-8", errors="replace")
    check("accept-run no longer launches Python for stream start", "& $python $streamScript start --id" not in src)
    check("accept-run writes run_start/phase in-process (WriteAllLines)",
          "WriteAllLines($streamPath" in src and "$runStartJson" in src and "$phaseJson" in src)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "stream.jsonl"
        env = dict(__import__("os").environ, HERNESS_STREAM_FILE=str(out))
        p = subprocess.run([sys.executable, str(ROOT / "bin" / "stream_base.py"), "start", "--id", "T-189-check"],
                           cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=30)
        lines = out.read_text(encoding="utf-8").splitlines() if out.exists() else []
        objs = [json.loads(x) for x in lines]
        check("stream_base start contract: run_start then phase, thinking, t_ms=0",
              p.returncode == 0 and len(objs) == 2 and objs[0]["type"] == "run_start" and objs[0]["id"] == "T-189-check"
              and objs[0]["t_ms"] == 0 and objs[1]["type"] == "phase" and objs[1]["phase"] == "thinking" and objs[1]["t_ms"] == 0)
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-189 stream-start: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
