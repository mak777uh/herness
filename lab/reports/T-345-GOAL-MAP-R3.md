# T-345 / D-138 — Goal Map R3: «Очередь» и задачи на дереве/карте

**Статус: реализовано локально, тесты/скриншоты есть; live CUA/ui_evidence и закрытие T-345 — за lead. Board T-345 остаётся `claimed`.** Контракт: `docs/TASK-QUEUE-R0.md`. Цели/goalmap.json и его schema не менялись; очередь — отдельный data/taskqueue.json (`herness.taskqueue.r1`).

**UI:** `herness-ui-rs`, commit **`c0f66c670512a46a375a0185af9eaa28dba929f9`** поверх `c0ba4c7` (T-344). Изменены src/app.rs, src/goal_graph.rs, src/lib.rs; новый src/taskqueue.rs. Push недоступен (403, archived). Release exe: `C:\111\herness-ui-rs\target\release\herness-ui.exe`, sha256 `ac88addc4266e3ef3db6c6dd756d8cd756c8931a4a4197764fa2f25814834be2`.

## Что реализовано

- **taskqueue.json:** строгая схема R1: schema, revision, updated_at, updated_by (owner/agent), tasks[] c id/goal_id/title/state(queued|running|waiting_owner|done|blocked)/worker/note/updated_at; deny_unknown_fields; unique id, известный state, непустой title, blocked требует note, goal_id проверяется по текущему GoalView (честная ошибка при неизвестной цели).
- **Порядок:** номера queued 1..N по порядку queued-задач в массиве; running/waiting_owner/done/blocked номеров не занимают. Reorder двигает только queued-слоты, non-queued сохраняют relative order. `TaskQueueStore`: загрузка/перечитывание по mtime+len; owner reorder читает свежий файл, temp `taskqueue.json.tmp`+rename, revision++, updated_by=owner; изменение файла извне до записи → `FileChanged` без перезаписи, затем reload+notice; внешние правки → notice о перечитывании.
- **Третья вкладка Goal Map «Очередь»:** сводка «Общая очередь задач · N в очереди» и «В работе · Ждут вас · В очереди · Готово [· Блокировано]»; секции running (spinner/worker), waiting_owner (amber `!` + note), queued (крупный номер, ≡ drag-handle, title, goal, optional worker, ↑/↓), blocked (красный + причина), done свёрнут по умолчанию (toggle). Клик по карточке/строке → выбрать goal_id в общем инспекторе. Во время drag внешний sync откладывается; при drop конфликт не затирается. Reduced-motion → статичный индикатор; иначе `request_repaint_after(120ms)`.
- **Дерево/карта:** per-goal status-полоса: `● N в работе`, `! N ждёт вас`, `№2, №5`, `✓ N`, `✕ N блок` (map — компактные символы); root card тоже показывает полосу (waiting_owner виден). Running — spinner/arc (reduced motion static); waiting_owner — amber `!`. При наличии задач узлы карты получают единую доп. строку +16px (`layout_with_tasks`, без overlap), пустая очередь сохраняет старую геометрию. Инспектор цели — блок «ЗАДАЧИ» из taskqueue с теми же статусами/worker/note; при отсутствии queue-задач — старый goalmap.tasks fallback.
- **Dev-only screenshot hooks:** `HERNESS_UI_GOALMAP_VIEW=queue`, `HERNESS_UI_QUEUE_DONE_OPEN=1`, `HERNESS_UI_QUEUE_MOVE=tq-6:0`, `HERNESS_UI_QUEUE_SCROLL_Y=285`, `HERNESS_UI_QUEUE_SCROLL_BOTTOM=1`. Штатная UI-логика owner-reorder одна и та же. Авто-скролл у края при drag не реализован (желательно, не обязательно).
- **Не сделано:** live drag мышью не проверялся в этой сессии (CUA approval недоступен delegated room-ui); production seed taskqueue.json не писал (active data не трогал); seed для скриншотов — temp fixture. Авто-скролл drag — нет.

## Тесты

`cargo test --release` → **173 lib + 16 bin passed, 0 failed** (было 166+14; +6 taskqueue, +1 goal_graph layout, +2 UI helper tests; существующие сохранены). Покрыты strict validation/unknown fields, дубли id, blocked note, unknown goal, numbering/summaries, reorder only queued, atomic revision/owner/preserve fields, FileChanged+reload, missing→created sync, map extra-height/overlap, UI env parse/markers. Лог: lab/tasks/T-345-evidence/tests-release.txt.

## Скриншоты (temp-home, 17 шт.)

Папка lab/tasks/T-345-evidence/screens/; манифест/hashes/env: `capture-manifest.json`. Размеры: 1477×1014 (raw 1477×1014), 1280×720, narrow 900×700. Фикстура: synthetic home/root + current goalmap 7 целей/10 рев. + gtd + `fixture-taskqueue-10.json` (running 1, waiting_owner 1, queued 4, blocked 1, done 3); без /ask/active/keys.

- **Tree с задачами:** `tree-with-tasks-1477x1014.png`, `tree-with-tasks-1280x720.png`, `tree-with-tasks-narrow-900x700.png` — полосы у целей, root `! 1 ждёт вас`, инспектор ЗАДАЧИ.
- **Map с задачами:** `map-with-tasks-1477x1014.png`, `map-with-tasks-1280x720.png`, `map-with-tasks-narrow-900x700.png` — бейджи в узлах, выбранная дуга, reduced-motion.
- **Очередь:** `queue-populated-1477x1014.png`, `queue-populated-1280x720.png`, `queue-populated-narrow-900x700.png` (верх: running + waiting_owner); `queue-queued-1477x1014.png`, `queue-queued-1280x720.png`, `queue-queued-narrow-900x700.png` (прокрутка к строкам 1–4, blocked, стрелки, ≡); `queue-empty-1280x720.png` (честный пустой экран + fallback старых задач в инспекторе); `queue-running-animated-1280x720.png` (reduce_motion=0, spinner); `queue-done-collapsed-1280x720.png`, `queue-done-expanded-1280x720.png`.
- **Reorder before/after:** before = `queue-queued-1280x720.png` (порядок tq-3,tq-4,tq-5,tq-6); after = `queue-after-reorder-1280x720.png` (tq-6→1, notice «Очередь сохранена · 4 → 1», ревизия 8, owner; same owner path through `HERNESS_UI_QUEUE_MOVE`). Доказательство: `reorder-proof.json` (before/after queued order, revision=8, updated_by=owner, tmp absent). 

**Готовность:** UI commit c0f66c67; main report/evidence commit — следом. Lead deploy/live CUA: проверить drag мышью и ↑/↓ на 900×700, переключение вкладок/выбор инспектора, внешний reload; затем закрыть T-345 с ui_evidence. Остальные T-343 findings не трогались.
