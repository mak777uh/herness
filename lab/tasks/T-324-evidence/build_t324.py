#!/usr/bin/env python3
"""T-324 auto UI-variant proposals: design/prereg evidence builder (static only)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-324-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-324-AUTO-UI-VARIANT-PROPOSALS.md"
png = EV / "proposal-in-context.png"
html = EV / "proposal-in-context.html"

triggers = [
    {"code": "T1", "name": "new task class", "signal": "first task of a new class/new UI pattern; no stored preference", "threshold": "first occurrence; preference_needed=true", "example": "first 100-task list: how to show it", "anti_example": "routine one-document report with accepted template"},
    {"code": "T2", "name": "repeated UI friction", "signal": "same correction/complaint/rework in >=2 tasks or >=2 review loops", "threshold": ">=2 cases in 7 days (or 2 tasks in a row), confirmed by owner feedback", "example": "owner asked twice for denser/shorter/no huge cards", "anti_example": "one random wording remark"},
    {"code": "T3", "name": "costly ambiguity", "signal": ">=2 reasonable defaults with materially different consequences; wrong default causes rework/block", "threshold": "expected rework >15 owner minutes OR full repeat of a step; not resolvable by evidence", "example": "dense list vs focus inbox for 100 tasks", "anti_example": "cosmetic 'make it bolder' — just do it"},
    {"code": "T4", "name": "owner preference needed", "signal": "subjective alternatives: density, placement, one-click vs batch, order; requirements allow several", "threshold": ">=2 materially distinct variants; no stored preference", "example": "where to show decisions: task or separate queue", "anti_example": "fact/deadline/source — ask data, not UI variant"},
    {"code": "T5", "name": "cheap to variant", "signal": "2–4 variants from existing patterns as mini previews; no new capability", "threshold": "<=4 variants; <=5 agent minutes/<=8k tokens draft budget; no build/network/keys", "example": "three mini previews for task list", "anti_example": "need engine rewrite/app build to compare"},
    {"code": "T6", "name": "explicit owner request", "signal": "'show variants'/'board'", "threshold": "allowed if T4+T5 and not suppressed", "example": "owner asks for a board to choose", "anti_example": "'just do it' — just do it"},
]
must_true = ["owner preference genuinely needed; variants change how owner works with task/result; not derivable from requirements/data; if one option clearly best -> just do it", "trigger fires: T1 new class or T2 repeated friction >=2 or T3 costly ambiguity high or T6 explicit; and T4 preference + T5 cheap", "cheap variants: 2–4 distinct static previews within <=5 agent minutes/<=8k tokens (draft), no new tools/build/network/keys/runtime", "expected benefit > interruption cost; if not, do not ask", "no already chosen/suppressed preference; budget not exhausted; max 1 active/task; <=1 new/day; <=3/7 days; class <=once/14 days (draft)", "UI-only: never disguise authority/boundary/security/policy/egress/data/network/acceptance-rule changes as UI preference", "owner can ignore/defer; no push; queue only; never auto-choose recommendation; blocking only if choice is on critical path"]
when_not = ["trivial task / single obvious option", "accepted template exists", "cannot cheaply preview distinct variants", "owner already answered or said decide yourself", "access/safety/policy/money/deadline as UI preference", "already 1 active proposal in this task", "daily/weekly budget exhausted", "owner asleep/away — no wake, queue and one mention in while-away", "question resolvable by fact or single clarification"]
budgets = {"max_active_per_task": 1, "max_new_per_day": 1, "max_new_per_7_days": 3, "same_class_cooldown_days": 14, "defer_cooldown_hours": 24, "never_for_class": "suppress until explicit owner reopen", "two_ignored_or_deferred_in_row": "pause/stop", "agent_minutes_per_proposal": 5, "tokens_per_proposal": 8000, "variants_min": 2, "variants_max": 4}

prereg = {
    "schema": "herness.t324-auto-ui-proposals.prereg.v1", "task": "T-324", "at": now,
    "authority": "D-127 owner request; D-123/D-125/D-126; D-122/D-124 focus owner tasks↔result↔goal; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "status": "design/prereg only; no implementation/deploy/new powers; no automatic proposals in running harness",
    "must_be_true_for_optimal": must_true,
    "gate": "show = preference_needed AND cheap_variants AND ui_scope_only AND NOT already_answered_or_suppressed AND budget_ok AND (new_class OR repeated_friction>=2 OR costly_ambiguity_high OR owner_request) AND expected_benefit > interruption_cost",
    "triggers": triggers, "when_not": when_not, "budgets_draft": budgets,
    "proposal_contract": {"variants": "2–4 materially distinct options + exactly one recommended (with reason) when recommendation exists", "tradeoffs": "each variant has honest upside and downside; no hidden minuses/strawmen", "custom": "field 'свой вариант' always available; custom saved as preference text", "actions": ["choose variant (one click)", "custom text", "later/defer", "never ask for this class"], "recommendation": "not auto-selected/default; not silently prefilled in batch; owner must explicitly choose", "non_blocking": "if not critical path, continue independent work with reversible provisional default labelled; if blocking, task status ждёт вас and queue; never silent final choice", "placement": "task context + decision queue (ui_preference item) + one mention in while-away; not separate meta-chat; chat may link only", "why_now": "one plain line; no agent-world/technical noise"},
    "synthetic_example": {"task": "Показывать 100 задач в списке", "question": "Как показывать 100 задач?", "triggers": ["T1", "T2", "T3", "T4", "T5"], "recommended": "A1", "recommendation_reason": "задач много, а вы просили видеть всё сразу", "variants": [{"code": "A1", "title": "Плотные строки", "plus": "все задачи на экране, быстрый скан", "minus": "нужен фильтр «требует решения», чтобы не утонуть", "recommended": True}, {"code": "A2", "title": "Фокус-инбокс", "plus": "меньше шума, заметнее ваши действия", "minus": "выполненные/остальные не видны без клика", "recommended": False}, {"code": "A3", "title": "Две вкладки", "plus": "чистое разделение режимов", "minus": "лишний клик; две точки входа", "recommended": False}]},
    "measurement": {"baseline": "NOT_RUN / UNKNOWN; static mocks T-321/322/323 are not baseline measurements", "window": "first 6–8 triggered proposals or 14 days (whichever first); descriptive; no statistical generalization", "primary": ["owner_accepted_without_manual_fix", "time_to_acceptance", "manual_fix_count vs baseline"], "secondary": ["answer_rate", "recommendation_acceptance", "custom_rate", "later_rate", "ignore_rate", "never_ask_rate", "median time_to_choose", "owner_seconds", "agent_minutes/tokens", "changed_later/regret", "proposals per task/day/week", "false trigger rate"], "continue": ["owner says useful", "answer rate >=50% shown", "no 2 ignored/deferred in a row", "no never-ask/noise complaint", "measurable acceptance/time improvement vs baseline OR clear savings without deterioration", "cost within budget"], "pause_stop": ["immediate: owner says never ask/this is noise -> suppress class; global stop on owner request", "pause: 2 consecutive ignored/deferred or >50% ignored in last 6–10; answer rate <50% after 6 shown; low recommendation acceptance -> revise variants; duplicate known preference; false trigger; budget exceeded", "stop after window: no measurable benefit vs baseline after 6–8 proposals/14 days, or owner does not want to continue", "never count impulses/clicks/autonomy/PASS as success; success = less time/rework at acceptable noise + preserved owner authority"], "success_definition": "less owner time/rework and/or better accepted result vs baseline at acceptable noise, with owner authority preserved; not number of proposals/clicks/PASS"},
    "choice_record_schema": {"proposal_id": "string", "task_ref": "string", "task_class": "string", "trigger_codes": "array", "shown_at": "timestamp", "chosen": "variant|code|custom|text|later|never", "recommended_code": "string|null", "matched_recommendation": "boolean", "response": {"latency_ms": "integer", "owner_comment": "string?", "fit": "yes|partly|no?"}, "outcome": "accepted? manual_fixes? changed_later? final_acceptance_ref?", "cost": "agent_minutes/tokens/owner_seconds", "suppression": "class/global, until?, reason?"},
    "owner_decisions": {"P-OD-1": "trigger conditions", "P-OD-2": "budgets/anti-spam", "P-OD-3": "2–4 variants/recommendation", "P-OD-4": "placement", "P-OD-5": "batch behavior", "P-OD-6": "record/feedback", "P-OD-7": "measurement/stop", "P-OD-8": "separate owner-approved implementation task"},
    "mock": {"png": "lab/tasks/T-324-evidence/proposal-in-context.png", "html": "lab/tasks/T-324-evidence/proposal-in-context.html", "dimensions": "1600x860", "synthetic": True, "demo_only": True},
}
(EV / "prereg.json").write_text(json.dumps(prereg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "https://herness.invalid/contracts/ui-proposal/v1",
    "title": "HerNess auto UI-variant proposal v1 (T-324 design-only; not implemented)",
    "type": "object", "additionalProperties": False,
    "required": ["proposal_id", "task_ref", "task_class", "status", "trigger_codes", "why_now", "question", "variants", "recommendation", "custom_allowed", "blocking", "created_at"],
    "properties": {
        "proposal_id": {"type": "string"}, "task_ref": {"type": "string"}, "task_class": {"type": "string"},
        "status": {"enum": ["pending", "chosen", "custom", "deferred", "never", "expired"]},
        "trigger_codes": {"type": "array", "items": {"enum": ["T1", "T2", "T3", "T4", "T5", "T6"]}, "minItems": 1},
        "why_now": {"type": "string", "maxLength": 200}, "question": {"type": "string", "maxLength": 70},
        "variants": {"type": "array", "minItems": 2, "maxItems": 4, "items": {"type": "object", "additionalProperties": False, "required": ["code", "title", "one_line", "how_it_works", "upside", "downside", "best_when", "preview_ref", "recommended"], "properties": {"code": {"type": "string"}, "title": {"type": "string"}, "one_line": {"type": "string"}, "how_it_works": {"type": "string"}, "upside": {"type": "string"}, "downside": {"type": "string"}, "best_when": {"type": "string"}, "preview_ref": {"type": "string"}, "recommended": {"type": "boolean"}}}},
        "recommendation": {"type": "object", "additionalProperties": False, "required": ["code", "reason"], "properties": {"code": {"type": "string"}, "reason": {"type": "string", "maxLength": 160}}},
        "custom_allowed": {"const": True}, "blocking": {"type": "boolean"},
        "budget": {"type": "object", "properties": {"max_variants": {"type": "integer"}, "agent_minutes": {"type": "integer"}, "tokens": {"type": "integer"}}},
        "created_at": {"type": "string"}, "expires_at": {"type": ["string", "null"]},
    },
    "x-design-status": "proposal only; T-324 does not implement/run/automatically offer proposals; recommendation is not auto-selected; owner choice required; no authority changes disguised as UI preference",
}
(EV / "proposal.schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

questions = {"schema": "herness.t324-feedback.v1", "task": "T-324", "at": now, "mock_png": "proposal-in-context.png", "questions": ["Понятны ли варианты и почему рекомендован A1?", "Удобно ли выбрать в один клик или написать свой?", "Когда такие вопросы уместны, а когда это шум?"], "note": "mock only; not owner approval"}
(EV / "feedback-questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-324-AUTO-UI-VARIANT-PROPOSALS", "task": "T-324", "status": "DESIGN/PREREG ONLY + optional static mock; not runtime implementation/deploy/new powers", "verdict": "PASS",
    "at": now, "authority": prereg["authority"],
    "primary_doc": {"ref": "lab/reports/T-324-AUTO-UI-VARIANT-PROPOSALS.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "mock": {"ref": "lab/tasks/T-324-evidence/proposal-in-context.png", "sha256": sha(png), "dimensions": "1600x860", "html_ref": "lab/tasks/T-324-evidence/proposal-in-context.html", "html_sha256": sha(html), "synthetic": True, "demo_only": True},
    "prereg": {"ref": "lab/tasks/T-324-evidence/prereg.json", "sha256": sha(EV / "prereg.json"), "triggers": [t["code"] for t in triggers], "budgets": budgets, "baseline": "NOT_RUN/UNKNOWN"},
    "schema": {"ref": "lab/tasks/T-324-evidence/proposal.schema.json", "sha256": sha(EV / "proposal.schema.json"), "status": "design-only; not implemented"},
    "key_design": {"must_be_true": must_true, "when_not": when_not, "format": "2–4 distinct variants; exactly one recommended with reason; honest upside/downside; custom field; choose one click; later/never_for_class; recommendation not auto-selected", "placement": "task context + decision queue (ui_preference) + one while-away mention; not meta-chat", "non_blocking": "continue independent work with reversible provisional default; if blocking -> status ждёт вас and queue; no silent final choice", "record_feedback": "choice record (variant/custom/later/never, matched recommendation, latency, feedback fit yes/partly/no, outcome, cost); optional short feedback; owner-only acceptance; reuse preference for class", "measurement": prereg["measurement"], "stop_rule": "immediate on owner 'noise/never'; pause after 2 ignored/deferred or >50% over last 6–10; stop after window no benefit; budgets ≤1/task, ≤1/day, ≤3/7d, class cooldown 14d"},
    "links": {"D-123": "interface may change; owner preference still decides", "D-125": "bits/boards gallery; D-127 is targeted context-specific 2–4 proposal, not dumping 24 variants", "D-126": "decision queue/batch/one-click; recommendation not prefilled; while-away one mention", "D-122/D-124": "owner tasks↔agent result↔goal; no agent-world primary", "T-317/T-318": "QF hold NO-GO/BLOCKED 0/4; T-318 blocked unchanged"},
    "not_claimed": ["not implemented/running automatic proposals in current harness", "no runtime/deploy/restart/UI/state/network/LLM/keys/active/new tools/powers/agents/cells", "no measured benefit/baseline; static mock only; no life/autonomy/impact/QF PASS", "recommendation is not a command/auto-choice; owner decides"],
    "limitations": "T-324 PASS for design/prereg + optional static mock ONLY: optimality gate/triggers T1 new class, T2 repeated UI friction (>=2 in 7 days), T3 costly ambiguity (>15 owner min or full repeat), T4 owner preference needed, T5 cheap variants (2–4; draft <=5 agent min/<=8k tokens), T6 explicit owner request; mandatory T4+T5+one trigger, no existing/suppressed preference, budget; when-not list. Format 2–4 distinct variants, exactly one recommended with reason, honest trade-offs/upside+downside, one-click choose/custom field, later/never-for-class; recommendation not auto-selected; non-blocking provisional default or status ждёт вас. Placement: task context + decision queue item + one while-away mention, not meta-chat. Choice record schema + optional short fit feedback; reuse preference. Evaluation: first 6–8 triggered proposals or 14 days; baseline NOT_RUN/UNKNOWN; primary acceptance/time/manual fixes vs baseline; noise/ignore/defer/recommendation/custom/cost/secondary metrics; stop/pause thresholds and budgets (<=1 active/task, <=1/day, <=3/7 days, class 14 days). Mock proposal-in-context.png 1600x860 synthetic (A1 dense rows recommended, A2 focus inbox, A3 two tabs; custom/own, later, never; demo only). No implementation/runtime/deploy/network/LLM/keys/active/new powers; current UI unchanged; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged; owner approval not claimed; baseline not measured. D-123/D-125/D-126 linked; no agent-world primary. Prereg thresholds are drafts for owner decisions P-OD-1..8.",
}
(REP / "T-324-AUTO-UI-VARIANT-PROPOSALS.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-324 — автоматические предложения вариантов интерфейса (design/prereg)

Главный документ: [T-324-AUTO-UI-VARIANT-PROPOSALS.md](../../reports/T-324-AUTO-UI-VARIANT-PROPOSALS.md) · [JSON](../../reports/T-324-AUTO-UI-VARIANT-PROPOSALS.json).

**Optional static mock:** [proposal-in-context.png](proposal-in-context.png) — 1600×860, synthetic. Пример «Как показывать 100 задач?»: A1 Плотные строки (рекомендован), A2 Фокус-инбокс, A3 Две вкладки; trade-offs, один клик / свой вариант / позже / не спрашивать; запись выбора.

Схема и prereg: [proposal.schema.json](proposal.schema.json), [prereg.json](prereg.json), [feedback-questions.json](feedback-questions.json).

**Коротко:** предлагать только когда (T4) нужна преференция владельца + (T5) дёшево вариантить + есть T1 новый класс / T2 повторяющаяся боль ≥2 / T3 дорогая неоднозначность / T6 явная просьба; не каждый чих; бюджеты ≤1/задачу, ≤1/день, ≤3/неделю; 2–4 варианта с одним recommended и честными trade-offs; рекомендация не выбирается сама; место — задача/очередь решений, не мета-чат; запись выбора + короткий фидбек; baseline NOT_RUN; стоп при шуме/отсутствии пользы.

Только design/prereg/static mock; no runtime/deploy/network/LLM/keys/active/new powers; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются. Synthetic data; кнопки в HTML — демо-заглушки.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-324 design/prereg only + optional static mock: reports/evidence/HTML/PNG only; no runtime implementation/deploy/restart/network/LLM/keys/active/write/shell/new powers; synthetic data, demo buttons; no agent-world primary; QF hold T-317 NO-GO/T-318 blocked unchanged.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-324-AUTO-UI-VARIANT-PROPOSALS.json"), "png_sha256": sha(png), "prereg_sha256": sha(EV / "prereg.json"), "schema_sha256": sha(EV / "proposal.schema.json")}, ensure_ascii=False))
