# T-460 — P2 web_search Q18: live-smoke gate + record/replay harness split (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure `core/web_test_gate.py` + `tests/test_web_live_gating.py`; **8/8 OK**; живая сеть не вызывалась (sentinel `live_fn`).

## Сделано (`core/web_test_gate.py`)
- **`check_live_gate(argv, env) -> GateDecision`**: affirmative-only — live разрешён ТОЛЬКО при `HERNESS_WEB_SMOKE=1` (точно «1», не yes/true/0) **И** наличии `--allow-live` в argv; иначе `allowed=False, status="skipped", skipped=True` и reason `live-smoke-skipped: missing HERNESS_WEB_SMOKE=1 and/or --allow-live` (указываются конкретные недостающие условия), `env_set`/`flag_set` фиксируются, `as_dict()` schema `herness.web-test-gate.v1`.
- **`run_live_or_skip(argv, live_fn, env, record=None)`**: по умолчанию **никогда не вызывает** `live_fn` — возвращает `{status:"skipped", skipped:true, executed:false, reason, gate}` и дописывает в `record["runs"]` запись причины; `live_fn` вызывается единственный раз, когда выполнены оба условия (и только тогда `executed:true`); результат/исключение → `passed/failed` + остаётся в record.
- **`Recorder.add/save_records/load_records`**: JSONL-записи `{schema,url,status,content_type,charset,peer,body_b64,sha256}`; `save_records` валидирует ВСЕ записи (schema/url/body_b64/sha256) до открытия файла (атомарный отказ `bad-record` — файл не создаётся при ошибке), `load_records` — `replay-missing` для отсутствующего файла, `replay-corrupt` для битой строки/JSON, `replay-tampered` при подмене body (sha не совпал).
- **`ReplayTransport`**: отдаёт ТОЛЬКО записанные байты; на неизвестный URL — typed `GateRefusal("replay-missing", "…refusing (no live fallback)")`, никогда не ходит в сеть; `record_then_replay(responder, urls, path)` — локальный stub → запись → реплей → побайтовое сравнение.
- **StubTransport остаётся test-only**: тест сравнивает `Fetch.body` из `StubTransport` с реплеем; локально `Policy`/DNS stub (`_stub_dns`), без сети.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_web_live_gating.py` → `lab/tasks/T-460-evidence/unittest-t460.log` | 0 | **8/8 OK**: default skip с reason; requires both env&flag (env-only/flag-only/`0`/`yes` → skip; exact 1+flag → allowed); run_live_or_skip default never calls live_fn (calls=0), skipped runs записаны (4 runs: skipped/skipped/skipped/passed); record/replay equal; replay-missing no fallback (+absent file); corrupt/tampered record typed (`replay-corrupt`, `replay-tampered`); save refuses wrong sha and creates no file; StubTransport Fetch.body == replay bytes |
| 2 | sample → `sample-gate.json` | — | default allowed=false reason `live-smoke-skipped: missing HERNESS_WEB_SMOKE=1 and --allow-live`; both allowed=true; replay equal=true |

sha256 — `lab/tasks/T-460-evidence/summary.json`.

## Честный ход
- Первый прогон 6/8: `save_records` открывал файл «w» до валидации → при bad sha оставался пустой файл; исправлено: валидация всех записей заранее, файл создаётся только после проверки. Тест `StubTransport` использовал 93.184.216.34, а `_stub_dns` для duckduckgo возвращает 40.114.177.156 → use `_stub_dns(url)[0]` (реальный stub DNS policy, сеть не используется).

## Границы
- Pure helper + тесты; не подключён к `wsr0`/`Broker` live path — только новые модули; реальный live smoke не запускался (и не должен без явного opt-in владельца). `live_fn` — инъектируемый sentinel; разрешающая ветка выполняет что даст вызывающий, сам helper сеть не вызывает.
- Record/replay — only bytes + status/content-type; redirect chain/peer восстанавливается из записи отдельно (не моделируется в `ReplayTransport`); «запись» sha защищает от случайной порчи, не подпись.
- `save_records` перезаписывает файл целиком при вызове (это record-файл, не append-only provenance; для provenance — T-459).
