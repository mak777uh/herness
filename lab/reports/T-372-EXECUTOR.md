# T-372 — Inbox R2 control fast-path + meta-notes owner-gate + noise/debt hygiene (executor-research)

Дата: 2026-12-19. Исполнитель: executor-research. Verdict: **PARTIAL** — R0 pure shadow-контракт реализован и протестирован (20/20 + регрессии T-370 36/36 и probe 8/8); runtime-эффект на реальный диспетчер/lease/UI и персистентный `conversation/answered` в `gtd.json` не делались (вне R0-slice, отдельные owner-gated шаги).

## Что сделано

| Компонент | Где | Проверка |
|---|---|---|
| Capture-time routing (control meta noise ordinary; owner/top-level only) | `core/inbox_control.py::route_capture` | 20 unit-тестов: control→`fast_path:true, executed:false, atom_kind:null`; meta→`meta_note_owner_gate` (`pending_owner_decision`, `applied:false`; owner decision only records `owner_approved/rejected`, non-owner decision ignored); noise→`conversation_noise`; ordinary→splitter |
| Shadow control effect (T-365 `SchedulerState`) | `core/inbox_control.py::shadow_control_effect` | без lease: `Dispatch → Listen`, фаза `stopped_for_owner_decision`; с активным lease: `Listen(owner_present) → Listen(stopped)`, lease отозван (generation 2→3), late heartbeat old gen = False; исходное состояние не мутировано; все 3 control-команды; already-stopped остаётся stopped; обычный текст не трогает selector |
| Noise outcome (raw always kept) | `core/inbox_control.py::noise_outcome` | `conversation/answered`, `raw_kept:true`, `clears_working_set:true`, `creates_task_or_note:false`; привет+задача, non-owner, атомы — не noise |
| Debt summary (aging numbers) | `core/inbox_control.py::debt_summary` | 2 open (1 new 60s, 1 needs_context 26h): total_open=2, undecided=1, needs_context=1, requires_you=1, undecided_age_max_s=93660, stale=1, eternal=0 — read-only (данные T-370 gate) |
| Доки | `docs/INBOX-R2-CONTROL-R0.md` | контракт/границы |

## Evidence (rc и sha256)

| # | Команда/артефакт | rc | Результат | sha256 |
|---|---|---|---|---|
| 1 | `python tests/test_inbox_control.py` → `lab/tasks/T-372-evidence/unittest-inbox-control.log` | 0 | Ran 20 tests, OK | см. summary |
| 2 | `python tests/test_inbox_r2.py` (регрессия T-370) → `regression-inbox-r2.log` | 0 | Ran 36 tests, OK | — |
| 3 | `python bin/gate_probe.py --profile inbox` → `regression-gate-probe-inbox.txt` | 0 | recall 8/8=1.000, control stop PASS, verdict PASS | — |
| 4 | `python lab/tasks/T-372-evidence/run_evidence.py` → `summary.json`, `run-evidence.log` | 0 | демо-матрица: «стоп»/«отмени»/«смени приоритет» → `Dispatch→Listen`, lease revoked; «привет, как дела?» → `conversation_noise`; «теперь триаж не нужен» → `meta_note_owner_gate`; «Сделать обзор» → ordinary (selector без изменений) | см. summary |

Полные hashes: `lab/tasks/T-372-evidence/summary.json` (ключ `sha256`): `core/inbox_control.py` `4dcdc66c…`, `tests/test_inbox_control.py` `a5870b67…`, `docs/INBOX-R2-CONTROL-R0.md` — в result JSON.

## Red→green в ходе работы (честно)

- Первый прогон `tests/test_inbox_control.py`: 12/20 — ошибки были в тестовых ожиданиях T-365 (активный lease даёт `Listen(owner_present)`, `background_slice_running`/`stopped` не дают Dispatch) и в порядке правил: «Отмени правила триажа» сначала ловилось как control. Исправлено в модуле и тестах: meta-проверка теперь ДО control; control — только целиком сообщение или закрытая команда; owner-decision учитывается лишь с `owner=="owner"`; audit-канал/атомы — данные.
- «привет, как дела?» изначально не распознавалось noise (regex не допускал хвост small talk) — исправлено и покрыто тестом.

## Границы / что не доказано

- **Runtime не подключался**: `bin/task_dispatch.py`, UI, host leases, воркеры и `gtd.json` не тронуты; остановка — только теневая проекция `SchedulerState` из T-365 (существующий pure shadow модуль, не изменён — hash в summary). Настоящий kill/revoke живых lease и эффект на реальный диспетчер — отдельный owner-gated шаг (T-365/T-372 runtime).
- p95 revoke ≤ quantum — не измерялось (нет runtime-сэмплов); переход in-memory O(1), но это не подтверждение порога.
- Детекторы — regex-эвристики закрытого словаря control и planted-набора meta/noise, не семантический классификатор.
- Персистентный исход `conversation/answered` в `gtd.json` (новый outcome enum в Rust-сторе/UI) не реализован — `noise_outcome` возвращает только контракт-запись.
- Prompt-injection из не-owner канала → `injection_suspected`, `executed:false`, данных-атом не создаётся; новых полномочий/LLM/сети/авто-экшенов нет. Секреты/sealed/root/GUI/доска не тронуты.

## Файлы (scope)

`core/inbox_control.py`, `tests/test_inbox_control.py`, `docs/INBOX-R2-CONTROL-R0.md`,
`lab/tasks/T-372-evidence/*`, `lab/reports/T-372-EXECUTOR.md`, `lab/tasks/T-372-result.json`.
