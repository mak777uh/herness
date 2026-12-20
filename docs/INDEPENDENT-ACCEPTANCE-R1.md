# INDEPENDENT-ACCEPTANCE-R1 — разделение submit / verify / accept (T-347)

**Статус:** дизайн + минимальный реализованный срез протокола. UI не меняется (`ui_impact=no`); старые задачи и `finish()` совместимы. Решение принято по `docs/AUTONOMY-AUDIT-R0.md` §2: исполнитель больше не может сам объявить свою работу принятой в новом контуре.

## Проблема

`core/task_protocol.py::TaskBoard.finish()` одним вызовом исполнителя переводит задачу в `done` с его же вердиктом. Это смешивает **сдачу работы**, **независимую проверку** и **приёмку**. Аудит требует отдельных состояний и ролей, при этом сохранить старые задачи/тесты/контракты.

## Состояния и переходы

Существующие статусы (`open, claimed, running, review, done, blocked`) остаются валидными. Новый staged-контур добавляет:

```
OPEN → CLAIMED → (RUNNING) → SUBMITTED ──verify PASS──→ VERIFIED ──accept──→ ACCEPTED (терминальное)
                                  │                         └─verify FAIL / reject→ REJECTED (терминальное)
                                  ├─verify NEEDS_REVISION→ NEEDS_REVISION ──submit──→ SUBMITTED
                                  └─verify FAIL──────────→ REJECTED (терминальное)
```

- **SUBMITTED** (`submitted`): исполнитель = `task.owner` сдал пакет: verdict, evidence, limitations; задача ещё не закрыта, `finished_at` пуст, `acceptance_record` пуст.
- **VERIFIED** (`verified`): независимый верификатор (не `task.owner`) дал `outcome=PASS` и собственную evidence; это ещё не принятие.
- **ACCEPTED** (`accepted`): уполномоченный accept-актор принял; терминальное состояние (наравне с legacy `done` для `next_task`/зависимостей).
- **NEEDS_REVISION** (`needs_revision`): верификатор вернул на доработку с note+evidence. Владелец может снова `submit`; старая verification-запись при новом submit сбрасывается (истории раундов в этом срезе нет).
- **REJECTED** (`rejected`): `verify(... outcome=FAIL)` — терминальное; `finished_at` проставлен, verification-запись сохранена. Acceptance-уровень reject в API этого среза не выделен (rejected уже достижим через verifier FAIL).
- **BLOCKED** (`blocked`): существующий статус с вопросом владельцу; поведение не менялось.
- **DONE** (`done`): legacy-терминал. `finish()` сохранён для обратной совместимости старых задач/тестов; он не участвует в новом маршруте. Новые задачи следует вести через `submit → verify → accept`.

`ACTIVE_STATUSES` не расширялись: `needs_revision` — возвращённое владельцу состояние вне автоматического цикла; `task_loop` и автоматический `finish()` не подключены к staged-контуру в этом срезе.

## Роли и полномочия

| действие | кто | ограничение |
|---|---|---|
| `submit(task, owner, result)` | `task.owner` | только из `claimed/running/review/needs_revision`; не закрывает задачу |
| `verify(task, verifier, result)` | независимый верификатор | `verifier != task.owner`; исход `PASS`/`FAIL`/`NEEDS_REVISION`; своя непустая evidence; PASS требует success-команду/тест/CI rc=0 или file/report с sha256; FAIL/NEEDS_REVISION требуют note |
| `accept(task, actor, role, note)` | `lead` для рутинной технической работы; `owner` для важных решений | только из `verified`; `actor != task.owner`; `role ∈ {lead, owner}`; `role=lead` → только actor `lead`; `role=owner` → только actor `owner` |
| `finish(...)` | legacy | оставлен без изменения поведения: прямой `done`; не использовать для нового staged-контура |

**Required authority** (`required_acceptance_authority`):

- `owner`, если `kind == "decision"` или `impact >= 5` (важные решения/высокий impact);
- `owner`, если явно `acceptance_authority == "owner"`;
- иначе `lead` (рутинная техническая работа).

Поле `acceptance_authority` опционально, допустимо `lead|owner`; оно не может ослабить правило для decision/impact≥5. Владелец всегда может принять; `lead` не может принять задачу, требующую owner. Исполнитель не может принять свою задачу ни в одной роли (включая `lead`).

## Данные (обратимо-совместимые)

У `Task` добавлены только опциональные поля; для legacy-задач они `None` и **не сериализуются**:

- `submitted_at: str | None` — время submit (UTC, `utc_now`/переданное).
- `verification: dict | None` — строго `{verifier, at, outcome, evidence, note?}`; неизвестные ключи → ошибка; evidence — существующий формат `Evidence` (command/test/ci/file/report/...); verifier не равен owner; PASS требует успешную evidence; FAIL/NEEDS_REVISION требуют непустой note.
- `acceptance_record: dict | None` — строго `{accepted_by, role, decision, at, note?}`; decision ∈ `ACCEPTED|REJECTED` (REJECTED зарезервирован); role/actor/authority и no-self проверяются валидатором.
- `acceptance_authority: str | None` — опциональное усиление до `owner` (см. выше).

Валидатор `Task.validate()` проверяет новые статусы, включая evidence/verdict/limitations/reason/PASS-evidence/prereg/controls (как у legacy `done`) **до** `verified`; это нужно, чтобы `verify` не мог пройти поверх неполного пакета. D-136 UI-гейт расширен на `submitted/verified/needs_revision/rejected/accepted`: `ui_impact=yes` + `PASS/PARTIAL` без `ui_evidence`, ссылающегося на hashed file/report, отвергается уже на `submit`; существующий legacy-гейт не ослаблен.

`next_task()` и `task_dispatch` считают закрытыми `done` **и** `accepted`; `WORKLIST/AGENT_STATE` при наличии staged-задач показывают секцию «Ждут проверки/приёмки» и `awaiting`; для старых досок вывод байт-в-байт прежний. `as_dict/from_dict` сохраняют новые поля при наличии; старые JSON читаются без миграции, неизвестные поля и раньше не были строго запрещены на верхнем уровне Task.

## CLI (тот же `bin/task_protocol.py`)

```bash
python bin/task_protocol.py submit BOARD T-NNN --owner WORKER --result submission.json
python bin/task_protocol.py verify BOARD T-NNN --verifier REVIEWER --result verification.json
python bin/task_protocol.py accept BOARD T-NNN --by lead      # routine only
python bin/task_protocol.py accept BOARD T-NNN --by owner     # important decisions
```

`verification.json`: `{"outcome":"PASS|FAIL|NEEDS_REVISION","evidence":[...],"note":"..."}`; `submission.json` — тот же пакет, что для legacy `finish` (`verdict/evidence/limitations/...`, `ui_evidence` при UI-impact yes). `submit/verify/accept` идут через `TaskBoard.mutate` (свежая доска + lock/revision retry), семантическая ошибка не ретраится.

## Границы среза / не заявляем

- Не менялись права/владельцы, active root/GUI/data, агенты/ячейки, сеть, LLM, схема `board.schema` (`herness.tasks.v1` остаётся).
- Legacy `finish()` всё ещё доступен и всё ещё смешивает submit/accept для старых сценариев; это осознанная совместимость, а не новый путь. `task_loop` переведён на staged-контур (срез 2): verdict executor → `submit`; с `--verifier` отдельный executor проводит `verify` (`role=verifier`, submission в контексте), `PASS` → `verified` → auto-`accept` от `lead` только для рутинной authority, owner-authority остаётся `verified`; `NEEDS_REVISION` возвращается в бюджет попыток, `FAIL` → `rejected`, ошибка/невалидный outcome verifier → fail-closed `verify_error` (задача остаётся `submitted`). Без `--verifier` задача паркуется в `submitted` до внешней приёмки. Проверки: `tests/t347_loop_staged.py` (13 кейсов).
- Нет append-only журнала раундов приёмки: при resubmit `verification` сбрасывается; stored evidence/verification текущего раунда. Нет отдельного постоянного агента-верификатора; роль задаётся актором строки (не новый агент/полномочие).
- `acceptance_record` с `decision=REJECTED` валидируется, но отдельного accept-reject API/CLI нет; `REJECTED` достигается через verifier FAIL.
- Никаких UI-изменений; отображение новых статусов в UI (если понадобится) — отдельная `ui_impact=yes` задача.
- Не заявляем, что это доказывает независимость личности: протокол проверяет строковую роль/actor != owner и фиксирует evidence; это организационная граница, не криптографическая аутентификация.

## Тесты / evidence

- `tests/t347_acceptance_cases.py` — 25 проверок (RED до кода: `TypeError acceptance_authority`; см. `lab/tasks/T-347-evidence/red-before.txt`): happy path/JSON round-trip, terminal, self-acceptance, authority (impact≥5/decision/owner-marked lead refused, owner allowed), verifier independence/evidence, NEEDS_REVISION→resubmit, REJECTED terminal, UI gate at submit, legacy `finish`/`done` + accepted dependency, legacy payload no new keys, CLI submit/verify/accept.
- `tests/test_contracts.py` включает suite T-347 отдельным subprocess-case; legacy contract tests/ T-346/T-348 не менялись этим срезом.
- Отчёт/evidence: `lab/reports/T-347-INDEPENDENT-ACCEPTANCE.md`, `lab/tasks/T-347-evidence/`.
