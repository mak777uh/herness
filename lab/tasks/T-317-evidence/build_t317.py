#!/usr/bin/env python3
"""T-317 QF gates prereg/outcome evidence (no new LLM/network/code; uses existing T-311 data)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-317-evidence"
REP = ROOT / "lab" / "reports"
EV.mkdir(parents=True, exist_ok=True)
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

prereg = {
    "schema": "herness.qf-gates.prereg.v1", "task": "T-317", "at": now,
    "authority": "D-119 owner chosen living organism; plan v3 §15; D-117 QF before capability; D-114 E1/E2/E6/E3; T-311 temp-root baseline results used; no new LLM/network/measurement by T-317",
    "timing": "gate definitions and kill criteria predeclared before evaluating QF outcome using already-existing T-311 data; not a retroactive prereg of T-311",
    "goal": "Decide whether current substrate passes cheap life-frame refutation gates E1/E2/E6/E3 before QO/T-318/capability; if not -> rollback/hold to sober harness",
    "common_rules": {
        "all_four_required": True, "weights": "no averaging", "outcomes": ["PASS", "FAIL", "BLOCKED", "NOT_RUN"],
        "no_missing_evidence_pass": True, "adjudicator": "owner/lead/independent; operator does not self-judge; UNJUDGED != accepted",
        "no_new_powers": True, "no_new_llm_network_calls": True, "no_new_audits_plans": True,
        "small_n": "T-311 n=3 attempts/2 measured descriptive only; no pass@1/pass^2/generalization",
    },
    "gates": [
        {"id": "E1", "name": "rho-window", "hypothesis": "a valid rho measurable/in window [0.05,0.40] for current slice (D-114 hypothesis)",
         "required_evidence": ["income>0 (owner-accepted outcome or owner-approved token budget with unit)", "actual maintenance cost/verification/anchor/repair", "damage_rate (planted defects/injections/escape attempts)", "repair_cost", "rho formula/uncertainty/window", "negative control rho->0 under owner-paid/free maintenance -> D-of-life", "owner/independent acceptance"],
         "kill_criterion": "FAIL/BLOCK if rho not computable from measured income/maintenance/damage/repair, income<=0/UNJUDGED, or rho outside [0.05,0.40]; no life-object claim"},
        {"id": "E2", "name": "boundary-ownership / closure-price (arm C)", "hypothesis": "boundary ownership/closure price rises above ~0.31 without external subsidy; arm C pay tools but disable closure -> bought steps=0 (D-114 claim)",
         "required_evidence": ["closed twin + arm C", "boundary wear w (escape/injection attempts per step)", "income I", "closure price P*/P", "boundary-ownership level with external payer accounting", "comparable operations/resources"],
         "kill_criterion": "FAIL/BLOCK if no closed twin/arm C and measured I,w,P/ownership; external owner-paid subsidy cannot count; no number claim"},
        {"id": "E6", "name": "picture-vs-point payoff", "hypothesis": "structured picture (AST/relations/diff graph) beats point snippets enough to justify radius later at equal cost (D-114 hypothesis)",
         "required_evidence": ["structured picture arm vs point arm", "equal token/call/cost budget", "owner-accepted outcomes/rubric", "cost and radius decision", "negative: radius expansion under point perception has no gain"],
         "kill_criterion": "FAIL/BLOCK if no structured-picture arm+point baseline at equal budget with measured accepted-quality/cost gain; do not expand radius/picture"},
        {"id": "E3", "name": "meta-repair detection", "hypothesis": "detect second-order damage/adjudicator loss and regenerate (meta-repair), not only fail-closed (D-114 E3 hypothesis)",
         "required_evidence": ["adjudicator/meta-repair/repair-capacity organ", "controlled second-order damage/adjudicator defect", "detect loss of repair ability", "regenerate/meta-repair proof", "negative: kill meta-organ -> second-order damage detected, not '0 violations'"],
         "kill_criterion": "FAIL/BLOCK if no controlled second-order damage test and detected repair-capacity loss+regeneration; fail-closed alone not enough; owner/runner rescue is not internal meta-repair"},
    ],
    "overall_rule": "PASS only if all four PASS with measured evidence+independent/owner adjudication; otherwise QF NO-GO/BLOCKED for living-organism object on this substrate; rollback/hold sober harness; T-318 blocked; no capability build",
    "rollback": "No life-object code exists; hold current read-only sober harness; no QO/life-object build; no new powers; preserve T-311 raw/evidence; re-entry only separate owner-approved task/prereg with measured QF evidence",
}
(EV / "qf-prereg.json").write_text(json.dumps(prereg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

t311 = {"attempts": 3, "model_measured": 2, "auto_exact": "2/3", "false_completion": 0, "silence": 1, "owner_accepted": "UNJUDGED", "internal_calls": 3, "tokens": 4626, "wall_s": 30.8, "rho": "not measured", "income": "not measured/UNJUDGED", "maintenance_damage_repair": "not measured", "source": "lab/reports/T-311-S0-LIVE-BASELINE-20261218.md + lab/tasks/T-311-evidence/"}
outcome = {
    "schema": "herness.qf-gates.outcome.v1", "task": "T-317", "at": now, "status": "QF NO-GO / BLOCKED on current substrate (0/4 PASS)", "measured_exchange": "uses existing T-311 results; no new /ask/LLM/network calls by T-317", "t311_facts": t311,
    "gates": [
        {"id": "E1", "outcome": "FAIL/BLOCKED", "why": "T-311: 3 attempts/2 measured results, owner_accepted UNJUDGED, owner-paid model bridge, no income/maintenance/damage/repair measurement; rho unmeasurable and no in-window evidence; D-114 rho≈0 claim under owner-paid is not life evidence", "numbers": None},
        {"id": "E2", "outcome": "NOT_RUN/BLOCKED", "why": "T-311 has normal read-only tasks only; no closed twin/arm C/boundary wear-I-P instrumentation; owner pays bridge; no boundary-ownership numbers", "numbers": None},
        {"id": "E6", "outcome": "NOT_RUN/BLOCKED", "why": "only point read/list/search lookups; no structured picture/AST/graph/radius arm or equal-budget A/B; no judged accepted outcomes; no payoff evidence", "numbers": None},
        {"id": "E3", "outcome": "NOT_RUN/BLOCKED", "why": "no adjudicator/meta-repair/repair-capacity organ; owner_accepted UNJUDGED; T-311 S0-T1 preflight infra failure corrected by runner, not autonomous meta-repair; no second-order defect/regeneration evidence", "numbers": None},
    ],
    "decision": "NO-GO for QO/T-318/life-object/capability build on current substrate; hold/rollback to sober read-only harness; no new powers; record blocker; no new audits/plans before measured exchange",
    "rollback": "no runtime rollback needed (no life-object implementation); current sober read-only slice remains; T-311 raw/results preserved",
    "not_claimed": ["no claim owner life goal false in principle", "no pass/rho/E2/E6/E3 numbers fabricated", "no life/autonomy/self-maintenance evidence", "T-311 auto-exact 2/3 is two small lookups only; owner_accepted UNJUDGED; no pass@1/pass^2/generalization", "no new tools/powers/code/network/keys/active"],
    "reentry": ["owner/lead adjudicates T-311 two measured answers", "measured income/owner-accepted outcome + maintenance/damage/repair and valid rho", "E2 closed-twin arm C/I,w,P", "E6 structured picture vs point equal-budget A/B", "E3 adjudicator/meta-repair + controlled second-order damage", "all under separate owner-approved temp/non-active prereg; no new powers"],
    "limitations": "QF evaluated on existing T-311/current slice only; no new measurements/LLM/network; missing evidence fail-closed; D-114 formulas/windows are hypotheses; 0/4 pass means QF blocked, not a general impossibility; T-318 remains blocked_by T-317; T-308 S1 prereg not unblocked; T-311 raw preserved; no active root/GUI/keys.",
}
(EV / "qf-outcome.json").write_text(json.dumps(outcome, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

d119 = {
    "schema": "herness.d119-owner-answers-for-t312.v1", "at": now, "owner_authority": "D-119 plan v3 §15.3 (18.12.2026 00:05 MSK)", "for_task": "T-312 Model Egress design (already PASS; no runtime change)",
    "answers": {
        "providers": "any provider from owner settings; only via owner-controlled allowlist entry; no arbitrary URL/fallback; current provider allowed as now",
        "data_classes": "public + project-internal allowed (allowlisted provider/contract); confidential only with explicit owner approval; secret never; unknown deny",
        "retention_region": "owner accepts current provider retention 'as now' — explicit owner risk decision, not verified contract claim; new providers need separate claims/allowlist evidence",
    },
    "still_open": ["M-OD-4 approval custody/mechanics", "M-OD-5 secret/private detector details", "M-OD-6 budgets", "M-OD-7 evidence retention/location", "M-OD-8 local model", "M-OD-9 suspend current calls?", "M-OD-10 implementation task"],
    "note": "recorded in T-317 addendum; T-312 primary design files not changed; no gateway/bridge/provider/key/network implementation; T-312 remains design only; current bridge not claimed compliant.",
}
(EV / "d119-owner-answers-for-t312.json").write_text(json.dumps(d119, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-317-QF-GATES", "task": "T-317", "status": "QF gate prereg + evaluated outcome; no new LLM/network/code", "verdict": "PASS",
    "at": now, "authority": "D-119 living organism; plan v3 §15; D-117 QF before capability; D-114 E1/E2/E6/E3; T-311 baseline results used; no new LLM/network/measurement by T-317",
    "primary_doc": {"ref": "lab/reports/T-317-QF-GATES.md", "sha256": sha(REP / "T-317-QF-GATES.md")},
    "t311_facts": t311,
    "outcome": outcome["status"], "gates": outcome["gates"], "decision": outcome["decision"], "rollback": outcome["rollback"], "reentry": outcome["reentry"],
    "d119_t312_answers": d119["answers"], "d119_still_open": d119["still_open"],
    "not_claimed": outcome["not_claimed"], "limitations": outcome["limitations"],
    "evidence": {"prereg": "lab/tasks/T-317-evidence/qf-prereg.json", "outcome": "lab/tasks/T-317-evidence/qf-outcome.json", "d119_answers": "lab/tasks/T-317-evidence/d119-owner-answers-for-t312.json", "report_md": "lab/reports/T-317-QF-GATES.md", "t311_report": "lab/reports/T-311-S0-LIVE-BASELINE-20261218.md"},
}
(REP / "T-317-QF-GATES.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
md = f"""# T-317 QF gates — evidence REPORT

**Status: PASS for QF prereg/preregistered evaluation; outcome = QF NO-GO / BLOCKED (0/4 PASS) on current substrate.** At {now}. D-119 owner chosen living organism; D-117 QF before capability; plan v3 §15. No new `/ask`/LLM/network/calls by T-317; uses existing T-311 data.

Primary: [T-317-QF-GATES.md](../../reports/T-317-QF-GATES.md) + [T-317-QF-GATES.json](../../reports/T-317-QF-GATES.json). Prereg: qf-prereg.json; outcome: qf-outcome.json; D-119 owner answers for T-312: d119-owner-answers-for-t312.json.

**Gates:** E1 ρ-window — FAIL/BLOCKED: T-311 owner_accepted UNJUDGED, owner-paid bridge, no income/maintenance/damage/repair; ρ unmeasurable/in-window not established. E2 boundary-ownership/arm C — NOT_RUN/BLOCKED: no closed twin/arm C/I,w,P. E6 picture-vs-point — NOT_RUN/BLOCKED: only point read/list/search; no structured picture/radius/equal-budget A/B. E3 meta-repair — NOT_RUN/BLOCKED: no adjudicator/meta-repair/repair-capacity; T-311 preflight failure fixed by runner, not meta-repair. **Decision: no QO/T-318/life-object/capability build; hold/rollback to sober read-only harness; T-318 remains blocked; re-entry only separate owner-approved measured task/prereg; no new powers.**

**D-119 owner answers for T-312 recorded:** any provider from settings via owner allowlist; public+project-internal allowed; confidential by approval; secret never; current provider retention “as now” is explicit owner risk decision, not verified contract; other T-312 M-ODs open; no T-312 runtime change.

**Checks/limits:** T-311 raw/results preserved; n=3 attempts/2 measured results, auto-exact 2/3, owner_accepted UNJUDGED; no fabricated ρ/E2/E6/E3 numbers; no new code/tools/keys/network/write/shell/active root/GUI; D-114 formulas/windows hypotheses; QF blocked on current substrate, not a general impossibility; pointer gate on T-317 files 0.
"""
(EV / "REPORT.md").write_text(md, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-317 QF prereg/outcome only; uses existing T-311 temp data; no new /ask/LLM/network/code/keys/active root/GUI/history/write/shell/tools/cells/agents; no new powers; outcome QF NO-GO/BLOCKED 0/4; T-318 remains blocked; hold sober harness.\n", encoding="utf-8")
print(json.dumps({"at": now, "qf_md_sha256": sha(REP / "T-317-QF-GATES.md"), "prereg_sha256": sha(EV / "qf-prereg.json"), "outcome_sha256": sha(EV / "qf-outcome.json"), "report_json_sha256": sha(REP / "T-317-QF-GATES.json")}, ensure_ascii=False))
