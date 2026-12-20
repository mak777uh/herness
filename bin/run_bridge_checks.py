"""T-535 offline bridge/facade/capability/egress check runner (unittest discovery-free list).

    python bin/run_bridge_checks.py [--out FILE] [--timeout SECONDS]
Exit 0 only if all nine named suites ran successfully; 1 for any unittest failure
or nonzero process result; 2 for missing/errored suites (e.g. import error or timeout).
Each suite gets its own child interpreter with cwd and PYTHONPATH pinned to this
repository. The runner never calls network APIs and is not imported by DSH runtime.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    "test_t484_network_bridge",
    "test_t520_web_search_facade",
    "test_network_bridge_cli",
    "test_t525_bridge_facade",
    "test_t526_bridge_capability",
    "test_t531_bridge_capability_integration",
    "test_t533_bridge_end_to_end",
    "test_t455_web_egress_policy",
    "test_t536_bridge_ip_literals",
)
_COUNT = re.compile(r"Ran (\d+) tests? in ", re.M)


def run_one(name: str, timeout: float) -> dict:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONIOENCODING"] = "utf-8"
    start = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, "-m", "unittest", f"tests.{name}", "-v"],
                              cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
        output = proc.stdout + proc.stderr
        rc = proc.returncode
        note = "ok" if rc == 0 else "FAIL"
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") + (exc.stderr or "") if isinstance(exc.stdout, str) else ""
        rc = None
        note = "TIMEOUT"
    except OSError as exc:
        output, rc, note = f"{type(exc).__name__}: {exc}", None, "LAUNCH-ERROR"
    found = _COUNT.search(output)
    count = int(found.group(1)) if found else None
    # A zero-test child exit would be suspicious; unittest normally gives rc=5
    # on no tests, but require explicit count as second guard.
    ok = rc == 0 and count is not None and count > 0 and "FAILED" not in output.splitlines()[-1:] if output else False
    if rc == 0 and not ok:
        note = "NO-TESTS-OR-INCOMPLETE"
    return {"suite": name, "rc": rc, "count": count, "note": note, "ok": ok,
            "elapsed_s": round(time.monotonic() - start, 3), "output": output}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="optional UTF-8 log output file (also printed to stdout)")
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args(argv)
    if args.timeout <= 0 or args.timeout != args.timeout:
        parser.error("--timeout must be positive")
    rows = [run_one(name, args.timeout) for name in SUITES]
    lines = [f"# T-535 offline bridge checks {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
             f"# repository: {ROOT.name}; python: {sys.version.split()[0]}",
             "# summary per suite:"]
    for row in rows:
        lines.append(f"{row['suite']}: {row['note']}; rc={row['rc']}; tests={row['count']}; elapsed_s={row['elapsed_s']}")
    passed = sum(row["ok"] for row in rows)
    cases = sum(row["count"] or 0 for row in rows)
    lines.append(f"TOTAL suites={len(rows)} passed={passed} failed={len(rows) - passed} tests={cases}")
    for row in rows:
        lines.append(f"\n===== {row['suite']} (rc={row['rc']}) =====")
        lines.append(row["output"].rstrip("\n"))
    summary = {"schema": "herness.bridge-checks.v1", "offline_runner": True,
               "suite_count": len(rows), "passed_suites": passed, "tests": cases,
               "ok": passed == len(rows), "suites": [{k: v for k, v in row.items() if k != "output"} for row in rows]}
    text = "\n".join(lines) + "\n"
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    sys.stdout.write("BRIDGE_CHECKS_SUMMARY " + json.dumps(summary, ensure_ascii=False) + "\n")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
