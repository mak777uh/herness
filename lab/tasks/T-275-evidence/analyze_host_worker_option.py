#!/usr/bin/env python3
"""T-275 host-worker/Python launcher feasibility arithmetic (static; zero calls)."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

EV = Path(__file__).resolve().parent
REPO = EV.parents[2]
t269 = json.loads((REPO / "lab/tasks/T-269-evidence/analysis.json").read_text(encoding="utf-8"))
t271 = json.loads((REPO / "lab/tasks/T-271-evidence/analysis.json").read_text(encoding="utf-8"))
micro = json.loads((REPO / "lab/tasks/T-268-evidence/microbench.json").read_text(encoding="utf-8"))
pwsh = [float(x) for x in micro["pwsh_ms"]]
python = [float(x) for x in micro["python_ms"]]
for line in (REPO / "lab/tasks/T-269-evidence/host-probes.jsonl").read_text(encoding="utf-8").splitlines():
    if line.strip():
        d = json.loads(line)
        pwsh += [float(x) for x in d.get("pwsh_no_profile_exit_ms", [])]
        python += [float(x) for x in d.get("python_child_ms", [])]
pwsh_min, pwsh_max = min(pwsh), max(pwsh)
python_min, python_max = min(python), max(python)
max_save = pwsh_max
real_rows = [r["total_ms"] for r in t269["real"]["rows"]]
real_enq = [r["enqueue_ms"] for r in t269["real"]["rows"]]
mock_rows = [r["total_ms"] for r in t269["mock"]["rows"]]
a0_rows = [r["total_ms"] for r in t271["A0"]["rows"]]


def med(xs):
    return float(statistics.median(xs))


out = {
    "schema": "t275-host-worker-feasibility-v1",
    "calls": 0,
    "inputs": {
        "pwsh_child_ms_all": sorted(round(x, 1) for x in pwsh),
        "python_child_ms_all": sorted(round(x, 1) for x in python),
        "pwsh_child_min": round(pwsh_min, 1),
        "pwsh_child_max": round(pwsh_max, 1),
        "python_child_min": round(python_min, 1),
        "python_child_max": round(python_max, 1),
        "t269_mock_total_ms": mock_rows,
        "t269_mock_median_total_ms": med(mock_rows),
        "t269_real_total_ms": real_rows,
        "t269_real_median_total_ms": med(real_rows),
        "t269_real_enqueue_ms": real_enq,
        "t269_real_median_enqueue_ms": med(real_enq),
        "t269_real_provider_ms": [r["provider_ms"] for r in t269["real"]["rows"]],
        "t269_real_provider_median_ms": t269["real"]["median"]["provider_ms"],
        "t269_real_host_total_median_ms": t269["real"]["median"]["host_total_ms"],
        "t269_mock_provider_median_ms": t269["mock"]["median"]["provider_ms"],
        "t271_A0_total_ms": a0_rows,
        "t271_A0_median_total_ms": med(a0_rows),
        "t271_A0_provider_median_ms": t271["A0"]["median"]["provider_ms"],
        "t271_A0_host_total_median_ms": t271["A0"]["median"]["host_total_ms"],
        "t271_P1_median_total_ms": t271["P1"]["median"]["total_ms"],
        "t271_P1_provider_median_ms": t271["P1"]["median"]["provider_ms"],
    },
    "bounds": {
        "max_save_from_pwsh_child_ms": round(max_save, 1),
        "real_rows_after_max_save_ms": [round(x - max_save, 1) for x in real_rows],
        "real_median_after_max_save_ms": round(med(real_rows) - max_save, 1),
        "a0_rows_after_max_save_ms": [round(x - max_save, 1) for x in a0_rows],
        "a0_median_after_max_save_ms": round(med(a0_rows) - max_save, 1),
        "unrealistic_all_enqueue_removed_real_rows_ms": [round(x - e, 1) for x, e in zip(real_rows, real_enq)],
        "unrealistic_all_enqueue_removed_real_median_ms": round(med(real_rows) - med(real_enq), 1),
        "max_remove_entire_enqueue_ms": round(max(real_enq), 1),
        "m1_can_close_on_host_alone": False,
        "why": "Even subtracting the max observed pwsh child startup (819.6ms) from every T-269 real row leaves all rows and median >4s; even unrealistic removal of entire median enqueue (1089ms) leaves median 4457ms >4s; T-271 A0 provider median 3420ms dominates. Host candidate is margin-only; provider/rounds must change separately.",
    },
    "decision": {
        "sealed_prereg": "lab/prereg/M1-HOST-WORKER-R1.json",
        "experiment": "E-0211",
        "plan_only": True,
        "implementation_in_t275": False,
        "m1": "PARTIAL",
        "candidate": "temp-only persistent host worker/Python launcher (one warm accept worker per block); thin Python wrapper rejected",
        "pilot_signal_rule": "all guards pass AND enqueue median drop >=300ms AND >=3/4 paired enqueue lower AND total median lower -> larger separate prereg only",
        "max_gain_statement": "observed pwsh child 614-820ms upper bound; Python child 92-135ms; expected net host saving <=~0.82s, not enough for M1 alone",
    },
}
(EV / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(out["bounds"], ensure_ascii=False, indent=2))
