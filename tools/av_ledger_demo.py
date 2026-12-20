#!/usr/bin/env python
"""T-590 AV-CODEBOOK demo — synthetic ghost transitions → effect ledger → Beta posterior + ECE.

Pure stdlib; uses tools.av_fixture_app.ghost_transitions (synthetic fixture, no real UI).
Print one JSON document with: transition count, the learned toggle contract (posterior,
predicted delta, status), dispute count and a held-out-style ECE on the synthetic ghost
transitions at 2 and 3 bins.  Synthetic only — H-AV5 (real calibration) is NOT claimed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_ledger as lg  # noqa: E402
from tools import av_fixture_app as fx  # noqa: E402


def learned_toggle_delta(transitions: list[dict]) -> dict:
    """The most frequent verified post-delta for verb 'toggle' (deterministic tie-break by signature)."""
    counts: dict[str, int] = {}
    for t in transitions:
        if t.get("verb") == "toggle" and t.get("verified"):
            sig = lg.delta_signature(t.get("post", {}))
            counts[sig] = counts.get(sig, 0) + 1
    if not counts:
        return {}
    best = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    sample = next(t["post"] for t in transitions if t.get("verb") == "toggle" and lg.delta_signature(t.get("post", {})) == best)
    return dict(sample)


def run(n: int = 20) -> dict:
    transitions = fx.ghost_transitions(n=n)
    predicted = learned_toggle_delta(transitions)
    ledger = lg.EffectLedger()
    for t in transitions:
        pre = {"role": "checkbox", "automation_id": t.get("eid_key", "agree")}
        # the learned contract (most frequent verified post-delta) is the expectation for each transition;
        # the synthetic ghost transitions alternate post states, so half of them contradict it
        ledger.record_transition(pre, t.get("verb", "toggle"), t.get("post"), observed=True, confirmed=bool(t.get("verified")),
                                 predicted_delta=predicted)
    contract = ledger.predict({"role": "checkbox", "automation_id": "agree"}, "toggle")
    # ECE: the contract's posterior confidence as the forecast, compared with whether the actual post met it
    confidences, correct = [], []
    for t in transitions:
        if t.get("verb") != "toggle":
            continue
        confidences.append(contract["posterior"]["mean"])
        correct.append(lg.success_label(predicted, t.get("post", {})))
    ece2 = lg.ece(confidences, correct, bins=2)
    ece3 = lg.ece(confidences, correct, bins=3)
    return {
        "tool": "av_ledger_demo",
        "schema": "agentview.ledger-demo.v1",
        "synthetic": True,
        "source": "tools.av_fixture_app.ghost_transitions",
        "transitions": len(transitions),
        "contract": {"role": contract["role"], "verb": contract["verb"], "posterior": contract["posterior"],
                     "predicted_delta": contract["predicted_delta"], "status": contract["status"]},
        "disputes": len(ledger.disputes),
        "counters": [c.to_dict() for c in ledger.counters.values()],
        "ece_2bin": ece2,
        "ece_3bin": ece3,
        "note": "synthetic ghost transitions only; posteriors and ECE are fixture illustrations; H-AV5 not claimed",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="AV-CODEBOOK synthetic ledger demo")
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args(argv)
    print(json.dumps(run(a.n), ensure_ascii=False, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
