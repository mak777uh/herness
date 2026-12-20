# Goal Map R2 — tree hierarchy rails + «Карта связей»

**Status:** implemented in `herness-ui-rs` (T-342, D-137). Same
`goalmap.json` / `herness.goalmap.r1` data and revisions; no schema migration,
no new goals/edges entity. One shared selected node, one shared collapsed set
and the same right inspector for both views. The R1 owner edit / add child /
history / conflict / external reload behavior is unchanged.

## Views and tabs

The left pane of the Goal Map modal has two segmented tabs:

- **«Дерево»** — the working view (default; indented hierarchy with rails).
- **«Карта связей»** — read-only horizontal layered connection map for
  overview. No edit/drag on the map; use inspector «Изменить»/«Открыть» and
  the tree «+ Подцель» as before.

Switching tabs keeps `goal_selected`, `goal_collapsed`, the right inspector
and any open owner edit form. The tab is view-only state; it is not written to
goalmap.json. Tree/map share the same selection and collapse set.

## Tree hierarchy (D-137)

- **32 px per depth** (`GOAL_TREE_INDENT = 32.0`); title/label columns start
  32 px right of the parent column. The old ~16 px indent is gone.
- **Fixed twisty column** (`18 px`) for every row: `▾`/`▸` for nodes with
  children, blank reserved space for leaves, so titles do not jump.
- **Hand-drawn rails and elbows** (painter lines, not Unicode):
  - each ancestor level has a vertical rail at the centre of its twisty column;
  - a non-last child continues the rail through its row; a last child ends with
    an elbow at its row centre;
  - strict ancestors continue only along a non-last branch; rails disappear
    with a collapsed subtree;
  - an expanded node has a short own-branch stub to its children;
  - lines stay left of labels (left padding = rail/twisty column; no text
    crossing).
- **Level distinction:**
  - depth 0 (top-level subgoal): 15 px semibold title, accent status stripe at
    the left, accent badge «подцель», 64 px row;
  - depth 1: 13.5 px title, tinted capsule row (`theme::BG`), badge
    «подцель · 2», 58 px row;
  - depth 2+: 12.8 px title, deeper capsule, badge «подцель · N», 56 px row;
  - selected row gets accent fill + accent rounded border; hover tint; a row
    with children shows `done/total подцелей`, leaves show task count, and
    agent-authored revisions keep the violet `vN · агент` chip.
- **Breadcrumb in inspector:** above the goal header/detail the inspector shows
  `project › top-level goal › … › selected` (for the root: `project › root
  statement`), with each goal statement shortened for the crumb; full
  statement/done_when/history stay below. It is visible for both tabs.
- Clicking a row still selects the goal; clicking the twisty area of a parent
  toggles collapse (top-most row interaction is registered after labels, as in
  T-331/T-339). The dev/test click regression covers the R2 row helper.

## «Карта связей» — horizontal layered node-link graph

Layout lives in the egui-free `herness-ui/src/goal_graph.rs` so geometry is unit-tested:

- visible nodes = root + descendants, stopping at collapsed nodes; collapsed
  branches remain one node and report `hidden_children` (direct children);
- **x = depth × (NODE_W + H_GAP)** (root left, children to the right);
- **y** = consecutive leaf rows; a parent is centred over the first/last
  visible child (deterministic layered tree, no force simulation);
- nodes are 164×50 world px; layout exposes `width/height/max_depth` and
  parent→child edges; edges to a hidden collapsed child are omitted;
- `path_to(view, selected)` returns the full root→…→selected chain for
  selected-path highlighting.

Canvas implementation (egui painter, no new dependencies):

- dark canvas (`theme::BG`) inside the left pane; node cards use panel fill,
  rounded corners, thin border; status dot colour from the goal status; title
  wrapped to at most two lines (ellipsis, adaptive to zoom); small bottom meta
  `vN` plus author/child/task info; collapsed node shows `+N подцель/подцели`
  in warn colour. Selected card gets accent border + soft shadow; ancestors on
  the selected path get an accent-tinted border; path edges are accent 2.2 px,
  other edges neutral 1.35 px.
- **Bezier edges:** cubic curve from parent's right centre to child's left
  centre, drawn as 24 sampled segments by `goal_graph_edge_curve`.
- **Click card:** selects that node in the shared selection → same right
  inspector; **click `−`/`+`** button or **double-click card** toggles that
  branch in the shared collapsed set; no edit/drag on the map.
- **Fit / zoom / pan:** fit-to-view on first map display, tab switch to map,
  window/canvas size change, and the `Вписать` toolbar button; wheel over the
  canvas zooms around the pointer (0.35×..2.4×, factor from scroll); drag on
  the canvas background pans; toolbar `−`/`+` zoom around the canvas centre
  and shows current %. Toolbar is in the top-right of the map pane (not
  overlapping nodes); bottom-left shows the zoom %. `Вписать`, `−`, `+` have
  accessible button widgets; canvas is clipped to its rounded rect.
- A 3-level/7-node test fixture shows all labels readably at 1477×1014 and
  1280×900 (fit ≈110% / ≈92%); the denser 10-node fixture fits at ≈66% at
  1280×900 with controls available to zoom. Layout scales text with zoom so
  cards never overlap text.

## Dev/test hooks (off by default)

- `HERNESS_UI_GOALMAP_VIEW=map` starts in «Карта связей» (otherwise tree).
- `HERNESS_UI_GOALMAP_COLLAPSE=g-2,g-3` initialises the shared collapsed set.
- Existing `HERNESS_UI_GOALMAP`, `..._SELECT`, `..._EDIT`, `..._HISTORY`
  remain for temp screenshots.

These are read-only screenshot/dev switches, not UI controls, not persisted
and not part of goalmap.json.

## Not changed / out of scope

No goalmap schema, revision, store, external-agent contract, edit form,
history/diff, conflict guard, mtime reload or GTD/dense/chat behavior was
changed. No drag/drop, arbitrary edges, force layout, radial view, schema
changes, new dependencies, network, LLM or powers. Deploy/live CUA is done by
lead; screenshots are temp-home evidence.

## Tests

- `goal_graph::tests`: 3 layout tests (columns/parent centring/path, collapse
  hiding nodes/edges + hidden child count, path_to chain).
- `app::t342_goal_r2_tests`: 3 UI tests (32 px indent + ancestor chain/last
  child; R2 tree row click Select/caret Toggle on top of labels; breadcrumb +
  card title wrapping).
- Existing R1/T-339 tests (goal_map append/conflict/reload/history, t340 GTD,
  T-331/T-332) remain green.

```powershell
cargo test goal_graph
cargo test t342
cargo test --release
```
