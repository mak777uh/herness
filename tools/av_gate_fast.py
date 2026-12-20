"""Offline-гейт: AST-аудит (только чтение / без сети), дрейф схемы, детерминизм,
полнота дельт, чувствительность recall-экзамена. Windows-лейны тут НЕ оцениваются."""
from __future__ import annotations
import argparse, ast, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from core import agent_view as av
from core import agent_view_codec as codec
from tools import av_fixture_app as fx
from tools import av_recall_exam as exam
from tools.av_preflight import aggregate, sha256_file, ROOT, SCHEMA

FORBIDDEN_ATTR = {"Invoke", "SetValue", "SetFocus", "SendInput", "keybd_event", "mouse_event",
                  "SetWindowText", "SendMessage", "PostMessage", "Toggle", "Expand", "Collapse",
                  "Select", "Scroll", "SetScrollPercent"}
FORBIDDEN_IMPORT = {"socket", "urllib", "http", "requests", "httpx", "aiohttp",
                    "ftplib", "smtplib", "telnetlib", "ssl"}


def ast_audit(paths: list[pathlib.Path]) -> dict:
    viol = []
    for p in paths:
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTR:
                viol.append({"file": p.name, "line": node.lineno, "kind": "attr", "name": node.attr})
            if isinstance(node, ast.Import):
                for al in node.names:
                    if al.name.split(".")[0] in FORBIDDEN_IMPORT:
                        viol.append({"file": p.name, "line": node.lineno, "kind": "import", "name": al.name})
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in FORBIDDEN_IMPORT:
                viol.append({"file": p.name, "line": node.lineno, "kind": "import", "name": node.module})
    return viol


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=False)
    ap.add_argument("--ast-only", action="store_true")
    a = ap.parse_args()
    core_files = sorted((ROOT / "core").glob("agent_view*.py"))
    checks = []

    v = ast_audit(core_files)
    checks.append({"id": "AST_READONLY_NO_NETWORK", "status": "PASS" if not v else "FAIL", "detail": v})
    if a.ast_only:
        rep = {"tool": "av_gate_fast", "checks": checks, "status": aggregate(checks)}
        print(json.dumps(rep, ensure_ascii=False, indent=1)); return 0 if not v else 1

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    drift = []
    if sorted(schema["required"]) != sorted(av.REQUIRED_TOP): drift.append("top")
    if sorted(schema["definitions"]["entity_full"]["required"]) != sorted(av.REQUIRED_ENTITY): drift.append("entity")
    if sorted(schema["definitions"]["capability_full"]["required"]) != sorted(av.REQUIRED_CAP): drift.append("cap")
    checks.append({"id": "SCHEMA_DRIFT", "status": "PASS" if not drift else "FAIL", "detail": drift})

    raw = fx.build()
    ids = {av.make_snapshot(raw, seq=1, at_ms=1000 + i)["view_id"] for i in range(100)}
    checks.append({"id": "DETERMINISM_100", "status": "PASS" if len(ids) == 1 else "FAIL",
                   "detail": {"distinct_view_ids": len(ids)}})

    base = av.make_snapshot(raw, seq=1, at_ms=1000)
    bad = []
    sizes = {"L0_full": len(av.canonical_json(base).encode("utf-8"))}
    for p in fx.PERTURBATIONS:
        cur = av.make_snapshot(fx.perturb(raw, p), prev=base, seq=2, at_ms=1500)
        cert = av.diff(base, cur)["certificate"]
        if not cert["complete"]:
            bad.append({"perturbation": p, "cert": cert})
        if p == "drag_window":
            types = {d["type"] for d in cur["deltas"]}
            if types != {"frame_changed"}:
                bad.append({"perturbation": p, "unexpected_deltas": sorted(types)})
        if p == "rerender":
            if {e["eid"] for e in base["entities"]} != {e["eid"] for e in cur["entities"]}:
                bad.append({"perturbation": p, "issue": "eid churn on rerender"})
    checks.append({"id": "DELTA_COMPLETENESS_EXAM", "status": "PASS" if not bad else "FAIL", "detail": bad})

    for lv in codec.LEVELS:
        sizes[lv] = len(av.canonical_json(codec.project(base, lv, query={"name_contains": "сохр"}, k=8)).encode("utf-8"))
    mono = sizes["L0_full"] > sizes["L1_interactive"] > sizes["L2_task"] > sizes["L4_handle"]
    checks.append({"id": "CODEC_MONOTONIC", "status": "PASS" if mono else "FAIL", "detail": sizes})

    clean, planted = exam.run(0.0), exam.run(0.2)
    ok = clean["recall"] == 1.0 and planted["recall"] < 0.95
    checks.append({"id": "RECALL_EXAM_SENSITIVITY", "status": "PASS" if ok else "FAIL",
                   "detail": {"clean": clean["recall"], "planted": planted["recall"],
                              "scope": "PIPELINE_RECALL only"}})

    canary = fx.CANARY
    leak = any(canary in av.canonical_json(codec.project(base, lv)) for lv in codec.LEVELS)
    checks.append({"id": "PASSWORD_CANARY", "status": "FAIL" if leak else "PASS", "detail": {"leak": leak}})

    checks.append({"id": "WINDOWS_COLLECTOR", "status": "SKIP",
                   "detail": "R0.3 not delivered; UIA/PrintWindow/OCR unmeasured"})

    rep = {"tool": "av_gate_fast", "schema": "herness.av-gate.v1", "checks": checks,
           "status": aggregate(checks),
           "artifacts": {str(SCHEMA.relative_to(ROOT)): sha256_file(SCHEMA)}}
    txt = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.report:
        pathlib.Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.report).write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if rep["status"] in ("PASS", "PARTIAL") else 1


if __name__ == "__main__":
    raise SystemExit(main())
