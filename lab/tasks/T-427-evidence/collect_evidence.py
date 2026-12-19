#!/usr/bin/env python3
"""T-427 evidence collector: runs the workbench test suite (unittest -v) and the
CLI smoke on the shipped fixture, and writes JSON artifacts next to this file.

Usage:  python lab/tasks/T-427-evidence/collect_evidence.py
Outputs (same dir): unittest.log, unittest.json, cli-smoke.json, summary.json
Exit code 0 only when every non-skipped test passed and the CLI smoke is ok.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    # 1) unit tests through subprocess with verbose output
    cp = subprocess.run([sys.executable, str(ROOT / "tests" / "test_workbench.py"), "-v"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace",
                        cwd=str(ROOT), timeout=180)
    log = (cp.stdout or "") + (cp.stderr or "")
    (HERE / "unittest.log").write_text(log, encoding="utf-8")
    lines = [ln for ln in log.splitlines() if " ... " in ln]
    passed = [ln for ln in lines if ln.rstrip().endswith("... ok")]
    skipped = [ln for ln in lines if "skipped" in ln]
    failed = [ln for ln in lines if ln.rstrip().endswith("FAIL") or ln.rstrip().endswith("ERROR")]
    # 2) CLI smoke
    import test_workbench as tw
    smoke = tw.run_cli_smoke()
    (HERE / "cli-smoke.json").write_text(json.dumps(smoke, ensure_ascii=False, indent=2), encoding="utf-8")
    code_files = ["core/workbench.py", "core/workbench_child.py", "bin/workbench.py",
                  "tests/test_workbench.py"]
    hashes = {f: sha256_file(ROOT / f) for f in code_files}
    summary = {
        "task": "T-427",
        "owner": "qwen-codework",
        "started_at": started,
        "python": sys.version.split()[0],
        "unittest_rc": cp.returncode,
        "tests_total": len(lines),
        "passed": len(passed),
        "skipped": len(skipped),
        "failed": len(failed),
        "skipped_names": [s.split(" ... ")[0].strip() for s in skipped],
        "cli_smoke_ok": bool(smoke.get("ok")),
        "cli_steps": len(smoke.get("steps", [])),
        "file_sha256": hashes,
        "verdict": "PASS" if (cp.returncode == 0 and smoke.get("ok")) else "FAIL",
    }
    (HERE / "unittest.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
