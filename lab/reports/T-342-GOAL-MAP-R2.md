# T-342 / D-137 — Goal Map R2: иерархия-рельсы в дереве + вкладка «Карта связей»

**Статус: PASS локальной реализации в herness-ui-rs (ui_impact=yes; live CUA/UI evidence за lead).** Сделан отзыв владельца: дерево теперь явно показывает уровень (32 px/уровень, фиксированная twisty-колонка, нарисованные rails/elbows, бейджи, капсулы, semibold верхнего уровня) и breadcrumb в инспекторе; добавлена вторая read-only вкладка **«Карта связей»** — горизонтальная layered node-link карта с bezier-рёбрами, статусными точками, выбранным путём, сворачиванием, fit/zoom/pan и общим инспектором. Схема/ревизии `herness.goalmap.r1` не менялись; same goalmap.json. **Active GUI/runtime/deploy не трогались**; новых зависимостей/сети/прав нет.

**Код:** `herness-ui-rs`, local commit **`925d08b`** поверх `ca2d246`. Файлы: src/goal_graph.rs (новый pure-layout), src/app.rs (UI), src/lib.rs (+1 модуль), docs/GOAL-MAP-R2.md (контракт/дизайн реализации). Push снова **403: remote archived/read-only**; коммит локальный. Патч: [ui.patch](../tasks/T-342-evidence/ui.patch). Pre-existing unstaged runtime-файлы не тронуты.

## Что изменено

### 1. Дерево — читаемая иерархия

- **Indent 32 px на уровень** (было ~16), фиксированная колонка twisty **18 px** у всех строк: `▾/▸` у родителей, пустое место у листьев — заголовки не «прыгают».
- **Rails/elbows рисуются painter-линиями**, не Unicode: вертикальный rail на уровне каждого предка; не-последний ребёнок продолжает rail через свою строку, последний заканчивается elbow на центре строки; у раскрытого узла — короткий собственный ствол к детям; свёрнутое поддерево исчезает вместе с линиями; линии не пересекают текст (twisty/rail-колонка слева).
- **Уровни различимы:** глубина 0 — 15 px semibold, accent-полоска у левого края, accent-бейдж «подцель», 64 px строка; глубина 1 — 13.5 px, тёмная tinted-капсула, бейдж «подцель · 2», 58 px; глубина 2+ — 12.8 px, более глубокая капсула, бейдж «подцель · N», 56 px. Selected — accent-fill + accent border на всю строку; hover — tint. Счётчики: `done/total подцелей` у родителя, `N задач` у листа, `vN · агент` фиолетовым у агентских ревизий.
- **Breadcrumb в инспекторе:** `Главная › Владелец видит, что происходит. › Цели видны как дерево…` (project › top-level › … › selected; для root — project › root statement). Полные statement/done_when/next_step/история/diff остаются ниже без изменений.
- Клик по строке/заголовку выбирает цель; клик по twisty родителя сворачивает/раскрывает (top-most interact после labels; regression-тест R2-rows). `+ Подцель` остался в tree-режиме; создание/правка также через инспектор.

### 2. Вкладка «Карта связей»

- Сегментированные вкладки **«Дерево» | «Карта связей»** в левой панели одной модалки. Переключение сохраняет выбранный узел, collapsed set, правый инспектор и открытую owner-форму; вкладка — view-only (в goalmap.json не пишется). По умолчанию «Дерево».
- **Pure layout** в src/goal_graph.rs (unit-tested без egui): видимые узлы root+descendants до collapsed; x = depth × (NODE_W 164 + H_GAP 36); y — последовательные leaf-ряды, родитель центрируется над первым/последним видимым ребёнком; узлы 164×50 world px; layout отдаёт `nodes/edges/width/height/max_depth`; `hidden_children` у свёрнутого = число прямых детей; `path_to(view, selected)` — цепочка root→…→selected. Collapsed branches остаются одним узлом; рёбра к скрытым детям не рисуются.
- **Egui canvas:** тёмный фон, rounded-карточки с тонкой рамкой, статусная точка, title в 1–2 строки с ellipsis (адаптивно к zoom), нижний meta (`vN`, автор/число детей/задач); свёрнутый узел показывает warn-строку `+N подцель/подцели`. Selected — accent border + мягкая тень; предки на пути — accent-tinted border; рёбра выбранного пути — accent 2.2 px, остальные — neutral 1.35 px. **Bezier** из правого центра родителя в левый центр ребёнка (cubic, 24 сегмента, `goal_graph_edge_curve`).
- **Клик по карточке** → тот же selected id → тот же инспектор/история/diff/«Изменить»/«Открыть». **`−`/`+`** на карточке или **двойной клик** сворачивает/раскрывает ветвь в общем collapsed set (как в дереве). На самой карте редактирования/перетаскивания нет — edit остаётся в инспекторе/дереве.
- **Fit/zoom/pan:** fit-to-view при первом показе карты, переключении вкладки на карту и изменении размера canvas; toolbar вверху справа внутри панели карты — **«Вписать»**, `−`, `+`, текущий %; колесо мыши над canvas — zoom вокруг курсора (0.35×..2.4×); drag по фону — pan; `Вписать` возвращает fit. Кнопки/зум не перекрывают узлы (toolbar вынесен в строку подсказки). Внизу canvas — % масштаба.
- **7-node / 3-уровневый fixture** для приемочных temp-скриншотов: root → «Владелец видит, что происходит.» → 3 подцели (глубина 2), плюс «Результат можно проверить.» → 1 ребёнок; 7 целей/10 ревизий. Выбрана `g-1-3` (глубина 2); collapse `g-2` (виден `+1 подцель · v1` и `+` вместо `−`). На 1477×1014 fit ≈110%, на 1280×900 ≈92%; подписи читаемы. Дополнительный плотный 10-node fixture на 1280×900 честно fit ≈66% с доступными zoom-кнопками (текст не overlap-ит; для чтения можно приблизить) — [sanity screenshot](../tasks/T-342-evidence/t342-map-10nodes-1280x900.png).

## Скриншоты (temp home, synthetic fixture; не live CUA)

1477×1014: [tree selected](../tasks/T-342-evidence/t342-tree-selected-1477x1014.png) · [tree collapsed](../tasks/T-342-evidence/t342-tree-collapsed-1477x1014.png) · [map selected](../tasks/T-342-evidence/t342-map-selected-1477x1014.png) · [map collapsed](../tasks/T-342-evidence/t342-map-collapsed-1477x1014.png).

1280×900: [tree selected](../tasks/T-342-evidence/t342-tree-selected-1280x900.png) · [tree collapsed](../tasks/T-342-evidence/t342-tree-collapsed-1280x900.png) · [map selected](../tasks/T-342-evidence/t342-map-selected-1280x900.png) · [map collapsed](../tasks/T-342-evidence/t342-map-collapsed-1280x900.png).

Fixture: [fixture-goalmap-7goals-10revisions.json](../tasks/T-342-evidence/fixture-goalmap-7goals-10revisions.json) (собран из temp T-339 fixture, только demo; не production seed). Исходный отзыв-скриншот владельца остаётся рядом: [current-goalmap-tree-20261218.png](../tasks/T-342-evidence/current-goalmap-tree-20261218.png). Dev env: `HERNESS_UI_GOALMAP=1`, `…_SELECT=g-1-3`, `…_VIEW=map`, `…_COLLAPSE=g-2`; в обычном запуске не задаются; в схему не пишутся.

## Контракт / неизменность данных

- **goalmap.json / herness.goalmap.r1 не менялись**: те же projects/revisions; никаких новых сущностей, миграций, полей для вкладки/графа/collapsed. Состояние вида — только UI state (вкладка, zoom/pan/fit, collapsed set, selected). 
- Store, owner edit/add child, expected_revision guard, conflict/FileChanged, atomic write, external agent reload по mtime, история/diff не менялись; инспектор вызывается из обеих вкладок одним кодом. R1/T-339 tests и GTD/T-340, dense/T-331/T-332 тесты остаются зелёными.
- Contract/implementation doc: [GOAL-MAP-R2.md](../tasks/T-342-evidence/GOAL-MAP-R2.md); базовый R1 contract не менялся.

## Тесты

- `cargo test --release` → **166 lib passed + 13 bin passed, 0 failed**. 
- `goal_graph::tests` (3): колонки/центрирование/высота/рёбра, collapsed-ветка и hidden_children, `path_to`.
- `app::t342_goal_r2_tests` (3): indent≥30 + ancestor chain/last-child; R2 tree row click Select/Toggle поверх labels; breadcrumb и перенос title-карточки.
- Старые: 9 goal_map, 2 t339 UI, 9 gtd, 2 t340 UI, t331/t332 и прочие lib — зелёные.

## Ограничения / NOT-CLAIMED

- **Active deploy/live CUA не выполнялись** — lead деплоит `925d08b`/ui.patch под active-guard и проверяет live: две вкладки, сохранение selection, tree indent/rails/breadcrumb, map click→inspector, collapse кнопкой/двойным кликом, fit/zoom/pan, owner edit/history/reload R1. Скриншоты — temp-home evidence, не ui_evidence/live CUA.
- Карта read-only: нет drag/drop, произвольных рёбер, force layout, radial-вида; скрытые collapsed-узлы не рисуются (только счётчик); на плотном 10-node fixture при 1280×900 fit-масштаб 66%, подписи уменьшаются (zoom/«Вписать» доступны); 7-node fixture показывает целевой читаемый вид. 
- Wheel zoom использует `smooth_scroll_delta` egui; drag pan — по фону canvas; toolbar вынесен из canvas, чтобы не перекрывать узлы. 
- Новых зависимостей/сети/LLM/прав нет; GTD/другие вкладки/метаданные не менялись; QF-hold T-317/T-318 blocked unchanged.
