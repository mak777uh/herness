# T-370 — Inbox R2 conservation gate + planted-defect probe + metrics (executor-research)

Дата: 2026-12-19. Исполнитель: executor-research. Задача: Inbox R2 conservation gate + planted-defect probe + metrics
(inbox_check / gate_probe inbox profile). Verdict: **PARTIAL** — read-only audit-слой реализован и протестирован;
runtime control stop (реальный диспетчер/lease/UI) и пороги латентности не делались (T-372/T-365 runtime, prereg).

## Что сделано (минимальный срез, без новых полномочий)

| Компонент | Файл | Проверка |
|---|---|---|
| Conservation gate (`raw→atoms→decisions→refs→derived state`) | `core/inbox_r2.py` (+ `core/inbox_r2_legacy.py`) | 22+ unit-кейса; T-357 фикстура balanced (`orphan=0`) |
| CLI `inbox_check --check gtd.json` (read-only) | `bin/inbox_check.py` | rc=0 fixture, rc=1 на legacy live (см. ниже); файл не изменён (sha until после) |
| Planted-defect probe | `bin/gate_probe.py --profile inbox` (9 проб: 8 planted + metrics baseline) | recall **8/8 = 1.000**, control stop PASS, круг обычных `PROBES` не тронут (37) |
| Metrics | `core/inbox_r2_metrics.py` | orphan=0, undecided_age_max, fallback_share, needs_context_share; p95/replay только из переданных сэмплов, иначе `null` |
| Shadow control view | `core/inbox_dispatch.py` | сид: `Dispatch → Listen`, фаза `stopped_for_owner_decision`, состояние вызывающего не мутировано, `executed=false` |
| Tests | `tests/test_inbox_r2.py` | **36/36 OK** (`unittest-inbox-r2.log`) |
| Docs | `docs/INBOX-R2-GATE.md` | контракт, раскладка legacy, границы |

## Evidence (все команды с rc)

| # | Команда / артефакт | rc | Результат | sha256 |
|---|---|---|---|---|
| 1 | `python tests/test_inbox_r2.py` → `lab/tasks/T-370-evidence/unittest-inbox-r2.log` | 0 | Ran 36 tests, OK | `771105a7…` |
| 2 | `python bin/gate_probe.py --profile inbox` → `lab/tasks/T-370-evidence/gate-probe-inbox.txt` (+ `--json` → `.json`) | 0 | recall 8/8=1.000; control stop PASS (shadow, read-only); verdict PASS | txt `a4991975…`, json `a4f9bc99…` |
| 3 | negative control: gate monkeypatched «слепой» → `lab/tasks/T-370-evidence/negative-control.txt` | 1 | recall 0/3=0.000, verdict FAIL (проба умеет краснеть) | `c2dc42d3…` |
| 4 | `python bin/inbox_check.py --check lab/tasks/T-357-evidence/fixture-gtd-r1-t357.json --now 2026-12-19T04:00:00Z` → `inbox-check-t357-fixture.json` | 0 | ok=true, layout envelopes, orphan=0, undecided_age_max=17400 s, fallback_share=0, needs_context_share=0 | `1f43a6a4…` |
| 5 | `python bin/inbox_check.py --check %LOCALAPPDATA%\herness-ui\data\gtd.json --now 2026-12-19T09:20:00Z` → `inbox-check-live-readonly.json` | 1 | live T-340 legacy: layout `t340_no_raw_on_disk`, 2 items / 2 decisions / 0 raw_messages → 2 × `lost_raw` (raw есть только после Rust normalize_legacy из text при загрузке). **sha256 файла до и после совпадают** (`1eed35d7…`) — read-only | `95a3f3a2…` |
| 6 | `python lab/tasks/T-370-evidence/run_evidence.py` → `summary.json`, `run-evidence.log` | 0 | консолидация 1–6: unittest 36/36, probe 8/8, blind 0/3, live unchanged=true, shadow Dispatch→Listen | `70c78d7f…`, `7fd23ccc…` |
| 7 | `python tests/test_gates_readonly.py` → `test-gates-readonly.log` | 0 | 9 checks, 0 failures (обычный `gates` не зовёт probe-runner; mutation runner ловит/краснеет как раньше) | `c9ecccc6…` |
| 8 | `python tests/test_gates_w11.py` → `test-gates-w11.log` | 1 | 15/16: **1 unrelated pre-existing** `claims disposable` failure (`verify_claims --fast: C-0001: Python`) — не связан с T-370, не трогал | `c41e5f01…` |

Исходники: `core/inbox_r2.py` `f650cb0e…`, `core/inbox_r2_legacy.py` `c113e119…`, `core/inbox_r2_metrics.py` `5e534778…`,
`core/inbox_dispatch.py` `78dbea05…`, `bin/inbox_check.py` `ef055b4f…`, `bin/gate_probe.py` `8ede30a9…`,
`tests/test_inbox_r2.py` `967cb636…`, `docs/INBOX-R2-GATE.md` `30c6281f…`, `research/outputs/gate-probes-inbox.txt` `104e8288…`.
Полные hashes — в `lab/tasks/T-370-evidence/summary.json` (ключ `sha256`).

## Честный ход baseline / prereg

- Первый прогон probe: 7/8 — ошибка была в **ожидании теста** (`in-b` должен стать `triaged`, а тест ждал `reference`); исправлено ожидание теста, не ослаблен гейт.
- Первое сравнение с live T-340: гейт помечал T-340 как legacy T-357 из-за того, что `Rust normalize_legacy` копирует raw только при загрузке. Это было исправлено явно (3 layout: `envelopes`, `legacy_t357_items_only`, `t340_no_raw_on_disk`; T-340 ⇒ `lost_raw`, честно), плюс устранён дубль `lost_raw` на один item.
- Пороги (`lab/tasks/T-370-evidence/prereg.md`) объявлены ПОСЛЕ baseline: orphan=0, recall 100% на planted-наборе, control stop обязателен; undecided_age_max — параметр T (окно по умолчанию 24 ч только для сканера); fallback_share/needs_context_share и latency-пороги **не порогируются** до прод-baseline; p95 `null` без телеметрии; replay — наблюдение.

## Что доказано / что нет (границы)

- Доказано (offline, синтетика + T-357 фикстура): гейт ловит структурные дефекты (lost raw/removed or emptied atom, orphan decision, orphan parent, atom без конверта, duplicate envelope/source id, raw mismatch, stale/eternal pending, derived-state mismatch, enum/author/why/refs, invalid root/schema), пропускает balanced данные, read-only (объект и файл не меняются).
- Доказано: `gate_probe --profile inbox` умеет краснеть (blind-gate negative control rc=1, recall 0/3) и зеленеет на гейте.
- **Не доказано / не сделано:** control stop в `core/inbox_dispatch.py` — теневая проекция `SchedulerState` (T-365), она не отзывает lease и не останавливает `bin/task_dispatch.py`, UI или воркеров; real runtime kill — T-372/T-365 (отдельная owner-gated задача). Детекторы injection/meta-note — regex-эвристики для пробных сценариев, не enforcement и не семантический классификатор. Гейт ловит структурную потерю, не семантическую MISROUTING. Live telemetry отсутствует: `reply_latency_p95`/`revoke_latency_p95` — `null`, пороги `≤ квант` не выдумывались.
- Live `%LOCALAPPDATA%\herness-ui\data\gtd.json` не изменялся (sha до=после); legacy-дефицит `raw` в старых T-340 записях остаётся (миграция — вне scope, владелец store/UI).
- Секреты, sealed/accept/gates, активные root/GUI, доска/чужие assignment не трогались. `worklist --write` выполнен через протокол.

## Файлы (scope)

`core/inbox_r2.py`, `core/inbox_r2_legacy.py`, `core/inbox_r2_metrics.py`, `core/inbox_dispatch.py`,
`bin/inbox_check.py`, `bin/gate_probe.py` (inbox profile additive), `tests/test_inbox_r2.py`,
`docs/INBOX-R2-GATE.md`, `research/outputs/gate-probes-inbox.txt`, `lab/tasks/T-370-evidence/*`,
`lab/reports/T-370-EXECUTOR.md`, `lab/tasks/T-370-result.json`.
