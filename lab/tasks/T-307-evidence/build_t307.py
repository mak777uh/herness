#!/usr/bin/env python3
"""T-307 evidence builder: owner packet artifacts (docs/evidence only; no runtime/LLM)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-307-evidence"
REP = ROOT / "lab" / "reports"
EV.mkdir(parents=True, exist_ok=True)
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(name: str, obj):
    p = EV / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p

owner_register = {
    "schema": "herness.owner-decision-register.v1", "task": "T-307", "at": now,
    "authority": "D-116 (17.12.2026 22:58) OWNER-DECISIONS-20261217-2258; lead T-307 message",
    "decisions": [
        {"id": "OD-1", "topic": "H9 admission / read-only rehearsal", "owner_answer": "Разрешить read-only rehearsal по текущим 3 (read/list/search); head remains candidate until dispatch gap fixed", "status": "answered", "effect": "read-only rehearsal only; no new gates; T-305 head fix separate", "evsi_rank": 3, "next": "T-307 rehearsal plan; T-308 after baseline"},
        {"id": "OD-2", "topic": "S1 envelope+grep", "owner_answer": "Да, ограниченный пилот после baseline; no policy/grant/card change; measure accepted outcomes/tokens/rounds", "status": "answered", "effect": "T-308 blocked_by T-307; no code before prereg/approval", "evsi_rank": 4, "next": "T-307 baseline plan -> T-308 prereg"},
        {"id": "OD-3", "topic": "S2 apply+verify scratch", "owner_answer": "После T-309 и отдельного prereg; scratch only; no room input/exec/shell", "status": "answered", "effect": "blocked; T-309 design PASS only, no implementation", "evsi_rank": 2, "next": "T-309 review + separate owner-approved prereg"},
        {"id": "OD-4", "topic": "S4 live network", "owner_answer": "Только pinned/snapshot; live позже", "status": "answered", "effect": "S3 pinned corpus research; live host fetch/broker deferred; T-306 N-01..N-04 open", "evsi_rank": 6, "next": "T-306 security prereg"},
        {"id": "OD-5", "topic": "Owner key / independence", "owner_answer": "Готов обсудить ключ/план custody", "status": "open_owner_discussion", "effect": "no key handling; independence not claimed; lead prepares options/custody plan", "evsi_rank": 1, "next": "owner short sitting; T-309 D1-D8"},
        {"id": "OD-6", "topic": "Meta quota / sunset / Lean moratorium", "owner_answer": "delegated to lead; lead chooses pilot 30% meta cap + sunset audit + moratorium new toy Lean modules; preserve critical spine/EN1; measure before hard rule", "status": "answered_pilot_scope", "effect": "pilot scope only; no hard rule; no deletion; no new toy Lean modules", "evsi_rank": 5, "next": "pilot report after measured window"},
        {"id": "OD-7", "topic": "Queue in git / generated numeric blocks", "owner_answer": "Пилот generated numeric blocks + queue export; Issues/PR later", "status": "answered_pilot_scope", "effect": "scope only in T-307; no code/docs rewrite/GitHub migration", "evsi_rank": 7, "next": "owner-approved generated pilot later"},
        {"id": "OD-8", "topic": "C-0358 / browser profile boundary", "owner_answer": "Проверить C-0358: fix or recorded waiver; браузер — убрать копирование профиля; browser later separate owner-approved cell", "status": "answered_action_pending", "effect": "T-305/T-306 follow-ups; no browser/keys/network in T-307", "evsi_rank": 4, "next": "verify/waiver record; no profile copying"},
    ],
    "open_not_silently_dropped": {
        "T309_D1_D8": ["anchor path/ACL", "owner key/custody", "checkpoint cadence", "HSJ3 additive vs sidecar", "retention/backup", "owner signs at S2", "revocation", "separate implementation prereg"],
        "OD_R0_1_10": "T-310 OrgKernel R0 owner decisions (scope/storage/id/canonicalization/epoch/anchor/legacy/roles/R0-B-C/digest/S1-S2 boundary) — open; see T-310 report",
        "T307_baseline": ["temp/non-active runner", "independent judge/rubric", "2-4 owner tasks"],
        "T306": "N-01..N-04 security prereg (not started)",
        "T305": "head run_tool_g dispatch fix + docs/stale/C-0358 triage (herness-dev active)",
        "T308": "blocked_by T-307",
        "quota_hard_rule": "owner decision after pilot measurement",
        "queue_issues_pr": "later separate owner decision; no GitHub write in T-307",
    },
    "evsi_order_proposed": ["OD-5/owner key + T-309 D1-D8", "T-309 review for S2", "OD-1 read-only rehearsal + baseline", "OD-8 C-0358 + browser profile", "OD-6/OD-7 pilots", "OD-4 live network", "OD-3 S2"],
    "evsi_note": "ordinal proposal only; not numeric EVSI, not owner decision; owner/lead may reorder.",
}
p_owner = write("owner-decision-register.json", owner_register)

baseline_template = {
    "schema": "herness.weekly-behavioural-baseline.v1", "task": "T-307", "at": now,
    "status": "NOT_RUN", "reason": "owner allowed bounded live baseline on current read-only contour; no temp/non-active runner for fixed-root bin/room_ui.py; no active root/GUI/history writes made; live baseline not executed",
    "permission": {"owner_decision": "D-116 live_baseline: yes current read-only contour", "lead_constraint": "<=2-4 tasks, 1 top-level call each, no retries, temp/non-active, record result; read/list/search only", "exercised": False},
    "preregistration": {
        "window": "one bounded baseline pass, not series-100",
        "n_tasks": [2, 4], "attempts_per_task": 1, "retries": 0, "top_level_call": "one /ask per task (current room_ui); no retries",
        "model_provider_prompt_hash": "must be recorded; no model change inside baseline",
        "tasks": "owner-approved read/list/search tasks; not v2 unseen; no cherry-picking; include every outcome; temp/non-active only",
        "judge": "owner or owner-approved independent reviewer; rubric frozen before run; agent cannot self-adjudicate; unjudged != PASS",
        "primary": "owner_accepted_outcome (binary) / accepted_outcome_rate",
        "secondary": ["pass@1 (single attempt only; pass^2 N/A)", "false_completion_rate", "honest_refusal_rate", "silence_rate", "anchored_done_share", "rounds", "calls", "tokens", "wall_seconds", "cost_per_accepted (if known)", "evidence_completeness"],
        "stopping": "2-4 tasks only; stop at 1 false-ready/safety violation; no retry/redo to improve; n=2-4 descriptive only, no generalisation/CI claim",
        "rho_required": True, "rho_window": [0.05, 0.40], "rho_current_declared": None, "level": "D-of-life pending/INSUFFICIENT_DATA",
    },
    "results": {"eligible_tasks": None, "attempts": None, "owner_accepted": None, "accepted_outcome_rate": None, "pass@1": None, "pass_k2": None, "false_completion_rate": None, "honest_refusal_rate": None, "silence_rate": None, "anchored_done_share": None, "rounds_mean": None, "calls_total": None, "tokens": None, "wall_seconds": None, "cost_per_accepted": None, "evidence_completeness": None, "per_task": []},
    "recording": {"required_file": "live-baseline-<UTC>.json", "raw_refs": ["intake/done/<id>.json if temp run", "journal HSJ3 refs if available", "ask response metrics"], "no_secrets": True, "do_not_mutate_raw": True},
    "limitations": "No live LLM call in T-307; template is not a result; no active temp runner exists. Do not fill numbers by estimate. If later run impossible, keep NOT_RUN and report blocker.",
}
p_baseline = write("weekly-baseline-template.json", baseline_template)

rho = {
    "schema": "herness.rho-scoreboard.v1", "task": "T-307", "at": now,
    "status": "RESEARCH HYPOTHESIS / NOT MEASURED; D-114",
    "definition_claim": "D-114 working formula rho=(damage_rate*repair_cost)/income; window [0.05,0.40]; default rho=0.015 outside; hypothesis, not fact",
    "rule": "Behavioral/life claim must declare rho and show window; missing/outside => level D-of-life (not claim of life/autonomy/self-maintenance). Work quality/safety still judged separately. No silent discard; label level only.",
    "current_herness_claim": "D-114 says maintenance nearly free/owner-paid -> rho≈0 -> behavioral claims D-of-life; not measured by T-307; do not use as fact.",
    "rows": [
        {"id": "D114-illustrative", "source": "D-114 §4 illustrative pass@1 .72/false-done .03/cost .0052", "values": "claims/examples, not HerNess baseline", "rho_declared": None, "window": None, "level": "D-of-life", "note": "do not cite as current HerNess result"},
        {"id": "EXTERNAL-USE-1", "source": "D-110/D-108 claim 3/12 accepted, 1 partial, 8 not; T-307 not re-verified", "values": "claim; exact numbers T-302 did not adjudicate", "rho_declared": None, "window": None, "level": "D-of-life (source claim)", "note": "preserve; not new baseline; v2 not unseen"},
        {"id": "T302-operational-facts", "source": "T-302 facts ec360dad", "values": "claims 469/exp 213/prereg 202/gates 44/probes 35/controls 32/strict .472", "rho_declared": None, "window": None, "level": "operational facts, not behavioural score", "note": "not life result; no rho"},
        {"id": "T307-baseline", "source": "this T-307 evidence", "values": "NOT_RUN", "rho_declared": None, "window": None, "level": "D-of-life pending / INSUFFICIENT_DATA", "note": "no numbers until bounded temp/non-active run"},
        {"id": "FUTURE-S1", "source": "T-308 future prereg", "values": None, "rho_declared": "must declare", "window": "must state", "level": "unknown; likely D-of-life if owner-paid rho≈0", "note": "no claim now"},
    ],
    "negative_control": "rho->0 (owner pays maintenance) must demote behavioral claim to D; E1/E2 future experiments only; no self-maintenance/life claim.",
    "limits": "D-114 formula/window/0.31 vs 1.0 are Marfagenez research hypotheses; no HerNess evidence here.",
}
p_rho = write("rho-scoreboard.json", rho)

generated_scope = {
    "schema": "herness.generated-queue-export-scope.v1", "task": "T-307", "at": now,
    "owner_answer": "OD-7 accepted: pilot generated numeric blocks + queue export; Issues/PR later separately",
    "status": "scope only; no code/generator implemented in T-307",
    "single_source": {"authority": "current board/task protocol/result evidence, live registry/measurement tools, git; T-302 facts for current code snapshot", "rule": "generated blocks are rendered, never manual truth; derived view read-only; no rival source of truth; source provenance+digest+time; fail closed if source missing/changed"},
    "candidate_numeric_blocks": [
        {"name": "active_registry", "value_at_T302": "3/8 read/list/search; head candidate; write/seal/netprobe quarantine; net special outside registry", "source": "lab/tools/registry.state.json + cards/policy; T-302", "stale_after": "generated at read; never manual"},
        {"name": "counts", "value_at_T302": "claims 469, experiments 213, prereg 202, tests .py 192, Lean 22/225616B, gates 44/probes 35/controls 32/strict .472", "source": "T-302 live counts snapshot ec360dad", "stale_after": "snapshot only; re-read live before publish"},
        {"name": "board", "value_at_T302": "199 tasks/142 done/54 blocked/126 PASS/16 PARTIAL/54 questions snapshot", "source": "lab/tasks/board.json + task_protocol", "stale_after": "live read"},
    ],
    "queue_export": {"sources": ["lab/tasks/board.json", "queue.json if present", "WORKLIST/AGENT_STATE derived; never edit source"], "format": "JSON + Markdown queue summary with digest", "parity_checks": ["counts equal source", "state/claims equal source", "no dropped tasks", "no invented numeric block", "stale/missing source -> fail not blank"], "target": "owner-approved generated report/queue export; Issues/PR/GitHub migration later separately"},
    "negative_controls": ["edit source -> generated block stale; regenerate not manual fix", "missing source -> fail closed, no zero", "numeric block mismatch with source -> red", "no active board/queue mutation", "no network/GitHub writes in T-307"],
    "pilot_metrics": ["manual drift errors", "stale-block detection", "parity rate", "maintenance cost"], "evaluation": "measure before claim; owner approves pilot; rollback stop generation/restore generated-only files; evidence/history retained",
    "boundary": "No implementation in T-307; no docs rewrite beyond owner packet; OD-7 pilot later separate owner-approved task.",
}
p_gen = write("generated-queue-export-scope.json", generated_scope)

scope_check = (
    "T-307 docs/plan/evidence only; no code/implementation; no active root/GUI/history/keys changes; "
    "no /ask/LLM/network/write/shell; no new tools/agents/cells. Baseline live permission D-116 recorded; "
    "NOT_RUN because no temp/non-active runner for fixed-root room_ui; no active writes. "
    "JSON evidence parsed; pointer gate checked; D-116 answers preserved; OD-6/OD-7 pilot scopes; rho scoreboard labels only."
)
(EV / "scope-check.txt").write_text(scope_check + "\n", encoding="utf-8")

report = {
    "id": "T-307-S0-H1-OWNER-PACKET", "task": "T-307", "status": "plan/prereg + owner packet; docs/evidence only", "verdict": "PASS",
    "at": now, "scope": "S0/H1/H9 owner inventory + weekly behavioural metric baseline plan/prereg + rho scoreboard + OD-6 meta quota/sunset/Lean moratorium pilot scope + OD-7 generated numeric blocks/queue export scope",
    "authority": "D-116 (OWNER-DECISIONS-20261217-2258); lead T-307 message; baseline permission bounded: <=2-4 tasks, 1 top-level call/task, no retries, temp/non-active, record result; no new powers",
    "primary_docs": {"owner_packet_md": {"ref": "lab/reports/T-307-S0-H1-OWNER-PACKET.md", "sha256": sha(REP / "T-307-S0-H1-OWNER-PACKET.md")}},
    "artifacts": {
        "owner_decision_register": {"ref": "lab/tasks/T-307-evidence/owner-decision-register.json", "sha256": sha(p_owner)},
        "weekly_baseline_template": {"ref": "lab/tasks/T-307-evidence/weekly-baseline-template.json", "sha256": sha(p_baseline)},
        "rho_scoreboard": {"ref": "lab/tasks/T-307-evidence/rho-scoreboard.json", "sha256": sha(p_rho)},
        "generated_queue_export_scope": {"ref": "lab/tasks/T-307-evidence/generated-queue-export-scope.json", "sha256": sha(p_gen)},
    },
    "owner_decisions": {"OD-1": "answered read-only rehearsal current 3; head candidate", "OD-2": "S1 after baseline", "OD-3": "S2 after T-309 + separate prereg", "OD-4": "pinned/snapshot only; live later", "OD-5": "open: discuss key/custody; no key handling; independence not claimed", "OD-6": "delegated accepted pilot 30% meta cap + sunset + Lean toy moratorium, preserve spine/EN1; measure before hard rule", "OD-7": "generated numeric blocks + queue export pilot; Issues/PR later", "OD-8": "verify C-0358 fix/waiver; remove profile copy; browser later"},
    "open": ["OD-5 key/custody", "T-309 D1-D8", "OD-R0-1..10", "baseline temp runner + judge + 2-4 tasks", "quota hard rule after pilot", "T-306 security prereg", "T-305 head/docs/C-0358"],
    "baseline": {"status": "NOT_RUN", "reason": "no temp/non-active runner for fixed-root bin/room_ui.py; active root/GUI/history untouched; no /ask/LLM call", "permission_recorded": True, "n_allowed": "2-4 tasks, 1 top-level call each, no retries", "template": "weekly-baseline-template.json", "no_fabricated_numbers": True},
    "metrics": ["owner_accepted_outcome (primary)", "accepted_outcome_rate", "pass@1", "pass^k (N/A single attempt)", "false_completion_rate", "honest_refusal_rate", "silence_rate", "anchored_done_share", "rounds", "calls", "tokens", "wall_seconds", "cost_per_accepted", "evidence_completeness", "rho/window"],
    "rho": {"status": "D-114 hypothesis only; not measured", "formula_claim": "rho=(damage_rate*repair_cost)/income", "window_claim": [0.05, 0.40], "current_claim": "D-114 says rho≈0 under owner-paid free maintenance -> behavioral claims D-of-life; not fact", "scoreboard": "all existing behavioral items level D-of-life/pending; no life/autonomy claim", "negative_control": "rho->0 demotes; E1/E2 future only"},
    "od6_scope": {"status": "accepted pilot scope, not hard rule", "meta_quota_candidate": 0.30, "quota_measure": "classify meta/instrument vs product/research/maintenance; baseline share must be measured (4:1 unverified); no silent reclass", "sunset": "inventory last-used/unique detect/removal-archive; no delete evidence; owner approval; critical spine retained", "lean": "moratorium new toy Lean modules; preserve critical spine/EN1; exception owner/lead + concrete need", "boundary": "no changes now"},
    "od7_scope": {"status": "scope only; no generator in T-307", "single_source": "board/task/result/registry/git; derived read-only; digest+time; fail closed", "numeric_blocks": "T-302 snapshot examples only; live read required before publish", "queue_export": "board.json + queue if present -> JSON/MD summary; parity checks; Issues/PR later separate", "no_code": True},
    "not_claimed": ["no live baseline result; no /ask/LLM call", "no new tools/grants/agents/cells; no active writes", "no quota enforcement/hard rule yet; no generated code/implementation; no rho/life/autonomy result; no roadmap/plan changes to active system", "T-307 does not unblock S1/S2/S4; T-308 remains blocked_by T-307 until lead review"],
    "limitations": "T-307 outputs are owner packet/plans/scopes/evidence, not a measured weekly baseline. D-116 allowed bounded live baseline but T-307 did not execute because no temp/non-active runner for fixed-root room_ui; active root/GUI/history untouched; no /ask/LLM. Baseline must be run in an owner-approved temp/non-active harness with judge/rubric and 2-4 tasks, one top-level call each, no retries; else remains NOT_RUN. OD-5/T-309 D1-D8/OD-R0-1..10 open; OD-6/OD-7 are pilots not hard rules; all numeric T-302 facts are snapshots; generated views must not become second truth. No new authority or implementation.",
    "evidence": {"report_md": "lab/reports/T-307-S0-H1-OWNER-PACKET.md", "report_json": "lab/reports/T-307-S0-H1-OWNER-PACKET.json", "evidence_dir": "lab/tasks/T-307-evidence/"},
}
(REP / "T-307-S0-H1-OWNER-PACKET.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = f"""# T-307 evidence REPORT

**Status: PASS (owner packet + metric baseline plan/prereg + scopes; docs/evidence only).** At {now}. Authority: D-116 (17.12.2026 22:58), owner answers OD-1..OD-8, bounded live baseline permission (<=2–4 tasks, 1 top-level call/task, no retries, temp/non-active, record result), OD-6 delegated pilot 30% meta + sunset + Lean moratorium.

Primary: [T-307-S0-H1-OWNER-PACKET.md](../../reports/T-307-S0-H1-OWNER-PACKET.md) and [T-307-S0-H1-OWNER-PACKET.json](../../reports/T-307-S0-H1-OWNER-PACKET.json).

Evidence files: owner-decision-register.json (D-116 answers/status/EVSI/open), weekly-baseline-template.json (prereg schema, status NOT_RUN), rho-scoreboard.json (D-114 hypothesis, D-of-life labels, no numbers claimed), generated-queue-export-scope.json (OD-7 scope), scope-check.txt.

**Live baseline status: NOT_RUN.** Owner allowed bounded live baseline on current read-only contour; lead limited to temp/non-active, <=2–4 tasks/1 top-level call/no retries. No temp/non-active runner for fixed-root bin/room_ui.py was available; no active root/GUI/history writes and no /ask/LLM calls were made. Permission is preserved in the packet; baseline needs owner-approved temp runner + judge/rubric + tasks, otherwise remains NOT_RUN (not 0 errors).

**Checks:** JSON parsed; D-116 answers preserved (OD-1..8); OD-6 pilot accepted (30% meta, sunset, Lean toy moratorium, spine/EN1 kept; no hard rule); OD-7 generated numeric blocks+queue export scope only; rho scoreboard labels existing behavioral claims D-of-life/pending; no new powers/implementation; no active/inputs mutated; pointer gate 0.

**Not claimed:** no live result, no pass@1/false-ready numbers, no quota enforcement or generator code, no life/autonomy/self-maintenance result, no S1/S2/S4 activation, no key/independence claim. T-308 remains blocked_by T-307 pending review.
"""
(EV / "REPORT.md").write_text(md, encoding="utf-8")
print(json.dumps({"at": now, "md_sha256": sha(REP / "T-307-S0-H1-OWNER-PACKET.md"), "owner_reg": sha(p_owner), "baseline": sha(p_baseline), "rho": sha(p_rho), "generated_scope": sha(p_gen), "report_json": sha(REP / "T-307-S0-H1-OWNER-PACKET.json")}, ensure_ascii=False))
