# T-343 — D-77 daily UI visual audit capture (18.12.2026)

**Status: CAPTURED_WITH_FINDINGS — audit/capture only; no product code changed; no /ask; no active GUI/root/data/keys.**

Fresh temp-home set after T-340 GTD Inbox and T-342 Goal Map R2: **54 screenshots** (18 states × 1280×720, 1536×864, narrow 900×700) + 2 dense-result detail proxies. Main deliverable with state→file map, coverage and findings: [UI-VISUAL-20261218T1700Z/README.md](../../reports/UI-VISUAL-20261218T1700Z/README.md). Index: [index.json](../../reports/UI-VISUAL-20261218T1700Z/index.json).

**Captured with:** UI HEAD `925d08bb3105c97d116ffa057c76ee89a9da0243` (local T-342 commit `925d08b`), debug exe `C:\111\herness-ui-rs\target\debug\herness-ui.exe` sha256 `316068fca0957f1faf037d2bdfa264a0fdbe73ac5d8ce93d2ec6d8c639fb81c8`; fixture built from T-299-derived temp home/root with current goalmap 7 goals/10 revisions and gtd 7 items/6 decisions, dummy `HERNESS_ENV_DIR`, warm port 8799, reduce-motion, no active data. Raw physical frames 1600×900 / 1920×1080 / 1125×875 were resized to requested logical sizes.

**Findings to triage (details + files in README):**
- **VF-343-1 (P3 cosmetic, confirmed):** narrow 900×700 Goal Map «Карта связей» — hint line crowded/clipped by `Вписать` toolbar; files goalmap-map-selected-narrow-900x700.png, goalmap-map-collapsed-narrow-900x700.png. Candidate separate `ui_impact=yes` fix.
- **VF-343-2 (P3 observation):** Goal Map tree bottom row clipped at scroll boundary at 1280×720 and 900×700; no visible scroll cue.
- **VF-343-3 (P3, confirmed):** board state at 1280×720/narrow is below the sidebar fold (byte-identical to feed); at 1536 only «В работе: 1» visible; known VF-299-4 persists.
- **VF-343-4 (P3 observation):** plus-menu last row visually clipped at all sizes although panel is viewport-clamped; no scrollbar visible.
- **VF-343-5 (P3 subjective):** active Goal Map tab weak contrast.
- **VF-343-6 (P3 observation):** several scroll containers clip a row without visible scroll cue (Inbox list, tree, multi-line composer).

**Not captured:** chat-row «Детали» **expanded** — screenshot mode cannot click and CUA app approval was unavailable to delegated room-ui (`APP_APPROVAL_UNAVAILABLE`). `feed-*` shows Детали collapsed; `dense-result-expanded-1280x720.png` is only a dense-modal «Подробности» proxy. Archived rows themselves while expanded also not visible (header count/button state captured). Pending/live are explicit demo-hook states, not live LLM runs.

**Artifacts:** lab/reports/UI-VISUAL-20261218T1700Z/ (README, screens/, index.json); lab/tasks/T-343-evidence/ (prepare_fixture.py, capture_t343.py, capture_dense_details.py, logs, README.md this file, hashes.txt). No active GUI/root, no `/ask`, no new powers/network/LLM.
