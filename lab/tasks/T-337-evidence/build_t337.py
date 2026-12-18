#!/usr/bin/env python3
"""T-337 evidence/report builder (design-only static mockups; no implementation)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-337-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-337-GOAL-MAP-UI-DIRECTIONS.md"
files = [
    "A-tree-inspector.png", "A-owner-edit.png", "B-tree-sheet.png", "C-portfolio-chronicle.png",
    "A-tree-inspector.html", "A-owner-edit.html", "B-tree-sheet.html", "C-portfolio-chronicle.html",
    "goalmap.css", "make_edit.py", "README.md", "scope-check.txt",
]

report = {
    "id": "T-337-GOAL-MAP-UI-DIRECTIONS", "task": "T-337",
    "status": "DESIGN / STATIC TEMP MOCKUPS ONLY — PASS for requested 3 directions + recommendation; no implementation/deploy/new powers",
    "verdict": "PASS", "at": now,
    "authority": "D-131 goal map; docs/GOAL-MAP-R0.md; T-337; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-337-GOAL-MAP-UI-DIRECTIONS.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "recommended": "A — «Дерево + инспектор»",
    "recommendation_reason": "compact persistent tree + root pinned + inspector with done_when/next step/tasks/evidence/history/edit in one place; scales to deeper maps; owner and agent share the same surface; B bottom sheet and C chronicle are more specialized noisier daily views",
    "variants": [
        {"id": "A", "name": "Дерево + инспектор", "recommended": True, "screenshots": ["lab/tasks/T-337-evidence/A-tree-inspector.png", "lab/tasks/T-337-evidence/A-owner-edit.png"], "html": "lab/tasks/T-337-evidence/A-tree-inspector.html", "notes": "pinned rootbar; compact tree rows statuses 2/3; right inspector statement/done_when/next step/tasks/evidence/revisions; owner edit form v3->v4; while-away bar"},
        {"id": "B", "name": "Полотно + нижний лист", "recommended": False, "screenshots": ["lab/tasks/T-337-evidence/B-tree-sheet.png"], "html": "lab/tasks/T-337-evidence/B-tree-sheet.html", "notes": "full-width tree columns Цель/Следующий шаг/Готово/Изменено; bottom sheet for selected goal; map stays visible; sheet costs vertical space"},
        {"id": "C", "name": "Портфель + карта-хроника", "recommended": False, "screenshots": ["lab/tasks/T-337-evidence/C-portfolio-chronicle.png"], "html": "lab/tasks/T-337-evidence/C-portfolio-chronicle.html", "notes": "project tiles for herness/Дом/Личное; selected project tree + inline goal card + right Пока вас не было feed; best multi-project/chronicle, more dense"},
    ],
    "screenshots": {n: {"ref": "lab/tasks/T-337-evidence/" + n, "sha256": sha(EV / n), "bytes": (EV / n).stat().st_size, "dimensions": "1600x1000"} for n in ["A-tree-inspector.png", "A-owner-edit.png", "B-tree-sheet.png", "C-portfolio-chronicle.png"]},
    "requirements_shown": {
        "main_goal_always_visible": "rootbar pinned at top in A/B/C: statement + done_when + 1 из 3 + v7 + edit",
        "tree_status_2of3": "compact rows with status dots and 2/3, 1/3, 3/3 counts; root 1/3 not auto done; wait/ done states",
        "click_goal_card": "A right inspector; B bottom sheet; C inline card; each has current statement, done_when, next step, tasks/evidence, revision history",
        "owner_edit": "A-owner-edit.png form: Формулировка, done_when, Следующий шаг, Почему изменилось; diff было→станет; v4 · владелец; Сохранить как v4 / Отменить; parallel-edit hint",
        "agent_changed": "violet v3 · изменено агентом · 2 ч назад in inspector/row/sheet; history rows with agent/owner; topbar «Агент — тоже может менять»",
        "while_you_were_away": "A/B top bar «Пока вас не было · 3 ч» with 4 changes; C right chronicle with 4 events, old→new, author/time, links, mark read",
        "projects": "A/B project-pill herness ▾; C project tiles herness/Дом/Личное + проект; per-project root maps not mixed",
        "done_evidence": "green done goals/counts + evidence links; 3.2 closed with evidence; root not painted done by percentage",
    },
    "demo_data": "synthetic only; fictional goals, tasks T-401/T-402, evidence demo lines; visible ДЕМО pill; not connected to real data",
    "data_gaps": ["no goal store/done_when/next_step/parent_id/revision/author/why in current board", "no task<->goal link; TaskResult.evidence is a string not structured list", "no goal map contract/read/edit API or optimistic locking", "no owner acceptance/manual done in this slice"],
    "first_implementation_slice": [
        "owner-approved herness.goalmap.r0 store/contract (append-only revisions with author/why/expected_revision; task goal_id; evidence references to existing TaskResult.answer/evidence)",
        "first UI slice: read-only A layout for one project: pinned root, compact tree, click -> inspector statement/done_when/next/tasks/evidence/history; project switcher; honest empty state; no save buttons until write contract",
        "then owner edit (as A-owner-edit with why/diff/v4/optimistic lock) and same edit for agent author; then changed-while-away; then portfolio",
    ],
    "owner_decisions_open": ["choose direction A (recommended)", "approve goal store/contract and write rights for owner and agent", "GOAL-MAP-R0 §8: strict tree; can agent edit root?; manual owner acceptance; mandatory task link; no percentages"],
    "checks": {"mockups": "4 PNG 1600x1000 + HTML/CSS static, no JS/network", "synthetic_only": True, "no_code": True, "no_deploy": True, "no_new_powers": True, "link_gate_local": 0, "pointer_gate_local": 0},
    "not_claimed": ["not implementation/production UI/persisted goals/revisions", "no herness-ui-rs changes; no deploy/new powers/network/LLM/keys", "no real goal/task/evidence data; all demo synthetic", "QF hold T-317 and T-318 blocked unchanged"],
    "limitations": "T-337 PASS as DESIGN / STATIC TEMP MOCKUPS ONLY: three compact dark UI directions for D-131 goal map on synthetic demo data (ДЕМО labels): A «Дерево + инспектор» (recommended; pinned rootbar; compact tree with statuses/counts 2/3, 1/3, 3/3; inspector statement/done_when/next step/tasks/evidence/revisions; A-owner-edit shows owner form v3->v4 with why/diff/optimistic-lock hint; while-away bar); B «Полотно + нижний лист» (full-width tree columns + bottom sheet for selected goal, map stays visible; sheet costs vertical space); C «Портфель + карта-хроника» (project tiles herness/Дом/Личное, inline goal card, right chronicle of while-away changes). Shows root always visible, done evidence links, agent-changed badges/history, owner edit, while-away, any projects, tasks as leaves, revisions with author/date/why, no fake percentages. All 1600x1000 screenshots static HTML/CSS, temp, synthetic; no code/herness-ui-rs changes/deploy/new powers/network/LLM; current board lacks goal store/done_when/revision/task-goal links, so real implementation requires owner-approved herness.goalmap.r0 + goal store and then read-only A first slice, then owner/agent editing; GOAL-MAP-R0 §8 owner questions remain. Link/pointer gates 0 locally. QF-hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged.",
}
(REP / "T-337-GOAL-MAP-UI-DIRECTIONS.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-337 — D-131 goal map: три UI-направления (design only)

Главный отчёт: [T-337-GOAL-MAP-UI-DIRECTIONS.md](../../reports/T-337-GOAL-MAP-UI-DIRECTIONS.md) · [JSON](../../reports/T-337-GOAL-MAP-UI-DIRECTIONS.json).

**Рекомендую A — «Дерево + инспектор».** [A-tree-inspector.png](A-tree-inspector.png) · [A-owner-edit.png](A-owner-edit.png) · [B-tree-sheet.png](B-tree-sheet.png) · [C-portfolio-chronicle.png](C-portfolio-chronicle.png) — 1600×1000, temp HTML/CSS, synthetic demo (ДЕМО).

**Показано:** pinned главная цель, дерево со статусами и 2/3, клик → карточка с formulation/done_when/next step/задачами/доказательствами/историей v1→v3, «изменено агентом», owner edit form v4, «Пока вас не было», проекты (herness/Дом/Личное).

Только дизайн/статика; без кода, deploy, новых прав; QF-hold T-317/T-318 blocked. Первый slice — owner-approved goalmap R0 store, затем read-only A; подробности в отчёте.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-337 DESIGN ONLY / static temp mockups: 3 compact goal-map directions (A/B/C) + owner edit state; synthetic demo data, no implementation/no herness-ui-rs changes/no deploy/new powers/network/LLM; QF-hold T-317 and T-318 blocked unchanged; recommended A.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-337-GOAL-MAP-UI-DIRECTIONS.json"), **{n: sha(EV / n) for n in ["A-tree-inspector.png", "A-owner-edit.png", "B-tree-sheet.png", "C-portfolio-chronicle.png"]}}, ensure_ascii=False))
