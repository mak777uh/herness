#!/usr/bin/env python3
"""T-342 Goal Map R2 (tree rails + connection map) evidence/report builder."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-342-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-342-GOAL-MAP-R2.md"
shots = [
    "t342-tree-selected-1477x1014.png", "t342-tree-selected-1280x900.png",
    "t342-tree-collapsed-1477x1014.png", "t342-tree-collapsed-1280x900.png",
    "t342-map-selected-1477x1014.png", "t342-map-selected-1280x900.png",
    "t342-map-collapsed-1477x1014.png", "t342-map-collapsed-1280x900.png",
    "t342-map-10nodes-1280x900.png",
]
report = {
    "id": "T-342-GOAL-MAP-R2", "task": "T-342",
    "status": "PASS for local herness-ui-rs Goal Map R2 implementation; active GUI/runtime/deploy untouched; live CUA/ui_evidence pending lead deploy",
    "verdict": "PASS", "at": now,
    "authority": "D-137 GOAL-MAP-R2-VISUAL-R0; owner feedback on T-339 tree; T-342 ui_impact=yes; lead deploy/live CUA required for close",
    "primary_doc": {"ref": "lab/reports/T-342-GOAL-MAP-R2.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": r"C:\111\herness-ui-rs", "local_commit": "925d08b", "base_commit": "ca2d246",
                "files": ["src/goal_graph.rs (new)", "src/app.rs", "src/lib.rs", "docs/GOAL-MAP-R2.md (new)"],
                "push_status": "BLOCKED 403: remote archived/read-only; local commit only; remote CI not run",
                "patch_ref": "lab/tasks/T-342-evidence/ui.patch", "patch_sha256": sha(EV / "ui.patch"),
                "worktree_note": "pre-existing unstaged runtime files untouched/not staged"},
    "schema_change": "none — same goalmap.json herness.goalmap.r1; view tab/zoom/pan/collapsed/selected are UI state only; no new entities",
    "implemented": {
        "tabs": "segmented «Дерево» | «Карта связей» in left pane; tree default; switching preserves selected node, collapsed set, inspector and owner edit form; view-only, not persisted",
        "tree": "32px per level, fixed 18px twisty column, painter-drawn vertical rails/elbows for each ancestor (last child elbow; non-last continues; collapsed subtree lines disappear), 15px semibold top-level with accent stripe and accent badge, tinted capsules for descendants with level badges (подцель · N), selected fill/accent border, hover, child counts/task counts/author chip",
        "breadcrumb": "project › top-level › … › selected in inspector above detail (root: project › root statement); full detail/history unchanged",
        "graph_layout": "pure src/goal_graph.rs: visible nodes to collapsed boundary; depth columns; leaf-row y; parent centered; 164x50 nodes; edges; hidden direct children count; path_to root chain; 3 unit tests",
        "graph_canvas": "read-only painter canvas: status dots, wrapped 1-2 line card titles with ellipsis, small meta vN/author/children/tasks, collapsed +N counter, selected accent border+shadow, ancestor path accent, neutral 1.35px and path accent 2.2px cubic bezier edges (24 segments)",
        "collapse_click": "card click selects shared node -> same inspector; −/+ button or double-click toggles branch in shared collapsed set; no edit/drag on map; inspector Изменить/Открыть unchanged",
        "fit_zoom_pan": "fit on first map/tab switch/canvas resize/Вписать; wheel zoom around cursor (0.35..2.4); drag background pan; −/+ toolbar around center + percent; toolbar in top-right hint row (not overlapping nodes); bottom zoom %",
        "fixture": "7 goals / 10 revisions / 3 levels: root -> Владелец видит... -> 3 children, plus Результат можно проверить... -> 1 child; selected g-1-3 deep; collapsed g-2; temp synthetic derived fixture; plus 10-node dense sanity screenshot",
    },
    "tests": {
        "cargo_test_release": "166 lib passed + 13 bin passed, 0 failed",
        "goal_graph_tests": "3 passed: layered columns/parent centring/height/edges; collapsed branch hidden nodes/edges + direct hidden count; path_to full root chain",
        "ui_tests": "3 passed app::t342_goal_r2_tests: 32px indent + ancestor chain/last-child; R2 tree row click Select/Toggle on top of labels; breadcrumb and card title wrap; existing T-339 goal_map, T-340 GTD, T-331/T-332 kept",
        "screenshots": "8 acceptance PNG at 1477x1014 and 1280x900: tree-selected/tree-collapsed/map-selected/map-collapsed + 1 dense sanity 10-node map at 1280x900; temp synthetic fixture",
    },
    "screenshots": {n: {"ref": "lab/tasks/T-342-evidence/" + n, "sha256": sha(EV / n), "bytes": (EV / n).stat().st_size} for n in shots},
    "not_claimed": ["no active deploy/GUI/runtime touched", "no live CUA/ui_evidence by me — lead deploys 925d08b/ui.patch and verifies; live proxy UI evidence required for close", "no schema migration or new goal entities", "no drag/drop, force layout, radial view, arbitrary edges, map editing", "no new dependencies/network/LLM/powers; GTD/other tabs/metadata untouched; QF hold T-317/T-318 unchanged", "push/remote CI not run (archived 403)"],
    "limitations": "T-342 PASS local Goal Map R2 implementation, local commit 925d08b on ca2d246: src/goal_graph.rs new pure layout + src/app.rs tree R2/map tab/breadcrumb + docs/GOAL-MAP-R2.md. Tree 32px indent, fixed twisty column, painter rails/elbows, level badges/capsules/semibold top-level and selected border; inspector breadcrumb. New read-only «Карта связей» tab on same goalmap.json: deterministic horizontal layered layout, bezier edges, status dots, selected path accent, collapse −/+ or double-click shared with tree, fit/zoom/pan toolbar, card click opens same inspector/edit/history. goalmap schema/store/edit/history/reload unchanged. Tests cargo test --release 166 lib + 13 bin passed (3 goal_graph + 3 UI t342; R1/Gtd/T-331/T-332 kept). Screenshots 1477x1014 and 1280x900: tree/map selected/collapsed on temp 7-node 3-level synthetic fixture (fit 110%/92%) + dense 10-node 1280 sanity at 66% with zoom controls. Active data/UI untouched; deploy/live CUA/ui_evidence pending lead. No drag/drop/force/radial/map edit/new deps/network/powers; QF hold unchanged. Push herness-ui 403 archived/read-only; local commit only.",
}
(REP / "T-342-GOAL-MAP-R2.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-342 — Goal Map R2: tree rails + «Карта связей» (herness-ui-rs)

Главный отчёт: [T-342-GOAL-MAP-R2.md](../../reports/T-342-GOAL-MAP-R2.md) · [JSON](../../reports/T-342-GOAL-MAP-R2.json).

**Код:** local commit `925d08b` поверх `ca2d246` (src/goal_graph.rs new, src/app.rs, src/lib.rs, docs/GOAL-MAP-R2.md new). Дерево: 32px indent, фиксированная twisty-колонка, rails/elbows, level-бейджи/капсулы, semibold top-level, breadcrumb в инспекторе. Новая read-only вкладка «Карта связей»: горизонтальный layered layout, bezier-рёбра, статусные точки, выбранный путь, collapse −/+ и double-click (общий collapsed set с деревом), fit/zoom/pan, клик → тот же инспектор/история/edit. goalmap.json schema не менялась; новых зависимостей нет.

**Скриншоты 1477×1014:** [tree selected](t342-tree-selected-1477x1014.png) · [tree collapsed](t342-tree-collapsed-1477x1014.png) · [map selected](t342-map-selected-1477x1014.png) · [map collapsed](t342-map-collapsed-1477x1014.png). **1280×900:** [tree selected](t342-tree-selected-1280x900.png) · [tree collapsed](t342-tree-collapsed-1280x900.png) · [map selected](t342-map-selected-1280x900.png) · [map collapsed](t342-map-collapsed-1280x900.png). Dense sanity: [10 nodes 1280 map](t342-map-10nodes-1280x900.png).

**Fixture:** [fixture-goalmap-7goals-10revisions.json](fixture-goalmap-7goals-10revisions.json) — temp synthetic 7-node 3-level demo, не production seed. Dev env: `HERNESS_UI_GOALMAP_VIEW=map`, `..._COLLAPSE=g-2`, `..._SELECT=g-1-3`. Contract/implementation doc: [GOAL-MAP-R2.md](GOAL-MAP-R2.md).

**Тесты:** `cargo test --release` → 166 lib + 13 bin passed, 0 failed; 3 `goal_graph` layout + 3 UI `t342`; R1/T-339/Gtd/T-340/T-331/T-332 kept. **Active deploy/live CUA/ui_evidence:** не выполнялись, за lead; push herness-ui 403 archived/read-only; local commit only. QF-hold T-317/T-318 blocked.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-342 local Goal Map R2 implementation in herness-ui-rs commit 925d08b on ca2d246: tree hierarchy rails/32px indent/twisty/level badges/capsules/breadcrumb + read-only «Карта связей» layered node-link map with bezier edges, selected path, collapse, fit/zoom/pan, shared inspector; same goalmap.json schema; no new deps/network/powers; no active GUI/runtime/deploy; lead deploy/live CUA pending; QF hold T-317/T-318 unchanged.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-342-GOAL-MAP-R2.json"), **{n: sha(EV / n) for n in shots}}, ensure_ascii=False))
