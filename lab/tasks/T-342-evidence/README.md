# T-342 — Goal Map R2: tree rails + «Карта связей» (herness-ui-rs)

Главный отчёт: [T-342-GOAL-MAP-R2.md](../../reports/T-342-GOAL-MAP-R2.md) · [JSON](../../reports/T-342-GOAL-MAP-R2.json).

**Код:** local commit `925d08b` поверх `ca2d246` (src/goal_graph.rs new, src/app.rs, src/lib.rs, docs/GOAL-MAP-R2.md new). Дерево: 32px indent, фиксированная twisty-колонка, rails/elbows, level-бейджи/капсулы, semibold top-level, breadcrumb в инспекторе. Новая read-only вкладка «Карта связей»: горизонтальный layered layout, bezier-рёбра, статусные точки, выбранный путь, collapse −/+ и double-click (общий collapsed set с деревом), fit/zoom/pan, клик → тот же инспектор/история/edit. goalmap.json schema не менялась; новых зависимостей нет.

**Скриншоты 1477×1014:** [tree selected](t342-tree-selected-1477x1014.png) · [tree collapsed](t342-tree-collapsed-1477x1014.png) · [map selected](t342-map-selected-1477x1014.png) · [map collapsed](t342-map-collapsed-1477x1014.png). **1280×900:** [tree selected](t342-tree-selected-1280x900.png) · [tree collapsed](t342-tree-collapsed-1280x900.png) · [map selected](t342-map-selected-1280x900.png) · [map collapsed](t342-map-collapsed-1280x900.png). Dense sanity: [10 nodes 1280 map](t342-map-10nodes-1280x900.png).

**Fixture:** [fixture-goalmap-7goals-10revisions.json](fixture-goalmap-7goals-10revisions.json) — temp synthetic 7-node 3-level demo, не production seed. Dev env: `HERNESS_UI_GOALMAP_VIEW=map`, `..._COLLAPSE=g-2`, `..._SELECT=g-1-3`. Contract/implementation doc: [GOAL-MAP-R2.md](GOAL-MAP-R2.md).

**Тесты:** `cargo test --release` → 166 lib + 13 bin passed, 0 failed; 3 `goal_graph` layout + 3 UI `t342`; R1/T-339/Gtd/T-340/T-331/T-332 kept. **Active deploy/live CUA/ui_evidence:** не выполнялись, за lead; push herness-ui 403 archived/read-only; local commit only. QF-hold T-317/T-318 blocked.
