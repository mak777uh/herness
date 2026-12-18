#!/usr/bin/env python3
"""T-339 Goal Map R1 implementation evidence/report builder."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-339-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-339-GOALMAP-R1.md"
shots = ["t339-goalmap-main-1477x1014.png", "t339-goalmap-history-1477x1014.png",
         "t339-goalmap-edit-1477x1014.png", "t339-goalmap-empty-1477x1014.png",
         "t339-sidebar-1280.png", "t339-sidebar-1477.png"]
report = {
    "id": "T-339-GOALMAP-R1", "task": "T-339",
    "status": "PASS for local herness-ui-rs Goal Map R1 implementation; no active GUI/runtime/deploy touched; lead deploys and live-CUA verifies",
    "verdict": "PASS", "at": now,
    "authority": "D-131 goal map; docs/GOAL-MAP-R0.md; owner 18.12 ~08:55 permission to implement directly in UI; T-339; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-339-GOALMAP-R1.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": r"C:\111\herness-ui-rs", "local_commit": "bb7d12a", "base_commit": "dece048",
                "files": ["src/goal_map.rs (new)", "src/app.rs", "src/lib.rs", "docs/GOALMAP-R1.md (new)"],
                "push_status": "BLOCKED 403: remote archived/read-only; local commit only; remote CI not run",
                "patch_ref": "lab/tasks/T-339-evidence/ui.patch", "patch_sha256": sha(EV / "ui.patch"),
                "worktree_note": "pre-existing unstaged runtime files untouched/not staged"},
    "contract": {"schema": "herness.goalmap.r1", "file": "data/goalmap.json",
                 "contract_ref": "lab/tasks/T-339-evidence/GOALMAP-R1.md", "contract_sha256": sha(EV / "GOALMAP-R1.md"),
                 "seed_ref": "lab/tasks/T-339-evidence/seed-goalmap-r5.json", "seed_sha256": sha(EV / "seed-goalmap-r5.json"),
                 "fixture_ref": "lab/tasks/T-339-evidence/fixture-goalmap-13rev.json", "fixture_sha256": sha(EV / "fixture-goalmap-13rev.json"),
                 "data_path_default": r"C:\Users\Admin\AppData\Local\herness-ui\data\goalmap.json",
                 "data_path_override": r"%HERNESS_UI_HOME%\data\goalmap.json",
                 "active_data_modified": False},
    "implemented": {
        "sidebar_entry": "«Карта целей» next to «Мои задачи» in Tasks sidebar; old tabs/chat/board/goal session unchanged; 1280/1477 temp sidebar screenshots",
        "pinned_root": "root statement, done_when, status, version/author/time, N of M direct subgoals done",
        "tree": "compact collapsible rows; status dot; done/total for parents; task count for leaves; version/agent mark; click selects, caret toggles; top-most interact after labels + egui regression test",
        "inspector": "statement, done_when, next step, status, version/author/date, task_refs (subject from board if found), evidence_refs, revision history with author/time/why and field-level old→new diff; scrollable; history screenshot via dev env",
        "owner_edit": "«✎ Изменить» form: statement, done_when, next_step, status ComboBox, why required, collapsed task/evidence refs; save creates new revision author owner at now UTC with why; old revisions preserved",
        "add_child": "«+ Подцель» creates new goal revision 1 parent_id selected; new g-id; second root rejected",
        "revision_guard": "expected_revision checked against fresh disk read; Conflict leaves foreign revision intact; file stamp double-check before atomic tmp→goalmap.json replace; FileChanged abort; save error visible in form",
        "external_agent_reload": "same goalmap.json append revision author agent; GoalMapStore sync_from_disk compares file stamp modified+len; Reloaded notice (+N revisions, last author); no silent form overwrite; stale save conflicts",
        "empty_state": "honest «Карта целей пока пуста» + «Создать главную цель»; no demo data in production; temp empty screenshot",
        "persistence": "GoalMapStore::load(data_dir.join(goal_map::FILE_NAME)) in HerenessApp; no active data file written",
    },
    "revisions_invariants": ["one root per project; one parent per non-root; parent exists; no self-parent/cycle; all reachable from root", "per-goal revisions 1..N without gaps/duplicates; append-only; current=highest", "statement/done_when/at/why non-empty; refs no empty strings; unknown fields rejected", "status done requires >=1 evidence_refs", "status: draft|active|waiting|blocked|done|paused; author: owner|agent; task_refs/evidence_refs arrays"],
    "tests": {
        "cargo_test_release": "154 lib passed + 8 bin passed, 0 failed",
        "goal_map_tests": "9 passed: append-only root/edit/add-child; stale expected Conflict; done evidence; root/cycle/gap validation; external agent reload; stale save preserves agent; add-child after external preserves; corrupt fail-closed; diff",
        "ui_tests": "2 passed in app::t339_goal_map_tests: visible collapsed rows; row click Select and caret Toggle on top of labels; T-331/T-332 regressions still pass",
        "seed_validation": "JSON parse OK; 1 root revision, docs/GOAL.md R5 statement",
        "screenshots": "6 PNG: main/history/edit/empty 1477x1014 + sidebar 1280x900/1477x900; temp home/root synthetic fixture; not live CUA proof",
    },
    "screenshots": {n: {"ref": "lab/tasks/T-339-evidence/" + n, "sha256": sha(EV / n), "bytes": (EV / n).stat().st_size} for n in shots},
    "not_claimed": ["no active GUI/runtime/deploy touched", "no live CUA click/save verified by me — lead deploys and verifies", "no real goal seeded into active data", "no reparent/delete/acceptance/Decision/structured evidence/while-away/portfolio", "no new powers/network/LLM/keys; QF hold/T-318 unchanged", "push/remote CI not run (archived 403)"],
    "limitations": "T-339 PASS for local herness-ui-rs Goal Map R1 implementation, local commit bb7d12a on dece048: new src/goal_map.rs persistent append-only revision log data/goalmap.json schema herness.goalmap.r1 + src/app.rs modal + docs/GOALMAP-R1.md. Sidebar «Карта целей» next to «Мои задачи»; pinned root statement/done_when/status/version/progress; compact collapsible tree status dots/done-of-total (2/3 etc) and caret; click → inspector with statement/done_when/next_step/status/tasks/evidence refs/history author/time/why + diff; owner edit (statement/done_when/next_step/status/why + collapsed refs) appends new revision author owner, old history preserved; add child creates new revision 1; revision guard expected_revision checked against fresh disk read, conflict/file-changed/atomic tmp replace; external agent edits same JSON (author agent, why) reloaded by modified+len file stamp with notice, no form overwrite; corrupt file fail-closed; honest empty state creates root; per-project maps. Tests: cargo test --release 154 lib + 8 bin passed; 9 goal_map tests + 2 UI tests; screenshots 1477x1014 main/history/edit/empty and sidebars 1280/1477 temp synthetic; seed candidate docs/GOAL.md R5 in evidence; path %LOCALAPPDATA%\\herness-ui\\data\\goalmap.json (or %HERNESS_UI_HOME%\\data\\goalmap.json); active data not modified. No active deploy/CUA (lead); no new powers; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged. R1 limitations: no delete/reparent/drag, acceptance/Decision, automatic goal done, structured evidence, auto task-goal linking, while-away, portfolio; external reload detector mtime+length (atomic replace recommended).",
}
(REP / "T-339-GOALMAP-R1.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-339 — Goal Map R1 (herness-ui-rs)

Главный отчёт: [T-339-GOALMAP-R1.md](../../reports/T-339-GOALMAP-R1.md) · [JSON](../../reports/T-339-GOALMAP-R1.json).

**Код:** local commit `bb7d12a` в `herness-ui-rs` (src/goal_map.rs, src/app.rs, src/lib.rs, docs/GOALMAP-R1.md). Реальная карта целей: кнопка «Карта целей», закреплённая главная цель, сворачиваемое дерево со статусами/2 из 3, инспектор с формулировкой/done_when/next_step/задачами/evidence/историей и diff, owner edit и add child создают новую ревизию, revision guard, external agent JSON reload по mtime, честный empty state.

**Файл данных:** `%LOCALAPPDATA%\\herness-ui\\data\\goalmap.json` (override `%HERNESS_UI_HOME%\\data\\goalmap.json`), schema `herness.goalmap.r1`. Активный каталог не менялся.

**Seed настоящей цели:** [seed-goalmap-r5.json](seed-goalmap-r5.json) — кандидат из docs/GOAL.md R5 (statement владельца; done_when/next_step — краткая производная, можно уточнить). Если карта уже есть — не перезаписывать файл, добавлять ревизию по контракту [GOALMAP-R1.md](GOALMAP-R1.md).

**Скриншоты 1477×1014:** [main](t339-goalmap-main-1477x1014.png) · [history](t339-goalmap-history-1477x1014.png) · [edit](t339-goalmap-edit-1477x1014.png) · [empty](t339-goalmap-empty-1477x1014.png). Sidebar: [1280](t339-sidebar-1280.png) · [1477](t339-sidebar-1477.png). Temp synthetic fixture [fixture-goalmap-13rev.json](fixture-goalmap-13rev.json); не live CUA proof.

**Тесты:** `cargo test --release` → 154 lib + 8 bin passed; 9 goal_map + 2 UI t339; T-331/T-332 kept. **Deploy/CUA:** не выполнялись; lead деплоит `bb7d12a`/`ui.patch` под active-guard. Push herness-ui 403 archived/read-only. QF-hold T-317/T-318 blocked.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-339 local Goal Map R1 implementation in herness-ui-rs commit bb7d12a: persistent goalmap.json herness.goalmap.r1, append-only revisions, pinned root/tree/inspector/history/diff, owner edit + add child with revision guard, external agent JSON reload, empty state, contract docs, tests. No active GUI/runtime/deploy/data modification; no new powers/network/LLM/keys; QF-hold T-317 and T-318 blocked unchanged; lead deploys/CUA.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-339-GOALMAP-R1.json"), **{n: sha(EV / n) for n in shots}}, ensure_ascii=False))
