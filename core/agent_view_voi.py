"""T-575 AV-VOI — static VOI probe planner over unknown areas + epistemic receipt.  Pure stdlib.

Given an Agent-View snapshot (v1 or v2 draft) and a question spec (find by role/name or
has_text(area)), propose candidate probes from ``unknowns`` entries (``area`` +
``what`` + optional ``suggested_probe``), price them from a caller-supplied costs table
``{kind: (cost_ms_est, bytes_est)}`` and rank by heuristic expected gain per unit cost
(gain/cost_ms and gain/bytes combined as gain / (cost_ms_est * ms_weight + bytes_est * byte_weight)).
The planner NEVER executes a probe: it only returns a plan and an epistemic receipt
{question, covered_by_view, unresolved, plan, total_cost}.  Deterministic ordering;
unknown costs are not chosen (no silent free probes); a probe that cannot fit the
remaining budget is skipped and noted.  No network, no capture, no runtime wiring.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Iterable

VOI_SCHEMA = "agentview.voi-plan.v1"
KINDS = ("uia_refresh", "grid", "ocr", "vision")
# Default heuristic prior: base expected gain (0..1) per probe kind for resolving an unknown.
BASE_GAIN = {"ocr": 0.55, "grid": 0.45, "uia_refresh": 0.60, "vision": 0.50}
# Default cost table (estimates only, ms and bytes) used when caller does not supply one.
DEFAULT_COSTS = {"uia_refresh": (80.0, 2048), "ocr": (120.0, 2048), "grid": (40.0, 3500), "vision": (400.0, 8192)}
# Weights converting costs to a single comparable resource unit ("cost_eff" denominator).
DEFAULT_WEIGHTS = {"ms": 1.0, "bytes": 0.01}


def canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


# ---------------------------------------------------------------------------
# Question handling
# ---------------------------------------------------------------------------
def parse_question(q: dict[str, Any]) -> dict[str, Any]:
    """Normalise a question spec.  Supported kinds:
      {"kind": "find", "role": ..., "name": ...}       -> find(role/name)
      {"kind": "has_text", "area": [x,y,w,h]}          -> has_text(area)
      {"kind": "find", "role": ..., "text": True}      -> text-seeking find (ocr gets higher gain)
    Unknown kinds raise ValueError (typed by caller as ValueError).
    """
    if not isinstance(q, dict) or "kind" not in q:
        raise ValueError("question must be a dict with 'kind'")
    kind = q["kind"]
    if kind not in ("find", "has_text"):
        raise ValueError(f"unsupported question kind {kind!r}")
    out = {k: q[k] for k in ("kind", "role", "name", "area", "text", "actions") if k in q and q[k] is not None}
    if kind == "has_text":
        if "area" not in out or not (isinstance(out["area"], (list, tuple)) and len(out["area"]) == 4):
            raise ValueError("has_text question requires area [x,y,w,h]")
        out["area"] = [int(v) for v in out["area"]]
    return out


def _intersects(a: Iterable[int], b: Iterable[int]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


_TEXT_KINDS = ("text", "edit", "document", "hyperlink", "text_block", "static_text", "paragraph")


def _snapshot_nodes(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    """v2 draft: ``entities`` (rect, ev, kind…); v1: ``scene.nodes`` (bounds, evidence_class…)."""
    if isinstance(snapshot.get("entities"), list):
        return [{"id": e.get("eid"), "kind": e.get("kind"), "name": e.get("name", ""), "bounds": e.get("rect"),
                 "evidence_class": e.get("ev", "unknown")} for e in snapshot["entities"] if isinstance(e, dict)]
    if isinstance(snapshot.get("nodes"), list):
        return list(snapshot["nodes"])
    return list(snapshot.get("scene", {}).get("nodes", []))


def _node_matches(node: dict[str, Any], q: dict[str, Any]) -> bool:
    if q["kind"] == "find":
        if q.get("role") is not None and node.get("kind") != str(q["role"]).lower():
            return False
        if q.get("name") is not None:
            want = str(q["name"]).lower()
            if want not in str(node.get("name", "")).lower():
                return False
        return True
    # has_text(area): a node in the area counts as coverage only if it carries text evidence
    return _intersects(node.get("bounds", [0, 0, 0, 0]), q["area"]) and node.get("kind") in _TEXT_KINDS


def _covered_by_view(snapshot: dict[str, Any], q: dict[str, Any]) -> dict[str, Any]:
    nodes = _snapshot_nodes(snapshot)
    hits = [n for n in nodes if _node_matches(n, q)]
    stale = bool(snapshot.get("stale")) or snapshot.get("coverage", {}).get("stale") is True
    # a stale or unknown-class node does not cover the question; inferred stays a belief only
    strong = [n for n in hits if n.get("evidence_class") in ("observed", "proved", "direct") and not stale]
    return {"answered": bool(strong), "hit_ids": sorted(str(n.get("id")) for n in hits),
            "strong_hit_ids": sorted(str(n.get("id")) for n in strong),
            "evidence_classes": sorted({str(n.get("evidence_class")) for n in hits}),
            "stale": stale, "count": len(hits)}


# ---------------------------------------------------------------------------
# Unknowns -> candidate probes
# ---------------------------------------------------------------------------
def _unknown_area(u: dict[str, Any]) -> list[int] | None:
    area = u.get("area")
    if isinstance(area, (list, tuple)) and len(area) == 4:
        return [int(v) for v in area]
    node_or_area = str(u.get("node_or_area", ""))
    m = re.search(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]", node_or_area)
    if m:
        return [int(m.group(i)) for i in range(1, 5)]
    return None


def _candidate_kinds(u: dict[str, Any], q: dict[str, Any]) -> list[str]:
    """Kinds worth trying on an unknown item according to the heuristic prior."""
    sugg = u.get("suggested_probe")
    suggested: list[str] = []
    if isinstance(sugg, str):
        suggested = [s.strip().lower() for s in re.split(r"[+,/| ]+", sugg) if s.strip()]
    elif isinstance(sugg, dict):
        k = sugg.get("kind")
        suggested = [str(k).strip().lower()] if k else ([str(x).strip().lower() for x in sugg.get("kinds", [])] if isinstance(sugg.get("kinds"), (list, tuple)) else [])
    elif isinstance(sugg, (list, tuple)):
        suggested = [str(s.get("kind") if isinstance(s, dict) else s).strip().lower() for s in sugg if s is not None]
    what = (str(u.get("what", "")) + " " + str(u.get("node_or_area", ""))).lower()
    wants_text = q["kind"] == "has_text" or q.get("text") is True or "text" in what or "ocr" in what
    is_canvas = "canvas" in what or "drawing" in what or "image" in what
    kinds: list[str] = []
    if "uia" in suggested or "uia failed" in what or "no uia" in what or q["kind"] == "find" and not is_canvas:
        kinds.append("uia_refresh")
    if wants_text or "ocr" in suggested:
        kinds.append("ocr")
    if is_canvas or "grid" in suggested or q["kind"] == "has_text":
        kinds.append("grid")
    if is_canvas:
        kinds.append("vision")
    if not kinds:
        kinds = ["uia_refresh", "ocr"]
    # dedupe keep order
    out: list[str] = []
    for k in kinds:
        if k in KINDS and k not in out:
            out.append(k)
    return out


def expected_gain(kind: str, u: dict[str, Any], q: dict[str, Any]) -> float:
    """Heuristic expected gain in [0,1]; NOT a measured probability."""
    g = BASE_GAIN.get(kind, 0.0)
    what = (str(u.get("what", "")) + " " + str(u.get("node_or_area", ""))).lower()
    if kind == "ocr":
        if q["kind"] == "has_text" or q.get("text") or "text" in what:
            g += 0.25
        if "no uia" in what or "uia failed" in what or "canvas" in what or "drawing" in what:
            g += 0.10
    if kind == "grid":
        if "canvas" in what or "drawing" in what or q["kind"] == "has_text":
            g += 0.15
        if "no uia" in what or "uia failed" in what:
            g += 0.05
    if kind == "vision":
        if "canvas" in what or "drawing" in what or "icon" in what or "image" in what:
            g += 0.15
    if kind == "uia_refresh":
        if "canvas" in what or "drawing" in what:
            g -= 0.25
        if "timeout" in what or "failed" in what or "slow" in what or "no uia" in what:
            g -= 0.10
    # suggested by the unknown's own heuristic gets a small bump
    sugg = u.get("suggested_probe")
    sugg_txt = str(sugg.get("kind", "") if isinstance(sugg, dict) else sugg).lower()
    if kind in sugg_txt:
        g += 0.05
    return round(max(0.0, min(1.0, g)), 3)


def _cost(kind: str, costs: dict[str, Any] | None) -> tuple[float, int] | None:
    table = costs if costs is not None else DEFAULT_COSTS
    c = table.get(kind)
    if c is None:
        return None
    try:
        ms, by = float(c[0]), int(c[1])
    except (TypeError, ValueError, IndexError):
        return None
    if ms < 0 or by < 0:
        return None
    return ms, by


def plan_probes(snapshot: dict[str, Any], question: dict[str, Any] | dict | str, *,
                budget_ms: float = 500.0, budget_bytes: int = 32768,
                costs: dict[str, tuple[float, int]] | None = None,
                weights: dict[str, float] | None = None) -> dict[str, Any]:
    """Static VOI planning over the snapshot's unknowns; returns plan + epistemic receipt.

    ``question``: spec dict (see parse_question) or plain string -> {"kind":"has_text",
    "what": text} style is mapped to a text-seeking find over the whole window when no area
    is given: {"kind":"find","text":True,"name":<string>} is NOT used because a free-form
    question has no reliable name; instead it becomes a has_text over the snapshot window
    rect.  Costs missing for a kind -> that probe is not chosen (noted in ``skipped``).
    Deterministic rank: expected_gain/cost_eff descending, then gain desc, then kind, then area.
    Budgets are consumed greedily; a probe that does not fit is skipped (noted).
    """
    if isinstance(question, str):
        rect = snapshot.get("window", {}).get("rect") or [0, 0, 0, 0]
        q_in = {"kind": "has_text", "area": rect, "what": question}
    else:
        q_in = dict(question)
    if q_in.get("kind") == "has_text" and "area" not in q_in:
        raise ValueError("has_text question requires area [x,y,w,h]")
    q = parse_question(q_in)
    w = dict(DEFAULT_WEIGHTS)
    if weights:
        w.update({k: float(v) for k, v in weights.items() if k in ("ms", "bytes")})
    cov = _covered_by_view(snapshot, q)
    unknowns = list(snapshot.get("unknowns") or snapshot.get("unknown_nodes") or [])
    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    unresolved: list[str] = []
    for i, u in enumerate(unknowns):
        if not isinstance(u, dict):
            skipped.append({"reason": "unknown item is not an object", "index": i})
            continue
        area = _unknown_area(u)
        if area is None:
            # no geometry available: can still refresh UIA for the whole window when find question
            area = list(snapshot.get("window", {}).get("rect") or [0, 0, 0, 0])
            if q["kind"] == "find" and "uia_refresh" in _candidate_kinds(u, q):
                area = area  # window-scope refresh
        # a has_text area question only looks inside the asked area; unknowns outside do not help
        if q["kind"] == "has_text" and not _intersects(area, q["area"]):
            continue
        if cov["answered"] and q["kind"] == "find":
            # strongly observed hits cover the find question; probes are not needed for it
            continue
        label = str(u.get("node_or_area") or (f"area{area}" if area else u.get("what")) or f"unknown[{i}]")
        if u.get("node_or_area") is None and area and u.get("what"):
            label = f"{u.get('what')} @area{area}"
        unresolved.append(label)
        for kind in _candidate_kinds(u, q):
            c = _cost(kind, costs)
            gain = expected_gain(kind, u, q)
            if c is None:
                skipped.append({"unknown": label, "kind": kind, "reason": "unknown cost (no cost entry); not chosen"})
                continue
            ms, by = c
            if ms <= 0 and by <= 0:
                skipped.append({"unknown": label, "kind": kind, "reason": "zero-cost probe refused"})
                continue
            denom = ms * w.get("ms", 1.0) + by * w.get("bytes", 0.01)
            cost_eff = round(gain / denom, 8) if denom > 0 else 0.0
            candidates.append({"probe": f"probe:{kind}:{label}", "unknown": label, "kind": kind, "area": area,
                               "cost_ms_est": ms, "bytes_est": by, "expected_gain": gain,
                               "cost_eff": cost_eff, "why": f"{kind} heuristic gain {gain} for: {str(u.get('what', ''))[:80]}"})
    # deterministic ranking
    candidates.sort(key=lambda p: (-p["cost_eff"], -p["expected_gain"], p["cost_ms_est"], p["kind"], p["area"], p["unknown"]))
    plan: list[dict[str, Any]] = []
    used_ms = 0.0
    used_bytes = 0
    for c in candidates:
        if used_ms + c["cost_ms_est"] > budget_ms or used_bytes + c["bytes_est"] > budget_bytes:
            skipped.append({"probe": c["probe"], "reason": "budget exhausted", "cost_ms_est": c["cost_ms_est"], "bytes_est": c["bytes_est"]})
            continue
        if any(p["kind"] == c["kind"] and p["area"] == c["area"] and p["unknown"] == c["unknown"] for p in plan):
            continue
        used_ms += c["cost_ms_est"]
        used_bytes += c["bytes_est"]
        plan.append({k: c[k] for k in ("probe", "kind", "area", "cost_ms_est", "bytes_est", "expected_gain", "cost_eff")} | {"unknown": c["unknown"], "why": c["why"]})
    covered_unresolved = [] if cov["answered"] or not plan else []
    receipt = {
        "schema": VOI_SCHEMA,
        "question": q,
        "covered_by_view": cov,
        "unresolved": unresolved if not cov["answered"] else [],
        "plan": [{k: p[k] for k in ("probe", "kind", "area", "cost_ms_est", "bytes_est", "expected_gain", "cost_eff")} for p in plan],
        "total_cost": {"ms_est": used_ms, "bytes_est": used_bytes},
        "budget": {"ms": budget_ms, "bytes": budget_bytes},
        "skipped": skipped,
        "note": "heuristic static VOI; no probe executed; gains are priors, not measured probabilities",
    }
    receipt_sha = hashlib.sha256(canon(receipt).encode("utf-8")).hexdigest()
    out = dict(receipt)
    out["receipt_sha256"] = receipt_sha
    out["probes_executed"] = 0
    return out


def epistemic_receipt(snapshot: dict[str, Any], question: dict | str, **kw: Any) -> dict[str, Any]:
    """Alias: the plan + receipt object (same as plan_probes)."""
    return plan_probes(snapshot, question, **kw)
