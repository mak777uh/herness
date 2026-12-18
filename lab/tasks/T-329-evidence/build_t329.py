#!/usr/bin/env python3
"""T-329 evidence/report builder (local UI slice; no active deploy)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-329-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-329-RESULT-READONLY.md"
png = EV / "t329-result-detail-ui.png"
patch = EV / "ui.patch"

report = {
    "id": "T-329-RESULT-READONLY", "task": "T-329", "status": "PASS for bounded read-only result view; local UI only; no active deploy; not full v3", "verdict": "PASS",
    "at": now,
    "authority": "D-130 pilot follow-up; T-328 accepted read-only «Результат» as next UI step; T-329; D-128 accepted v3 baseline; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-329-RESULT-READONLY.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": r"C:\111\herness-ui-rs", "local_commit": "07f824a", "base_commit": "31475c0", "files": ["src/app.rs", "src/dense_tasks.rs"], "push_status": "BLOCKED 403: remote archived/read-only; local commit only; remote CI not run", "patch_ref": "lab/tasks/T-329-evidence/ui.patch", "patch_sha256": sha(patch), "worktree_note": "pre-existing unstaged runtime/sitecustomize.py and runtime/vision_probe.py untouched/not staged"},
    "screenshot": {"ref": "lab/tasks/T-329-evidence/t329-result-detail-ui.png", "sha256": sha(png), "dimensions": "1920x1080 (requested 1600x900, DPI 120%)", "kind": "temp UI app screenshot with synthetic 100-task fixture; task EU-017 selected via dev env HERNESS_UI_DENSE_TASK=EU-017", "manual_click_verified": False},
    "implemented": {
        "row_click": "dense_row_ui allocates clickable 29px row (Sense::click, hover highlight); click sets dense_selected; in-modal result view replaces list; «← К списку» returns; close/Esc/backdrop clears selection; missing task falls back to list",
        "short_answer": "dense_tasks::short_answer(task,320): TaskResult.answer -> human_from_raw -> collapsed whitespace -> truncate 320; if answer empty/missing -> description -> «—»; evidence not used as short answer; empty raw answer returns None in full_answer (no placeholder)",
        "details_collapsed": "egui::CollapsingHeader «Подробности» default closed: description, ID, status, priority, verdict, run_id; full humanized answer only when >320 chars; no result -> honest note",
        "evidence_collapsed": "egui::CollapsingHeader «Доказательства» default closed: plain TaskResult.evidence if nonempty else em dash; note evidence single string / no structured citations",
        "no_acceptance": "no Принять/Нужна правка or write actions; honest note acceptance/Decision contract absent; statuses only real (ожидает/выполняется/выполнена/заблокирована)",
        "old_ui": "additive modal only; sidebar/board_group_ui/chat/composer unchanged; default off; sidebar «Список» entry from T-326",
        "dev_env": "HERNESS_UI_DENSE_TASKS=1 opens modal; HERNESS_UI_DENSE_TASK=EU-017 preselects task for temp screenshot only; default not set",
        "new_tests": "dense_tasks::tests::short_answer_uses_answer_then_description_never_evidence_or_fake_text (plus T-326 5 tests)"
    },
    "data_gaps": ["TaskResult has only verdict/answer/run_id/evidence:String; no structured details/citations/sources", "no acceptance/needs changes/feedback or Decision/options/custom/batch; no accept buttons added", "pending/in_progress usually have no result -> description/— fallback", "no due_at/urgency/ждёт вас/на приёмке, goal/milestones, while-away, D-127 proposals"],
    "checks": {"cargo_test_release": "145 lib passed + 4 bin passed, 0 failed (writable TEMP override)", "cargo_test_dense_tasks": "6 passed", "temp_screenshot": "temp home/root, synthetic fixture 100 tasks, env HERNESS_UI_DENSE_TASKS=1, HERNESS_UI_DENSE_TASK=EU-017, HERNESS_UI_NO_AUTOMIN=1, HERNESS_UI_REDUCE_MOTION=1; binary target/debug/herness-ui.exe --screenshot --size 1600x900 --screenshot-delay-ms 2500", "manual_click": "not verified via CUA; screenshot uses dev env preselection; lead active-guard deploy + click test required"},
    "not_claimed": ["not active deploy/restart", "not verified manual click/CUA", "not full v3", "no accept/needs-fix/decision queue/goal/while-away", "no new powers/write/network/LLM/keys/active; no fake statuses/acceptance", "push/remote CI not passed (archived 403)"],
    "limitations": "T-329 PASS for bounded read-only result view in herness-ui-rs, local commit 07f824a on 31475c0: clickable dense row opens in-modal «Результат»; short plain answer from TaskResult.answer humanized via human_from_raw and truncated to 320 chars; empty/missing answer falls back to description then em dash (evidence not in short answer); collapsed «Подробности» (description/ID/status/priority/verdict/run_id/full answer if >320) and «Доказательства» (TaskResult.evidence plain string, else —) default closed; no accept/needs-fix buttons, no fake statuses; old UI preserved; sidebar/modal additive default off; env HERNESS_UI_DENSE_TASK for temp screenshot selection only. Release tests 145 lib + 4 bin pass; dense 6 tests; temp screenshot 1920x1080 from synthetic fixture; manual click/CUA not tested, no active deploy/restart (lead deploys under active-guard); push to herness-ui blocked 403 archived/read-only, local commit only, remote CI not run; patch in evidence. Data gaps explicit: no structured details/citations, no acceptance/Decision contract, no due/goal/while-away; Result/Decision queue etc not implemented. QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged; no new powers/network/LLM/keys/active.",
}
(REP / "T-329-RESULT-READONLY.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-329 — read-only «Результат» по клику в плотном «Мои задачи»

Главный документ: [T-329-RESULT-READONLY.md](../../reports/T-329-RESULT-READONLY.md) · [JSON](../../reports/T-329-RESULT-READONLY.json).

**Сделано:** локальный herness-ui-rs commit `07f824a` (поверх `31475c0`): клик по строке открывает в том же modal «Результат» — короткий plain-ответ (2–3 строки) + свёрнутые «Подробности»/«Доказательства» на существующих `TaskResult.answer/evidence`; `← К списку`; fallback description/—; без accept-кнопок/фейковых статусов; старый UI сохранён. Патч: [ui.patch](ui.patch).

**Скриншот:** [t329-result-detail-ui.png](t329-result-detail-ui.png) — temp screenshot 1920×1080 (synthetic 100 задач, EU-017 выбран через `HERNESS_UI_DENSE_TASK`); ручной клик/CUA не проверялся, active deploy не было.

**Проверки:** `cargo test --release` → 145 lib + 4 bin passed; `cargo test dense_tasks` → 6 passed.

**Push:** herness-ui remote archived → 403 read-only; локальный коммит; CI на remote не запускался. Lead должен задеплоить под active-guard и проверить клик/раскрытие секций.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-329 bounded read-only result view: local herness-ui-rs commit 07f824a; temp screenshot only; no active deploy/restart; no new powers/write/network/LLM/keys; old UI preserved; QF hold/T-318 blocked; push blocked 403 archived remote.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-329-RESULT-READONLY.json"), "png_sha256": sha(png), "patch_sha256": sha(patch)}, ensure_ascii=False))
