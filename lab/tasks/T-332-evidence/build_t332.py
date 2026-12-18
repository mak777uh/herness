#!/usr/bin/env python3
"""T-332 evidence/report builder (local UI polish; no active deploy)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-332-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-332-DENSE-ENTRY-SCROLL-POLISH.md"
patch = EV / "ui.patch"
shots = {
    "expanded_top": EV / "t332-result-expanded-1600x900.png",
    "evidence_bottom": EV / "t332-result-evidence-1600x900.png",
    "sidebar_1280": EV / "t332-sidebar-1280.png",
    "sidebar_1477": EV / "t332-sidebar-1477.png",
}

report = {
    "id": "T-332-DENSE-ENTRY-SCROLL-POLISH", "task": "T-332", "status": "PASS for bounded local UI polish in herness-ui-rs; no active deploy; live CUA check by lead pending", "verdict": "PASS",
    "at": now,
    "authority": "D-129 live CUA UX polish; T-331 live click verified; T-332; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-332-DENSE-ENTRY-SCROLL-POLISH.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": r"C:\111\herness-ui-rs", "local_commit": "dece048", "base_commit": "f01e56e", "files": ["src/app.rs"], "push_status": "BLOCKED 403: remote archived/read-only; local commit only; remote CI not run", "patch_ref": "lab/tasks/T-332-evidence/ui.patch", "patch_sha256": sha(patch), "worktree_note": "pre-existing unstaged runtime files untouched/not staged"},
    "implemented": {
        "sidebar_entry": "small_btn_ui(\"Список\") -> small_btn_ui(\"Мои задачи\"); same dense_tasks_open toggle; hover «Мои задачи: плотный список (только чтение)»; same additive modal/old UI",
        "layout_check": "default UI temp screenshots at actual 1280x900 and 1477x900: header row «Задачи · 100» + «Мои задачи» + «+» fits one row without wrap/overlap; old tabs/groups/chat/composer preserved",
        "result_scroll": "new dense_result_scroll_ui: ScrollArea::vertical() id_salt((dense-result-scroll, task.id)), auto_shrink([false,false]), max_height body_max_h = (modal_h - 178.0).max(200.0) same as list; wraps status row, short answer, expanded details/evidence, inner note; modal header/back/close/external footer stay outside",
        "plain_subtitles": "result small label «только чтение»; result subtitle «Короткий ответ; подробности и доказательства — ниже.»; list subtitle «Только реальные задачи · сроки, решения и приёмка пока не хранятся в доске»",
        "read_only": "no accept/needs-fix/Decision controls, no fake statuses, no new data; details/evidence CollapsingHeaders default closed in normal run; old UI unchanged",
        "dev_env_only": {"HERNESS_UI_DENSE_TASKS": "1 opens modal", "HERNESS_UI_DENSE_TASK": "EU-017 preselects task for temp screenshot", "HERNESS_UI_DENSE_EXPAND": "1 default_open(true) both sections for screenshot", "HERNESS_UI_DENSE_SCROLL_BOTTOM": "1 stick_to_bottom(true) for screenshot lower part; default off"},
    },
    "screenshots": {
        "expanded_top": {"ref": "lab/tasks/T-332-evidence/t332-result-expanded-1600x900.png", "sha256": sha(shots["expanded_top"]), "bytes": shots["expanded_top"].stat().st_size, "dimensions": "1600x900 actual PNG (logical --size 1280x720 at DPI 125%)", "describes": "expanded Подробности top, Доказательства header open; content bounded"},
        "evidence_bottom": {"ref": "lab/tasks/T-332-evidence/t332-result-evidence-1600x900.png", "sha256": sha(shots["evidence_bottom"]), "bytes": shots["evidence_bottom"].stat().st_size, "dimensions": "1600x900", "describes": "same result scrolled to bottom via dev stick_to_bottom: evidence «17 источник» + evidence note + read-only footer reachable"},
        "sidebar_1280": {"ref": "lab/tasks/T-332-evidence/t332-sidebar-1280.png", "sha256": sha(shots["sidebar_1280"]), "bytes": shots["sidebar_1280"].stat().st_size, "dimensions": "1280x900 actual PNG", "describes": "default UI no modal; entry fits sidebar row"},
        "sidebar_1477": {"ref": "lab/tasks/T-332-evidence/t332-sidebar-1477.png", "sha256": sha(shots["sidebar_1477"]), "bytes": shots["sidebar_1477"].stat().st_size, "dimensions": "1477x900 actual PNG", "describes": "default UI no modal; entry fits sidebar row"},
    },
    "tests": {
        "new": "app::t332_dense_result_scroll_tests::dense_result_scroll_is_bounded_and_scrollable_when_sections_expand: long task, both sections expanded, max_height=180 -> content_height > max_height and viewport_height <= max+1",
        "click_unchanged": "app::t331_dense_row_click_tests::dense_row_click_is_received_on_top_of_labels still PASSED (same dense_row_ui click handling)",
        "cargo_test_t33": "2 passed in bin tests",
        "cargo_test_release": "145 lib + 6 bin passed, 0 failed",
    },
    "not_done": ["active deploy/restart", "live CUA verification (lead does)", "no new data/Decision/acceptance/powers"],
    "not_claimed": ["no active deploy", "no live CUA on T-332 yet", "push/remote CI not run (archived 403)", "no new powers/network/LLM/keys", "QF hold/T-318 unchanged"],
    "limitations": "T-332 PASS for bounded local UI polish in herness-ui-rs, commit dece048 on f01e56e (src/app.rs only): sidebar entry «Список» renamed «Мои задачи» (same additive modal), layout verified by default-UI temp screenshots at actual 1280x900 and 1477x900; result content wrapped in dense_result_scroll_ui vertical ScrollArea with id_salt (dense-result-scroll, task.id), auto_shrink false, max_height = (modal_h-178).max(200) same as list; header/back/close/external footer outside; plain result/list subtitles; dev-only HERNESS_UI_DENSE_EXPAND=1 and HERNESS_UI_DENSE_SCROLL_BOTTOM=1 for 1600x900 temp screenshots; default off. Tests: t332 scroll regression (content taller than 180 max, viewport <=180+1) PASSED; T-331 click regression still PASSED; cargo test --release 145 lib + 6 bin passed. Screenshots: actual 1600x900 expanded top and scrolled-to-bottom evidence (EU-017 preselected, synthetic fixture, temp home/root; not live click proof); actual 1280x900 and 1477x900 sidebar. No active deploy/restart (lead deploys under active-guard and verifies live CUA); push herness-ui blocked 403 archived/read-only, local commit only, remote CI not run; ui.patch in evidence. No new data/acceptance/Decision/powers/network/LLM/keys; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged.",
}
(REP / "T-332-DENSE-ENTRY-SCROLL-POLISH.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-332 — вход «Мои задачи» + прокручиваемый результат (herness-ui-rs)

Главный документ: [T-332-DENSE-ENTRY-SCROLL-POLISH.md](../../reports/T-332-DENSE-ENTRY-SCROLL-POLISH.md) · [JSON](../../reports/T-332-DENSE-ENTRY-SCROLL-POLISH.json).

**Локальный коммит:** `dece048` поверх `f01e56e` (app.rs). Кнопка «Список» → «Мои задачи»; result-контент в ограниченном вертикальном ScrollArea (`body_max_h = (modal_h-178).max(200)`); простые подзаголовки; старый UI/read-only/acceptance не менялись. Патч: [ui.patch](ui.patch).

**Скриншоты 1600×900:** [expanded top](t332-result-expanded-1600x900.png) · [scrolled to evidence/footer](t332-result-evidence-1600x900.png). Sidebar: [1280×900](t332-sidebar-1280.png) · [1477×900](t332-sidebar-1477.png). Temp fixture, dev-env preselection; не live CUA.

**Тесты:** `cargo test --release` → 145 lib + 6 bin passed; T-332 scroll test + T-331 click test passed. Lead должен задеплоить под active-guard и проверить live CUA; push herness-ui 403 archived/read-only; QF hold/T-318 blocked.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-332 bounded local UI polish herness-ui-rs commit dece048: sidebar entry rename to «Мои задачи»; result content in bounded vertical ScrollArea; plain subtitles; tests incl T-331 click; temp 1600x900 screenshots; no active deploy/restart; no new data/acceptance/powers/network/LLM/keys; QF hold/T-318 blocked; lead live CUA pending.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-332-DENSE-ENTRY-SCROLL-POLISH.json"), "patch_sha256": sha(patch), **{k: sha(v) for k, v in shots.items()}}, ensure_ascii=False))
