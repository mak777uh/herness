# NEXUS Agent-View — задача на разработку прототипа «языка экрана» для агента

**Статус:** task spec / design brief, версия 0.1 (2026-12-20). **Не реализация и не прогон.** Владелец: Илья. Лейн: `nexus` внутри `herness`. Предшественники: `docs/nexus/AUDIT-01.md`, `docs/prereg/NEXUS-01.md`, `docs/research/NEXUS-01-HYPOTHESIS.json` (S0), `docs/nexus/NEXUS-01-BENCHMARK-DESIGN.md` (T-553, при наличии).

## 0. Одна фраза
Построить **Agent-View**: прототип, который превращает видимый интерфейс (окна Windows) в компактный, семантически типизированный, дельта-обновляемый **канонический снимок сцены** для агента — не скриншот и не картинка в токенах, — с калиброванной уверенностью, провенансом, TTL и нулевой потерей наблюдаемых элементов. Ответ агента — «что можно сделать и что изменится», а не «какой пиксель».

## 1. Зачем это (гипотеза и границы)
**Гипотеза H-AV1:** канонический UIA-снимок (A1) даёт ту же или большую полноту интерактивных элементов, чем screenshot-CUA (A0), при размере payload на 1–2 порядка меньше (байт/токенов) и времени сканирования в десятки миллисекунд, а добавление компактного «occupancy-grid + OCR» (A1+) закрывает разрыв на canvas/Electron-окнах.
**Честная граница (обязательна в отчёте):** «100% реалистичности» не гарантирует ни один пассивный сканер: часть состояния приложения скрыта (сеть, внутренняя память, canvas без accessibility). Система обязана **знать и показывать границу**: класс свидетельства (observed/inferred/proved/predicted), confidence, TTL, provenance, и `unknown` вместо выдумки. Это эпистемический слой NEXUS.
**Не-заявления:** это не «полная симуляция интерфейса», не «универсальный драйвер всех приложений», не замена безопасности/owner-гейтов; никаких live-кликов по рабочему столу владельца в этом срезе (только пассивное чтение/скриншоты temp/offscreen).

## 2. Пользователи и сценарии
- **Агент-наблюдатель:** получает `agent-view` активного окна и может задать вопрос об элементе/области; должен понять, какие действия доступны и что изменится, без платного vision-прохода.
- **Человек (владелец):** видит тот же мир глазами, но его проекция — привычный GUI; Agent-View не вмешивается в отрисовку и не требует активного окна (работает в фоне по запросу).
- **NEXUS-01 бенчмарк:** нужен стабильный формат снимка и дельт для сравнения A0/A1/A1+ и замера SDR/O2D/TTR.
- Сценарии: (a) «найди кнопку Сохранить и поле имени»; (b) «что изменилось за последние 500 мс после planted-возмущения?»; (c) «какие элементы доступны по действию, но недоступны по правам?»; (d) «что осталось неизвестным и какое одно наблюдение разрешит неопределённость?».

## 3. Scope прототипа (MVP = один срез)
**В scope:**
1. **UIA-адаптер (Python, stdlib + comtypes/pywin32 или только ctypes; Windows):** взять активное окно / окно по PID-hwnd; обход UI Automation tree; фильтр только видимых и (отдельным полем) интерактивных узлов; поля: role/control_type, name, automation_id, class, value (если доступен без паролей), enabled/offscreen/has_keyboard_focus, bounds(x,y,w,h в DIP), actions/patterns (Invoke/Toggle/Selection/ExpandCollapse), children/parent-id. Лимиты: ≤500 узлов, ≤64 KB JSON; никогда не читать пароли (is_password), не читать скрытые/offscreen значения по умолчанию.
2. **Канонический формат `herness.agent-view.v1` (JSON Schema + Python dataclasses):** envelope `{schema, snapshot_id, seq, at_monotonic_ms, ttl_ms, source, window:{hwnd,pid,title,rect}, scene:{nodes[], roots[]}, deltas[], unknowns[], limits_hit[]}`; node: `{id (stable path hash), parent, kind, name, bounds, state, actions[], evidence_class, confidence, source_layer: uia|ocr|grid, provenance}`; event/delta: `{seq, at, type: appeared|gone|moved|value_changed|focus|enabled_changed, node_id, before/after, evidence_class}`; нормализация строк (Unicode/trim), стабильная сортировка, дедуп по hash.
3. **Дельта-движок:** между снимками передавать только изменившиеся узлы/поддеревья; TTL-инвалидация; missing-by-timeout ≠ gone (различать disappearance и недоступность); повторная синхронизация по seq/generation; если UIA-провайдер ответил медленно — деградация без потери известных узлов.
4. **Каналы восприятия:** A) UIA (основа; ~мс, ~КБ); B) локальный «occupancy grid» для окон/canvas, где UIA даёт <N элементов: downscale-кадр окна (Win32 PrintWindow без вывода на экран) → сетка 64×36: `{cell:[row,col], fill_color, has_text_edge, changed}` (~10 КБ); C) OCR (Tesseract если установлен; иначе заглушка/None) → текстовые боксы с координатами и confidence. OCR/grid — только по запросу `detail=auto|full|minimal`, по умолчанию UIA-only.
5. **Вопросы и «действия»:** read-only `query` API: `find(role/name/actions/area)`, `diff(prev_snapshot_id)`, `explain(node_id)`, `what_can_change(node_id)` (какие actions дают какие наблюдаемые изменения — из actions; predictions помечаются как inferred, не факт).
6. **CLI:** `python bin/agent_view.py snapshot --window active|--hwnd N --detail auto --out file.json`, `--diff`, `--json-lines` для потока событий (polling 200–500мс, не busy-loop), `--metrics` (bytes, build_ms, node counts, uia_errors), `--list-windows`.
7. **Метрики и тесты:** unit-тесты на temp-фикстурах JSON (schema validate, детерминизм, лимиты, дельта-корректность, TTL, unknown не факт); один реальный smoke на temp/offscreen: открыть известное окно (например, самосборное тестовое окно-окно или блокнот в temp) и снять UIA-снимок; сравнить `bytes(view)` vs `bytes(screenshot png)` и `build_ms`; 3 повтора, seed не нужен; если UIA недоступен в среде — честный PARTIAL.
8. **Документация:** `docs/nexus/AGENT-VIEW-R0.md`: формат, схема, пример реального снимка (без приватных данных — только синтетическое окно), ограничения (canvas/Electron/UWP), как подключать к NEXUS-01 (A1 = UIA-снимок; A1+ = снимок+grid/OCR), boundary statement (нет 100%).
**Вне scope MVP:** любые клики/ввод/инъекции, запись в приложение, сеть/браузер, чтение секретов, нейросеть-экстрактор (только интерфейс-хук под будущий ONNX-классификатор), постоянный демон/служба, новые глобальные права, активный GUI владельца (только пассивный read и temp/offscreen).
**Ограничения платформы:** Windows 10/11; UIA доступен (COM); приложение может не выставлять UIA-дерево (Electron/canvas/UWP) — тогда `unknowns` растёт, grid/OCR — fallback. Работать на CPU, python -B.

## 4. Архитектура и файлы (предлагаемые)
- `core/agent_view.py` — чистые dataclasses/schema (validate, canonical JSON, hash id, diff; без Win32-импортов, тестируется на fixtures).
- `core/agent_view_win.py` — Windows UIA-сборщик (ctypes/comtypes; optional import, graceful `UIA_UNAVAILABLE`); `core/agent_view_grid.py` — командо-независимый downscale в grid (чистая функция на bytes/RGB).
- `bin/agent_view.py` — CLI.
- `tests/test_agent_view.py` — unit/offline; `tests/fixtures/agent-view/*.json` — синтетические снимки (2 окна, 20 узлов, 3 дельты); `tests/test_agent_view_smoke.py` — optional Windows smoke (skip если нет UIA).
- `docs/nexus/AGENT-VIEW-R0.md`.
**Переиспользовать:** `docs/nexus/AUDIT-01.md` (термины observed/inferred/proved/predicted, VOI, TTL), `docs/prereg/NEXUS-01.md` (метрики SDR/TTR/O2D), формат журнала HSJ2/HSJ3 только как ссылку (Agent-View ничего не пишет в журнал без явной команды; события можно сериализовать в JSONL для будущего anchor). Не создавать второй TaskBoard/журнал/policy-слой.

## 5. Формат данных (черновик, для ревью аудиторов)
```json
{
  "schema": "herness.agent-view.v1",
  "snapshot_id": "av-<hash8>", "seq": 12, "at_monotonic_ms": 123456, "ttl_ms": 1000,
  "window": {"hwnd": 197602, "pid": 1234, "title": "demo — text", "rect": [100,100,800,600]},
  "source": {"uia": true, "grid": false, "ocr": false, "detail": "auto"},
  "nodes": [
    {"id":"n1","parent":null,"kind":"window","name":"demo — text","bounds":[100,100,800,600],"state":{"enabled":true,"offscreen":false},"actions":[],"evidence_class":"observed","confidence":1.0,"source_layer":"uia"},
    {"id":"n2","parent":"n1","kind":"text_field","name":"Имя","value_provided":true,"bounds":[120,160,300,24],"state":{"enabled":true,"has_focus":true},"actions":["set_value"],"evidence_class":"observed","confidence":1.0,"source_layer":"uia"}
  ],
  "deltas": [{"seq":12,"at":123456,"type":"value_changed","node_id":"n2","before":"A","after":"AB","evidence_class":"observed"}],
  "unknowns": [{"node_or_area":"canvas[200,200,300,200]","what":"no UIA descendants","evidence_class":"unknown","suggested_probe":"grid+ocr"}],
  "limits": {"max_nodes":500,"max_bytes":65536,"hit":false}
}
```
Правила: `value` только если не пароль и не пустой; `name` из UIA; `bounds` в screen DIP; `evidence_class` ∈ observed/inferred/proved/predicted/unknown; `confidence` для UIA = 1.0 по факту присутствия (не истинность смысла), для OCR = score, для inferred — <1; `ttl_ms` по умолчанию 500–1000; повторный снимок при неизменном состоянии даёт пустые дельты (детерминизм).

## 6. API (Python, эскиз)
```python
class AgentView:  # core/agent_view.py
    @staticmethod
    def make_snapshot(raw_tree: dict, window: dict, *, seq: int, at_ms: int, detail: str = "auto") -> dict
    @staticmethod
    def canonical_json(snapshot: dict) -> str
    @staticmethod
    def validate(obj: object) -> None  # typed errors
    @staticmethod
    def diff(prev: dict, cur: dict) -> dict  # deltas only
    @staticmethod
    def query(snapshot: dict, role: str | None = None, name_contains: str | None = None, area: tuple|None = None) -> list[dict]
```
CLI: `agent_view.py list-windows`, `snapshot --hwnd N|active --detail auto --out X`, `diff --prev A --cur B`, `stream --interval-ms 400 --max-events 100 --out X.jsonl` (stop по лимиту; не бесконечный цикл). Коды ошибок: `UIA_UNAVAILABLE`, `WINDOW_NOT_FOUND`, `LIMIT_REACHED`, `SCHEMA_INVALID`, `TIMEOUT_PROVIDER`; exit ≠ 0 печатает typed code в stdout JSON + человеко-читаемую строку в stderr.

## 7. Нефункциональные требования
- **Размер:** типичный снимок окна — ≤16 КБ JSON (hard cap 64 КБ); дельта — ≤2 КБ; grid — ≤12 КБ. Метры: bytes, wall ms; бюджет сканирования p95 ≤200 мс (UIA), stream 400 мс интервал — <10% одного ядра.
- **Детерминизм:** одинаковый raw_tree → идентичный canonical_json (сортировка id); snapshot_id = sha256 prefix; без времени в hashed части, кроме `at_ms` (и он нормализуется).
- **Безопасность:** никаких value паролей; никакой записи/клика/фокуса/инъекций; только чтение. Вызов UIA-кликов не реализован. Не логировать приватные имена/title вне temp (в evidence маскировать).
- **Ошибки:** провайдер UIA упал → сохранить предыдущий снимок, пометить `stale=true`, `unknowns`; не считать элементы gone по таймауту.
- **Расширяемость:** `source_layer` и `evidence_class` — открытые enum-строки через schema; будущий ONNX-классификатор вставляется как ещё один `source_layer:"vision"` с confidence, не меняя формат.

## 8. План работ (разбить на независимые deliverables)
1. **Mock-first (lead/agent):** schema + dataclasses + canonical JSON + diff + query + unit tests на synthetic fixtures (20+ тестов), без Windows API. Оценка: S–M, 1–2 часа.
2. **UIA collector:** Windows ctypes/comtypes сборка UIA-дерева из активного/hwnd окна; soft fallback на `UIA_UNAVAILABLE`; smoke на собственном тестовом окне/блокноте в temp; маскирование паролей; лимиты. Оценка: M, 3–5 часов, требует проверки на Windows.
3. **Grid/OCR fallback:** PrintWindow → downscale → grid + optional Tesseract OCR; условно по `detail` и если UIA nodes < threshold; тесты на синтетических RGB-буферах; без OCR-биндингов — мягкий `OCR_UNAVAILABLE`. Оценка: M.
4. **CLI/stream/metрики:** команды + --metrics JSON; 3 повтора времени; payload bytes vs PNG размер; evidence JSONL. Оценка: S.
5. **Docs + NEXUS-01 hook:** `AGENT-VIEW-R0.md`, как A1 использует snapshot, какие метрики пишутся в benchmark results; схема `herness.agent-view.v1` заморожена; пример реального synthetic-снимка. Оценка: S.
6. **Независимый негативный тест (verifier):** (а) подменить node/добавить скрытый/парольный — должен быть отфильтрован/скрыт; (б) удалить узел без события → diff обязан показать `gone`, а не тихо; (в) истёк TTL → `stale`; (г) упал UIA → не выдумывать узлы, `unknowns`; (д) окно 0×0/свернуто → `WINDOW_NOT_FOUND`/empty scene с причиной. Оценка: S–M, отдельный исполнитель (verifier ≠ author).
**Ориентир бюджета:** MVP суммарно 1–2 дня одного разработчика; без сети, без GPU; риск: UIA на реальных окнах Windows может требовать pywin32/comtypes — проверить наличие в окружении; если нет — ctypes-обход UIA (`oleacc`/`IUIAutomation` через COM) или честно пометить Windows-smoke как непроверенный.

## 9. Приёмка (definition of done)
- [ ] `python -B -m unittest tests.test_agent_view -v` ≥90% зелёных, новая фича покрыта синтетикой; все ошибки типизированы.
- [ ] CLI `snapshot --window active --detail auto` на Windows возвращает валидный `herness.agent-view.v1`; размер ≤16 КБ (типично), p95 ≤200 мс, повторы детерминированы; smoke-лог с rc.
- [ ] `diff` корректен на 20+ synthetic парах (appeared/gone/moved/value/focus/enabled), TTL и stale покрыты тестами; no false gone.
- [ ] Пароль/скрытое поле не попадает в value; no clicks/writes/network/OCR-call by default.
- [ ] Метрики: bytes(view) vs bytes(640×360 PNG) на одном окне; рендер-время; число узлов UIA/OCR/grid; таблица в отчёте.
- [ ] Документ `docs/nexus/AGENT-VIEW-R0.md` + отчёт `lab/reports/T-<id>-agent-view.md`, evidence с sha256, честные limitations/NOT-CLAIMED.
- [ ] Проверка независимым reviewer (не автором): negative controls выше пройдены или зафиксированы как failing/UNKNOWN.
- [ ] Никаких live кликов по рабочему столу владельца и никаких сетевых вызовов; QF-hold/гейты не тронуты.

## 10. Открытые вопросы для аудита (что хочу от нескольких агентов)
1. Достаточно ли UIA как A1-канала для типичных Windows-приложений в вашем аудите; какие доли окон без UIA-дерева (Electron/canvas/UWP/игры)?
2. Какой минимальный канонический набор полей достаточен агенту для действий/навигации и не избыточен (role/name/bounds/actions/state — что убрать/добавить)?
3. Чем измерять «полноту» относительно эталона (UIA vs ручной список/planted perturbations) — precision/recall по элементам?
4. Порог, когда переключаться на grid/OCR (UIA nodes < N? доля canvas?), и стоимость OCR на CPU (Tesseract) — стоит ли или раньше маленькая ONNX-модель?
5. Какой формат дельт (JSON patch vs custom) лучше для модели с малым контекстом/токенами?
6. Как безопасно работать с активным окном владельца: какие данные маскировать до передачи агенту (title URL/имена файлов/пароли), политика неизменяемости?
7. Можно ли и как использовать это без установленного UIA (fallback на Win32 accessibility/`GetWindowText`/классический `EnumChildWindows`)?
8. Как встроить в существующий herness: нужен ли отдельный CLI-демон или достаточно on-demand snapshot+stream по запросу агента; кто вызывает — комнатный агент или host-сторона?

## 11. Честные границы и риски
- **Нет 100%**: скрытое состояние, сеть, canvas-приложения, анимации, dragging/промежуточные жесты не наблюдаются статичным снимком; `unknown` обязателен.
- **UIA медленный/зависающий** на тяжёлых окнах (может быть 0.5–2 с) — нужна блокировка/таймаут и stale-режим; локальный COM в отдельном потоке/процессе, не блокировать GUI.
- **Секреты:** value паролей и приватные названия не уходят в payload/log/evidence; маскирование — в collector, а не только в UI.
- **Токены:** JSON в модели всё равно стоит токенов (~1 токен/3–4 байта); фиксировать бюджет и усечение (top interactive + лимит), а не надеяться на «0 токенов».
- **Нейросеть** — будущий опциональный слой для незнакомых canvas-элементов; не часть MVP.
- **Совместимость:** разные Windows-версии могут менять UIA-имена/паттерны; пины и версии фиксировать в отчёте.

## 12. Артефакты и роли
- Разработчик (executor-code): `core/agent_view*.py`, `bin/agent_view.py`, unit-тесты, метрики; коммит только своих файлов.
- Проверяющий (executor-research/independent): негативные контроли/полнота/размеры/обход паролей; собственные evidence.
- Lead: ревью, приёмка по чек-листу §9, интеграция в бенчмарк NEXUS-01 (A1/A1+), отчёт о результатах владельцу.
- Никаких новых постоянных агентов/демонов; субагенты DSH живут только в рамках хода; данные — в `lab/tasks/T-<id>-evidence/`.
