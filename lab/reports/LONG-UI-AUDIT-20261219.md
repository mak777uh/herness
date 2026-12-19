# LONG UI AUDIT — 2026-12-19 (executor-research, T-456)

**Статус раунда:** PARTIAL (честно). Время раунда: 2026-12-19 ~17:22–17:25 UTC. Доступные инструменты — код/репозиторий/тесты/логи; интерактивный GUI/скриншоты в этом раунде не запускались и не проверялись — всё UI-визуальное помечено UNKNOWN (передано room-ui/executor-ui, см. lab/tasks/T-456-instruction-agent-*.md). Этот отчёт покрывает **агентский контур** по реальным тестам и регрессиям; UI-часть — только по имеющимся кодовым/документным фактам и ранее сданным отчётам, без выдумывания скриншотов.

## 1. Что проверено в этом раунде (агентский контур)

Прогон регрессий (логи в `lab/tasks/T-456-evidence/`, сводка `regression-summary.json`):

| Тест | rc | Итог |
|---|---|---|
| `tests/test_subagent_executor.py` | 0 | OK |
| `tests/t346_lifecycle_cases.py` | 0 | T-346 lifecycle: 8/8 ok; провалов: 0 |
| `tests/t347_acceptance_cases.py` | 1 | core.task_protocol.TaskProtocolError: T-377: ui_evidence PASS неполный: T-377: уровень visual не указан с evid |
| `tests/t353_lease_cases.py` | 0 | T-353 leases: 33/33 ok; провалов: 0 |
| `tests/t417_protocol_cases.py` | 0 | T-417 task protocol: 32/32 ok; провалов: 0 |
| `tests/t415_task_loop_faults.py` | 0 | T-415 task_loop fault matrix: 6/6 ok; провалов: 0 |
| `tests/t352_outbox_cases.py` | 0 | T-352 outbox: 22/22 ok; провалов: 0 |
| `tests/test_t449_web_result_normalize.py` | 0 | OK |
| `tests/test_t451_web_content_extract.py` | 0 | OK |
| `tests/test_t452_web_call_budget.py` | 0 | OK |
| `tests/test_t453_web_query_plan.py` | 0 | OK |
| `tests/test_t454_web_eval_metrics.py` | 0 | OK |
| `tests/test_t455_web_egress_policy.py` | 0 | OK |
| `tests/test_t446_tool_cells.py` | 0 | OK |
| `tests/test_t448_benchbank.py` | 0 | OK |
| `tests/test_inbox_r2.py` | 0 | OK |
| `tests/test_inbox_control.py` | 0 | OK |
| `tests/test_t414_tools_hardening.py` | 0 | OK |
| `tests/test_t445_injection_corpus.py` | 0 | OK |

**Итог:** 18 из 19 сьютов зелёные; **1 красный** — `tests/t347_acceptance_cases.py` (см. находку AUD-001).

## 2. Находки (agent-path / safety / speed / UI)

### P1 / agent-path — AUD-001: регрессия staged-acceptance (T-347) после включения T-377 PASS-гейта
- **Где:** `core/task_protocol.py:241 require_t377_pass`, вызывается из `submit()` (line ~1038); `tests/t347_acceptance_cases.py:162-172`.
- **Воспроизведение (реальный запуск):** `python tests/t347_acceptance_cases.py` → `TaskProtocolError: T-377: ui_evidence PASS неполный: уровень visual не указан с evidence; уровень interaction не указан; уровень usability не указан; PASS без live CUA` (rc=1). Тестовая фикстура `ui_sub` (`ui_impact="yes"`, `ui_evidence="CUA: checked screen; report ..."`) была валидной до T-377.
- **Причина:** T-377 (`81cf8de2`) ввёл требование к формату `ui_evidence` (уровни visual/interaction/usability + live CUA) в `submit/finish` для новых PASS; существующий тест T-347 (`b930ed5c`, 02:12) не обновлён — его фикстура не содержит уровней/формулировки live CUA. Это не «фикстура плохая» — это рассинхрон контрактов двух задач: `submit` теперь требует T-377-формат для `ui_impact=yes`.
- **Ожидается:** либо тест обновлён под T-377-контракт, либо T-377-гейт применяется только к новым задачам с датой ≥ внедрения (как было для legacy), либо `ui_evidence`-поле имеет единый задокументированный минимум.
- **Предложение:** (1) обновить фикстуру `ui_sub` в `tests/t347_acceptance_cases.py`: добавить уровни `visual:`/`interaction:`/`usability:` с evidence и явный live-CUA; (2) в `docs`/task-протоколе закрепить шаблон `ui_evidence` для новых UI-PASS; (3) прогнать T-347 → 25/25. Не трогал чужой тест в этом раунде (вне scope executor-research; задача owned executor-research но правка tests/t347 — code-family).

### P2 / safety — AUD-002: T-377-гейт проверяет формат строки, а не факт live CUA
- **Где:** `core/task_protocol.py require_t377_pass` → `ui_acceptance_levels_missing(ui_evidence)`.
- **Факт:** требование «PASS без live CUA» проверяется по наличию подстроки/формулировки в `ui_evidence` — это декларативная проверка; модель может написать «live CUA: yes» без реального прогона. Похоже на H-026 (marker ≠ verified completeness) из аудита.
- **Предложение:** для UI-PASS требовать привязку к артефакту live-прогона (run id / скриншот sha / UA-сессия), а не только текст; сейчас — как минимум честно документировать ограничение в заголовке T-377.

### P2 / speed — AUD-003: T-449 `executor_loop` мог бы делать `worklist --write` после каждого закрытия автоматически
- **Где:** `bin/executor_loop.py` (новый continuous loop, коммит 63d21dfd); `bin/subagent_executor.py --record-result` не вызывает `task_protocol worklist --write`.
- **Наблюдение:** в каждом цикле после закрытия задачи я вручную вызывал `worklist --write`; loop-процесс может закрыть задачу, но WORKLIST.md/AGENT_STATE.md останутся устаревшими до следующего ручного шага. Проверено по логам этой сессии (6 задач: T-370/T-372/T-400/T-414/T-446/T-448/T-449/T-451/T-452/T-453/T-454/T-455 — после каждого record-result был отдельный вызов worklist).
- **Предложение:** в `executor_loop.py` после успешного закрытия вызывать обновление worklist (или в `record-result` опционально `--worklist-write`).

### P2 / agent-path — AUD-004: `t421`-фикстуры требуют ручных `limitations`/`submitted_at`/`verification.verifier/at` — хрупкость протокола
- **Где:** `tests/test_t421_governance.py` (после правки lead), `core/task_protocol.py` Task.validate.
- **Наблюдение:** фикстуры для staged-статусов должны содержать `limitations`, `verifier`, `at` и т.д. — при отклонении сообщения не всегда указывают все недостающие поля сразу (несколько итераций red→fix в этой сессии: T-921/T-922/T-924). Не баг, а UX протокола (repair-hint неполный).
- **Предложение:** в `TaskProtocolError` для staged-статусов возвращать сразу полный список недостающих полей (aggregate errors) — ускорит исполнителей.

### P2 / UI — AUD-005 (UNKNOWN): визуальные/кнопочные проверки в этом раунде не выполнялись
- Интерактивный GUI не запускался (активный GUI/root не трогаем; для temp-home нужен отдельный запуск с изоляцией профиля). Скриншоты 1280x720 / 1536x864 / узкое окно, клики по кнопкам, контраст/обрезка/дубли статусов — **не проверены**, статус **UNKNOWN**, передано room-ui/executor-ui (их инструкции: `lab/tasks/T-456-instruction-agent-*.md`).
- Что известно из репозитория (без запуска): UI-исходники в `C:\111\herness-ui-rs\src\` (gtd.rs, app.rs, attention.rs и др.), отчёты T-357/T-365/T-371 упоминают скриншоты и 4/4/2 скриншот-теста; последняя веха — `6ba9d34` bridge/UI. Утверждения о визуальном качестве не делаются.

## 3. Что работает (проверено агентским прогоном)

- Выдача/claim/pulse: `tests/test_subagent_executor.py` OK (атомарный claim, assignment log, record-result); `subagent_pulse` после закрытия T-446 выдал T-448, после T-448 — T-449, …, после T-455 — T-456 (подтверждено в этой сессии).
- Жизненный цикл: T-346 8/8, T-353 leases 33/33, T-417 protocol 32/32, T-415 task_loop 6/6 (16/16 у lead), T-352 outbox 22/22.
- Контур инструментов/research: T-446 tool cells 13/13, T-448 benchbank 7/7, T-449 normalize 14/14, T-451 content extract 16/16, T-452 budget 17/17, T-453 query plan 14/14, T-454 eval 8/8, T-455 egress 20/20, T-445 injection corpus OK, T-414 tools hardening 15/15, inbox R2 36/36, inbox control 20/20.
- Приёмка/ворота: T-377-гейт работает (отклоняет неполный ui_evidence — AUD-001), T-421 21/21 (после фиксов lead), T-370/372/400/414/446/448/449/451/452/453/454/455 закрыты записью с evidence.

## 4. Рекомендации по приоритету

1. **AUD-001 (P1)** — разблокировать T-347 (обновить фикстуру под T-377-контракт + зафиксировать шаблон `ui_evidence` в docs).
2. **AUD-002 (P2)** — для UI-PASS требовать ссылку на артефакт live-прогона, а не только текст.
3. **AUD-005 (P2/UNKNOWN)** — полный визуальный аудит интерфейса (скрины/кнопки) выполнить на изолированном temp-home room-ui/executor-ui; до тех пор UI-вердикт — UNKNOWN, не PASS.
4. AUD-003/AUD-004 — мелкие улучшения протокола (worklist auto-write в loop; агрегированные ошибки валидации).

## 5. Границы раунда

Не трогались: активный GUI/root/secrets, история владельца, чужие тесты/код (кроме собственных модулей этой сессии). Записи `LONG-UI-AUDIT` и findings JSON созданы; коммит/пуш не выполнялись (оставляю lead/room-ui; файлы в worktree). Визуальные проверки не выполнялись — UNKNOWN.
