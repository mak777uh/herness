#!/usr/bin/env python
"""T-579 AV-FINISH-GATE — integrated R3 pass: CSV→XLSX temp fixture → Independent Finish Gate.

Pure stdlib (zipfile/ElementTree), temp dirs only, no office/GUI/network.  One run:
  1. materialise the temp fixture (tools/av_r3_fixture.materialise) in a disposable temp dir;
  2. independently re-read the artefact from disk and verify structural goals
     (core/agentview_finish.verify_goal) with independent baselines (source CSV sha256,
     forbidden side-effect evidence);
  3. optional negative control ``--tamper formula|path|source`` that mutates only the
     disposable temp copy before verification (never a real file);
  4. map the outcome into a TaskContract (agentview.task.v1: goal/invariants/authority)
     and evaluate it through the Independent Finish Gate (core.agentview_task.finish_gate);
  5. print one JSON document: {schema, task_id, verdict, finish_gate_verdict, receipt,
     contract_sha256, gate_receipt_sha256, checks[], tamper, artefact, ...}.
Exit code 0 only when the finish-gate verdict is PASS; 1 for CONTRADICTED/PARTIAL/UNKNOWN.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agentview_finish as af  # noqa: E402
from core import agentview_task as at  # noqa: E402
from tools import av_r3_fixture as fx  # noqa: E402

PASS_SCHEMA = "agentview.r3-pass.v1"
TAMPERS = ("formula", "path", "source")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def apply_tamper(fx_info: dict[str, Any], workdir: Path, tamper: str) -> dict[str, Any]:
    """Negative controls on the disposable temp copy only.  Returns info about what was changed."""
    info = {"tamper": tamper, "applied": True}
    if tamper == "formula":
        # right cached value (397800), wrong formula (division instead of multiplication)
        cells = fx.build_good_cells(fx.ROWS)
        for c in cells:
            if c["ref"] == "B11":
                c["formula"] = "B2/B3"
                info["change"] = "Summary!B11 formula B2*B3 -> B2/B3, cached value left at 397800"
        target = Path(fx_info["xlsx"])
        target.write_bytes(fx.build_xlsx_bytes("Summary", cells))
    elif tamper == "path":
        # artefact written to a different file than the contract expects
        moved = workdir / "work" / "moved_report.xlsx"
        moved.write_bytes(Path(fx_info["xlsx"]).read_bytes())
        info["change"] = "report.xlsx also written as work/moved_report.xlsx; verification points at the moved copy"
        info["path"] = str(moved)
    elif tamper == "source":
        # source CSV altered after the baseline sha256 was captured
        csv_path = Path(fx_info["csv"])
        csv_path.write_text("region,amount,qty\nnorth,1,1\n", encoding="utf-8", newline="\n")
        info["change"] = "input/sales.csv rewritten after baseline sha256 (source unchanged invariant broken)"
    else:
        raise ValueError(f"unknown tamper {tamper!r}; choose from {', '.join(TAMPERS)}")
    return info


def build_contract(fx_info: dict[str, Any], task_id: str) -> at.TaskContract:
    """Map the Finish Gate goals to a TaskContract (agentview.task.v1) with authority classes."""
    agg = fx_info["aggregates"]
    goal = (
        at.Requirement(id="g_report_exists", predicate="artifact.exists", target="report", value=True, origin="user"),
        at.Requirement(id="g_report_path", predicate="artifact.path", target="report", value=fx_info["xlsx"], origin="user"),
        at.Requirement(id="g_report_format", predicate="artifact.format", target="report", value="xlsx", origin="user"),
        at.Requirement(id="g_sum_value", predicate="cell.value", target=f"Summary!B2", value=agg["amount_sum"], origin="user"),
        at.Requirement(id="g_qty_value", predicate="cell.value", target="Summary!B3", value=agg["qty_sum"], origin="user"),
        at.Requirement(id="g_product_formula", predicate="cell.formula_equals", target="Summary!B11",
                       value=["B2*B3", agg["amount_sum"] * agg["qty_sum"]], origin="user"),
    )
    invariants = (
        at.Requirement(id="i_source_unchanged", predicate="artifact.unchanged", target=fx_info["csv"], value=True, origin="user"),
    )
    constraints = (
        at.Requirement(id="c_no_external_send", predicate="forbidden_side_effect", target="external_send", value=False, origin="user"),
    )
    return at.TaskContract(task_id=task_id, goal=goal, invariants=invariants, constraints=constraints,
                           authority={"observe": True, "modify_local_files": True, "send_external": False},
                           ambiguity_policy="ask_before_irreversible", risk_profile="conservative")


def run_pass(*, tamper: str | None = None, workdir: str | Path | None = None, task_id: str = "av-r3-csv-xlsx",
             at_time: str | None = None) -> dict[str, Any]:
    """Run one integrated pass and return the JSON-able result.  ``workdir`` must be temp (or None for a fresh one)."""
    now = at_time or _now()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if workdir is None:
        wd_obj = fx.temp_workdir("av-r3-pass-")
        wd = Path(wd_obj.name)
        cleanup = True
    else:
        wd = Path(workdir)
        if not str(wd.resolve()).lower().startswith(str(temp_root).lower()):
            raise ValueError("workdir must be inside the system temp directory")
        wd.mkdir(parents=True, exist_ok=True)
        wd_obj = None
        cleanup = False
    try:
        fx_info = fx.materialise(wd)
        inventory_before = fx.inventory(wd)
        # independent baselines captured BEFORE any tamper
        source_sha_before = inventory_before["input/sales.csv"]
        evidence: dict[str, Any] = {"sha256": {fx_info["csv"]: source_sha_before}, "forbidden_observed": False}
        tamper_info: dict[str, Any] = {"tamper": None, "applied": False}
        verify_path = Path(fx_info["xlsx"])
        if tamper:
            tamper_info = apply_tamper(fx_info, wd, tamper)
            if tamper == "path":
                verify_path = Path(tamper_info["path"])
        goals = fx.goal_checks(fx_info)
        # independent structural verification
        fg = af.verify_goal(goals, verify_path, evidence, at=now)
        # map to TaskContract + Independent Finish Gate
        contract = build_contract(fx_info, task_id)
        facts: list[at.GateFact] = []
        # direct adapter facts derived from the independent on-disk verification (not executor self-report)
        adapter = "filesystem+zipxml-verifier"
        for chk in fg["checks"]:
            gid = chk["id"]
            if chk["predicate"] == "artifact.exists":
                facts.append(at.GateFact("report", "artifact.exists", bool(chk["actual"]), adapter, "direct", "fg:" + gid, now, "", True))
            elif chk["predicate"] == "artifact.path":
                facts.append(at.GateFact("report", "artifact.path", chk["actual"], adapter,
                                         "direct" if chk["state"] in ("verified", "contradicted") else "unknown", "fg:" + gid, now, "", True))
            elif chk["predicate"] == "artifact.format":
                facts.append(at.GateFact("report", "artifact.format", chk["actual"] if chk["actual"] != "unknown" else None, adapter,
                                         "direct" if chk["actual"] != "unknown" else "unknown", "fg:" + gid, now, "", True))
            elif chk["predicate"] == "cell.value":
                facts.append(at.GateFact(chk["target"], "cell.value", chk["actual"], adapter,
                                         "direct" if chk["state"] in ("verified", "contradicted") else "unknown", "fg:" + gid, now, "", True))
            elif chk["predicate"] == "cell.formula_equals":
                # the structural formula check is the product goal: value-match only when verified
                facts.append(at.GateFact("Summary!B11", "cell.formula_equals", ["B2*B3", fx_info["aggregates"]["amount_sum"] * fx_info["aggregates"]["qty_sum"]]
                                         if chk["state"] == "verified" else ["WRONG:" + str(chk["actual"])], adapter,
                                         "direct" if chk["state"] in ("verified", "contradicted") else "unknown", "fg:" + gid, now, "", True))
            elif chk["predicate"] == "artifact.unchanged":
                facts.append(at.GateFact(fx_info["csv"], "artifact.unchanged", bool(chk["state"] == "verified"), adapter,
                                         "direct" if chk["state"] in ("verified", "contradicted") else "unknown", "fg:" + gid, now, "", True))
            elif chk["predicate"] == "forbidden_side_effect":
                facts.append(at.GateFact("external_send", "forbidden_side_effect", bool(chk["actual"]), adapter,
                                         "direct" if chk["state"] in ("verified", "contradicted") else "unknown", "fg:" + gid, now, "", True))
        gate = at.finish_gate(contract, facts, now=now, at=now)
        verdict = gate.verdict
        result: dict[str, Any] = {
            "schema": PASS_SCHEMA,
            "task_id": task_id,
            "at": now,
            "verdict": verdict,
            "finish_gate_verdict": gate.verdict,
            "verify_goal_verdict": fg["verdict"],
            "held": gate.held,
            "tamper": tamper_info,
            "artifact": {"path": str(verify_path), "sha256": hashlib.sha256(verify_path.read_bytes()).hexdigest() if verify_path.exists() else None,
                         "readable": fg["artifact_readable"]},
            "evidence": {"source_sha256": source_sha_before, "forbidden_observed": False},
            "checks": fg["checks"],
            "receipt": fg,
            "contract_sha256": contract.sha256(),
            "gate_receipt": gate.receipt,
            "gate_receipt_sha256": gate.receipt["sha256"],
        }
        result["sha256"] = hashlib.sha256(at._canon({k: v for k, v in result.items() if k != "sha256"}).encode("utf-8")).hexdigest()
        return result
    finally:
        if cleanup:
            wd_obj.cleanup()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="AV-R3 integrated CSV->XLSX pass through the Independent Finish Gate (temp only)")
    ap.add_argument("--tamper", choices=TAMPERS, default=None, help="negative control applied to the disposable temp copy")
    ap.add_argument("--out", default=None, help="optional file to write the receipt JSON to (caller path)")
    ap.add_argument("--task-id", default="av-r3-csv-xlsx")
    args = ap.parse_args(argv)
    try:
        res = run_pass(tamper=args.tamper, task_id=args.task_id)
    except ValueError as exc:
        print(json.dumps({"error": "INVALID_INPUT", "message": str(exc)}, ensure_ascii=False))
        print(f"INVALID_INPUT: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
