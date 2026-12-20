"""Offline-гейт: AST-аудит (только чтение / без сети), дрейф схемы, детерминизм,
полнота дельт, чувствительность recall-экзамена. Windows-лейны тут НЕ оцениваются."""
from __future__ import annotations
import argparse, ast, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from core import agent_view as av
from core import agent_view_codec as codec
from tools import av_fixture_app as fx
from tools import av_recall_exam as exam
from tools.av_preflight import aggregate, sha256_file, ROOT, SCHEMA, PIN
import hashlib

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


def _load_schema(path: pathlib.Path) -> dict:
    """Read the frozen av.schema.v2.json document (raises on missing/invalid JSON)."""
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def schema_drift(schema: dict, core=None) -> list[str]:
    """Compare the schema document with core.agent_view REQUIRED_TOP / REQUIRED_ENTITY / REQUIRED_CAP.

    Returns a list of drift ids (subset of "top", "entity", "cap", "schema_id", "structure").
    Raises KeyError/TypeError if the schema document is malformed (missing required/definitions).
    """
    av_mod = core if core is not None else av
    drift: list[str] = []
    if not isinstance(schema, dict) or "required" not in schema or "definitions" not in schema:
        return ["structure"]
    if schema.get("$id") not in (None, av_mod.SCHEMA_ID) and schema.get("$id") != "av.schema.v2":
        # $id may be a plain document id ("av.schema.v2.json") or the SCHEMA_ID; anything else is drift
        drift.append("schema_id")
    if sorted(schema.get("required", [])) != sorted(av_mod.REQUIRED_TOP):
        drift.append("top")
    defs = schema.get("definitions", {})
    if not isinstance(defs, dict):
        return sorted(set(drift + ["structure"]))
    if sorted(defs.get("entity_full", {}).get("required", [])) != sorted(av_mod.REQUIRED_ENTITY):
        drift.append("entity")
    if sorted(defs.get("capability_full", {}).get("required", [])) != sorted(av_mod.REQUIRED_CAP):
        drift.append("cap")
    return sorted(drift)


def schema_pin(schema_path: pathlib.Path, pin_path: pathlib.Path | None = None) -> dict:
    """Check the frozen schema file sha256 against docs/nexus/av.schema.v2.sha256 (the pin file)."""
    schema_path = pathlib.Path(schema_path)
    if pin_path is not None:
        pin_path = pathlib.Path(pin_path)
    else:
        # docs/nexus/av.schema.v2.json -> docs/nexus/av.schema.v2.sha256
        pin_path = schema_path.with_name(schema_path.name.rsplit(".", 1)[0] + ".sha256")
    actual = sha256_file(schema_path)
    expected = None
    if pin_path.exists():
        expected = pin_path.read_text(encoding="utf-8").strip().split()[0].lower()
    return {"actual": actual, "expected": expected, "ok": expected is not None and actual == expected}


def build_checks(schema_path: pathlib.Path = SCHEMA, pin_path: pathlib.Path | None = None, *,
                 core_files: list[pathlib.Path] | None = None, schema: dict | None = None) -> tuple[list[dict], dict]:
    """Run all fast gate checks and return (checks, artifacts).  Pure apart from reading the given paths."""
    if core_files is None:
        core_files = sorted((ROOT / "core").glob("agent_view*.py"))
    checks: list[dict] = []
    v = ast_audit(core_files)
    checks.append({"id": "AST_READONLY_NO_NETWORK", "status": "PASS" if not v else "FAIL", "detail": v})

    drift: list[str]
    try:
        schema_doc = schema if schema is not None else _load_schema(schema_path)
        drift = schema_drift(schema_doc)
    except Exception as exc:  # malformed/tampered document -> drift FAIL, not a crash
        drift = ["structure:" + type(exc).__name__]
    checks.append({"id": "SCHEMA_DRIFT", "status": "PASS" if not drift else "FAIL",
                   "detail": {"drift": drift, "schema_path": str(schema_path)} if drift else drift})
    artifacts: dict[str, str] = {}
    try:
        artifacts[str(pathlib.Path(schema_path).relative_to(ROOT))] = sha256_file(pathlib.Path(schema_path))
    except ValueError:
        artifacts[str(schema_path)] = sha256_file(pathlib.Path(schema_path))
    # pin check (only when the schema is the canonical one or a pin was given)
    if pin_path is not None or pathlib.Path(schema_path).resolve() == SCHEMA.resolve():
        p = schema_pin(pathlib.Path(schema_path), pin_path)
        checks.append({"id": "SCHEMA_PIN_SHA256", "status": "PASS" if p["ok"] else "FAIL",
                       "detail": {"actual": p["actual"], "expected": p["expected"]}})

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
    mono = _mono(sizes)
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
    return checks, artifacts


def _mono(sizes: dict) -> bool:
    """Codec monotonicity: the full view is strictly larger than the handle, and the ordered
    levels present are non-increasing in size (L0_full > L1/L2 > L4_handle, with at least one
    intermediate level strictly smaller than full)."""
    full = sizes.get("L0_full")
    handle = sizes.get("L4_handle")
    if full is None or handle is None:
        return False
    mids = sorted(v for k, v in sizes.items() if k not in ("L0_full", "L4_handle", "L3_delta"))
    return bool(mids) and full > max(mids) and min(mids) > handle and full > handle


def verify_results(check: dict | None = None, paths: list[str] | None = None) -> list[dict]:
    """Optional T-557 helper: run core.task_result_verifier over result JSON files/dicts; returns checks."""
    from core.task_result_verifier import verify_result
    checks = []
    for item in (paths or []):
        if isinstance(item, dict):
            res, label = item, "<dict>"
        else:
            label = str(item)
            res = json.loads(pathlib.Path(label).read_text(encoding="utf-8"))
        rep = verify_result(res)
        checks.append({"id": "RESULT_JSON", "status": "PASS" if rep.ok else "FAIL",
                       "detail": {"file": label, "problems": [p.to_dict() for p in rep.problems]}})
    return checks


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=False)
    ap.add_argument("--ast-only", action="store_true")
    ap.add_argument("--schema", required=False, help="override schema path (for drift negative controls)")
    ap.add_argument("--verify-results", nargs="*", default=None,
                    help="optional T-557 result JSON files to verify with core.task_result_verifier")
    a = ap.parse_args(argv)
    core_files = sorted((ROOT / "core").glob("agent_view*.py"))
    if a.ast_only:
        v = ast_audit(core_files)
        checks = [{"id": "AST_READONLY_NO_NETWORK", "status": "PASS" if not v else "FAIL", "detail": v}]
        rep = {"tool": "av_gate_fast", "checks": checks, "status": aggregate(checks)}
        print(json.dumps(rep, ensure_ascii=False, indent=1)); return 0 if not v else 1
    schema_path = pathlib.Path(a.schema) if a.schema else SCHEMA
    checks, artifacts = build_checks(schema_path)
    if a.verify_results is not None:
        try:
            checks.extend(verify_results(paths=a.verify_results))
        except Exception as exc:  # unreadable result file must not crash the gate
            checks.append({"id": "RESULT_JSON", "status": "FAIL", "detail": {"file": str(a.verify_results), "error": str(exc)}})
    rep = {"tool": "av_gate_fast", "schema": "herness.av-gate.v1", "checks": checks,
           "status": aggregate(checks),
           "artifacts": artifacts}
    txt = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.report:
        pathlib.Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.report).write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if rep["status"] in ("PASS", "PARTIAL") else 1


if __name__ == "__main__":
    raise SystemExit(main())
