#!/usr/bin/env python3
"""T-326 evidence/report builder (docs + UI local commit facts; no deploy)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-326-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-326-UI-IMPLEMENTATION-R0.md"
png = EV / "t326-dense-tasks-ui.png"
default_png = EV / "t326-default-ui.png"
fixture = EV / "fixture-tasks-100.json"
ui_commit = "31475c0"
ui_repo = r"C:\111\herness-ui-rs"

report = {
    "id": "T-326-UI-IMPLEMENTATION-R0", "task": "T-326", "status": "PASS for bounded read-only dense «Мои задачи» implementation slice; not full v3; no deploy/new powers", "verdict": "PASS",
    "at": now,
    "authority": "D-128 accepted v3 baseline; T-326 implementation R0; D-123/D-125/D-126/D-127 design history; QF T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-326-UI-IMPLEMENTATION-R0.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": ui_repo, "commit": ui_commit, "branch": "master", "files": ["src/app.rs", "src/lib.rs", "src/dense_tasks.rs"], "diff_stat": "3 files changed, 490 insertions(+), 3 deletions(-)", "push_status": "BLOCKED 403: GitHub remote herness-ui archived/read-only; local commit only; CI not run for this commit", "worktree_note": "pre-existing unstaged runtime/sitecustomize.py and runtime/vision_probe.py untouched/not staged"},
    "screenshots": {"dense_modal": {"ref": "lab/tasks/T-326-evidence/t326-dense-tasks-ui.png", "sha256": sha(png), "dimensions": "1920x1080 (requested 1600x900; display DPI 120%)", "kind": "temp UI app screenshot, synthetic 100-task fixture"}, "default_ui": {"ref": "lab/tasks/T-326-evidence/t326-default-ui.png", "sha256": sha(default_png), "dimensions": "1920x1080", "kind": "temp UI app screenshot, default board UI preserved"}},
    "fixture": {"ref": "lab/tasks/T-326-evidence/fixture-tasks-100.json", "sha256": sha(fixture), "kind": "synthetic only temp-home fixture; not production data", "tasks": 100},
    "implemented": {"modal": "additive read-only egui::Modal in src/app.rs dense_tasks_ui; default off; opens via sidebar button «Список» or dev env HERNESS_UI_DENSE_TASKS=1", "data": "real BoardTask from Board state filtered by current main_id; no mutations", "rows": "dense_tasks.rs DenseRow; status dot/label + ! high priority + title + one-line summary; 31px rows via ScrollArea::show_rows; 100 tasks scroll", "filters": ["Все", "Ожидают", "В работе", "Выполнено"], "sort": "blocked/pending -> in_progress -> completed; high priority within status (temporary; no due/decision fields)", "summary": "TaskResult.answer via human::human_from_raw -> evidence -> description -> —; no fake 'Готово'", "labels": {"pending": "ожидает", "in_progress": "выполняется", "completed": "выполнена", "blocked": "заблокирована"}, "old_ui": "board_ui/board_group_ui behavior unchanged; only «Список» button added", "new_module": "src/dense_tasks.rs with 5 unit tests: status honesty, filter/count, sort/high priority, summary fallback, 100 rows"},
    "data_map": [
        {"v3": "Мои задачи / dense list", "existing": "BoardTask subject/status/priority/description/result + Board; board_ui sidebar + new modal", "status": "IMPLEMENTED read-only"},
        {"v3": "ждёт вас / на приёмке", "existing": "only pending/in_progress/completed (+possible blocked); no owner-decision or acceptance state", "status": "DATA GAP; not faked: pending shown as ожидает, completed as выполнена"},
        {"v3": "у агента", "existing": "in_progress", "status": "IMPLEMENTED display as выполняется"},
        {"v3": "one-line result summary", "existing": "TaskResult.answer/evidence, human_from_raw, description fallback", "status": "IMPLEMENTED from real fields; completed may have result; no structured summary"},
        {"v3": "фильтр/сортировка требует решения первым; срок", "existing": "no requires_decision/due_at/urgency; only priority/blocked_by/timestamps", "status": "DATA GAP; no due dates shown; temporary status/priority sort"},
        {"v3": "Результат: short plain summary + collapsed details/evidence", "existing": "TaskResult.answer raw/human + evidence String; no structured details/citations/acceptance", "status": "NOT IMPLEMENTED as separate screen; map available; needs contract for structure/acceptance"},
        {"v3": "Принять/Нужна правка one-click", "existing": "no owner acceptance/needs changes/feedback fields; Board complete/reopen different", "status": "NOT IMPLEMENTED; contract/power change, separate owner approval"},
        {"v3": "Очередь решений one-click/custom/batch + urgency", "existing": "no Decision/options/custom/batch/due_at model", "status": "NOT IMPLEMENTED; data-model blocker"},
        {"v3": "Цель / этапы / Пока вас не было", "existing": "no goal/milestones/last_seen in Board; session GoalState unrelated", "status": "NOT IMPLEMENTED; data gap"},
    ],
    "data_gaps": ["statuses ждёт вас/на приёмке/accepted not stored; pending/completed not equivalent", "no due_at/urgency/waiting_since", "no Decision/options/custom_text/batch/answered_at", "TaskResult has no structured details/citations/sources; evidence is String", "no owner acceptance/needs changes/feedback/manual fixes", "no Board goal/milestones or last-seen/completed-window", "no D-127 proposal/choice record", "synthetic fixture only temp, not production"],
    "checks": {"cargo_test_release": "144 lib passed + 4 bin passed, 0 failed (writable TEMP override)", "cargo_test_dense_tasks": "5 passed", "debug_full": "143/144 lib passed; existing a11y t176 modal test fails in debug on epaint TexturesDelta; same test + full release pass; not our module test", "screenshot": "temp home/root only; HERNESS_UI_HOME temp; HERNESS_UI_DENSE_TASKS=1; HERNESS_UI_NO_AUTOMIN=1; HERNESS_UI_REDUCE_MOTION=1; binary target/debug/herness-ui.exe --screenshot ... --size 1600x900", "no_active_touch": True, "no_deploy_restart": True},
    "not_done": ["Результат separate screen", "Принять/Нужна правка actions", "Очередь решений one-click/custom/batch", "Цель/этапы", "Пока вас не было", "D-127 auto proposals"],
    "next_slice_plan": {"result": "add read-only selected-task detail in dense_tasks_ui using DenseRow/TaskResult; human_from_raw answer; flat evidence in CollapsingHeader; no accept actions until acceptance contract; files src/dense_tasks.rs + src/app.rs; no new fields required for plain result only", "decision_queue": "requires owner-approved persisted Decision model (options 2–3/custom/urgency/batch) + write API; cannot be UI-only; separate slice", "goal": "needs Goal↔BoardTask/milestone contract; session GoalState is not board goal"},
    "not_claimed": ["not full v3 implementation/production acceptance", "no active deploy/restart/GUI/root/history touched", "no new powers/write/shell/network/LLM/keys; no task mutations", "QF hold/T-318 blocked unchanged", "push/CI not passed: remote archived 403; local commit only", "synthetic fixture only temp demo, not production data"],
    "limitations": "T-326 PASS for bounded read-only dense «Мои задачи» slice in herness-ui-rs: local commit 31475c0 (push 403 because remote archived/read-only; CI not run), src/dense_tasks.rs + src/app.rs + src/lib.rs; additive modal default off, sidebar «Список», real tasks.json only, statuses honest (ожидает/выполняется/выполнена; no fake ждёт вас/на приёмке), 100-row ScrollArea::show_rows, real-status filters, temporary status/priority sort, one-line humanized result/evidence/description fallback. Data gaps explicitly: no decision/acceptance state, due dates, Decision options/custom/batch, structured details/citations, acceptance feedback, goal/milestones, while-away, proposals; Result/decision queue not implemented. Release tests 144 lib + 4 bin pass; 5 dense tests pass; debug 143/144 with existing a11y t176 epaint texture fail that passes in release; temp screenshots in evidence from synthetic 100-task fixture and temp home/root; default UI screenshot shows old UI preserved; no active deploy/restart/root/GUI/history/network/LLM/keys/new powers; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked stay; remote push blocker needs lead decision (mirror/new remote/transfer patch).",
}
(REP / "T-326-UI-IMPLEMENTATION-R0.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-326 — evidence / implementation slice

Главный документ: [T-326-UI-IMPLEMENTATION-R0.md](../../reports/T-326-UI-IMPLEMENTATION-R0.md) · [JSON](../../reports/T-326-UI-IMPLEMENTATION-R0.json).

**Сделано:** read-only плотный список «Мои задачи» в `C:\\111\\herness-ui-rs` (local commit `31475c0`): additive modal, кнопка «Список», src/dense_tasks.rs (5 тестов), фильтры по реальным статусам, 100 задач в `ScrollArea::show_rows`, high priority внутри статуса, one-line humanized result/description. Старый UI сохранён.

**Скриншоты (temp/synthetic):** [t326-dense-tasks-ui.png](t326-dense-tasks-ui.png) — модалка с 100 задачами; [t326-default-ui.png](t326-default-ui.png) — обычный UI с кнопкой «Список». [fixture-tasks-100.json](fixture-tasks-100.json) — только temp fixture, не production.

**Проверки:** `cargo test --release` → 144 lib + 4 bin passed; `cargo test dense_tasks` → 5 passed. Debug full 143/144: existing a11y test t176 падает в debug на epaint TexturesDelta, в release проходит.

**Data gaps:** нет owner-decision/accepted/needs changes, due_at/urgency, Decision/options/custom/batch, structured details/citations, acceptance feedback, goal/milestones, while-away, proposals. «Результат»/«Очередь решений» не реализованы — карта и точные файлы в отчёте. QF hold/T-318 blocked.

**Публикация:** push в `herness-ui` не прошёл — remote archived (403). Коммит только локально; CI не запускался. Нужно решение lead (зеркало/новый remote/перенос патча).
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-326 bounded UI implementation slice: herness-ui-rs local commit 31475c0; additive read-only dense tasks modal; no active deploy/restart; no new powers/write/shell/network/LLM/keys; temp home/root synthetic fixture; QF hold/T-318 blocked; push blocked 403 archived remote; Result/decision queue not implemented.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-326-UI-IMPLEMENTATION-R0.json"), "dense_png_sha256": sha(png), "default_png_sha256": sha(default_png), "fixture_sha256": sha(fixture)}, ensure_ascii=False))
