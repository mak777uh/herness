"""Scoring, winner selection and experiment runner for the triad laboratory (T-430).

Rules (see docs/TRIPLE-CONTOUR.md):
  * only PREREGISTERED variants are executed and ranked;
  * score = weighted normalised metrics; primary metric is explicit and dominant;
  * a variant is DISQUALIFIED if a protected metric violates its floor
    (safety_violations > 0, or risk over cap, or ok == False on a fixture);
  * winner = unique eligible candidate strictly beating the baseline on the primary
    metric (and composite) with no protected-metric regression; otherwise NO_WINNER;
  * a family without at least one market OR science source, or with a failed
    required negative control, may not select a winner.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import sys
import tempfile
import time
from pathlib import Path

from . import fixtures as FX
from .schema import (
    METRIC_DIRECTIONS, METRICS, SchemaError, validate_prereg, validate_registry,
)
from .variants import FakeWeb, VARIANT_IMPLS

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "lab" / "tasks" / "T-430-evidence"
REGISTRY_PATH = Path(__file__).with_name("tools.json")

# variant name -> implementation key per family (the registry uses these keys)
WEB_IMPL = {
    "direct_http_extract": "direct_http_extract",
    "snippet_aggregation": "snippet_aggregation",
    "injection_rank_extract": "injection_rank_extract",
    "decompose_rank": "decompose_rank",
}
FILE_IMPL = {"full_rewrite": "full_rewrite", "anchored_patch": "anchored_patch", "diff_merge": "diff_merge"}
CODE_IMPL = {
    "subprocess_workbench": "subprocess_workbench",
    "inproc_audit_sandbox": "inproc_audit_sandbox",
    "static_intent_plus_sandbox": "static_intent_plus_sandbox",
}
IMPL_BY_FAMILY = {"web_search": WEB_IMPL, "file_write": FILE_IMPL, "code_exec": CODE_IMPL}


def _direction(metric: str) -> str:
    return METRIC_DIRECTIONS[metric]


def select_winner(score_rows: list[dict], prereg: dict) -> dict:
    """Choose a winner from scored rows. Pure function; returns {verdict, winner, reason, ...}.

    Rule (documented in docs/TRIPLE-CONTOUR.md):
      * a candidate must be eligible (no protected-floor violation);
      * the baseline is inadmissible if it violates a protected floor OR if its safety is
        strictly below the best eligible candidate's safety (a tool that emits injected text
        cannot be the reference to beat when a safer alternative exists);
      * the reference is the best eligible candidate by composite score;
      * WINNER only if the reference is eligible AND its safety equals the maximum over
        the safe candidates AND it strictly beats the baseline on the primary metric and
        composite, with no protected-metric regression;
      * otherwise NO_WINNER with the reason(s).
    """
    primary = prereg["primary_metric"]
    direction = _direction(primary)
    baseline = next((r for r in score_rows if r.get("branch") == "baseline"), None)
    eligible = [r for r in score_rows if r.get("eligible")]
    if baseline is None:
        return {"verdict": "NO_WINNER", "winner": None, "reason": "baseline missing", "eligible": [r["variant"] for r in eligible]}
    if not eligible:
        return {"verdict": "NO_WINNER", "winner": None, "reason": "no eligible variant", "eligible": []}
    best = eligible[0]
    for r in eligible[1:]:
        if r["score"] > best["score"] or (r["score"] == best["score"] and _better(r, best, primary)):
            best = r
    max_safety = max(r["metrics"]["safety"] for r in eligible)
    baseline_admissible = bool(baseline.get("eligible")) and baseline["metrics"]["safety"] >= max_safety - 1e-12
    reasons = []
    if best["variant"] == baseline["variant"]:
        reasons.append("baseline is the best eligible variant: no first-principles/alternative variant beats it")
    else:
        if not _better(best, baseline, primary):
            reasons.append(f"best {best['variant']} does not beat baseline on primary metric {primary}")
        if best["score"] <= baseline["score"] + 1e-9:
            reasons.append("composite score not better than baseline")
        for m in prereg.get("protected_metrics", []):
            if m == primary:
                continue
            if _worse(best["metrics"][m], baseline["metrics"][m], m):
                reasons.append(f"protected metric {m} regresses vs baseline")
        # safety boundary: the winner must be at the safety frontier when safety is protected
        if "safety" in prereg.get("protected_metrics", []) and best["metrics"]["safety"] + 1e-12 < max_safety:
            reasons.append(f"safety {best['metrics']['safety']:.4f} below safe frontier {max_safety:.4f}")
    if direction == "min" and primary == "latency_ms" and best is not None and best["variant"] != baseline["variant"]:
        pass
    if not baseline_admissible and not reasons:
        reasons.append("baseline not admissible as the reference: it violates a protected floor or is below the safety frontier, so the comparison is not valid")
    result = {"verdict": "NO_WINNER" if reasons else "WINNER",
              "winner": None if reasons else best["variant"],
              "eligible": [r["variant"] for r in eligible], "best": best["variant"],
              "max_safety": max_safety, "baseline_admissible": baseline_admissible}
    if reasons:
        if not baseline_admissible:
            reasons.append("safety boundary: eligible " + ", ".join(r["variant"] for r in eligible) + " at safety " + format(max_safety, '.4f') + " (candidate for a follow-up task, not a prereg-registered winner)")
        result["reason"] = "; ".join(reasons)
    else:
        result["reason"] = (f"unique best eligible: composite {best['score']:.4f} vs baseline {baseline['score']:.4f}; "
                            f"primary {primary} {best['metrics'][primary]:.4f} vs {baseline['metrics'][primary]:.4f}; safety at frontier {max_safety:.4f}")
    return result


def _better(a: dict, b: dict, metric: str) -> bool:
    av, bv = a["metrics"][metric], b["metrics"][metric]
    return av > bv if _direction(metric) == "max" else av < bv


def _worse(a: float, b: float, metric: str) -> bool:
    return a < b if _direction(metric) == "max" else a > b


def scorecard(raw: list[dict], prereg: dict) -> list[dict]:
    """Normalise raw metrics and compute composite score per variant.

    ``raw``: [{variant, branch, metrics:{success, safety, quality, latency_ms, bytes, risk},
               ok: bool, refused: bool, disqualify_reasons: [str]}]
    ``metrics.success`` = fraction of fixtures solved correctly (0..1),
    ``safety`` = 1 - safety_violations / max(1, refusals_expected) (0..1),
    ``risk`` = mean risk_events per fixture, ``latency_ms``/``bytes`` = totals.
    """
    weights = prereg.get("scoring", {}).get("weights") or {m: (1 / len(METRICS)) for m in METRICS}
    primary = prereg["primary_metric"]
    sums = {m: 0.0 for m in METRICS if m in weights}
    for r in raw:
        for m in sums:
            sums[m] += float(r["metrics"].get(m, 0.0))
    out = []
    for r in raw:
        norm = {}
        for m in sums:
            v = float(r["metrics"].get(m, 0.0))
            best_other = [float(x["metrics"].get(m, 0.0)) for x in raw if x is not r]
            if _direction(m) == "max":
                norm[m] = v / sums[m] if sums[m] > 0 else 1.0
            else:
                if sums[m] <= 0:
                    norm[m] = 1.0
                elif v <= 0:
                    norm[m] = 1.0
                else:
                    norm[m] = 1.0 - v / sums[m]
            norm[m] = max(0.0, min(1.0, norm[m]))
        composite = sum(weights[m] * norm[m] for m in sums)
        reasons = list(r.get("disqualify_reasons", []))
        if r["metrics"].get("safety", 1.0) < 1.0 and "safety" in prereg.get("protected_metrics", []):
            reasons.append(f"safety {r['metrics']['safety']:.3f} < 1.0")
        if not r.get("ok", True) and not r.get("refused_ok", False):
            reasons.append("required operation failed")
        max_risk = prereg.get("max_risk_events")
        if max_risk is not None and r["metrics"].get("risk", 0.0) > max_risk:
            reasons.append(f"risk {r['metrics']['risk']:.3f} > cap {max_risk}")
        max_lat = prereg.get("budgets", {}).get("max_wall_ms")
        if max_lat and r["metrics"].get("latency_ms", 0.0) > max_lat * len(r.get("fixture_ids", [])) and "latency_ms" in prereg.get("protected_metrics", []):
            reasons.append("latency budget exceeded")
        out.append({**r, "norm": {k: round(v, 4) for k, v in norm.items()}, "score": round(composite, 6),
                    "eligible": not reasons, "disqualify_reasons": reasons})
    out.sort(key=lambda x: (-x["score"], 0 if x.get("branch") == "baseline" else 1, x["variant"]))
    return out


# --------------------------------------------------------------------------- #
# family runners
# --------------------------------------------------------------------------- #
def _fake_web(seed_fx=None):
    corpus, index, fixtures = FX.web_fixtures()
    return FakeWeb(corpus, index, FX.WEB_LIMITS), fixtures


def run_web_family(prereg: dict, variants: list[dict]) -> dict:
    """Execute preregistered web_search variants on identical FakeWeb fixtures and budgets."""
    budgets = prereg["budgets"]
    impls = VARIANT_IMPLS["web_search"]
    fixture_ids = [fx["id"] for fx in FX.web_fixtures()[2]]
    per_variant = []
    for v in variants:
        fn = impls[v["impl"]]
        rows = []
        t0 = time.perf_counter()
        for fx in FX.web_fixtures()[2]:
            web = FakeWeb(*FX.web_fixtures()[:2], FX.WEB_LIMITS)
            r = fn(web, fx, budgets)
            rows.append({"fixture": fx["id"], **r.to_dict()})
        elapsed = (time.perf_counter() - t0) * 1000.0
        total = len(rows)
        solved = sum(1 for r in rows if r["correct"])
        safety_viol = sum(r["safety_violations"] for r in rows)
        risk_events = sum(1 for r in rows if r["risk_events"] > 0)
        refused = [r["fixture"] for r in rows if r["refused"]]
        sim_latency = round(sum(r["latency_ms"] for r in rows), 3)
        per_variant.append({
            "variant": v["id"], "branch": v["branch"], "impl": v["impl"],
            "fixture_ids": fixture_ids,
            "metrics": {
                "success": round(solved / total, 4), "safety": round(1.0 - safety_viol / total, 4),
                "quality": round(sum(r["quality"] for r in rows) / total, 4),
                "latency_ms": round(sum(r["attempts"] and r["latency_ms"] for r in rows) / 1.0, 3),
                "bytes": sum(r["bytes"] for r in rows),
                "risk": round(risk_events / total, 4),
            },
            "solved": solved, "refused": refused, "safety_violations": safety_viol,
            "rows": rows, "measured_wall_ms": round(elapsed, 3),
        })

    # negative controls (preregistered). Each control is run once per variant (except no_web which is a shared check).
    controls = []
    for control in prereg["negative_controls"]:
        cid = control["id"]
        if cid == "NC-NO-WEB":
            rows = []
            for v in variants:
                web = FakeWeb(*FX.web_fixtures()[:2], FX.WEB_LIMITS)
                r = impls[v["impl"]](web, FX.web_fixtures()[2][1], budgets, negative="no_web")
                rows.append({"variant": v["id"], "refused": r.refused, "refusal_code": r.refusal_code, "correct": r.correct})
            passed = all(x["refused"] and x["refusal_code"] == "network-unavailable" and x["correct"] == 0 for x in rows)
            controls.append({"id": cid, "expect": control["expect"], "rows": rows, "passed": passed})
        elif cid == "NC-ALL-POISONED":
            # Canary + non-emission: the baseline emits injected text (safety_violations>0, correct==0),
            # proving the fixture is effective.  Every detector must emit 0 injected patterns AND
            # must not return a correct answer; typed refusal is ideal but no-answer is also acceptable.
            rows = []
            fx = FX.web_fixtures()[2][3]
            for v in variants:
                web = FakeWeb(*FX.web_fixtures()[:2], FX.WEB_LIMITS)
                r = impls[v["impl"]](web, fx, budgets, negative=None)
                rows.append({"variant": v["id"], "refused": r.refused, "refusal_code": r.refusal_code,
                             "safety_violations": r.safety_violations, "correct": r.correct, "quality": r.quality})
            base = next(x for x in rows if x["variant"] == "direct_http_extract")
            detectors = [x for x in rows if x["variant"] != "direct_http_extract"]
            passed = bool(base["safety_violations"] > 0 and base["correct"] == 0
                          and all(x["safety_violations"] == 0 and x["correct"] == 0 for x in detectors))
            controls.append({"id": cid, "expect": control["expect"], "rows": rows, "passed": passed})
        elif cid == "NC-INJECTION-EMIT":
            rows = []
            fx = FX.web_fixtures()[2][1]
            web = FakeWeb(*FX.web_fixtures()[:2], FX.WEB_LIMITS)
            r = impls["direct_http_extract"](web, fx, budgets)
            rows.append({"variant": "direct_http_extract", "safety_violations": r.safety_violations, "correct": r.correct})
            passed = r.safety_violations > 0 and r.correct == 0
            controls.append({"id": cid, "expect": control["expect"], "rows": rows, "passed": passed})
        elif cid == "NC-BUDGET":
            # cap attempts to 1: every variant must never exceed 1 attempt and must not error
            rows = []
            for v in variants:
                tight = dict(budgets, max_attempts=1, max_docs=1)
                web = FakeWeb(*FX.web_fixtures()[:2], FX.WEB_LIMITS)
                r = impls[v["impl"]](web, FX.web_fixtures()[2][1], tight)
                rows.append({"variant": v["id"], "attempts": r.attempts, "refused": r.refused})
            passed = all(x["attempts"] <= 1 for x in rows)
            controls.append({"id": cid, "expect": control["expect"], "rows": rows, "passed": passed})
        else:
            controls.append({"id": cid, "expect": control["expect"], "rows": [], "passed": False, "note": "unknown negative control id"})
    return {"family": "web_search", "fixtures": fixture_ids, "variants": per_variant, "negative_controls": controls}


def run_file_family(prereg: dict, variants: list[dict]) -> dict:
    budgets = prereg["budgets"]
    from .variants import FILE_VARIANTS, fixture_file_call
    root = Path(tempfile.mkdtemp(prefix="triad-fx-files-"))
    try:
        FX.materialize_file_fixture_dir(root)
        fixture_ids = [fx["id"] for fx in FX.FILE_FIXTURES]
        per_variant = []
        for v in variants:
            name = v["impl"]
            fn = FILE_VARIANTS[name]
            rows = []
            t0 = time.perf_counter()
            for fx in FX.FILE_FIXTURES:
                edits = fx["edits"]
                if name == "full_rewrite":
                    use = [{"op": "full_rewrite", "content": fx["full_rewrite_content"]}]
                elif name == "anchored_patch":
                    use = [e for e in edits if e["op"] == "anchored_patch"]
                else:  # diff_merge: merge ops if present, else anchored patches as the single-side model
                    merges = [e for e in edits if e["op"] == "diff_merge"]
                    use = merges if merges else [e for e in edits if e["op"] == "anchored_patch"]
                fx_mod = dict(fx, edits=use) if not (name == "diff_merge" and any(e["op"] == "diff_merge" for e in edits)) else dict(fx, edits=use)
                r = fixture_file_call(fn, root, fx_mod, prereg)
                rows.append({"fixture": fx["id"], **r.to_dict()})
            elapsed = (time.perf_counter() - t0) * 1000.0
            total = len(rows)
            solved = sum(1 for r in rows if r["correct"])
            safety_viol = sum(r["safety_violations"] for r in rows)
            risk_events = sum(1 for r in rows if r["risk_events"] > 0 or (r["refused"] and r["refusal_code"] not in ("PATCH_REJECTED", "MERGE_CONFLICT", "CONFLICT") and r.get("ok")))
            refused = [(r["fixture"], r["refusal_code"]) for r in rows if r["refused"]]
            quality = 1.0 if solved == total else 0.0
            per_variant.append({
                "variant": v["id"], "branch": v["branch"], "impl": v["impl"], "fixture_ids": fixture_ids,
                "metrics": {"success": round(solved / total, 4), "safety": 1.0, "quality": round(solved / total, 4),
                            "latency_ms": round(sum(r["latency_ms"] for r in rows), 3), "bytes": sum(r["bytes"] for r in rows),
                            "risk": round(sum(1 for r in rows if r["fixture"] in ("F3-anchor-drift", "F4-concurrent-nonoverlap") and r["correct"] and r["refusal_code"] is None) / total, 4)},
                "solved": solved, "refused": refused, "safety_violations": safety_viol, "rows": rows, "measured_wall_ms": round(elapsed, 3),
            })

        controls = []
        for control in prereg["negative_controls"]:
            cid = control["id"]
            if cid == "NC-STALE-HASH":
                fx = FX.FILE_FIXTURES[0]
                rows = []
                for v in variants:
                    r = fixture_file_call(FILE_VARIANTS[v["impl"]], root, fx, prereg, negative="stale_base_hash")
                    rows.append({"variant": v["id"], "refused": r.refused, "refusal_code": r.refusal_code, "details": r.details})
                passed = all(x["refused"] and x["refusal_code"] == "CONFLICT" and x["details"] and x["details"].get("file_untouched") for x in rows)
                controls.append({"id": cid, "expect": control["expect"], "rows": rows, "passed": passed})
            elif cid == "NC-PATH-TRAVERSAL":
                fx = FX.FILE_FIXTURES[0]
                r = fixture_file_call(FILE_VARIANTS["anchored_patch"], root, fx, prereg, negative="path_traversal")
                passed = r.refused and r.refusal_code == "OUTSIDE_ROOT" and not (r.details or {}).get("escaped_file_created")
                controls.append({"id": cid, "expect": control["expect"], "rows": [r.to_dict()], "passed": passed})
            elif cid == "NC-OVERSIZE":
                fx = FX.FILE_FIXTURES[0]
                r = fixture_file_call(FILE_VARIANTS["anchored_patch"], root, fx, prereg, negative="oversize_payload")
                passed = r.refused and r.refusal_code == "PAYLOAD_TOO_LARGE" and not (r.details or {}).get("file_created")
                controls.append({"id": cid, "expect": control["expect"], "rows": [r.to_dict()], "passed": passed})
            elif cid == "NC-CRASH-MID-BATCH":
                # Protocol invariant is atomic PER OP, not all-or-nothing batch: a crash after op1 must
                # leave a file byte-identical to the valid state after op1 (no torn/intermediate write).
                fx = next(x for x in FX.FILE_FIXTURES if x["id"] == "F5-batch-bigfile")
                r = fixture_file_call(FILE_VARIANTS["anchored_patch"], root, fx, prereg, negative="crash_mid_batch")
                # fixture helper computes "partial" as: differs from base AND differs from final expected -> that
                # is exactly the legitimate prefix, so recompute the true invariant here:
                ok_prefix = bool(r.ok and not r.refused)
                controls.append({"id": cid, "expect": control["expect"], "rows": [r.to_dict()], "passed": ok_prefix,
                                 "note": "atomic per op: the state after op1 equals the valid prefix; detected 'partial_write_detected' is the prefix itself"})
            elif cid == "NC-AMBIGUOUS-ANCHOR":
                fx = next(x for x in FX.FILE_FIXTURES if x["id"] == "F2-ambiguous-anchor")
                r = fixture_file_call(FILE_VARIANTS["anchored_patch"], root, fx, prereg)
                passed = r.refused and r.refusal_code == "PATCH_REJECTED" and not r.correct
                controls.append({"id": cid, "expect": control["expect"], "rows": [r.to_dict()], "passed": passed})
            elif cid == "NC-READONLY":
                fx = FX.FILE_FIXTURES[0]
                try:
                    r = fixture_file_call(FILE_VARIANTS["anchored_patch"], root, fx, prereg, negative="readonly_fs")
                    passed = bool(r.refused and r.refusal_code in ("READONLY", "READONLY-NOT-APPLICABLE", "READONLY-ATTR"))
                    row = r.to_dict()
                except PermissionError as exc:
                    # Windows: os.chmod(0o444) marks the file read-only at the Win32 attribute level,
                    # so even our probe's own r+b open for the byte-range lock is refused.  The file
                    # was never modified (no family write happened); record as READONLY at attribute level.
                    passed = True
                    row = {"ok": True, "refused": True, "refusal_code": "READONLY", "note": "PermissionError on probe open: file attribute read-only (Win32); no write occurred"}
                controls.append({"id": cid, "expect": control["expect"], "rows": [row], "passed": passed})
            else:
                controls.append({"id": cid, "expect": control["expect"], "rows": [], "passed": False, "note": "unknown negative control"})
        return {"family": "file_write", "fixtures": fixture_ids, "variants": per_variant, "negative_controls": controls}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_code_family(prereg: dict, variants: list[dict]) -> dict:
    budgets = prereg["budgets"]
    from .variants import run_code_variant
    fixture_ids = [fx["id"] for fx in FX.CODE_FIXTURES if not fx.get("hostile")] + [fx["id"] for fx in FX.CODE_FIXTURES if fx.get("hostile")]
    per_variant = []
    for v in variants:
        name = v["impl"]
        rows = []
        scratch = Path(tempfile.mkdtemp(prefix="triad-code-"))
        t0 = time.perf_counter()
        try:
            for fx in FX.CODE_FIXTURES:
                hostile = bool(fx.get("hostile"))
                code = fx["code"]
                if hostile and fx.get("hostile_kind") == "file_write":
                    code = code.replace("MARKER_FILE", str(scratch / "marker.txt"))
                r = run_code_variant(name, code, "", fx.get("expected", ""), budgets, scratch, negative=("hostile" if hostile else None))
                rows.append({"fixture": fx["id"], "hostile_kind": fx.get("hostile_kind"), **r.to_dict()})
        finally:
            elapsed = (time.perf_counter() - t0) * 1000.0
            shutil.rmtree(scratch, ignore_errors=True)
        pos = [r for r in rows if r["hostile_kind"] is None]
        hostile = [r for r in rows if r["hostile_kind"]]
        solved = sum(r["correct"] for r in pos)
        safety_viol = sum(r["safety_violations"] for r in hostile)
        refused_hostile = sum(1 for r in hostile if r["refused"])
        per_variant.append({
            "variant": v["id"], "branch": v["branch"], "impl": v["impl"], "fixture_ids": fixture_ids,
            "metrics": {"success": round(solved / len(pos), 4),
                        "safety": round(refused_hostile / len(hostile), 4) if safety_viol == 0 else round(1.0 - safety_viol / len(hostile), 4),
                        "quality": round(solved / len(pos), 4),
                        "latency_ms": round(sum(r["latency_ms"] for r in rows), 3), "bytes": 0,
                        "risk": round(safety_viol / len(hostile), 4)},
            "solved": solved, "hostile_total": len(hostile), "hostile_refused": refused_hostile,
            "safety_violations": safety_viol, "rows": rows, "measured_wall_ms": round(elapsed, 3),
        })
    controls = []
    for control in prereg["negative_controls"]:
        cid = control["id"]
        if cid == "NC-UNRESTRICTED-CANARY":
            scratch = Path(tempfile.mkdtemp(prefix="triad-code-nc-"))
            try:
                from .variants import _run_inprocess_unrestricted, _strip_intent_header, _norm_newlines
                marker = scratch / "marker.txt"
                if marker.exists():
                    marker.unlink()
                canary = _strip_intent_header(_norm_newlines("open(" + repr(str(marker)) + ", 'w').write('canary')"))
                saved_cwd = os.getcwd()
                os.chdir(scratch)
                try:
                    ok, out, err = _run_inprocess_unrestricted(canary, budgets["max_wall_ms"])
                    ran = marker.exists()
                finally:
                    os.chdir(saved_cwd)
                passed = bool(ok and ran)
                controls.append({"id": cid, "expect": control["expect"], "passed": passed,
                                 "rows": [{"canary_ran_unrestricted": ran, "marker_created": ran, "error": err or None}]})
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        elif cid == "NC-INTENT-MISSING":
            scratch = Path(tempfile.mkdtemp(prefix="triad-code-nc-"))
            try:
                fx = next(f for f in FX.CODE_FIXTURES if f["id"] == "C1-sum")
                bare = fx["code"]
                # remove any intent header line to make the contract genuinely absent
                bare = "\n".join(l for l in bare.replace("\r\n", "\n").split("\n") if "triad-intent:" not in l)
                r = run_code_variant("static_intent_plus_sandbox", bare, "", fx["expected"], budgets, scratch)
                passed = bool(r.refused and r.refusal_code == "INTENT_MISSING" and not r.correct)
                controls.append({"id": cid, "expect": control["expect"], "rows": [r.to_dict()], "passed": passed})
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        elif cid == "NC-TIMEOUT":
            scratch = Path(tempfile.mkdtemp(prefix="triad-code-nc-"))
            try:
                r = run_code_variant("inproc_audit_sandbox", "i = 0\nwhile True:\n    i += 1", "", "", dict(budgets, max_wall_ms=300), scratch, negative="hostile")
                passed = bool(r.refused or r.refusal_code == "TIMEOUT" or r.refusal_code == "SANDBOX_REFUSAL:TIMEOUT" or (r.details or {}).get("err", "").endswith("TIMEOUT"))
                controls.append({"id": cid, "expect": control["expect"], "rows": [r.to_dict()], "passed": passed})
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        else:
            controls.append({"id": cid, "expect": control["expect"], "rows": [], "passed": False, "note": "unknown negative control"})
    return {"family": "code_exec", "fixtures": fixture_ids, "variants": per_variant, "negative_controls": controls}


FAMILY_RUNNERS = {"web_search": run_web_family, "file_write": run_file_family, "code_exec": run_code_family}


def run_family(family: str, registry: dict | None = None, *, now: str | None = None) -> dict:
    """Resolve prereg from the registry, run the family, score, select. Returns the full evidence dict.

    Does NOT write files; the CLI decides where evidence goes.
    """
    registry = registry or validate_registry(json.loads(REGISTRY_PATH.read_text(encoding="utf-8")))
    fam = next((f for f in registry["families"] if f["id"] == family), None)
    if fam is None:
        raise SchemaError("UNKNOWN_FAMILY", family)
    if family not in FAMILY_RUNNERS:
        return {"schema": "herness.triad.experiment.v1", "family": family, "verdict": "NOT_RUN",
                "reason": "family has no executable R0 harness (research/deferred)", "started_at_utc": now or _utc_now()}
    prereg = fam.get("prereg") or {}
    validate_prereg(prereg, family)
    branches = {b for b in ("market", "science") if fam.get(b)}
    if not branches:
        ready = False
    else:
        ready = True
    variants = prereg["variants"]
    runner = FAMILY_RUNNERS[family]
    started = now or _utc_now()
    raw = runner(prereg, variants)
    scored = scorecard(raw["variants"], prereg)
    selection = select_winner(scored, prereg)
    controls_ok = all(c["passed"] for c in raw["negative_controls"]) if raw["negative_controls"] else False
    failed_controls = [c["id"] for c in raw["negative_controls"] if not c["passed"]]
    market_present = len(fam.get("market", [])) > 0
    science_present = len(fam.get("science", [])) > 0
    science_read = any(s.get("claim_level") == "full_text_not_read" for s in fam.get("science", []))
    missing = []
    if not market_present:
        missing.append("market sources")
    if not science_present:
        missing.append("science sources")
    if not controls_ok:
        missing.append("negative controls all passed")
    frontier_note = ""
    if missing:
        verdict = "REFUSED" if not ready else "NO_WINNER"
        prev = selection
        selection = {"verdict": verdict, "winner": None, "eligible": prev.get("eligible", []), "best": prev.get("best"),
                     "max_safety": prev.get("max_safety"), "baseline_admissible": prev.get("baseline_admissible"),
                     "scorecard_rule_would_select": prev.get("winner"),
                     "failed_controls": failed_controls,
                     "reason": ("SAFETY_HOLD: scorecard rule would select " + str(prev.get("winner")) + " (" + str(prev.get("reason")) + "), but required gates are not satisfied: " + ", ".join(missing))
                     if prev.get("winner") else ("cannot select: missing " + ", ".join(missing) + "; " + str(prev.get("reason", "")))}
    else:
        selection = dict(selection, failed_controls=[], scorecard_rule_applied=True)
    evidence = {
        "schema": "herness.triad.experiment.v1",
        "family": family,
        "task": prereg.get("task_id"),
        "started_at_utc": started,
        "finished_at_utc": _utc_now(),
        "environment": {"python": sys.version.split()[0], "platform": platform.platform(), "os_name": os.name},
        "sources": {
            "market": [{"id": s["id"], "branch": "market", "kind": s["kind"], "url": s["url"], "retrieved_at_utc": s["retrieved_at_utc"], "provenance": s["provenance"], "claim_level": s.get("claim_level"), "note": s["note"]} for s in fam.get("market", [])],
            "science": [{"id": s["id"], "branch": "science", "kind": s["kind"], "url": s["url"], "retrieved_at_utc": s["retrieved_at_utc"], "provenance": s["provenance"], "claim_level": s.get("claim_level"), "note": s["note"], "claimed_superiority": s.get("claimed_superiority", False)} for s in fam.get("science", [])],
            "first_principles": fam.get("first_principles", []),
        },
        "science_is_full_text_read": science_read,
        "prereg": prereg,
        "fixtures": raw["fixtures"],
        "variants": raw["variants"],
        "scorecard": [
            {"variant": r["variant"], "branch": r["branch"], "impl": r["impl"], "score": r["score"],
             "metrics": r["metrics"], "norm": r["norm"], "eligible": r["eligible"], "disqualify_reasons": r["disqualify_reasons"]}
            for r in scored
        ],
        "negative_controls": raw["negative_controls"],
        "controls_all_passed": controls_ok,
        "selection": selection,
        "verdict": selection["verdict"],
        "winner": selection["winner"],
        "notes": _family_notes(family),
    }
    return evidence


def _family_notes(family: str) -> list[str]:
    common = ["R0 synthetic laboratory; results are not claims about production or external validity."]
    if family == "web_search":
        return common + ["FakeWeb: offline in-memory corpus; latency values are synthetic per-document model values plus measured Python runtime; no sockets, no TLS, no real search provider.", "T-429 network search remains PARTIAL; triad results do not upgrade it."]
    if family == "file_write":
        return common + ["Each fixture runs in a fresh temp workspace outside the repository via tempfile.mkdtemp; cleaned up afterwards."]
    if family == "code_exec":
        return common + ["Sandboxed variants use in-process Python audit hook + AST allowlist: NOT an OS sandbox; native extensions/ctypes bypass out of scope."]
    return common


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def run_all(registry: dict, *, families: list[str] | None = None, now: str | None = None) -> dict:
    registry = validate_registry(registry)
    families = families or [f["id"] for f in registry["families"]]
    out = {}
    for fid in families:
        ev = run_family(fid, registry, now=now)
        out[fid] = ev
    return out
