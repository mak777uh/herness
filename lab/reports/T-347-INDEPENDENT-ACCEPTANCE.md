# T-347 — независимая приёмка: SUBMITTED → VERIFIED → ACCEPTED

**Статус: design + smallest safe slice готов; tests/evidence есть; lead review; board T-347 оставлен claimed (не закрыт).** `ui_impact=no` — UI не менялся. Дизайн: `docs/INDEPENDENT-ACCEPTANCE-R1.md`.

## Что исправлено

`TaskBoard.finish()` больше не единственный способ закрыть новую работу: добавлен отдельный staged-контур с разделением сдачи, проверки и принятия.

- `submitted` — `TaskBoard.submit(task, owner, result)`; принимает только владелец-исполнитель (`task.owner`) из `claimed/running/review/needs_revision`. Ставит `submitted_at`, НЕ ставит `finished_at`/acceptance; пакет проверяется теми же evidence/verdict/limitations/PASS/prereg/UI-правилами, что и legacy `done` (включая D-136 `ui_evidence` → hashed file/report уже на submit).
- `verified` / `needs_revision` / `rejected` — `TaskBoard.verify(task, verifier, result)`: verifier обязан быть **не равен** `task.owner`; исход `PASS|FAIL|NEEDS_REVISION`; собственная непустая evidence; PASS требует успешную command/test/ci rc=0 либо file/report с sha256; FAIL/NEEDS_REVISION — непустой note. PASS → `verified`, FAIL → `rejected` (терминальный, `finished_at`), NEEDS_REVISION → `needs_revision` (owner может `submit` снова; старая verification сбрасывается).
- `accepted` — `TaskBoard.accept(task, actor, role, note)`: только из `verified`; `actor != task.owner` (никакого self-acceptance); `role ∈ {lead,owner}` и actor обязан совпадать с ролью (`lead`/`owner`); `lead` разрешён только для рутинной технической работы; `owner` — для `kind=decision` или `impact>=5` (а также явного `acceptance_authority="owner"`). Владелец всегда может принять; `lead` не может принять важное. Записывается отдельный `acceptance_record {accepted_by, role, decision, at, note?}`, `finished_at` ставится только здесь.
- Строгая валидация `verification` / `acceptance_record` (deny unknown keys, evidence validate, no-self, authority); новые поля опциональны и **не сериализуются у legacy-задач** → старые JSON/доски читаются без миграции, payload не растёт. `next_task()`/`task_dispatch` считают `accepted` закрытым наравне с `done`; `WORKLIST/AGENT_STATE` при наличии staged-задач показывают awaiting-секцию, старый вывод при их отсутствии не меняется.
- `finish()` оставлен **без изменения поведения** для обратной совместимости существующих задач/тестов (`finish()→done`); он не участвует в новом маршруте. Автоматический `task_loop` пока использует legacy finish; перевод loop на staged — следующий срез.
- CLI: `submit BOARD T --owner W --result submission.json`; `verify BOARD T --verifier R --result verification.json`; `accept BOARD T --by lead|owner`; все через `TaskBoard.mutate` (свежая доска + lock/revision retry), семантическая ошибка не ретраится.

## Изменённые файлы

- `docs/INDEPENDENT-ACCEPTANCE-R1.md` — дизайн, состояния/переходы, роли/authority, схемы записей, границы.
- `core/task_protocol.py` — статусы `submitted/verified/accepted/rejected/needs_revision`; `STAGED_STATUSES/CLOSED_STATUSES/ACCEPTANCE_ROLES/VERIFICATION_OUTCOMES`; поля Task; validation helpers; `submit/verify/accept`; closed-dependency и worklist/agent-state интеграция.
- `bin/task_protocol.py` — команды submit/verify/accept.
- `core/task_dispatch.py` — `accepted` учитывается как закрытый blocker.
- `tests/t347_acceptance_cases.py` — новый standalone suite (25 проверок).
- `tests/test_contracts.py` — регистрация T-347 subprocess-case.

## Тесты / evidence

- **RED до кода:** `lab/tasks/T-347-evidence/red-before.txt` — `TypeError: unexpected keyword argument 'acceptance_authority'` (фикстура запускается до реализации).
- **T-347:** `python tests/t347_acceptance_cases.py` → **25/25 ok, 0 failed**. Лог `lab/tasks/T-347-evidence/t347-tests.txt`.
  - happy path `claimed→submitted→verified→accepted` + JSON round-trip; accepted terminal (повторные accept/verify/finish отказ).
  - no self-acceptance (executor=lead → lead accept отказ, owner accept ok); role actor mismatch; impact≥5/decision/owner-marked → lead отказ, owner ok; routine → lead ok.
  - verifier ≠ executor; verifier evidence обязателен; PASS с rc=1 отказ; NEEDS_REVISION→resubmit; FAIL→rejected terminal; accept до verify отказ.
  - D-136 UI gate на submit: PASS UI без `ui_evidence` отказ; с hashed report-ссылкой staged-путь доходит до accepted.
  - legacy `finish()→done` сохранён; `done` и `accepted` оба закрывают `blocked_by`; у legacy-задач в as_dict нет новых ключей.
  - CLI submit/verify/accept rc0 и сохраняет accepted.
- **Регрессии:** `tests/t346_lifecycle_cases.py` → **8/8 ok** (`lab/tasks/T-347-evidence/t346-regression.txt`). `bin/task_protocol.py validate lab/tasks/board.json` → **OK: 246 задач, schema herness.tasks.v1** (`board-validate.txt`); существующая доска не мигрирована.
- `test_contracts.py`: все 100 кейсов, кроме локального T-263 (внешний `C:\111\herness-lab\...\20261217-063253\result.json` с историческим ответом 44), прошли — `ran 100 skipped 1 failed 0`; T-347 включён. В чистом CI внешнего файла нет; полный CI run после пуша — см. сообщение lead/commit. `t157` 8/8, `test_w03_lifecycle_review3` 9/9, `validate board` ок.
- Evidence: `lab/tasks/T-347-evidence/` (red-before, t347-tests, t346-regression, board-validate, runner); candidate `lab/tasks/T-347-result.json`.

## Границы / что не делается

- Legacy `finish()` остаётся и всё ещё смешивает submit/accept для старых сценариев — осознанная совместимость; новые задачи должны идти `submit→verify→accept`. Это не полный запрет legacy-пути.
- Нет append-only журнала раундов приёмки (при resubmit `verification` сбрасывается), нет отдельного постоянного агента-верификатора (роль строковая, не крипто-аутентификация), нет отдельного accept-reject API (REJECTED через verifier FAIL), `blocked`/UI/loop/агенты/полномочия не менялись.
- Никаких новых агентов/прав/сети/LLM/active data; UI-impact и lifecycle gates не ослаблены.
