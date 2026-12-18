#!/usr/bin/env python3
"""T-330 design evidence/report builder (no code/runtime changes)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-330-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-330-DECISION-CONTRACT-R0.md"
schema = EV / "decision-r0.schema.json"
card = EV / "decision-card-t319.json"
schema_obj = json.loads(schema.read_text(encoding="utf-8"))
card_obj = json.loads(card.read_text(encoding="utf-8"))

report = {
    "id": "T-330-DECISION-CONTRACT-R0", "task": "T-330", "status": "DESIGN/TEXT ONLY — PASS for pilot task 2 output; no implementation, no persisted decision, no new powers", "verdict": "PASS",
    "at": now,
    "authority": "D-130 pilot task 2 (lead=owner A, room-ui=agent-mediator); T-319; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-330-DECISION-CONTRACT-R0.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "artifacts": {
        "decision_schema": {"ref": "lab/tasks/T-330-evidence/decision-r0.schema.json", "sha256": sha(schema), "schema_id": schema_obj.get("$id")},
        "decision_card_example": {"ref": "lab/tasks/T-330-evidence/decision-card-t319.json", "sha256": sha(card), "design_only": True, "persisted": False, "status": card_obj.get("status")},
    },
    "one_decision_card": {
        "decision_id": "dec-t319-001", "task_ref": "T-319",
        "question": "Как поступить с карточками и реальными лимитами read/list/search?",
        "options": ["A — Сделать описание правдой", "B — Waiver без изменений", "C — Сначала enforcement"],
        "recommendation": "A — owner-signed re-admission D1 + explicit declarative waivers D2/D3 + narrow W03 successor for tests D4; runtime behavior unchanged; no new powers",
        "consequence_A": "Вы отдельно подписываете re-admission; карточки приводятся к runtime; D2/D3 фиксируются как waiver; W03 добавляет тесты; поведение не меняется, новых прав нет.",
        "consequence_B": "Долг зафиксирован, T-319 закрывается; код и карточки не меняются; описания остаются неточными, enforcement не обещаем.",
        "consequence_C": "T-319 остаётся открытым/ждёт новых задач и W03 successor; до их выполнения — статус-кво; дольше и дороже; поведение меняется только после отдельного согласования.",
        "evidence_refs": ["lab/reports/T-319-ENFORCEMENT-REMEDIATION.md#L30-L34", "lab/reports/T-319-ENFORCEMENT-REMEDIATION.md#L3-L24", "lab/tasks/T-319-evidence/gap-register.json", "lab/tasks/T-319-result.json"],
    },
    "contract_r0": {
        "schema": "herness.decision.r0", "format": "JSON Schema draft 2020-12 + field/state rules in report",
        "fields": ["schema", "decision_id", "task_ref", "asked_by", "title", "question", "context", "options[]", "recommendation", "evidence[]", "custom_allowed", "batch_allowed", "status", "urgency", "created_at", "waiting_since", "due_at", "defer_until", "deferred_at?", "blocking", "answer", "withdrawn_reason?"],
        "options": "2–4; T-319 uses 3 (A/B/C); each code/label/description/consequence; recommendation.code must exist, exactly one, never auto-selected",
        "answers": ["option one-click: kind=option+option_code+answered_at+answered_by=owner+batch_id?", "custom text: kind=custom+text+answered_at+answered_by=owner+batch_id?", "later: not an answer; status=deferred + deferred_at + defer_until, returns to open after due/manual reopen", "batch: not an answer kind; shared optional batch_id across answers; recommendation not prefilled; partial batch allowed"],
        "states": ["open", "deferred", "answered", "withdrawn", "expired"],
        "urgency_waiting": "urgency urgent/today/normal + due_at nullable + waiting_since; active queue sort: due/expired first, then due_at asc, urgency, waiting_since; deferred hidden until defer_until; waiting_seconds computed, not stored",
        "evidence": "evidence[] {label, ref, kind?, anchor?}; task evidence link references; no network; answer does not rewrite evidence; T-319 has report + gap-register refs",
        "invariants": ["agent cannot set answered_by=owner; owner-only", "no silent overwrite of answered; new object/version", "no goal/milestones, auto-proposals D-127, answer feedback, owner-key signature/execution, or machine card/code changes in R0"],
    },
    "mapping_to_current_gaps": [
        {"r0": "task_ref", "current": "BoardTask.id exists (T-319); no goal_ref", "gap": "link possible; don't invent goal"},
        {"r0": "question/options/recommendation/consequence/urgency/due_at/waiting_since", "current": "BoardTask has subject/description/status/priority/result.answer/evidence/timestamps only", "gap": "requires new persisted Decision model/store; UI-only impossible"},
        {"r0": "answer (option/custom)/later/batch_id/status", "current": "no Decision store/write API; Board::complete is not owner acceptance/decision", "gap": "cannot save decisions in T-330; implementation = new data/write → separate owner approval"},
        {"r0": "evidence[] structured links", "current": "TaskResult.evidence is one plain String; T-326/T-329 show flat evidence", "gap": "Decision evidence[] is separate structured list; do not conflate with TaskResult.evidence"},
        {"r0": "blocking/deferred/withdrawn/expired", "current": "Board only pending/in_progress/completed; no accepted/ждёт вас", "gap": "Decision states do not substitute Board status; no fake statuses/acceptance"},
        {"r0": "UI «что от меня»", "current": "T-326 dense modal list; T-329 read-only result click (answer + collapsed details/evidence)", "gap": "no decision card / one-click answer / custom / later / batch; cannot enable answer buttons before persisted Decision/write contract"},
    ],
    "owner_decisions_required": [
        "Choose A/B/C for T-319 (or custom); recommendation A; T-330 does not choose for owner",
        "If A: separately owner-sign/authorize corrected read/search card re-admission (D1) and narrow W03 successor (D4); choosing A is not a signature or new authority",
        "Approve Decision contract R0 + persisted Decision/write path if expecting saved answers, one-click/custom/later/batch and UI «что от меня»; new data/write, separate owner-approved implementation task",
        "Approve bounded next UI slice (read-only T-319 decision card in existing modal) if contract approved; answer buttons only after write contract and separate approval; no active deploy now",
    ],
    "next_ui_step_if_approved": "Read-only T-319 decision card in existing modal: question, 3 options, recommendation A + reason, consequences, evidence links; no one-click/custom/later/batch buttons until Decision store/write API exists; separate slice after.",
    "checks": {"schema_json_parse": True, "card_json_parse": True, "no_code_or_runtime_change": True, "no_active_deploy": True, "persisted_decision": False},
    "not_claimed": ["design/text only, not implementation", "decision-card-t319.json is example/design-only, not saved/recorded decision", "no code/new fields/persistence/powers/network/LLM/keys/active", "QF hold T-317 and T-318 blocked unchanged", "no auto-selected recommendation; no owner signature substituted"],
    "limitations": "T-330 PASS as DESIGN/TEXT ONLY for D-130 pilot task 2: one owner-facing decision card on T-319 (one question, 3 concrete options A/B/C with consequences, recommendation A, evidence links); derived minimal Decision/question contract R0 (herness.decision.r0 JSON Schema + field/state rules): fields, options 2–4 with recommendation not auto-selected, answers option one-click/custom text/later deferred/batch shared batch_id, states open/deferred/answered/withdrawn/expired, urgency/due_at/waiting_since/defer_until, evidence[] {label,ref,kind?,anchor?}, owner-only answers; mapped to current gaps: BoardTask/TaskResult have no Decision/options/answer/urgency/batch; evidence is String; T-326/T-329 have dense list/read-only result but no «что от меня» card and no answer buttons; new persisted Decision/write path requires separate owner approval; card example design-only not saved. No code/implementation, no new powers/network/LLM/keys/active, QF hold/T-318 blocked unchanged. Owner decisions explicit: choose A/B/C; if A separately sign re-admission D1/W03 D4; approve R0 + persisted write path; approve next read-only UI card slice. Recommendation A = card truth now, declarative waivers D2/D3, narrow W03 tests D4, no runtime change/new powers. Next bounded UI step if approved: read-only decision card in existing modal, no answer buttons until write contract.",
}
(REP / "T-330-DECISION-CONTRACT-R0.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-330 — одна карточка решения T-319 + Decision contract R0 (design only)

Главный документ: [T-330-DECISION-CONTRACT-R0.md](../../reports/T-330-DECISION-CONTRACT-R0.md) · [JSON](../../reports/T-330-DECISION-CONTRACT-R0.json).

**Только дизайн/текст:** одна owner-facing карточка T-319 — вопрос, 3 варианта A/B/C, рекомендация A, последствия, evidence links; минимальный `herness.decision.r0` — [schema](decision-r0.schema.json) и [design-only пример карточки](decision-card-t319.json) (не persisted, не ответ, не новая запись).

**Decision R0:** поля, состояния open/deferred/answered/withdrawn/expired; ответы option one-click / custom / later / batch; urgency, due_at, waiting_since, defer_until; evidence[] структурированные ссылки; ответы только owner. Сопоставление с data gaps и UI «что от меня» — в отчёте.

**Owner decisions:** выбрать A/B/C по T-319; при A — отдельно подписать re-admission D1/W03 D4; одобрить Decision contract + persisted write path для реальных ответов/очереди; одобрить следующий read-only UI slice. Кода/active deploy/новых полномочий нет; QF-hold/T-318 blocked.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-330 DESIGN/TEXT ONLY: one T-319 owner decision card + Decision contract R0 (schema + design-only example). No code/implementation, no persisted decision, no active deploy; no new powers/network/LLM/keys; QF-hold T-317 and T-318 blocked unchanged; owner decisions explicitly marked in report.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-330-DECISION-CONTRACT-R0.json"), "schema_sha256": sha(schema), "card_sha256": sha(card)}, ensure_ascii=False))
