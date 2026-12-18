# T-345 — D-138 Goal Map R3 «Очередь» + задачи на дереве/карте: live deploy/CUA (18.12.2026 ~23:25)

**PASS deploy/live view.** UI `c0f66c670512a46a375a0185af9eaa28dba929f9` (parent `c0ba4c7`); main report `3a1d71be`; UI tests 173 lib + 16 bin PASS; deployed exe sha `AC88ADDC4266E3EF3DB6C6DD756D8CD756C8931A4A4197764FA2F25814834BE2`.

## Deploy / seed

- Active-guard: old PID 27424 (T-344) stopped; backup `herness-ui-before-T345-20261218-2325.exe`; new PID **25256**, started with `HERNESS_UI_GOALMAP=1`, `HERNESS_UI_GOALMAP_VIEW=queue`.
- Production `C:\Users\Admin\AppData\Local\herness-ui\data\taskqueue.json` seeded (`herness.taskqueue.r1`, revision 1, updated_by agent) with real tasks: `tq-20261218-345` running (T-345), queued #1 `tq-...346` (lifecycle reliability), #2 `tq-...347` (independent acceptance), 5 done (T-339..T-344); all goal_ids exist. T-346/T-347 created on board as open for the queue.
- No `sample`/cat/demo data in production queue.

## Live CUA 1477×1014 (screens copied to `lab/tasks/T-345-evidence/`)

- `t345-live-queue-1477.png`: tabs `Дерево | Карта связей | Очередь`; header «Общая очередь задач · 2 в очереди», summary «В работе 1 · Ждут вас 0 · В очереди 2 · Готово 5»; running card with animated dot + `worker: agent-1`, linked goal line; numbered queue rows #1 «Надёжность жизненного цикла задач…», #2 «Независимая приёмка…» with ≡ and ↑/↓; «Готово: 5» collapsed; right inspector is root goal.
- Click first queued row near arrow (`t345-live-after-arrow.png`): right inspector switched to goal `g-trust` (shared inspector), numbering and revision 1 unchanged. **The click did not reorder**; likely hit row/label and opened goal — so live pointer reorder is **not confirmed** by this attempt. No write occurred (revision still 1).
- Room-ui `reorder-proof.json`: scripted before [tq-3,tq-4,tq-5,tq-6] → after [tq-6,tq-3,tq-4,tq-5], revision 8 updated_by owner, revision ++, tmp absent; 17 screens incl. queue populated/empty, narrow, running, done expanded, before/after. Unit tests 6 taskqueue cover numbering/reorder validation; actual drag gesture/↑↓ button hit in live UI remains unverified.

## Scope / limitations

- UI only: no worker launch/LLM; taskqueue is visualization/edit contract. Running spinner visible (static screenshot cannot prove animation; code/test and `HERNESS_UI_LAYER` etc provided).
- Other T-343 findings untouched; auto-scroll at drag edge not implemented.
- Lead live: tab/summary/running card/numbered queue/shared inspector/seed reload. No live drag/↑↓ success claim. No active data elsewhere touched.
- `ui_impact=yes`; ui_evidence recorded at close. QF-hold unchanged. Next task queue states T-346/T-347 are open; not yet dispatched.
