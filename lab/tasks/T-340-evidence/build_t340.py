#!/usr/bin/env python3
"""T-340 GTD Inbox R1 implementation evidence/report builder."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-340-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-340-GTD-INBOX-R1.md"
shots = ["t340-gtd-main-1477x1014.png", "t340-gtd-history-1477x1014.png",
         "t340-gtd-new-1477x1014.png", "t340-gtd-empty-1477x1014.png",
         "t340-gtd-reloaded-1477x1014.png", "t340-sidebar-1280.png",
         "t340-sidebar-1477.png"]
report = {
    "id": "T-340-GTD-INBOX-R1", "task": "T-340",
    "status": "PASS for local herness-ui-rs GTD Inbox R1 implementation; no active GUI/runtime/data/deploy touched; lead deploys/seeds/verifies CUA",
    "verdict": "PASS", "at": now,
    "authority": "D-135 GTD attention pipeline R0; T-340; owner wants owner capture + main-agent triage model/UI; R1 capture+triage only; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-340-GTD-INBOX-R1.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": r"C:\111\herness-ui-rs", "local_commit": "ca2d246", "base_commit": "bb7d12a",
                "files": ["src/gtd.rs (new)", "src/app.rs", "src/lib.rs", "docs/GTD-R1.md (new)"],
                "push_status": "BLOCKED 403: remote archived/read-only; local commit only; remote CI not run",
                "patch_ref": "lab/tasks/T-340-evidence/ui.patch", "patch_sha256": sha(EV / "ui.patch"),
                "worktree_note": "pre-existing unstaged runtime files untouched/not staged"},
    "contract": {"schema": "herness.gtd.r1", "file": "data/gtd.json", "separate_from": "data/goalmap.json",
                 "contract_ref": "lab/tasks/T-340-evidence/GTD-R1.md", "contract_sha256": sha(EV / "GTD-R1.md"),
                 "seed_empty_ref": "lab/tasks/T-340-evidence/seed-gtd-r1-empty.json", "seed_empty_sha256": sha(EV / "seed-gtd-r1-empty.json"),
                 "fixture_ref": "lab/tasks/T-340-evidence/fixture-gtd-7items-6decisions.json", "fixture_sha256": sha(EV / "fixture-gtd-7items-6decisions.json"),
                 "data_path_default": r"C:\Users\Admin\AppData\Local\herness-ui\data\gtd.json",
                 "data_path_override": r"%HERNESS_UI_HOME%\data\gtd.json",
                 "active_data_modified": False, "active_gtd_file_present": False},
    "implemented": {
        "sidebar_entry": "«Входящие · N» button alongside «Мои задачи»/«Карта целей» in wrapped row; N = open/waiting items (new or needs_context); hidden at 0; 1280/1477 sidebar screenshots",
        "owner_capture": "modal single-line quick-capture; Enter or «Во Входящие» appends immutable item {id,text,author=owner,at UTC,status=new}; trim + empty rejection; draft app state not cleared by external reload/notice/error/close; clears only after successful capture",
        "inbox_list": "newest first by at desc (tie append order), compact rows show text, author, timestamp, derived state and latest outcome; top-most click after labels opens detail; egui click regression test",
        "detail": "raw text, author/time, status new, derived state, id, decisions newest-first with outcome, why, author/at, optional goal_refs/task_refs; current decision highlighted, previous retained; honest «Ещё не разобрано» block when no decision",
        "states": "derived: none→new; task/subgoal/reference→triaged; someday/ignored→deferred; needs_context→needs_context; item.status remains new; badge = new + needs_context; all states shown in fixture",
        "external_agent_contract": "same data/gtd.json; append decision {item_id,outcome,why nonempty,goal_refs[],task_refs[],author=agent,at}; no item/decision edit/delete; latest decision for item = last in array; earlier remain history; actual temp reload test appends task decision while modal open",
        "reload_and_draft": "GtdStore sync compares modified+len every UI frame; reloads/validates; notice shows +items/+decisions/last author; no replacement of gtd_capture; screenshot t340-gtd-reloaded shows notice, updated state/counts, preserved unsaved draft",
        "validation": "strict schema + deny_unknown_fields on root/item/decision; item id unique/nonempty, text/at nonempty; item status only new; author enum; decisions item exists, author only agent, why/at nonempty, refs nonempty strings; unknown outcome/enum rejected; corrupt file fail-closed and capture refuses without overwriting",
        "empty_state": "absent file/empty items → honest «Входящих пока нет»; no demo items inserted; seed empty template provided",
        "persistence": "GtdStore data_dir.join(gtd::FILE_NAME) separate from GoalMapStore; capture fresh-reads disk, append one item, validates, atomic tmp→gtd.json, double stamp check/FileChanged; no active data write",
    },
    "tests": {
        "cargo_test_release": "163 lib passed + 10 bin passed, 0 failed",
        "gtd_tests": "9 passed: immutable capture/append/persist; external decision reload by stamp; latest decision by append order/history intact; outcome→state/open_count; validation schema/dups/empty/unknown item/owner decision/refs; unknown fields/enum reject; corrupt fail-closed/capture no overwrite; file removal honest empty",
        "ui_tests": "2 passed in app::t340_gtd_tests: newest-first ordering; row click opens detail on top of labels; T-339/T-332/T-331 regressions kept",
        "temp_reload_test": "GtdStore + real temp UI app: external Python appended +1 agent decision while modal open; screenshot shows notice, state/count changes, unsaved draft retained; temp home/root only, not active/live CUA",
        "screenshots": "7 PNG: main/history/new/empty/reloaded 1477x1014 + sidebar 1280x900/1477x900; temp synthetic fixture",
    },
    "screenshots": {n: {"ref": "lab/tasks/T-340-evidence/" + n, "sha256": sha(EV / n), "bytes": (EV / n).stat().st_size} for n in shots},
    "not_claimed": ["no active GUI/runtime/data/deploy touched", "no live CUA clicks/Enter/capture/active external agent verified by me — lead deploys ca2d246 and verifies CUA", "no real inbox items seeded into active data", "no workers/auto-pool/acceptance/task execution/task creation/owner triage UI/chat auto-capture/delete/edit/cross-store validation", "no new powers/network/LLM/keys; QF hold T-317/T-318 unchanged", "push/remote CI not run (archived 403)"],
    "limitations": "T-340 PASS for local herness-ui-rs GTD «Входящие» R1 implementation, local commit ca2d246 on bb7d12a: new src/gtd.rs persistent append-only revisionless inbox data/gtd.json schema herness.gtd.r1 separate from goalmap; src/app.rs sidebar «Входящие · N» (N = new+needs_context) with wrapped button row; additive modal: owner quick capture Enter/button appends immutable item author owner status new; newest-first compact rows with text/author/time/derived state/latest outcome; click opens detail with raw text and all main-agent decisions newest-first incl outcome/why/author/at/optional goal_refs/task_refs, honest no-decision block; derived states new/triaged/deferred/needs_context; external agent appends decision author=agent why outcome enum; reload by modified+len with notice and unsaved capture draft preserved (actual temp reload test + screenshot); validation unknown fields strict, corrupt fail-closed; honest empty state; seed empty template and path. Tests: cargo test --release 163 lib + 10 bin passed, 0 failed; 9 gtd tests + 2 UI t340 tests; 7 temp screenshots incl reload. Active data not modified (gtd.json absent); no active deploy/CUA (lead); no workers/auto-pool/acceptance/task execution/task creation/owner triage UI/chat auto-capture/delete/edit/cross-store checks; no new powers/network/LLM/keys; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged. Push herness-ui 403 archived/read-only; local commit only; remote CI not run.",
}
(REP / "T-340-GTD-INBOX-R1.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-340 — GTD «Входящие» R1 (herness-ui-rs)

Главный отчёт: [T-340-GTD-INBOX-R1.md](../../reports/T-340-GTD-INBOX-R1.md) · [JSON](../../reports/T-340-GTD-INBOX-R1.json).

**Код:** local commit `ca2d246` в `herness-ui-rs` поверх `bb7d12a` (src/gtd.rs new, src/app.rs, src/lib.rs, docs/GTD-R1.md new). Реальный persistent data/gtd.json schema `herness.gtd.r1` (отдельно от goalmap): sidebar «Входящие · N», owner quick capture (Enter/кнопка) → immutable item, лента newest-first, детали с решениями главного агента, derived states, reload по mtime с notice без потери черновика, strict validation, honest empty state. R1 capture+triage только: без worker/auto-pool/исполнения/приёмки.

**Файл данных:** `%LOCALAPPDATA%\\herness-ui\\data\\gtd.json` (override `%HERNESS_UI_HOME%\\data\\gtd.json`). Активный каталог не менялся; активный gtd.json отсутствует.

**Seed реальных входящих:** пустой валидный шаблон [seed-gtd-r1-empty.json](seed-gtd-r1-empty.json); items: `{id,text,author:"owner",at,status:"new"}`; decisions: `[]` или решения агента по контракту [GTD-R1.md](GTD-R1.md). Если файл уже есть — не перезаписывать. Synthetic fixture [fixture-gtd-7items-6decisions.json](fixture-gtd-7items-6decisions.json) — только temp demo для скриншотов, не production seed.

**Скриншоты 1477×1014:** [main](t340-gtd-main-1477x1014.png) · [new](t340-gtd-new-1477x1014.png) · [history](t340-gtd-history-1477x1014.png) · [empty](t340-gtd-empty-1477x1014.png) · [reloaded (notice + preserved draft)](t340-gtd-reloaded-1477x1014.png). Sidebar: [1280](t340-sidebar-1280.png) · [1477](t340-sidebar-1477.png).

**Тесты:** `cargo test --release` → 163 lib + 10 bin passed, 0 failed (9 gtd + 2 UI t340; T-339/T-332/T-331 kept). Temp reload test — реальный дополнительный append решения во время открытой модалки (см. [reload-test.py](reload-test.py)); temp home/root, не live CUA. **Deploy/seed/CUA:** не выполнялись; lead деплоит `ca2d246`/`ui.patch` под active-guard. Push herness-ui 403 archived/read-only. QF-hold T-317/T-318 blocked.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-340 local GTD Inbox R1 implementation in herness-ui-rs commit ca2d246 on bb7d12a: persistent data/gtd.json herness.gtd.r1 separate goalmap, immutable items/decisions append-only, owner quick capture, derived states, sidebar badge, modal list/detail, external agent decision append + reload by mtime with notice/preserved draft, strict validation, empty state, contract docs, tests. No active GUI/runtime/data/deploy changes; no workers/auto-pool/acceptance/task execution; no new powers/network/LLM/keys; QF-hold T-317/T-318 blocked unchanged; lead deploys/seeds/CUA.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-340-GTD-INBOX-R1.json"), **{n: sha(EV / n) for n in shots}}, ensure_ascii=False))
