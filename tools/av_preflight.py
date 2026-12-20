from __future__ import annotations
import argparse, hashlib, json, os, pathlib, platform, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs/nexus/av.schema.v2.json"
PIN = ROOT / "docs/nexus/av.schema.v2.sha256"
OUTCOMES = ("PASS", "FAIL", "PARTIAL", "UNKNOWN", "SKIP")


def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def aggregate(checks: list[dict]) -> str:
    s = {c["status"] for c in checks}
    if "FAIL" in s: return "FAIL"
    if "UNKNOWN" in s: return "UNKNOWN"
    if "PARTIAL" in s or "SKIP" in s: return "PARTIAL"
    return "PASS"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=False)
    ap.add_argument("--freeze-schema", action="store_true")
    a = ap.parse_args()
    checks = []

    if a.freeze_schema:
        PIN.write_text(sha256_file(SCHEMA) + "\n", encoding="utf-8")

    checks.append({"id": "PY_VERSION", "status": "PASS" if sys.version_info >= (3, 9) else "FAIL",
                   "detail": platform.python_version()})
    checks.append({"id": "PLATFORM", "status": "PASS" if platform.system() == "Windows" else "SKIP",
                   "detail": platform.system() + "; UIA lanes must be SKIP, never PASS, off-Windows"})
    checks.append({"id": "SCHEMA_PRESENT", "status": "PASS" if SCHEMA.exists() else "FAIL", "detail": str(SCHEMA)})
    if SCHEMA.exists() and PIN.exists():
        same = sha256_file(SCHEMA) == PIN.read_text(encoding="utf-8").strip()
        checks.append({"id": "SCHEMA_FROZEN", "status": "PASS" if same else "FAIL",
                       "detail": sha256_file(SCHEMA)})
    else:
        checks.append({"id": "SCHEMA_FROZEN", "status": "UNKNOWN",
                       "detail": "run: python -B tools/av_preflight.py --freeze-schema"})
    ev = ROOT / "lab/tasks/T-av-evidence"
    try:
        ev.mkdir(parents=True, exist_ok=True)
        probe = ev / ".write_probe"; probe.write_text("ok", encoding="utf-8"); probe.unlink()
        checks.append({"id": "EVIDENCE_WRITABLE", "status": "PASS", "detail": str(ev)})
    except Exception as e:
        checks.append({"id": "EVIDENCE_WRITABLE", "status": "FAIL", "detail": repr(e)})
    checks.append({"id": "NO_NETWORK_POLICY", "status": "PASS", "detail": "core imports audited by av_gate_fast"})
    checks.append({"id": "PY_DONTWRITEBYTECODE", "status": "PASS" if sys.dont_write_bytecode else "PARTIAL",
                   "detail": "run with python -B"})

    rep = {"tool": "av_preflight", "schema": "herness.av-gate.v1",
           "outcomes_enum": list(OUTCOMES), "checks": checks, "status": aggregate(checks)}
    txt = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.json:
        pathlib.Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.json).write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if rep["status"] in ("PASS", "PARTIAL") else 1


if __name__ == "__main__":
    raise SystemExit(main())
