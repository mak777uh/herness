"""T-410: requirement<->invariant relevance (F-17) + META-RATCHET current-state bytes gate (S-1).
Derived checks only: relevance classifies whether a requirement mechanic text is really about the
invariant's subject (model/measure/prose relation); ratchet allows current-state documentation to
shrink or stay equal, never grow (history/archive excluded, not deleted)."""
from __future__ import annotations
import json, sys
from pathlib import Path

MODEL_WORDS = ("model", "llm", "prompt", "weights", "agent", "context window")
TURN_WORDS = ("turn", "turn-level", "turn level")
MEASURE_WORDS = ("measure", "test", "assert", "benchmark", "probe", "suite", "gate", "check")
PROSE_WORDS = ("prose", "wording", "readme", "doc", "comment", "narrative", "report")

def classify_relevance(invariant_text: str, mechanic_text: str) -> dict:
    """F-17: presence is not relevance. relation: model-measure|model|measure-only|prose-only|measure|prose|unrelated."""
    inv = (invariant_text or "").lower(); mech = (mechanic_text or "").lower()
    inv_model = any(w in inv for w in MODEL_WORDS + TURN_WORDS)
    mech_model = any(w in mech for w in MODEL_WORDS)
    mech_measure = any(w in mech for w in MEASURE_WORDS)
    mech_prose = any(w in mech for w in PROSE_WORDS)
    if inv_model:
        if mech_prose and not mech_measure:
            return {"relation": "prose-only", "relevant": False, "why": "invariant about model; mechanic is documentation prose"}
        if mech_model:
            if mech_measure or any(w in mech for w in ("interceptor", "records", "usage", "measures", "asserts", "checks")):
                return {"relation": "model-measure", "relevant": True, "why": "mechanic directly measures model-level subject"}
            return {"relation": "model", "relevant": True, "why": "mechanic addresses model-level subject"}
        # turn-level interceptor must have token "turn-level"/"turn level"/"turn." not substring in "returns"
        if any(w in mech for w in ("turn-level", "turn level", "turn. ", "turn,", "turn;")) and mech_measure and any(w in mech for w in ("context", "interceptor", "agent", "llm")):
            return {"relation": "model-measure", "relevant": True, "why": "mechanic is a turn-level interceptor measuring model context"}
        if mech_measure:
            return {"relation": "measure-only", "relevant": False, "why": "invariant about model; mechanic only measures code/process — code vs model gap"}
        if mech_prose:
            return {"relation": "prose-only", "relevant": False, "why": "invariant about model; mechanic is documentation prose"}
        return {"relation": "unrelated", "relevant": False, "why": "no shared subject words"}
    if mech_measure:
        return {"relation": "measure", "relevant": True, "why": "mechanic is an executable measurement"}
    if mech_prose:
        return {"relation": "prose", "relevant": False, "why": "mechanic is prose, not executable contract"}
    return {"relation": "unrelated", "relevant": False, "why": "no shared subject words between invariant and mechanic"}

def ratchet_check(current_bytes: int, baseline_bytes: int, *, history_bytes: int | None = None) -> dict:
    """S-1 META-RATCHET: current-state bytes must not grow; history/archive excluded from the limit."""
    if current_bytes < 0 or baseline_bytes < 0:
        return {"ok": False, "reason": "negative bytes"}
    grew = current_bytes > baseline_bytes
    return {"ok": not grew, "grew": grew, "delta": current_bytes - baseline_bytes,
            "baseline_bytes": baseline_bytes, "current_bytes": current_bytes,
            "history_excluded_bytes": history_bytes or 0,
            "action": "shrink current-state docs; move narrative to history/archive (not delete)" if grew else "ok: current-state not grown"}

def current_state_bytes(paths: list[str | Path]) -> int:
    return sum(p.stat().st_size for p in (Path(x) for x in paths) if p.is_file())

def gate_state(state_path: str | Path, baseline_path: str | Path) -> dict:
    """Compare JSON state {current_state_bytes, baseline_bytes, history_bytes?}; missing baseline -> fail-closed."""
    try:
        cur = json.loads(Path(state_path).read_text(encoding="utf-8"))
    except Exception as e:
        return {"ok": False, "reason": f"current state unreadable: {e}"}
    if not Path(baseline_path).is_file():
        return {"ok": False, "reason": "no baseline: ratchet cannot certify decrease (fail-closed)"}
    try:
        base = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    except Exception as e:
        return {"ok": False, "reason": f"baseline unreadable: {e}"}
    if "baseline_bytes" not in base:
        return {"ok": False, "reason": "no baseline: ratchet cannot certify decrease (fail-closed)"}
    res = ratchet_check(int(cur.get("current_state_bytes", 0)), int(base["baseline_bytes"]), history_bytes=cur.get("history_bytes"))
    res["source"] = str(cur.get("source", ""))
    return res

def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="T-410 meta-ratchet current-state bytes gate")
    ap.add_argument("--state"); ap.add_argument("--baseline"); ap.add_argument("--current-paths", nargs="*")
    ap.add_argument("--history-bytes", type=int, default=0)
    a = ap.parse_args(argv)
    if a.current_paths is not None:
        print(json.dumps({"current_state_bytes": current_state_bytes(a.current_paths), "history_bytes": a.history_bytes}))
        return 0
    if a.state and a.baseline:
        r = gate_state(a.state, a.baseline)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["ok"] else 1
    ap.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())
