#!/usr/bin/env python3
"""T-343: write UI-VISUAL capture README + T-343 evidence report from index."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-343-evidence"
OUT = ROOT / "lab" / "reports" / "UI-VISUAL-20261218T1700Z"

idx = json.loads((OUT / "index.json").read_text(encoding="utf-8"))
by_state: dict[str, dict[str, dict]] = {}
for rec in idx["scenarios"]:
    by_state.setdefault(rec["state"], {})[rec["name"].rsplit("-", 1)[-1]] = rec

state_labels = {
    "feed": "chat feed; row «Детали» collapsed; archive button collapsed",
    "composer-single": "single-line composer draft",
    "composer-multiline": "multi-line composer draft with internal scroll",
    "pending": "pending assistant state (demo env)",
    "live": "live/demo streaming state (demo env)",
    "error-retry": "error banner + retry + collapsed «Подробности»",
    "archive-collapsed": "archive button collapsed (header: 4 старых записей)",
    "archive-expanded": "archive expanded (header: 5 старых записей; «Скрыть архив»)",
    "board": "board/tasks sidebar (env completed)",
    "settings": "settings right panel",
    "spend": "Расход/usage right panel",
    "plus-menu": "plus-menu open",
    "sessions": "sessions/history sidebar",
    "goalmap-tree-selected": "Goal Map R2 tree, g-1-3 selected; breadcrumb + inspector",
    "goalmap-tree-collapsed": "Goal Map R2 tree, g-1-3 selected; g-2 collapsed",
    "goalmap-map-selected": "Goal Map R2 «Карта связей», g-1-3 selected path",
    "goalmap-map-collapsed": "Goal Map R2 «Карта связей», g-1-3 selected; g-2 collapsed",
    "inbox-selected": "GTD «Входящие», selected in-20261218-1540 with two decisions",
}

lines = []
lines.append("# UI-VISUAL-20261218T1700Z — T-343 D-77 daily visual audit capture")
lines.append("")
lines.append("**Status: CAPTURED_WITH_FINDINGS (audit/capture only; no product code changed).** Fresh temp-home screenshot set after T-340 GTD Inbox and T-342 Goal Map R2. 54 screenshots = 18 states × 3 sizes (1280×720, 1536×864, narrow 900×700) + 2 dense-result detail proxy screenshots at 1280×720. Lead will read images and write the UI-VISUAL report.")
lines.append("")
lines.append(f"**Captured:** {idx['captured_at_utc']} · **UI HEAD:** `{idx['ui_head']}` (`925d08b`, T-342) · **exe:** `{idx['exe']}` · **sha256:** `{idx['exe_sha256']}`")
lines.append("")
lines.append("**Fixture:** synthetic temp home/root/`HERNESS_ENV_DIR` built by lab/tasks/T-343-evidence/prepare_fixture.py (derived from T-299 fixture, dates 18.12) + current goalmap 7 goals/10 revisions + gtd 7 items/6 decisions. No `/ask`, no active GUI/root/data/keys; `HERNESS_WARM_PORT=8799`; `HERNESS_UI_NO_AUTOMIN=1`; `HERNESS_UI_REDUCE_MOTION=1`. `--screenshot` mode; raw physical frames 1600×900 / 1920×1080 / 1125×875 were resized (LANCZOS) to the requested logical sizes. Full hashes/env are in [index.json](index.json); raw frames in lab/tasks/T-343-evidence/raw/.")
lines.append("")
lines.append("## State → file mapping")
lines.append("")
lines.append("| state | 1280×720 | 1536×864 | narrow 900×700 | what it shows |")
lines.append("|---|---|---|---|---|")
for state in idx["states"]:
    files = by_state[state]
    def link(size: str) -> str:
        rec = files.get(size)
        return f"[{rec['file'].split('/')[-1]}]({rec['file']})" if rec else "—"
    lines.append(f"| `{state}` | {link('1280x720')} | {link('1536x864')} | {link('narrow-900x700')} | {state_labels.get(state, '')} |")
lines.append("")
lines.append("**Additional dense-result proxy (1280×720 only):** [dense-result-collapsed-1280x720.png](screens/dense-result-collapsed-1280x720.png) · [dense-result-expanded-1280x720.png](screens/dense-result-expanded-1280x720.png) — dense «Мои задачи» result with «Подробности» collapsed/expanded (`HERNESS_UI_DENSE_TASKS=1 HERNESS_UI_DENSE_TASK=T-343`, expanded also `HERNESS_UI_DENSE_EXPAND=1`). This is a proxy, not the chat-row «Детали».")
lines.append("")
lines.append("## Coverage / not captured")
lines.append("")
lines.append("- **Captured:** chat feed, composer single + multi-line, pending, live/demo, error/retry, archive collapsed/expanded, board, settings, Расход, plus-menu, sessions/history, Goal Map tree selected/collapsed, Goal Map «Карта связей» selected/collapsed, Inbox selected — at all three sizes. Chat-row «Детали» collapsed is visible in every `feed-*` screenshot.")
lines.append("- **Not captured — chat-row «Детали» expanded:** screenshot mode cannot click and CUA app approval is unavailable to the delegated `room-ui` session (`APP_APPROVAL_UNAVAILABLE`). The dense-result expanded proxy above is close in spirit but uses the dense modal’s «Подробности», not the feed row’s «Детали». Needs a focused temp-window click / live CUA follow-up.")
lines.append("- **Not captured:** archived rows themselves while archive expanded (header count changes 4→5 and the button becomes «Скрыть архив»; view remains at recent rows). This is the same observation as the older UI-VISUAL archive note.")
lines.append("- **Pending/live** use the app’s explicit demo env hooks (`HERNESS_UI_DEMO_PENDING=1`, `HERNESS_UI_DEMO_LIVE=1`); these are deterministic demo states, not live LLM runs.")
lines.append("")
lines.append("## Visible findings / suspicions (not fixed — audit only)")
lines.append("")
lines.append("1. **VF-343-1 · narrow Goal Map «Карта связей» — hint line crowded/clipped by toolbar (P3 cosmetic, confirmed in temp capture).** At 900×700, the hint `root → дети слева направо · колесо — масштаб · фон — панорама` ends behind/right next to the `Вписать` toolbar; text appears cut (`панорам…`). Files: [goalmap-map-selected-narrow-900x700.png](screens/goalmap-map-selected-narrow-900x700.png), [goalmap-map-collapsed-narrow-900x700.png](screens/goalmap-map-collapsed-narrow-900x700.png). Likely a small follow-up `ui_impact=yes` task (e.g. stack toolbar below hint or shorten hint on narrow).")
lines.append("2. **VF-343-2 · Goal Map tree bottom row clipped at scroll boundary (P3 observation).** At 1280×720 and narrow 900×700 the last visible tree row is cut at the lower edge of the tree scroll area; no scrollbar/scroll cue is visible in the screenshot. Scrollability itself was not live-tested. Files: [goalmap-tree-selected-1280x720.png](screens/goalmap-tree-selected-1280x720.png), [goalmap-tree-selected-narrow-900x700.png](screens/goalmap-tree-selected-narrow-900x700.png), [goalmap-tree-collapsed-narrow-900x700.png](screens/goalmap-tree-collapsed-narrow-900x700.png).")
lines.append("3. **VF-343-3 · Board board groups below the sidebar fold at 1280×720 and narrow (P3, confirmed).** `board-1280x720.png` and `board-narrow-900x700.png` are byte-identical to the corresponding `feed-*` capture; the task groups start below the scroll viewport. At 1536×864 only «В работе: 1» is visible; «Ожидают/Выполнено» remain below. This reproduces the old VF-299-4 observation. Files: [board-1280x720.png](screens/board-1280x720.png), [board-narrow-900x700.png](screens/board-narrow-900x700.png), [board-1536x864.png](screens/board-1536x864.png).")
lines.append("4. **VF-343-4 · Plus-menu bottom row visually clipped at all sizes (P3 observation; panel is viewport-clamped but last row cut).** At 1280×720, 1536×864 and 900×700 the menu panel ends inside the viewport, but its last row is cut at the bottom and no scrollbar is visible. Scrollability was not live-tested here; T-300 had closed the earlier viewport overflow. Files: [plus-menu-1280x720.png](screens/plus-menu-1280x720.png), [plus-menu-1536x864.png](screens/plus-menu-1536x864.png), [plus-menu-narrow-900x700.png](screens/plus-menu-narrow-900x700.png).")
lines.append("5. **VF-343-5 · Active Goal Map tab is subtle (P3 subjective; lead asked).** `Дерево` and `Карта связей` differ mainly by text color/weight and a slightly lighter fill; the inactive/active contrast is weak at a glance, especially narrow. Files: [goalmap-tree-selected-1280x720.png](screens/goalmap-tree-selected-1280x720.png), [goalmap-map-selected-narrow-900x700.png](screens/goalmap-map-selected-narrow-900x700.png).")
lines.append("6. **VF-343-6 · Scroll containers clip a row without visible scroll cue (P3 observation).** The Inbox list bottom row is cut at 1280×720 and narrow, the Goal Map tree bottom row is cut, and the multi-line composer shows ~3 lines with the 3rd clipped and an internal scrollbar; all are likely scrollable. Files: [inbox-selected-1280x720.png](screens/inbox-selected-1280x720.png), [inbox-selected-narrow-900x700.png](screens/inbox-selected-narrow-900x700.png), [composer-multiline-1280x720.png](screens/composer-multiline-1280x720.png).")
lines.append("")
lines.append("**No new functional regression found in captured states:** feed/composer/pending/live/error-retry/archive/settings/Расход/sessions render; Goal Map R2 tree rails/breadcrumb and graph selected path/collapse render; Inbox selected detail renders. Observations above are visual/layout; separate owner-approved tasks needed for fixes.")
lines.append("")
lines.append("## Artifacts")
lines.append("")
lines.append("- `screens/` — 54 state screenshots + 2 dense proxies; `index.json` — env/hash/dimensions; this README.")
lines.append("- lab/tasks/T-343-evidence/ — `prepare_fixture.py`/manifest, `capture_t343.py`, capture logs, `REPORT.md`, hashes.")

readme = "\n".join(lines) + "\n"
(OUT / "README.md").write_text(readme, encoding="utf-8")

report = f"""# T-343 — D-77 daily UI visual audit capture (18.12.2026)

**Status: CAPTURED_WITH_FINDINGS — audit/capture only; no product code changed; no /ask; no active GUI/root/data/keys.**

Fresh temp-home set after T-340 GTD Inbox and T-342 Goal Map R2: **54 screenshots** (18 states × 1280×720, 1536×864, narrow 900×700) + 2 dense-result detail proxies. Main deliverable with state→file map, coverage and findings: [UI-VISUAL-20261218T1700Z/README.md](../../reports/UI-VISUAL-20261218T1700Z/README.md). Index: [index.json](../../reports/UI-VISUAL-20261218T1700Z/index.json).

**Captured with:** UI HEAD `{idx['ui_head']}` (local T-342 commit `925d08b`), debug exe `{idx['exe']}` sha256 `{idx['exe_sha256']}`; fixture built from T-299-derived temp home/root with current goalmap 7 goals/10 revisions and gtd 7 items/6 decisions, dummy `HERNESS_ENV_DIR`, warm port 8799, reduce-motion, no active data. Raw physical frames 1600×900 / 1920×1080 / 1125×875 were resized to requested logical sizes.

**Findings to triage (details + files in README):**
- **VF-343-1 (P3 cosmetic, confirmed):** narrow 900×700 Goal Map «Карта связей» — hint line crowded/clipped by `Вписать` toolbar; files goalmap-map-selected-narrow-900x700.png, goalmap-map-collapsed-narrow-900x700.png. Candidate separate `ui_impact=yes` fix.
- **VF-343-2 (P3 observation):** Goal Map tree bottom row clipped at scroll boundary at 1280×720 and 900×700; no visible scroll cue.
- **VF-343-3 (P3, confirmed):** board state at 1280×720/narrow is below the sidebar fold (byte-identical to feed); at 1536 only «В работе: 1» visible; known VF-299-4 persists.
- **VF-343-4 (P3 observation):** plus-menu last row visually clipped at all sizes although panel is viewport-clamped; no scrollbar visible.
- **VF-343-5 (P3 subjective):** active Goal Map tab weak contrast.
- **VF-343-6 (P3 observation):** several scroll containers clip a row without visible scroll cue (Inbox list, tree, multi-line composer).

**Not captured:** chat-row «Детали» **expanded** — screenshot mode cannot click and CUA app approval was unavailable to delegated room-ui (`APP_APPROVAL_UNAVAILABLE`). `feed-*` shows Детали collapsed; `dense-result-expanded-1280x720.png` is only a dense-modal «Подробности» proxy. Archived rows themselves while expanded also not visible (header count/button state captured). Pending/live are explicit demo-hook states, not live LLM runs.

**Artifacts:** lab/reports/UI-VISUAL-20261218T1700Z/ (README, screens/, index.json); lab/tasks/T-343-evidence/ (prepare_fixture.py, capture_t343.py, capture_dense_details.py, logs, README.md this file, hashes.txt). No active GUI/root, no `/ask`, no new powers/network/LLM.
"""
(EV / "REPORT.md").write_text(report, encoding="utf-8")
print("wrote", OUT / "README.md", len(readme), "and", EV / "REPORT.md", len(report))
