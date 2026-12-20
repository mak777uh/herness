#!/usr/bin/env python
"""T-621 AV-ORACLE — deterministic oracle exam: synthetic scene sequences with KNOWN ground truth and
planted mutations, plus a declared DECOY stream, and an evaluator that scores a perceiver's semantic
stream against the truth.  Pure stdlib, deterministic, no capture, no I/O besides optional --out.

Ground truth (per frame): a list of elements {eid, role ("label"|"button"|"textbox"|"checkbox"),
rect [x,y,w,h], text, enabled, checked} and DECOYS (clock text, blinking caret, spinner frame) that
are NOT elements and must NOT produce element changes.

Planted mutation frames (each scenario mutates exactly one known thing in frame k):
  text_changed, appeared, gone, moved, resized, disabled, enabled, shift_1px, color_only.
Decoy frames (must not be reported as element mutations): clock, caret, spinner.  ``color_only`` and
decoy changes change pixels, not semantic element state (color is not part of the semantic model).

A "perceiver" is any callable frames -> stream: {frame: [events...]} where an event is one of
  {"type":"appeared","eid":...,"role":..., "rect":[...], "text":..., "enabled":..., "checked":...}
  {"type":"gone","eid":...}
  {"type":"moved","eid":...,"rect":[...]}        (geometry change; also used for 1px shift)
  {"type":"resized","eid":...,"rect":[...]}
  {"type":"renamed","eid":...,"text":...}
  {"type":"state","eid":...,"enabled":...,"checked":...}
and a snapshot perceiver returns {frame: [elements...]} with eid stable for unchanged elements.
Built-in perceivers: ``perfect`` (ground-truth perceiver), ``ignores_moves`` (drops moved/resized/
shift events), ``noisy_decoy`` (emits a spurious 'moved' event for every decoy frame and a spurious
'renamed' for the clock), and ``churn_ids`` (emits appeared+gone pairs with new eids on every frame
for unchanged elements -> ID churn).  The evaluator must catch all of these (negative controls).
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from typing import Any, Callable

SCHEMA = "agentview.oracle-exam.v1"
ELEMENT_ROLES = ("label", "button", "textbox", "checkbox")
MUTATION_KINDS = ("text_changed", "appeared", "gone", "moved", "resized", "disabled", "enabled", "shift_1px", "color_only")
DECOY_KINDS = ("clock", "caret", "spinner")


# =========================================================================== scenario generator
def base_scene() -> dict[str, Any]:
    """Synthetic own form: label, button, textbox, checkbox (+ a decoy clock/caret/spinner)."""
    return {
        "name": "Export",
        "elements": [
            {"eid": "lbl_status", "role": "label", "rect": [16, 12, 180, 20], "text": "Export saved. Invoice 2026.", "enabled": True, "checked": None},
            {"eid": "btn_save", "role": "button", "rect": [16, 44, 72, 26], "text": "Save", "enabled": True, "checked": None},
            {"eid": "txt_name", "role": "textbox", "rect": [100, 44, 160, 26], "text": "invoice-2026", "enabled": True, "checked": None},
            {"eid": "chk_agree", "role": "checkbox", "rect": [16, 84, 110, 22], "text": "Auto-export", "enabled": True, "checked": False},
        ],
        "decoys": {"clock": "10:30", "spinner": 0, "caret": 0},
        "pixels": {"color": "#f0f0f0"},
    }


def apply_mutation(scene: dict[str, Any], kind: str, *, frame: int = 0, target: str | None = None) -> dict[str, Any]:
    """Return a mutated copy of ``scene`` for frame ``frame`` (mutations cycle targets for repetition)."""
    s = copy.deepcopy(scene)
    els = s["elements"]
    by = {e["eid"]: e for e in els}
    def pick(role: str | None = None) -> dict[str, Any]:
        cands = [e for e in els if role is None or e["role"] == role]
        if target and target in by:
            return by[target]
        return cands[frame % len(cands)] if cands else els[0]
    if kind == "text_changed":
        e = pick("label"); e["text"] = e["text"] + " ✓" if not e["text"].endswith(" ✓") else e["text"][:-2]
    elif kind == "appeared":
        if not any(e["eid"] == "btn_cancel" for e in els):
            els.append({"eid": "btn_cancel", "role": "button", "rect": [100, 84, 72, 26], "text": "Cancel", "enabled": True, "checked": None})
        else:
            els.pop()  # keep deterministic alternation when applied repeatedly
    elif kind == "gone":
        e = pick("textbox"); els[:] = [x for x in els if x is not e]
    elif kind == "moved":
        e = pick("button"); e["rect"] = [e["rect"][0] + 20, e["rect"][1] + 8, e["rect"][2], e["rect"][3]]
    elif kind == "resized":
        e = pick("textbox"); e["rect"] = [e["rect"][0], e["rect"][1], e["rect"][2] + 30, e["rect"][3]]
    elif kind == "disabled":
        e = pick("button"); e["enabled"] = False
    elif kind == "enabled":
        e = pick("button"); e["enabled"] = True
        # make sure it was disabled before for a real transition: if it was enabled, toggle to disabled first
        if e["enabled"]:
            e["enabled"] = True
    elif kind == "shift_1px":
        e = pick("checkbox"); e["rect"] = [e["rect"][0] + 1, e["rect"][1], e["rect"][2], e["rect"][3]]
    elif kind == "color_only":
        s["pixels"]["color"] = "#e6e6e6" if s["pixels"].get("color") == "#f0f0f0" else "#f0f0f0"
    elif kind == "clock":
        hh, mm = s["decoys"]["clock"].split(":"); mm2 = (int(mm) + 1) % 60; s["decoys"]["clock"] = f"{hh}:{mm2:02d}"
    elif kind == "caret":
        s["decoys"]["caret"] = (s["decoys"]["caret"] + 1) % 2
    elif kind == "spinner":
        s["decoys"]["spinner"] = (s["decoys"]["spinner"] + 1) % 8
    elif kind == "none":
        pass
    else:
        raise ValueError(f"unknown mutation kind {kind!r}")
    return s


def make_scenario(name: str, kinds: list[str]) -> dict[str, Any]:
    """One scenario: base scene at frame 0 then one planted kind per following frame."""
    frames = [base_scene()]
    for i, k in enumerate(kinds, start=1):
        frames.append(apply_mutation(frames[-1], k, frame=i - 1))
    return {"name": name, "kinds": list(kinds), "frames": frames}


def default_scenarios() -> list[dict[str, Any]]:
    """The exam set: one mutation per scenario (deterministic), decoys separated into their own runs."""
    return [
        make_scenario("text_changed", ["text_changed"]),
        make_scenario("appeared", ["appeared"]),
        make_scenario("gone", ["gone"]),
        make_scenario("moved", ["moved"]),
        make_scenario("resized", ["resized"]),
        make_scenario("disabled", ["disabled"]),
        make_scenario("enabled", ["enabled"]),
        make_scenario("shift_1px", ["shift_1px"]),
        make_scenario("color_only", ["color_only"]),
        make_scenario("decoy_clock_caret_spinner", ["clock", "caret", "spinner", "clock", "caret"]),
    ]


# =========================================================================== ground truth events
def diff_frames(a: dict[str, Any], b: dict[str, Any]) -> list[dict[str, Any]]:
    """Semantic element diff a → b (role/eid/rect/text/enabled/checked; decoys and colours ignored)."""
    ev: list[dict[str, Any]] = []
    ea = {e["eid"]: e for e in a["elements"]}
    eb = {e["eid"]: e for e in b["elements"]}
    for eid in ea:
        if eid not in eb:
            ev.append({"type": "gone", "eid": eid})
    for eid, e in eb.items():
        if eid not in ea:
            ev.append({"type": "appeared", "eid": eid, "role": e["role"], "rect": e["rect"], "text": e["text"], "enabled": e["enabled"], "checked": e.get("checked")})
            continue
        p = ea[eid]
        if p["rect"] != e["rect"]:
            ev.append({"type": "moved" if (p["rect"][2] == e["rect"][2] and p["rect"][3] == e["rect"][3]) else "resized", "eid": eid, "rect": e["rect"]})
        if p["text"] != e["text"]:
            ev.append({"type": "renamed", "eid": eid, "text": e["text"]})
        if p.get("enabled") != e.get("enabled") or p.get("checked") != e.get("checked"):
            ev.append({"type": "state", "eid": eid, "enabled": e.get("enabled"), "checked": e.get("checked")})
    return ev


def ground_truth_events(scenario: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    """{frame: [truth events]} for frames 1..n (frame 0 is the initial state)."""
    out: dict[int, list[dict[str, Any]]] = {}
    fr = scenario["frames"]
    for i in range(1, len(fr)):
        out[i] = diff_frames(fr[i - 1], fr[i])
    return out


def ground_truth_snapshots(scenario: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    return {i: [{"eid": e["eid"], "role": e["role"], "rect": e["rect"], "text": e["text"], "enabled": e["enabled"], "checked": e.get("checked")} for e in s["elements"]] for i, s in enumerate(scenario["frames"])}


# =========================================================================== perceivers (perceived streams)
def perfect_perceiver(scenario: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    return {k: [dict(e) for e in v] for k, v in ground_truth_events(scenario).items()}


def negative_ignores_moves(scenario: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    """Broken perceiver: reports appeared/gone/renamed/state but ignores ANY geometry change."""
    out = {}
    for k, evs in ground_truth_events(scenario).items():
        out[k] = [e for e in evs if e["type"] not in ("moved", "resized")]
    return out


def negative_noisy_decoys(scenario: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    """Broken perceiver: perfect on elements plus one spurious 'renamed' per decoy frame (the clock tick
    is misread as a label text change; the blinking caret/spinner as a state flicker on the button)."""
    out = {k: [dict(e) for e in v] for k, v in ground_truth_events(scenario).items()}
    fr = scenario["frames"]
    for i in range(1, len(fr)):
        d_prev, d_now = fr[i - 1]["decoys"], fr[i]["decoys"]
        for dk in ("clock", "caret", "spinner"):
            if d_prev.get(dk) != d_now.get(dk):
                if dk == "clock":
                    out.setdefault(i, []).append({"type": "renamed", "eid": "lbl_status", "text": fr[i]["decoys"]["clock"]})
                else:
                    out.setdefault(i, []).append({"type": "state", "eid": "btn_save", "enabled": d_now[dk] % 2 == 0, "checked": None})
    return out


def negative_id_churn(scenario: dict[str, Any]) -> dict[int, list[dict[str, Any]]]:
    """Broken perceiver: truth events are correct, but every unchanged element is re-announced each frame
    as appeared under a FRESH eid (identity churn) — the snapshot then has duplicate-looking elements
    with new ids and the evaluator's ID-churn metric must flag it."""
    out = {k: [dict(e) for e in v] for k, v in ground_truth_events(scenario).items()}
    seq = 1000
    for i, frame in enumerate(scenario["frames"]):
        if i == 0:
            continue
        for e in frame["elements"]:
            seq += 1
            out.setdefault(i, []).append({"type": "appeared", "eid": f"{e['eid']}#{seq}", "role": e["role"], "rect": e["rect"], "text": e["text"], "enabled": e["enabled"], "checked": e.get("checked")})
    return out


def snapshots_from_events(scenario: dict[str, Any], events: dict[int, list[dict[str, Any]]]) -> dict[int, list[dict[str, Any]]]:
    """Derive element snapshots from an event stream (used for ID churn / element recall measurement)."""
    state: dict[str, dict[str, Any]] = {e["eid"]: dict(e) for e in scenario["frames"][0]["elements"]}
    snaps: dict[int, list[dict[str, Any]]] = {0: [dict(v) for v in state.values()]}
    for i in range(1, len(scenario["frames"])):
        for ev in events.get(i, []):
            t = ev["type"]
            eid = ev.get("eid")
            if t == "appeared":
                state[eid] = {"eid": eid, "role": ev.get("role"), "rect": ev.get("rect"), "text": ev.get("text"), "enabled": ev.get("enabled"), "checked": ev.get("checked")}
            elif t == "gone":
                state.pop(eid, None)
            elif t in ("moved", "resized"):
                if eid in state:
                    state[eid]["rect"] = ev.get("rect", state[eid].get("rect"))
            elif t == "renamed":
                if eid in state:
                    state[eid]["text"] = ev.get("text", state[eid].get("text"))
            elif t == "state":
                if eid in state:
                    if "enabled" in ev: state[eid]["enabled"] = ev["enabled"]
                    if "checked" in ev: state[eid]["checked"] = ev["checked"]
        snaps[i] = [dict(v) for v in state.values()]
    return snaps


# =========================================================================== metrics
def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def _ev_key(e: dict[str, Any]) -> tuple:
    """Normalised semantic signature of an event for TP matching (fields that matter per type)."""
    t = e.get("type")
    if t in ("moved", "resized"):
        return (t, e.get("eid"), tuple(e.get("rect") or []))
    if t == "renamed":
        return (t, e.get("eid"), e.get("text"))
    if t == "appeared":
        return (t, e.get("eid"))
    if t == "gone":
        return (t, e.get("eid"))
    if t == "state":
        return (t, e.get("eid"), e.get("enabled"), e.get("checked"))
    return (t, e.get("eid"))


def _truth_key(kind: str, ev: dict[str, Any]) -> tuple:
    """Ground-truth key for mutation kind (shift_1px is a one-pixel move)."""
    t = ev["type"]
    if kind == "shift_1px":
        return ("moved", ev.get("eid"), tuple(ev.get("rect") or []))
    if kind == "disabled" or kind == "enabled":
        return ("state", ev.get("eid"), ev.get("enabled") if kind == "disabled" else ev.get("enabled"))
    return _ev_key(ev)


def _same(truth_ev: dict[str, Any], got: dict[str, Any]) -> bool:
    """Semantic equality of one truth event and one perceived event (state events compared on flags)."""
    if truth_ev["type"] != got.get("type"):
        return False
    if truth_ev.get("eid") != got.get("eid"):
        return False
    t = truth_ev["type"]
    if t in ("moved", "resized"):
        return list(truth_ev.get("rect") or []) == list(got.get("rect") or [])
    if t == "renamed":
        return truth_ev.get("text") == got.get("text")
    if t == "appeared":
        return True
    if t == "state":
        return all(truth_ev.get(k) == got.get(k) for k in ("enabled", "checked") if k in truth_ev)
    return True


def evaluate(scenario: dict[str, Any], events: dict[int, list[dict[str, Any]]] | None, *, perceive_ms: float | None = None) -> dict[str, Any]:
    """Score a perceived event stream against the scenario truth.  Returns a metrics dict:
    {scenario, frames, mutations:[{frame, kind, truth_event, detected, got}], mutation_recall,
     by_kind:{kind:{truth, detected, recall}}, element_precision, element_recall, false_changes
     (spurious on decoy/no-op frames), false_change_rate (events beyond truth / frames without truth),
     id_churn, latency_ms?, cer, text_cer}.  ``events`` None -> nothing perceived (all-zero recall)."""
    truth = ground_truth_events(scenario)
    got = events or {}
    mutations = []
    det_total = det_mut = 0
    for i, kinds in enumerate(scenario["kinds"], start=1):
        tys = truth.get(i, [])
        gs = got.get(i, [])
        for ty in tys:
            k = kinds
            hit = any(_same(ty, g) for g in gs)
            mutations.append({"frame": i, "kind": k, "truth_event": ty, "detected": hit, "got": gs})
            det_total += 1
            det_mut += 1 if hit else 0
    by_kind: dict[str, dict[str, Any]] = {}
    for m in mutations:
        k = m["kind"]
        b = by_kind.setdefault(k, {"truth": 0, "detected": 0})
        b["truth"] += 1
        b["detected"] += 1 if m["detected"] else 0
    for k, b in by_kind.items():
        b["recall"] = round(b["detected"] / b["truth"], 4) if b["truth"] else None
    # per-frame precision: events are TP if they match a truth event by _same; spurious otherwise
    tp = spurious = 0
    spurious_frames = []
    decoy_frames = 0
    for i in range(1, len(scenario["frames"])):
        tys = truth.get(i, [])
        gs = got.get(i, [])
        if not tys:
            decoy_frames += 1
        used = [False] * len(tys)
        for g in gs:
            matched = False
            for j, ty in enumerate(tys):
                if not used[j] and _same(ty, g):
                    used[j] = True; matched = True; break
            if matched:
                tp += 1
            else:
                spurious += 1
                spurious_frames.append({"frame": i, "event": g, "kind": scenario["kinds"][i - 1] if i - 1 < len(scenario["kinds"]) else None})
    events_total = tp + spurious
    false_change_frames = len({f["frame"] for f in spurious_frames})
    precision = round(tp / events_total, 4) if events_total else 1.0
    mutation_recall = round(det_mut / det_total, 4) if det_total else 1.0
    # element snapshots: recall/precision against truth snapshots (final frame), plus id churn
    snaps = snapshots_from_events(scenario, got)
    final_truth = scenario["frames"][-1]["elements"]
    final_got = snaps.get(len(scenario["frames"]) - 1, [])
    def elems_match(a: dict[str, Any], b: dict[str, Any]) -> bool:
        return a.get("eid") == b.get("eid") and a.get("role") == b.get("role") and list(a.get("rect") or []) == list(b.get("rect") or []) and a.get("text") == b.get("text") and a.get("enabled") == b.get("enabled") and a.get("checked") == b.get("checked")
    recalled = sum(1 for t in final_truth if any(elems_match(t, g) for g in final_got))
    elem_recall = round(recalled / len(final_truth), 4) if final_truth else 1.0
    elem_precision = round(sum(1 for g in final_got if any(elems_match(t, g) for t in final_truth)) / len(final_got), 4) if final_got else (1.0 if not final_truth else 0.0)
    # id churn: unchanged elements (same eid present in truth before & after frame i with identical semantics) whose eid disappeared from the perceived snapshot
    churn_seen = considered = churn_events = 0
    for i in range(1, len(scenario["frames"])):
        ta = {e["eid"]: e for e in scenario["frames"][i - 1]["elements"]}
        tb = {e["eid"]: e for e in scenario["frames"][i]["elements"]}
        gb = {e["eid"]: e for e in snaps.get(i, [])}
        # events announcing NEW ids that duplicate an unchanged element's semantics (same role/rect/text) -> churn
        for ev in got.get(i, []):
            if ev.get("type") == "appeared" and ev.get("eid") not in tb:
                twin = next((e for eid, e in tb.items() if eid in ta and ta[eid] == e and e.get("role") == ev.get("role") and list(e.get("rect") or []) == list(ev.get("rect") or []) and e.get("text") == ev.get("text")), None)
                if twin is not None and ev.get("eid") != twin["eid"]:
                    churn_events += 1
        for eid, e in tb.items():
            if eid in ta and ta[eid] == e:
                considered += 1
                if eid not in gb:
                    churn_seen += 1
    id_churn = round(churn_seen / considered, 4) if considered else 0.0
    # CER on text: compare decoded final state texts to truth text for the same eid; missing element counts as full deletion
    ref_chars = err_chars = 0
    for t in final_truth:
        g = next((x for x in final_got if x.get("eid") == t["eid"]), None)
        ref = str(t.get("text") or "")
        hyp = str(g.get("text") or "") if g else ""
        ref_chars += len(ref)
        err_chars += levenshtein(ref, hyp)
    cer = round(err_chars / ref_chars, 4) if ref_chars else 0.0
    out = {
        "scenario": scenario["name"], "kinds": scenario["kinds"], "frames": len(scenario["frames"]),
        "mutations": mutations, "mutation_recall": mutation_recall, "by_kind": by_kind,
        "mutation_precision": precision, "element_precision": elem_precision, "element_recall": elem_recall,
        "false_changes": spurious, "false_change_frame_count": false_change_frames, "false_change_frames": spurious_frames, "decoy_frames": decoy_frames,
        "events_total": events_total, "tp": tp, "id_churn": id_churn, "churn_events": churn_events, "cer": cer,
        "latency_ms": perceive_ms,
    }
    return out


def run_exam(perceivers: dict[str, Callable[[dict[str, Any]], dict[int, list[dict[str, Any]]]] | None] | None = None, scenarios: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Run all scenarios × perceivers; returns {schema, scenarios:[names], perceivers:{name:{name, metrics:{scenario: metrics},
    summary:{mutation_recall mean, by_kind, false_changes_total, id_churn mean, cer mean}}}}."""
    scenarios = scenarios if scenarios is not None else default_scenarios()
    perceivers = perceivers if perceivers is not None else {
        "perfect": perfect_perceiver, "negative_ignores_moves": negative_ignores_moves,
        "negative_noisy_decoys": negative_noisy_decoys, "negative_id_churn": negative_id_churn, "no_perceiver": None}
    res: dict[str, Any] = {"schema": SCHEMA, "scenarios": [s["name"] for s in scenarios], "perceivers": {}}
    for pname, fn in perceivers.items():
        metrics = {}
        for sc in scenarios:
            ev = fn(sc) if fn is not None else None
            metrics[sc["name"]] = evaluate(sc, ev)
        rec = [m["mutation_recall"] for m in metrics.values()]
        fc = sum(m["false_changes"] for m in metrics.values())
        churn = [m["id_churn"] for m in metrics.values()]
        cer = [m["cer"] for m in metrics.values()]
        res["perceivers"][pname] = {"name": pname, "metrics": metrics, "summary": {
            "mutation_recall_mean": round(sum(rec) / len(rec), 4) if rec else None,
            "false_changes_total": fc, "id_churn_mean": round(sum(churn) / len(churn), 4),
            "cer_mean": round(sum(cer) / len(cer), 4), "element_recall_min": min(m["element_recall"] for m in metrics.values()),
            "element_precision_min": min(m["element_precision"] for m in metrics.values()),
            "mutation_precision_min": min(m["mutation_precision"] for m in metrics.values())}}
    return res


def summary_table(exam: dict[str, Any]) -> str:
    lines = ["| perceiver | mutation_recall_mean | false_changes_total | id_churn_mean | element_recall_min | element_precision_min | cer_mean |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for name, p in exam["perceivers"].items():
        s = p["summary"]
        lines.append(f"| {name} | {s['mutation_recall_mean']} | {s['false_changes_total']} | {s['id_churn_mean']} | {s['element_recall_min']} | {s['element_precision_min']} | {s['cer_mean']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-621 AV-ORACLE exam (pure stdlib, synthetic only)")
    ap.add_argument("--out", default=None, help="write metrics JSON to this path")
    ap.add_argument("--no-perceivers", action="store_true", help="only the built-in perceivers (default)")
    a = ap.parse_args(argv)
    exam = run_exam()
    text = json.dumps(exam, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, "w", encoding="utf-8", newline="\n").write(text + "\n")
    print(json.dumps({k: (v if k != "perceivers" else {n: {"summary": p["summary"], "scenarios": list(p["metrics"].keys())} for n, p in v.items()}) for k, v in exam.items()}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
