# AGENT-VIEW AV-0 (R0) — канонический снимок окна для агента (`herness.agent-view.v1`)

**Статус: S0 design-only, чистый stdlib, без Win32.** Это слой данных и функций для
AV-0 (см. [AGENT-VIEW-TASK-SPEC.md](AGENT-VIEW-TASK-SPEC.md) §5–6, §8 п.1–2):
`core/agent_view.py` превращает переданное вызывающим **сырое дерево доступности**
(словарь/список) в компактный канонический снимок сцены, считает дельты, отвечает на
read-only вопросы. Сборщик UIA для Windows (AV-1, `core/agent_view_win.py` +
`bin/agent_view.py`) — отдельная задача; этот модуль не импортирует Win32, не
открывает сеть, не кликает, не хранит ничего сам и не подключён к рантайму.

**Границы (non-claims).** AV-0 не «видит» интерфейс и не гарантирует полноту:
источник дерева (UIA/OCR/сетка/vision) может отдать не всё или ошибиться.
`unknown` не превращается в факт никаким шагом (diff/query/explain не повышают класс).
Предикты `what_can_change` — всегда `inferred`, а не факт. Снимок не является заменой
безопасности/owner-гейтов; никакие секреты и пароли в снимке не хранятся.

## 1. Конверт `herness.agent-view.v1`

```json
{
  "schema": "herness.agent-view.v1",
  "snapshot_id": "av-<12 hex>",
  "seq": 4, "at_monotonic_ms": 1000750, "ttl_ms": 1000,
  "source": {"uia": true, "grid": false, "ocr": false, "detail": "auto"},
  "window": {"hwnd": 4096, "pid": 1001, "title": "Документы — тестовое окно", "rect": [100, 100, 800, 600]},
  "scene": {"nodes": [ ... ], "roots": ["n985ce5865ce8"]},
  "deltas": [],
  "unknowns": [{"node_or_area": "canvas[620,300,240,100]", "what": "no UIA descendants in drawing area",
                "evidence_class": "unknown", "suggested_probe": "grid+ocr"}],
  "limits": {"max_nodes": 500, "max_bytes": 65536, "hit": false}
}
```

Опционально: `stale: true` (снимок помечен устаревшим), `generation: int`.
Валидатор `validate(obj)` проверяет точный набор ключей, типы, сортировку `scene.nodes`
по `id`, уникальность `id`, `parent`/`roots` только на существующие узлы, монотонность
и пересчитывает `snapshot_id` из канонического тела (устаревший/подменённый id → `SCHEMA_INVALID`).
Машинная JSON Schema (черновик 2020-12) доступна как `core.agent_view.json_schema()`.

### Узел (`scene.nodes[i]`, поля фиксированы)

| Поле | Правило |
| --- | --- |
| `id` | `n<12 hex>` = sha256 от **пути** (kind, automation_id или name, индекс вхождения у родителя). Стабилен при перемещении/изменении геометрии и состояния; переименование/смена automation_id/смена родителя дают новый id (старый — `gone`, новый — `appeared`). |
| `parent` | `null` или id родителя из того же снимка. |
| `kind` | роль: `window`, `button`, `edit`, `text`, `document`, `password_field`, … (канонизируется в нижний регистр, Unicode NFKC + схлопывание пробелов). |
| `name` | нормализованная подпись (`NFKC`, trim, схлопывание пробелов/NBSP); у парольных контролов — `"[password]"`. |
| `bounds` | `[x, y, w, h]` целые, w/h ≥ 0; узел не фильтруется по скрытости иначе как `offscreen` (см. ниже). |
| `state` | словарь bool: `enabled`, `offscreen`, `focus` (сырое `has_focus`→`focus`), плюс `selected`, `checked`, `expanded`, `password`, `readonly`, `modal` если пришли; значения никогда не строки. |
| `actions` | отсортированный список канонических имён паттернов: `invoke`, `toggle`, `select`, `value`, `set_value`, `expand_collapse`, `scroll`. `LegacyIAccessible` и неизвестные имена игнорируются (не выдумываются). У парольных — пусто. |
| `value_present` | только **bool**: есть ли непустое значение. Само значение и пароль никогда не попадают в снимок. |
| `evidence_class` | `observed|inferred|proved|predicted|unknown`. UIA по умолчанию `observed`. Не-UIA слои не повышаются выше своего класса: `ocr` — `observed/inferred/predicted/unknown` (не `proved`), `grid` — `inferred`, `vision` — `inferred/predicted/unknown` (заявленный `observed` понижается до `inferred`). |
| `confidence` | 0..1; `unknown` → 0.0; `inferred`/`predicted` ≤ 0.99; по умолчанию 1.0 для UIA observed/proved и 0.5 для остальных. |
| `source_layer` | `uia|grid|ocr|vision`. |
| `provenance` | `{source_layer, source, path:[kind,...]}` — имя источника и путь видов. |
| `automation_id`, `class` | опционально (кроме парольных контролов: `automation_id` им не пишется). |

**Пароли и скрытое.** Узел с `is_password:true`, `state.password:true` или видом из
`password|password_field|password_edit|edit_password` обнуляет `name`→`[password]`,
удаляет `automation_id`, очищает `actions`, `value_present=false`; сырое `value` и
`state.password` в снимок не пишутся (проверено негативным контролем:
`not-a-real-secret:fixture-only` отсутствует в каноническом JSON). Узлы с
`state.offscreen:true` по умолчанию в снимок **не включаются** (они не «gone», а
невидимы для этого среза); `include_offscreen:true` возвращает их.

## 2. Детерминизм

* `canonical_json(obj)` = `json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False)` — стабильные байты для любого порядка ключей входа.
* `snapshot_id = "av-" + sha256(canonical_json(тело без snapshot_id/deltas/stale/limits.hit/generation))[:12]`. `seq` и `at_monotonic_ms` входят в хеш (новый тик — новый id), так что неизменное дерево на новом тике даёт другой снимок, но пустые дельты.
* Узлы сортируются по `id` (сортировка по пути-хешу, не по порядку обхода). Дубликаты `(kind, автоматизация/имя)` различаются индексом вхождения.
* `make_snapshot(raw_tree, window, *, seq, at_monotonic_ms, ttl_ms=1000, detail="auto", source=None, unknowns=None, deltas=None, limits=None, max_nodes=500, max_bytes=65536, stale=False, generation=None)` — вход не мутируется; циклы/дубликаты объектов запрещены (`SCHEMA_INVALID`).
* Лимиты: `len(nodes) > max_nodes` → `LIMIT_REACHED` (до сериализации); размер канонического снимка > `max_bytes` → `LIMIT_REACHED` (без молчаливого усечения). Реальный канонический узел занимает ~298 байт, поэтому даже ~220–250 «обычных» узлов могут упереться в 64 KiB — это честный типизированный отказ, а не ошибка.

## 3. TTL и устаревание

`is_stale(snapshot, now_ms)` = `snapshot.stale is True` или `now_ms >= at_monotonic_ms + ttl_ms`
(граница включительно). Политика fail-closed:

* `diff(prev, cur, now_monotonic_ms=...)`: если `cur` устарел — все дельты получают
  `"stale": true`, результат `stale: true`; сами дельты не выдумываются.
* `query(..., now_monotonic_ms=...)`: при устаревшем снимке возвращаемые узлы получают
  `stale: true` и `evidence_class: "unknown"`; `include_stale=False` отдаёт `[]`.
* `explain`/`what_can_change`: `stale: true` и заметка; предсказания по-прежнему `inferred`.

## 4. Дельта-движок `diff(prev, cur, now_monotonic_ms=None, max_deltas=None)`

Возвращает `{prev_snapshot_id, cur_snapshot_id, seq, at_monotonic_ms, stale, unavailable, deltas[], limits_hit, summary}`.
Элемент дельты: `{seq, at, type, node_id, before, after, evidence_class}` (+ `stale: true` при устаревшем `cur`).

| type | before → after |
| --- | --- |
| `appeared` | `null` → имя узла (новый id) |
| `gone` | имя → `null` (узел был и пропал — **в том числе без какого-либо события**) |
| `moved` | старые bounds → новые bounds (id тот же) |
| `value_changed` | bool «значение было/стало», никогда сами значения |
| `focus` | bool focus → bool |
| `enabled_changed` | bool enabled → bool |
| `reparented` | старый parent id → новый (только если id узла сохранился) |

* Семантика id: путь входит в id, поэтому **смена родителя у узла меняет его id** и
  наблюдаемый diff для такого узла — `gone`(старый id) + `appeared`(новый id) с новым
  `parent`; тип `reparented` предусмотрен контрактом только для случаев, когда id
  остался тем же. Переименование/смена `automation_id` ведёт себя так же.
* Неизменённое состояние (включая новый `seq`) — пустой `deltas` и нулевой `summary`.
* `cur=None` (снимок недоступен: провайдер UIA упал/таймаут) → `unavailable: true`,
  `stale: true`, **нулевые дельты, никаких `gone`** — исчезновение ≠ недоступность.
* `prev=None` — все текущие узлы `appeared`, `gone` = 0.
* Разные окна (`window.hwnd`) — `WINDOW_NOT_FOUND`. `max_deltas` усекает вывод и
  выставляет `limits_hit: true`.
* Подмножество типов должно быть явно непустым только там, где реально есть изменения.

## 5. Запросы (read-only)

* `query(snapshot, role=None, name_contains=None, actions=None, area=None, *, now_monotonic_ms=None, include_stale=True)` — точный фильтр по виду (регистронезависимо), подстрока имени (регистронезависимо, по нормализованному), все перечисленные канонические действия, пересечение bounds с прямоугольником `[x,y,w,h]`. Возвращает копии узлов, отсортированные по id. `find(...)` — алиас spec-имён (`name=`, `now_monotonic_ms=`).
* `explain(snapshot, node_id, *, now_monotonic_ms=None)` — узел (с провайдером и путем), родитель `{id,kind,name}`, дети (id), лимиты снимка, unknowns, примечание об устаревании. Неизвестный id → `AgentViewError("NODE_NOT_FOUND")`.
* `what_can_change(snapshot, node_id, *, now_monotonic_ms=None)` — наблюдаемое состояние (`enabled`, `focus`, `actions`) + список `predictions` `{action, predicted_effect, evidence_class:"inferred", confidence:0.5}` из таблицы паттернов (invoke/toggle/select/value/set_value/expand_collapse/scroll), `basis: "declared UIA actions only; not verified by this module"`. Предсказание не является фактом.
* `node_by_id`, `roundtrip`, `json_schema`, `is_stale`.

Типизированные ошибки (`AgentViewError(ValueError)` с `.code`): `SCHEMA_INVALID` (`SchemaError`),
`LIMIT_REACHED` (`LimitError`), `NODE_NOT_FOUND`, `WINDOW_NOT_FOUND`; в модуле-сборщике
AV-1 добавляется `UIA_UNAVAILABLE` (и прочие коды спецификации §6).

## 6. Синтетические фикстуры (`tests/fixtures/agent-view/`)

| Файл | Содержимое |
| --- | --- |
| `window_a_seq1.json` | «окно документов», вложенное дерево, 15 узлов: меню (2), вкладки (2), подписи, поле имени с фокусом, парольное поле (маска), карточка документа с документом, кнопкой «Сохранить» и скрытым offscreen-элементом. |
| `window_a_seq2.json` | после синтетического шага: кнопка disabled (`enabled_changed`), фокус снят (`focus`), подпись сдвинута (`moved`), у документа появилось значение (`value_changed` false→true), вкладка «Основное» удалена — появляется `gone` без события, «История» и «Отмена» — `appeared`. |
| `window_a_seq3_unchanged.json` | то же дерево на новом тике → пустой diff. |
| `window_a_seq4_moved.json` | сдвинут один элемент; id стабилен, единственная дельта `moved`. |
| `window_b_seq1.json` | «окно заметок» (плоский список с raw_id), 8 видимых узлов: UIA-контролы, `vision` predicted (confidence 0.62), `ocr` observed (0.91), `ocr` unknown (0.0), offscreen «Скрытая» отфильтрован; ttl 500 мс; unknowns имеет запись «status area unreadable by OCR». |
| `diff_a1_a2.json` | эталонный вывод `diff(a1, a2)`: 7 дельт (`appeared`×2, `gone`×1, `enabled_changed`, `moved`, `focus`, `value_changed`). |

## 7. Что покрыто тестами (`tests/test_agent_view.py`)

`python -B -m unittest tests.test_agent_view -v` — **35 тестов, rc0** (лог
`lab/tasks/T-560-evidence/final-tests.log`, ещё два прогона `determinism-run2/3.log`):

* целостность фикстур, валидация всех снимков, канонический JSON, пересчёт и подмена `snapshot_id`;
* детерминизм (идентичный canonical JSON), стабильность id при перемещении, разные id для дубликатов имён/пустых подписей с разными automation_id, отсутствие мутации входа;
* негативные контроли: секреты не попадают в JSON, пароль замаскирован, offscreen скрыт по умолчанию, удалённый без события узел → `gone`, истёкший TTL → `stale`, unknown никогда не повышается до факта (`proved`/`observed`), слои деградируют (vision→inferred, ocr proved→unknown), confidence≤0.99 для предсказаний;
* лимиты: >500 узлов → `LIMIT_REACHED` по max_nodes; превышение max_bytes → `LIMIT_REACHED`; `limits.hit` вне хеша; усечение дельт `max_deltas`;
* diff: неизменное → пусто, все 7 типов (reparent показан как gone+appeared с новым id), нет ложного gone при `cur=None`, `prev=None` → все appeared, запрет разных окон, детерминизм и JSON-раундтрип;
* query: роль, имя (регистр/NFKC/пробелы), действия, область (пересечение), парольные поля только как маскированный `password_field`, нормализация NBSP; explain (родитель/дети/неизвестный id), what_can_change (predictions=inferred; stale демотирует), find/node_by_id;
* схема: отсутствие/лишние ключи, неверные типы/значения, сортировка/дубликаты узлов, неизвестный класс, confidence вне [0,1], `value` в узле запрещён, parent/roots на несуществующие id, ошибки входных данных `make_snapshot` (seq/at/ttl/detail/цикл/родитель), согласованность `json_schema()`.

## 8. Ограничения и следующие шаги

* Только AV-0: рендер/UIA/OCR/сетка не реализованы здесь; AV-1 (`core/agent_view_win.py`,
  `bin/agent_view.py`) подключает сборщик UIA через ctypes COM и CLI. Если UIA недоступен —
  `UIA_UNAVAILABLE`, без выдуманных узлов.
* Id по пути не переживают переименование/смену автоматизации/родителя — это осознанный
  контракт (старый id исчезает с `gone`, новый появляется с `appeared`); сопоставление
  «был/стал» по IoU или автоматизации оставлено будущему слою.
* Секреты в `name` у непомеченных `is_password` полей не распознаются эвристически —
  маскирование основано на явных признаках (`is_password`, `state.password`, вид контрола).
* Число узлов 500 и 64 KiB — жёсткие пределы AV-0; при ~298 байт на узел и 64 KiB
  предел узлов срабатывает раньше только на очень «мелких» узлах.
* Не является вызовом UIA или проверкой реального окна; никаких live действий/сети.
