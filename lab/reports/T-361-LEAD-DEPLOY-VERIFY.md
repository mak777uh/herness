# T-361 — lead deploy screenshot addendum (19.12.2026)

- Current deployed UI `c8e2a7f` (built from master) includes T-361 UI commit `1112531` (ancestor check: yes).
- Ran deployed exe with synthetic temp-home `C:\111\herness-lab\temp-ui-t361\template`, env `HERNESS_UI_ASSIGN_GOAL=g-1-3`, `HERNESS_UI_ASSIGN_AGENT=slot-1`, `HERNESS_UI_GOALMAP_VIEW=tree`, `HERNESS_UI_GOALMAP_SELECT=g-1-3`, `--screenshot` (no production data).
- Screenshot observed: «НАЗНАЧИТЬ АГЕНТА», scope «Цель … и всё её поддерево (включая выбранную цель)», «Свободных задач: 1», slots 1/2, «Один агент на область. Повторное назначение того же слота … дубликат; другой слот получит явный конфликт», «Назначить». This proves deployed exe shows the T-361 chooser; interactive click-through (assign/pause/resume/cancel/conflict) still pending because scheduled background CUA clicks do not change egui state.
- Evidence `lab/tasks/T-361-evidence/screens/lead-deployed-assign-chooser-1280x720.png` sha256 `A113C06BB1F105124B4F12DA79C349B5724D159887BA6B09868DED456DB4D5DA` (479,597 B; resized from 1600x900 raw, raw in herness-lab tmp).
- Limitations: screenshot was triggered by the app's screenshot hook, not interactive CUA. T-361 remains claimed pending live click-through; no production data modified.
