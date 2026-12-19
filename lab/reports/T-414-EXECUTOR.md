# T-414 — GrepTool deny policy parity + bounded reads/regex time + webfetch server clamp (executor-research)

Дата: 2026-12-19. Verdict: **PASS** (scoped slice, F-03/F-22; wide audit 19.12; no new powers).

## Что изменено

- `core/tools.py::GrepTool` (F-03):
  - общая `_denied(path)` теперь применяется к каждому кандидату `rglob` ДО открытия: `.env` (корневой и вложенный `sub/.env`), `credentials.yaml`, `.secrets/*`, `*.key` и т.п. не читаются и не называются в выдаче — паритет с `ReadTool` (тот же `secret path denied`); symlink/junction, резолвящийся в deny/вне корня, отбрасывается (`_denied_parts`).
  - bounded reads: потоковое чтение строк с бюджетами `MAX_READ_BYTES=2 MiB` на файл / `MAX_TOTAL_BYTES=16 MiB` на вызов / `MAX_LINE_CHARS=4096`; при исчерпании — маркер `... (обрезано по лимиту байтов)`, не тихий короткий ответ.
  - caller caps: `max_results` из аргументов модели может только УМЕНЬШИТЬ настроенный потолок (`GrepTool(max_results=120)`; 100000 → 120 строк с маркером «лимит результатов … найдено не всё»); мусорный тип → exit 2. `glob` ограничен длиной/запретом `/ \ ..`; пустой/слишком длинный шаблон и вложенность >20 отвергаются (exit 2).
  - bounded regex time: честно — Python `re` не прерывается изнутри, а поток с застрявшим `(a+)+$` держит GIL и вешает сам вызов (воспроизведено: deadline проверка после `re.search` не спасает). Поэтому backtracking-опасные шаблоны (количественные группы, отрицательные классы — консервативно) отвергаются ДО исполнения типизированным exit 2 `backtracking_risk`; обычные шаблоны идут inline с проверкой `deadline` между строками (исчерпанный бюджет → типизированный частичный результат `обрезано по времени …`). Это не полноценный regex-timeout, а fail-closed отказ опасных классов — отражено в limitations.
  - `ReadTool` (F-03): `limit` из модели не может превысить настроенный cap (`clamp_limit`, ≤1000 строк) + байтовый бюджет `MAX_READ_CHARS=256 KiB` на вызов с маркером; потоковое построчное чтение вместо полного `read_text`.
- `core/webfetch.py` (F-22):
  - экспортирует `MAX_FETCH_BYTES=1_000_000` (единый серверный потолок из `net_security`), `clamp_timeout` (≤60 c, default 20 c), `_read_bounded` — чтение ограниченными чанками `READ_CHUNK_BYTES=64 KiB` до `min(clamp(max_bytes), MAX_FETCH_BYTES)` +1, никогда не `response.read(10^12+1)`; HTTP-error body ≤16 KiB.
  - `core/tools.py::ToolRouter.dispatch('fetch')`: model-supplied `max_bytes`/`timeout` только запрос — серверный clamp (`clamp_max_bytes` → 1_000_000, `clamp_timeout`). `read_file` limit clamped.

## Evidence (rc)

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python lab/tasks/T-414-evidence/repro.py` до фикса → `repro-before.txt` | 0 | GrepTool вернул `API_KEY=supersecret-env-value` и `password: supersecret-yaml-value`; max_results=100000 дал 300 строк; ToolRouter передал `10**12` в `webfetch.fetch` (- F-03/F-22 подтверждены синтетически) |
| 2 | `repro.py` после фикса → `repro-after.txt` | 0 | `GrepTool reads .env? False | reads credentials.yaml? False`; max_results=100000 → 121 строк (120 + маркер); `MAX_FETCH_BYTES present: True`; ToolRouter → 1000000 |
| 3 | `python tests/test_t414_tools_hardening.py` → `unittest-t414.log` | 0 | **15/15 OK** |
| 4 | `python tests/test_tools.py`, `test_webfetch.py`, `t395_net_security_cases.py` | 0/0/0 | 6/6, 6/6 (loopback), 23/23 |
| 5 | регрессии `test_capabilities` 4/4, `test_live` 7/7, `test_report` 5/5, `test_m1_journal`, `test_devmode_r0`, `test_loop_flail` 4/4, `ask_user_cases` 28/28, `plan_cases` 35/35 | 0 | логи `reg-*.log`, `test-*.log` |

sha256 ключевых файлов — в `lab/tasks/T-414-result.json` (`core/tools.py`, `core/webfetch.py`, тесты, логи).

## Честный ход отладки

- First test run hung (>2 min) на `(a+)+$`: `re.search` внутри одного вызова не прерывается, а попытка запустить его в дочернем потоке заблокировала `threading.start()` (GIL у застрявшего потока). Вывод: inline-timeout недостижим для backtracking-паттернов — принят fail-closed отказ (`backtracking_risk`, exit 2) + deadline между строками; тест переписан на «отказ быстрый, exit 2, без секрета» и достижимый путь `обрезано по времени` через крошечный бюджет.
- `ReadTool` байтовый бюджет введён по итогам теста: строковый cap 400 держал вывод ограниченным, но для одной огромной строки бюджет теперь явный (256 KiB + маркер).

## Границы / что не доказано

- Regex-timeout: не универсальный таймаут Python `re`; опасные классы отклоняются эвристикой (может быть консервативной — обычные шаблоны продолжат работать, некоторые безопасные с `(`+квантором отвергнутся с понятным кодом 2). ReDoS через нераспознанный класс остаётся теоретически возможным — отмечено.
- Проверка deny — по пути до открытия, не по содержимому; файл с другим именем внутри разрешённого пути, содержащий секреты, политикой `_denied` не покрывается (та же политика, что у `ReadTool`).
- `ListTool` не менялся (вне F-03/GrepTool scope), кроме того, он уже использует `_denied(base)`.
- Сетевых внешних вызовов нет (только loopback в тестах); мыши/GUI/секретные значения прод-окружения не использовались; synthetic-секреты в temp-каталогах удалены по окончании тестов (tempfile.mkdtemp).
- Правки — только `core/tools.py`, `core/webfetch.py`, новый тест и evidence; чужая untracked-работа (`bin/web_search_r0.py` и др.) не трогалась.
