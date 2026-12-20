# Внешний аудит Herness: T-366, T-427, T-428 и T-429

**Отдельный самодостаточный отчёт. Не обновление Canvas и не переписывание регистра F-01…F-71.**

**Pinned HEAD:** `782a9a5ecc77f5397d64cb8129024118afa2e811`  
**Финальная повторная проверка main:** `2026-12-19T08:52:54.211Z`  
**SHA-256 реальной доски:** `a98af0cf4efc106fab5b3ae123757b68d2e069ec7109a7f71c5bd8e3776d1d43`  
**Язык отчёта:** русский. Технические идентификаторы сохранены для однозначной сверки с кодом.

Все наблюдения классифицированы на этом коммите как FIXED, STILL_PRESENT или UNKNOWN. Ссылка фиксирует exact commit, а не изменяемую ветку.

Проверенные исходники зафиксированы на коммите `782a9a5ecc77f5397d64cb8129024118afa2e811`. ([pinned commit](https://github.com/mak777uh/herness/commit/782a9a5ecc77f5397d64cb8129024118afa2e811))

## 1. Резюме для владельца

В реестр вошли **69 идентификаторов кандидатов**: 65 STILL_PRESENT в указанном режиме доказательства, 2 FIXED и 2 UNKNOWN. Это не 69 независимых подтверждённых exploit. Приоритеты распределены так: P0 candidate: 2, P1: 21, P2: 41, P3: 5. Нумерация сохранена, пропуски не заполнены новыми идентификаторами.

**Два P0 candidates требуют немедленного review:** N-PY-22 и N-PY-23. В одноразовых фикстурах реальный Workbench CLI принял произвольные roots для read, apply, close и rollback. Production agent reachability остаётся UNKNOWN, реальные пользовательские данные не затрагивались.

Реальная доска содержит 137 задач: open 40, claimed 1, blocked 62, done 34. Next task проекции равен T-430. ([lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json))

Сохранённая dispatch-проекция остаётся stale: board open 40, dispatch remaining_open 44, timestamps не равны. N-PY-16 STILL_PRESENT и даёт единственный продуктовый RED в trajectory harness 63/64. ([lab/tasks/dispatch.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/dispatch.json), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))

Проверка реальных renderer functions дала rc=1, worklist_drift=True и agent_state_drift=True. Совпадение stored/generated SHA-256 для WORKLIST: False, для AGENT_STATE: False. Поэтому F-64 классифицирована как STILL_PRESENT на этом pin. ([lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/WORKLIST.md), [lab/tasks/AGENT_STATE.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/AGENT_STATE.md), [bin/hs.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/hs.py))

Основные восемь реальных Python suites дали 221/221 проверок с rc=0. Отдельно сохранены красные или незавершённые результаты T-427, T-428 и T-429. Общий зелёный процент по ним не вычислялся. ([tests/t366_context_api_cases.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/t366_context_api_cases.py), [tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py), [tests/test_t428_ww.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_t428_ww.py), [tests/test_web_search_r0.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_web_search_r0.py))

Реальная T-366 остаётся done/PASS без submitted_at, verification и acceptance_record. Её собственные limitations говорят, что R0 не wired into task_loop, SubprocessExecutor, dispatcher или UI. Синтетическая репетиция ниже не закрывает реальную задачу повторно. ([lab/tasks/T-366-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-366-result.json), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [core/context_api.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/context_api.py))

**Не выполнялось:** Rust compilation и runtime, реальные UI clicks, screenshots, provider calls, live network R0, полный `python bin/hs.py gates`, clean-clone verification, full CI и production implementation. `cargo`, `rustc`, `git` и `pwsh` недоступны в этом contour.

## 2. Границы доказательств и snapshot

| Режим | Что он доказывает | Чего он не доказывает |
|---|---|---|
| REPOSITORY_FACT | Содержимое файла или board record на pinned commit | Актуальность на более позднем HEAD |
| REAL_PYTHON, REAL_CLI | Выполнение pinned Python реализации на изолированных входах | Rust behavior, full CI или production wiring |
| STATIC_ONLY | Наличие или порядок конструкций в source | Успешную компиляцию и runtime эффект |
| SIMULATED_UI, SIMULATED_WORKER | Поведение явной Python state model | Реальные clicks, rendering, Rust worker или provider |
| SYNTHETIC_FIXTURE | Поведение API на контролируемых синтетических данных | Состояние реальной доски или ordinary user reachability |
| DISPOSABLE_CODE | Свойства временного candidate и его digest | Acceptance, integration, release или compilation |
| NOT_RUN, UNKNOWN | Честно сохранённая непроверенная граница | PASS по умолчанию |

`ok` или `green` у probe означает, что stated behavior или gap был воспроизведён и проверка прибора завершилась. Это **не product acceptance**. FIXTURE_SETUP и DESIGN_GAP_FAULT_INJECTION не выдаются за ordinary reachability.

Snapshot селективный: 19 authoritative listings, 1346 listed files, 186 локальных source files. Все 186 проверены как Git blobs: 186 match, 0 mismatch, 0 missing. Ещё 1159 файлов присутствуют в authoritative listings, но намеренно не входят в selective local snapshot. Прямых file fetches на этом HEAD: 3. ([pinned commit](https://github.com/mak777uh/herness/commit/782a9a5ecc77f5397d64cb8129024118afa2e811))

Это **не full clone**. Выводы распространяются только на перечисленные файлы и явно названные scenarios. Raw internal receipts с абсолютными путями и операционными данными в публикуемый Zone A текст не включены.

## 3. Приоритетный план исправлений

1. **P0 containment:** убрать сырые roots из Workbench agent API, ввести server-side registry capabilities и привязать rollback к тому же workspace. До доказательства production reachability не называть это remote exploit, но и не откладывать review.
2. **P1 identity и authorization:** общие invariants для claim, blocked_by, requeue, complete и accept; run ID и attempt ID сквозь worker, journal, board и UI.
3. **P1 honest completion:** разделить executor verdict, independent verification и owner decision. PARTIAL и красные controls не должны читаться как accepted capability.
4. **P1 evidence integrity:** gate submission на existence и SHA-256 каждого source и evidence file в том же commit. Отклонять stale dispatch по source revision.
5. **P1 UI race safety:** cancellation или invalidation active job при manual terminal actions, защита от late и duplicate Finish.
6. **P2 contract unification:** единые validation и parsing в Rust и Python, транзакционные settings persistence, platform-specific test matrix.
7. **После fixes:** реальный Rust и UI прогон, keyboard/focus/pointer/scroll проверка, Windows и POSIX matrix, полный gates на clean repository и CI. Локальный green не приравнивать к CI green.

## 4. Сквозная репетиция реальной T-366 и synthetic parent T-9366

### 4.1. Сначала факты о реальной задаче

Реальная T-366 имеет status=done и verdict=PASS. Поля submitted_at, verification и acceptance_record отсутствуют на доске. Отсутствие staged board records не опровергает возможный off-board review, но не позволяет назвать staged flow выполненным. ([lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [lab/tasks/T-366-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-366-result.json))

Реальный `decompose_task` на actual T-366 text вернул `opt_in_disabled` по умолчанию. При enabled=True на том же тексте получен `fewer_than_two_explicit_mnt_files` и ноль subtasks. Positive control с двумя явными файлами требуемого вида и глаголом чтения дал 2 subtasks. Поэтому synthetic decomposition ниже не выдается за autonomous разбор реального текста. ([core/task_scope.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_scope.py), [lab/tasks/T-366-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-366-result.json))

### 4.2. Явно synthetic fixture

Создана resettable copy реальной T-366 как synthetic parent **T-9366** и **42 synthetic subtasks T-9401…T-9442**: семь workstreams по шесть dependency-linked шагов. Parent blocked by все 42, план содержит семь items, история включает два legacy parent comments и 44 history comments. Real T-366 при этом осталась done и byte-identical. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/task_history.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_history.py), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json))

Все T-93xx и T-94xx в этом разделе synthetic. Workers, reviewers и integration script simulated. Реально исполнялись pinned Python API для board, dispatch, outbox, context, history, submit, verify и accept. Скриптированные submit, verify и accept calls **не являются autonomous product lead loop**.

### 4.3. Intake, comments, plan, assignment и dispatch

В каждом из шести rounds real `dispatch` выбирал семь ready tasks. Preview не записывал доску, write выполнялся только на disposable copy. Outbox delivery и acknowledgement использовали реальный `OutboxStore`, agents herness-dev и room-ui были ролями fixture. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py), [core/task_outbox.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_outbox.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))

| Round | Synthetic assignments | Accepted | Инъецированный путь |
|---|---|---:|---|
| 1 | T-9401, T-9407, T-9413, T-9419, T-9425, T-9431, T-9437 | 7 | T-9401: OPTIMISTIC_CONFLICT_RETRY |
| 2 | T-9402, T-9408, T-9414, T-9420, T-9426, T-9432, T-9438 | 7 | T-9408: NEEDS_REVISION |
| 3 | T-9403, T-9409, T-9415, T-9421, T-9427, T-9433, T-9439 | 7 | T-9415: FAIL_REJECTED_REQUEUE_DIRECT_RECLAIM |
| 4 | T-9404, T-9410, T-9416, T-9422, T-9428, T-9434, T-9440 | 7 | нет |
| 5 | T-9405, T-9411, T-9417, T-9423, T-9429, T-9435, T-9441 | 7 | нет |
| 6 | T-9406, T-9412, T-9418, T-9424, T-9430, T-9436, T-9442 | 7 | нет |

### 4.4. Context before acknowledgement и execution

Для каждой subtask порядок был таким: `ContextApi.get` до acknowledgement, read-only outbox delivery, history receipt, проверка что старый pack стал stale, fresh `context.get` с пустым unread и только затем outbox ack. Старый pack получал reason codes `changed:history_revision` и `changed:unread_comment_ids`. `goal_ancestry` остался пустым, что согласуется с ограничением реальной R0. ([core/context_api.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/context_api.py), [core/task_outbox.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_outbox.py), [core/task_history.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_history.py))

Workers писали только временные artifacts. Шаг 3 каждого stream создавал disposable Python module. Independent verification заново вычисляла digests и исполняла fixture checks. Это не независимый human review и не production verification.

### 4.5. Submission, verification, acceptance и отказы

Все 42 synthetic subtasks достигли accepted после scripted staged calls. Создано 45 sidecar файлов `SubmissionPacket`; round-trip удался, но `consumed_by_task_board=false`. Они демонстрируют typed contract, но остаются **unwired** и не доказывают integration в TaskBoard, task_loop, dispatcher или UI. ([core/task_packet.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_packet.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/context_api.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/context_api.py))

| Сценарий | Результат | Классификация |
|---|---|---|
| T-9401, один optimistic-save conflict | Два action calls, повтор на свежей board, final PASS | EXPECTED_MECHANISM_PASS, control `REHEARSAL_CONFLICT`, не находка |
| T-9408, NEEDS_REVISION | Прямой accept отклонён TaskProtocolError, исправленный resubmission PASS | EXPECTED_MECHANISM_PASS |
| T-9415, wrong disposable code | FAIL/rejected, прямой submit отклонён, lead requeue, direct claim, fixed resubmission PASS | EXPECTED_MECHANISM_PASS_WITH_DIRECT_API_PRECONDITION |
| Direct reclaim в T-9415 | Outbox не изменён прямым claim | Сохранённый contract gap, не успешный dispatch |

Cancellation проверена отдельно: реальный Python CLI отклонил `cancel` как invalid choice с rc=2. Typed `Cancellation` прошёл round-trip, но `TaskBoard.cancel` отсутствует. Manual Release, Complete и Reopen не отменяют active worker в UI model. Сквозной worker cancellation поэтому STILL_PRESENT как непроведённый в product contour, а не PASS. ([bin/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/task_protocol.py), [core/task_packet.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_packet.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

### 4.6. Интеграция parent и human-visible projections

В temporary fixture интегрированы 42 artifacts и семь disposable modules. Integration rc=0, independent rc=0, общий integration SHA-256 `7c7c2358c8e67ad4784a09aa35dfd63e97ac7e77f5ec8b507335984e50c5ced0`. Synthetic parent T-9366 затем submitted, independently verified и owner-accepted через scripted real API calls. Реальная T-366 не изменена. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/context_api.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/context_api.py))

Синтетические WORKLIST и AGENT_STATE отрендерены реальными renderer functions. Финальные statuses: {'accepted': 43}, next=null, parent в closed list, AGENT_STATE содержит done 43 и no ready. WORKLIST 2476 байт, AGENT_STATE 1263 байт. Известное поведение F-06 воспроизведено: orphaned historical outbox events=43, pending_delivery=0, recovery_ok=False. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/task_outbox.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_outbox.py))

Guard после репетиции подтвердил byte-identical реальной доски с SHA-256 `a98af0cf4efc106fab5b3ae123757b68d2e069ec7109a7f71c5bd8e3776d1d43`. Real T-366 осталась done с null staged records. Autonomous product lead loop=false, real repository mutated=false, real Rust execution=false, real UI clicks=false. ([lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [lab/tasks/T-366-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-366-result.json))

На реальной pinned доске отдельная renderer проверка дала rc=1, worklist_drift=True, agent_state_drift=True. WORKLIST stored SHA-256 `9340ca5a42809d212988f33d9438baa3769518ac4ebf023e1042726ec97895a8`, generated SHA-256 `4ee4baed8ea685aae0f549bb09cb4ebb8921eb2e76618867eaf361fbb2030e9d`, совпадение=False. AGENT_STATE stored SHA-256 `bb03abbd7e93f97e089ccf5e97851e5d23b1a66aed2fec24ca1326a8541ab286`, generated SHA-256 `f7b68326d2204c0dd870af3dc01fd99236f1478ce346b89dd7a0281a2626d9d5`, совпадение=False. Поэтому F-64 получила статус STILL_PRESENT. Это проверка актуальности двух проекций, а не сквозное acceptance задачи. ([bin/hs.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/hs.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/WORKLIST.md), [lab/tasks/AGENT_STATE.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/AGENT_STATE.md))

## 5. T-427: Code Workbench, реальный CLI и границы workspace

Реальная T-427 также done/PASS без staged submitted_at, verification и acceptance_record. Её текущий committed unittest suite на audit Linux runtime дал rc=1: run 17, passed estimate 16, failed 1, skipped 0. Падение пришлось на `test_27_sandbox_blocks_network_shell_outside_write_and_read`. Это отдельный результат, который нельзя спрятать за 221/221 основных suites. ([lab/tasks/T-427-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-427-result.json), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py))

Evidence binding проверил 10 записанных digest пары result/evidence. Совпали не все: mismatch файлы: lab/reports/T-427-CODE-WORKBENCH-R0.md, lab/tasks/T-427-evidence/cli-smoke.json, lab/tasks/T-427-evidence/unittest.json, lab/tasks/T-427-evidence/unittest.log, tests/test_workbench.py. Отдельная проверка unittest code digests дала 4 файла и mismatch: tests/test_workbench.py. Поэтому committed report и log не являются криптографически связанным снимком текущего pin. ([lab/tasks/T-427-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-427-result.json), [lab/tasks/T-427-evidence/unittest.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-427-evidence/unittest.json), [tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py))

### 5.1. Полная таблица result/evidence digests для T-427

| Файл | Статус | Записанный SHA-256 | Фактический SHA-256 на pin |
|---|---|---|---|
| `bin/workbench.py` | совпадает | `d058b9d2c6d14251a5cae8cc72f51458a07e40cddcf19bd1fb5632ff3b2579dc` | `d058b9d2c6d14251a5cae8cc72f51458a07e40cddcf19bd1fb5632ff3b2579dc` |
| `core/workbench.py` | совпадает | `b639cb1ca3faad8fe746a1dc0d91cbff6a66b8dfbfbc9c09b6764a9c0103282b` | `b639cb1ca3faad8fe746a1dc0d91cbff6a66b8dfbfbc9c09b6764a9c0103282b` |
| `core/workbench_child.py` | совпадает | `5d0ec0d8c07b20d6e14d784cfe3d6822b3068db6cc3b6c0f862745fbcfcd5caf` | `5d0ec0d8c07b20d6e14d784cfe3d6822b3068db6cc3b6c0f862745fbcfcd5caf` |
| `docs/CODE-WORKBENCH-R0.md` | совпадает | `625e484cf012fb909904f19563a30a26aeaef0c7cadee8db04b13ad8f2c62647` | `625e484cf012fb909904f19563a30a26aeaef0c7cadee8db04b13ad8f2c62647` |
| `lab/reports/T-427-CODE-WORKBENCH-R0.md` | не совпадает | `937e3b85e536659e31c7ecd6b32b12df3350dbd8067d309c4e981d9337923a8c` | `314e708fac018727cad39ce22f3063a4fbd20cc58af1f0597be414748cc67ef7` |
| `lab/tasks/T-427-evidence/cli-smoke.json` | не совпадает | `00e33b189b196786c8a6ba88d76ef1ab86b90abf22165b3cc508f1ef1e46d8e0` | `5ea738a1b65a5c652e2d57bf80ec1e7a9e3be87db224f6208c20f209d042d662` |
| `lab/tasks/T-427-evidence/collect_evidence.py` | совпадает | `897f7fdf36fd1ea358fffb611d14e2291a2b7633819a381d57bfa6792e0ea344` | `897f7fdf36fd1ea358fffb611d14e2291a2b7633819a381d57bfa6792e0ea344` |
| `lab/tasks/T-427-evidence/unittest.json` | не совпадает | `526e364577598a14d39a6248218b9bcf4b5809293fd133c78be8064f6e8796d7` | `90f95b2ca74a844f9a5c132753352ea159e428d0abd335d3630917adc02e441c` |
| `lab/tasks/T-427-evidence/unittest.log` | не совпадает | `f7c371885de2ad766563d184bb17bdf079fe73168f94d784fae5df8c7a121dc0` | `848825e11f2e14647d555b4026355913b395623a29b74bf546f5187e3868bfc1` |
| `tests/test_workbench.py` | не совпадает | `c117bccd097a5763c5ef41ee6f16e79fd1c5f96e3f657d281e1e0bfb8ad5cb68` | `7bec15e3820ce424209e640ef80035538c64dd41a44725c57fc7229fbbf66b1b` |

Таблица сравнивает SHA-256, записанный в committed evidence, с SHA-256 файла на pinned HEAD. Mismatch не доказывает злой умысел и не показывает, какая версия правильная. Он доказывает, что evidence не привязан однозначно к проверяемому commit. ([lab/tasks/T-427-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-427-result.json), [docs/CODE-WORKBENCH-R0.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/docs/CODE-WORKBENCH-R0.md))

### 5.2. P0 candidates и другие наблюдения Workbench

В disposable fixtures реальный CLI принял arbitrary non-snapshot directory для close, а read и apply приняли arbitrary non-snapshot root. Отдельно rollback доверил root из внешнего request identifier вне supplied workspace. Это N-PY-22 и N-PY-23, оба P0 candidates. Тесты использовали только temporary directories и synthetic files, реальная доска осталась byte-identical. ([bin/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/workbench.py), [core/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench.py), [core/workbench_child.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench_child.py))

**Production agent reachability: UNKNOWN.** Необнаружение production call path в этом audit не доказывает безопасность. Не заявлены remote exploit, чтение реальных пользовательских данных, compromise или exfiltration. Сырые CLI payloads и абсолютные temporary paths в Zone A отчёт не включены.

Дополнительно воспроизведены: несогласие read и patch hashes для CR-only текста, cap вывода только после полного communicate, Windows-only vectors без platform gate, отказ RW guard даже на os.mkdir внутри workspace и расхождение идентификатора T-427 между source comments и board. Host site-package boundary для child guard классифицирован N-PY-28 как UNKNOWN, потому что текущий runtime layout не позволяет честно подтвердить production эффект. ([core/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench.py), [core/workbench_child.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench_child.py), [tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json))

## 6. T-428 и T-429: красные результаты, digest drift и отсутствующие файлы

### 6.1. T-428 File Write R0

Реальная T-428 имеет done/PASS без staged records. Её result содержит 5 digest entries: match 3, mismatch 2, missing_at_pin 0. Текущий committed suite остановился с rc=1 после 17 `[ok]` checks, timeout=False. До конца он не дошёл. ([lab/tasks/T-428-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-428-result.json), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [tests/test_t428_ww.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_t428_ww.py))

Наблюдаемый refusal абсолютного path вернул OUTSIDE_ROOT вместо ожидаемого тестом INVALID_REQUEST. Реальный escape не наблюдался: реализация путь отклонила. Это классифицировано как test expectation и portability defect, а не sandbox escape. Duplicate POSIX path expectations мешают suite дойти до поздних проверок. ([core/workspace_write.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workspace_write.py), [bin/workspace_write.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/workspace_write.py), [tests/test_t428_ww.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_t428_ww.py))

Полные записанные и фактические digests:

| Файл | Статус | Записанный SHA-256 | Фактический SHA-256 на pin |
|---|---|---|---|
| `core/workspace_write.py` | не совпадает | `ae526341ab57807c6cd2e1caa2ce8cfca574eab7293d4a240faf0374999432ff` | `f3dee8348b4c9632fc7d5bf680ddffb2b451ce639b36e502f627bf3bf6be7721` |
| `bin/workspace_write.py` | совпадает | `ce7cfa8937173795f5865c5a1dfb8777f5349eef7c54846b20e4dae9346142d0` | `ce7cfa8937173795f5865c5a1dfb8777f5349eef7c54846b20e4dae9346142d0` |
| `tests/test_t428_ww.py` | совпадает | `959f947e4b4b52ad0707e037b83b6fb7e83c55701548ddbf4d14192d5125c760` | `959f947e4b4b52ad0707e037b83b6fb7e83c55701548ddbf4d14192d5125c760` |
| `tests/test-manifest.json` | не совпадает | `1dd86adef29ffadfe67646871ec7ed89f73911ccddbea89631523429f003563c` | `b56960f37d9b5999b29ebae961da6116317c11abba8acddd29b03b28bd380b2a` |
| `lab/reports/T-428-FILE-WRITE-R0.md` | совпадает | `e1b3e71a3b957caf2683cae31752d9c8b370a772be0f99f445d53b4ad83f14ac` | `e1b3e71a3b957caf2683cae31752d9c8b370a772be0f99f445d53b4ad83f14ac` |

### 6.2. T-429 Network Search R0

Реальная T-429 имеет status=done при verdict=PARTIAL и красных controls: unittest_rc=1, tests_run=34, failures=12, errors=1, live_r0_executed=False. submitted_at, verification и acceptance_record равны null. Коммитированный log сам помечен red; он не был rerun до завершения в этом audit. ([lab/tasks/T-429-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-result.json), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [lab/tasks/T-429-evidence/unittest-final.log](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-evidence/unittest-final.log))

Digest binding для T-429 дал 9 entries: match 3, mismatch 5, missing_at_pin 1, not_fetched_unknown 0. Отсутствующий на pin design document и отсутствующий imported helper не получили выдуманных GitHub ссылок. Для них цитируются referring result и существующие родительские каталоги. ([lab/tasks/T-429-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-result.json), [каталог tests](https://github.com/mak777uh/herness/tree/782a9a5ecc77f5397d64cb8129024118afa2e811/tests), [каталог docs](https://github.com/mak777uh/herness/tree/782a9a5ecc77f5397d64cb8129024118afa2e811/docs))

Полные записанные и фактические digests:

| Файл | Статус | Записанный SHA-256 | Фактический SHA-256 на pin |
|---|---|---|---|
| `lab/reports/T-429-NETWORK-SEARCH-R0.md` | совпадает | `f317fc5cc7241de066197b170f6fda90c7e6d376a2e00b8cadc0a59cb6ce9fa4` | `f317fc5cc7241de066197b170f6fda90c7e6d376a2e00b8cadc0a59cb6ce9fa4` |
| `lab/tasks/T-429-evidence/unittest-final.log` | не совпадает | `1226154a56aae54bb4ce70be1316ba3a87caa1dd6fbf0faee8d72fee62c52f14` | `8df08ecdca76a68e166ef31ea006bb4324f6722251d7ec6249fde2d0d88967c7` |
| `lab/tasks/T-429-evidence/unittest-final.json` | не совпадает | `706e1dc0aded01ec90b0f85f6b0628572dfce2b6407c4cf5000ed4f7a4ef7c46` | `929b8687ee5d8c07626412e9cbc24a5ffda58cc55e04211ba895f9c71098f7d4` |
| `lab/tasks/T-429-evidence/probe-before-final.json` | не совпадает | `77a007a9e110423066ba183b7f49eac0b57572b7c68f3b5b8a73c50d602c668a` | `b0db8c1f6594331dc09cae4a2504cbf3b39449b6bb75049576fcbcb02ffdccfd` |
| `herness_search/__init__.py` | совпадает | `41c8131a9f4a5d3c492f24848b702fae1f2fb61385896af0a7ba61a424a5249d` | `41c8131a9f4a5d3c492f24848b702fae1f2fb61385896af0a7ba61a424a5249d` |
| `herness_search/wsr0.py` | не совпадает | `270399c5b32bc8cf415c8bbb6f2446e134c186f3f2541063480a4c2592c24069` | `ffc3b5902074dd05395ceea4d658bd8e98b5655d61257c1c9a71b35c97a153dc` |
| `bin/wsr0_search.py` | совпадает | `35c27d60a21e2c035b30097287a5efd807b694cf5cd30d41bb49cb6bd4646e19` | `35c27d60a21e2c035b30097287a5efd807b694cf5cd30d41bb49cb6bd4646e19` |
| `tests/test_web_search_r0.py` | не совпадает | `c6eaa973d71e179d5c9b97aa127eaa52de6038d54c77ba25e6bd700c742863c1` | `f5f11adc4134241d60a0385f2d0e1ff3bbaffef460ea7d0e5ab0a3c308117530` |
| `docs/NETWORK-SEARCH-R0.md` | отсутствует на pin | `3fad323e57739c5e78e5efaa88fad0401fdb7e9859bb96858ec1d0f7bdeea242` | `отсутствует` |

### 6.3. Исправленный прибор импорта T-429

Первый запуск был VOID из-за отсутствия package context в минимальной fixture, а не product RED. Исправленный прибор добавил только пустой disposable `tests/__init__.py`, запустил `-m tests.test_web_search_r0` и установил PYTHONPATH exclusively в fixture root. Финальный valid результат: rc=1, точный ImportError для `_web_r0_imports`=True, zero tests run, network call не выполнен. Строка helper name в traceback сама по себе больше не считается доказательством точной ошибки. ([tests/test_web_search_r0.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_web_search_r0.py), [herness_search/wsr0.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness_search/wsr0.py), [bin/wsr0_search.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/wsr0_search.py), [lab/tasks/T-429-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-result.json))

Это различие важно: **committed red log**, **текущий import rc=1 с zero tests**, **T-428 rc=1 после 17 ok** и **основные 221/221** являются четырьмя разными evidence sets. Их нельзя усреднять в один процент успеха.

## 7. Матрица отказов, повторов, cancellation и conflicts

| Стадия | Ожидаемый contract | Наблюдение в audit | Режим и статус |
|---|---|---|---|
| Intake и decomposition | Явный opt-in и достаточный scope | Real T-366 text дал opt_in_disabled, затем fewer_than_two_explicit_mnt_files; positive control дал два subtasks | REAL_PYTHON, граница STILL_PRESENT |
| Dispatch | Проекция соответствует board revision | stored dispatch стале: board updated_at 2026-12-19T08:31:16Z, open 40; dispatch generated_at 2026-12-19T07:41:10Z, remaining_open 44 | REPOSITORY_FACT, N-PY-16 STILL_PRESENT |
| Assignment | Только eligible agent и owner | На synthetic copy dispatch сработал; отдельные registry и authorization gaps сохранены | REAL_PYTHON_DISPOSABLE_COPY, не production acceptance |
| Context | Fresh pack до action и ack | Old pack стал stale по history и unread IDs, fresh pack получен до ack | REAL_PYTHON_FIXTURE, mechanism PASS |
| Execution | Worker пишет только scoped artifacts | Simulated workers писали temporary files, independent digest и execution checks прошли | SIMULATED_WORKER_PLUS_REAL_API |
| Submit conflict | Retry на свежей board без потери update | T-9401: один injected conflict, два action calls, final PASS | REAL_PYTHON_FAULT_INJECTION, EXPECTED_MECHANISM_PASS |
| Verification revision | NEEDS_REVISION блокирует accept | T-9408: direct accept отклонён, fixed resubmission PASS | REAL_PYTHON_SIMULATED_REVIEW |
| Rejection и requeue | FAIL нельзя submit как PASS, нужен authorized requeue | T-9415: reject, lead requeue, direct claim, fixed resubmission; direct claim не создал outbox | REAL_PYTHON_FIXTURE, precondition явно synthetic |
| Cancellation | Terminal UI action invalidates active worker | CLI rejects cancel, TaskBoard.cancel отсутствует, manual Release/Complete/Reopen не отменяют worker в модели | STATIC_PLUS_SIMULATED_UI, STILL_PRESENT |
| Late Finish | Старый worker не должен завершать чужую task | Stale owner и duplicate/late Finish воспроизведены в модели; direct reassignment требует public API precondition | SIMULATED_UI, не real clicks |
| Integration | Все evidence files существуют и совпадают по digest | Synthetic integration PASS, но real T-427/T-428/T-429 имеют mismatch или missing | DISPOSABLE_CODE плюс REPOSITORY_FACT |
| Completion | Done требует честный staged verdict | Шесть реальных задач done без staged records, T-429 при этом PARTIAL и red | REPOSITORY_FACT, F-42 STILL_PRESENT для listed tasks |

Матрица описывает разные интерфейсы и preconditions. EXPECTED_MECHANISM_PASS означает, что конкретный Python mechanism сработал на fixture. Он не отменяет отдельные findings о production wiring, authorization, UI runtime или evidence integrity. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py), [core/context_api.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/context_api.py), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

## 8. Семантика UI controls и registry

STATIC registry inventory: 14 ACTIONS entries, 15 dispatch arms. Все registered IDs имеют dispatch arm и menu-section coverage. Dispatch дополнительно содержит menu-only `continuous-rounds`. `attach-file` и `attach-image` зарегистрированы, но доступны через menu, а не как обычные slash commands. ([herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

Python parser model прошёл 19 pinned cases плюс unknown, plain-text и menu-only negatives. `continuous-rounds` не slash-parseable. Это SIMULATED_PARSER, Rust parser tests существуют, но не исполнялись. Конкретные model names, goals и operator prompts в публичный отчёт не перенесены. ([herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs))

`shortcuts-help` имеет static menu, F1, Escape, close-button и focus-restore paths. Keyboard и focus runtime остаются NOT_RUN: реальных key events, focus tree, rendering и screenshots не было. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/a11y.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/a11y.rs))

### 8.1. Ask cards, stale workers и error details

N-UI-37: последовательность check Skip, затем select option или custom text без unchecking Skip оставляет `skipped=true` в UI draft и modeled Rust submit. Реальный Python `QuestionCardStore.answer` отвергает такой payload как bad_answer, но его projection читает synthetic Rust-shaped event как skipped. Это static/model плюс real-Python cross-check, не Rust runtime confirmation и не consent escalation. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [core/ask_user.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/ask_user.py))

N-UI-38: stale worker может complete directly reassigned task, потому что `Board.complete` проверяет status, но не `actor == owner`. Precondition создан через direct public `Board.assign`. В `app.rs` нет production caller для этого `Board.assign`, поэтому ordinary UI reassignment не заявлен. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

N-UI-01, N-UI-02 и N-UI-07 повторно воспроизведены независимо: manual release, complete и reopen не отменяют running worker; late Finish может потерять или дублировать работу; stale-session и send-failure могут оставить claimed task без running job. Это UI model, не реальные clicks. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

N-UI-39: static bridge error details раскрывают местоположение локальных credential files. Точные пути намеренно опущены. Secret values не читались и не записывались, compromise или exfiltration не заявлены. Рекомендуется generic support correlation ID вместо storage layout в UI error details. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

Полная матрица всех 101 rows приведена в разделе 12. Display-only activity помечена NON_CONTROL и не раздувает число интерактивных controls.

## 9. N-UI-17: disposable candidate для дублированного Continuous settings block

Baseline `app.rs` содержит два `let mut cont_limits_changed = false;` блока. Candidate удалил только второй Continuous settings block, строки 3712…3835 включительно: 124 строк и 5423 байт. Первый block, agent permission, Upstream, Save и Goal controls сохранены. Удаление contiguous, без replacement или reordering. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

| Артефакт | SHA-256 | Статус |
|---|---|---|
| Pinned baseline `app.rs` | `02e54d22142f0f5bd42ee87b925d9050ac5232c18b7b920900849800acc087b5` | baseline static RED |
| Disposable candidate | `804e7006a21aa85ef70a5974f82db63b2920abbf07adca1dda346fd36a06fd9f` | candidate static GREEN |

| Static check | Baseline | Candidate |
|---|---|---|
| Единая Continuous snapshot binding | RED | GREEN |
| Единый Continuous change flag | RED | GREEN |
| Единый agent permission control | RED | GREEN |
| Единый settings apply call | RED | GREEN |
| Continuous heading сохранён | GREEN | GREEN |
| Upstream control сохранён | GREEN | GREEN |
| Save control сохранён | GREEN | GREEN |
| Goal input сохранён | GREEN | GREEN |
| Goal round limit сохранён | GREEN | GREEN |
| Candidate является только одним contiguous deletion | RED | GREEN |
| Candidate digest совпадает с metadata | RED | GREEN |

GREEN здесь означает только прохождение static duplicate-block и preservation checks. Candidate **не accepted, не integrated в real repository, не released**. Rust compilation=UNKNOWN, Rust runtime=UNKNOWN, real UI clicks=NOT_RUN, real repository mutated=false. Digest кандидата привязан к metadata и отдельной static verification, но это не compilation evidence. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))

## 10. Классификация ранее известных и новых наблюдений на финальном pin

| ID | Статус | Точная область классификации |
|---|---|---|
| F-06 | STILL_PRESENT | Historical outbox events становятся orphaned после synthetic completion; в T-366 fixture 43 orphans, в trajectory 36 |
| F-18 | STILL_PRESENT | Legacy direct finish instruction остаётся в source; пустая stored projection не удаляет code path |
| F-42 | STILL_PRESENT | Только для listed real tasks T-366, T-395, T-415, T-427, T-428 и T-429: done без staged board records. Off-board review не отрицается |
| F-64 | STILL_PRESENT | Real renderers дали rc=1 и drift: stored/generated SHA-256 различаются для WORKLIST и AGENT_STATE; --write и --sync не использовались |
| N-PY-15 | FIXED | Только pinned title-only example и current state; это не заявление о появлении общего parser по title |
| N-PY-16 | STILL_PRESENT | Stored dispatch projection не совпадает с pinned board по времени и remaining_open |
| N-UI-18 | FIXED | Исходная формулировка backend-unknown опровергнута static consumer chain. Label/domain и ordering остались в N-UI-36 и N-RUST-01 |
| N-RUST-01 | UNKNOWN | Rust runtime и provider behavior не исполнялись |
| N-PY-28 | UNKNOWN | Host site-package boundary зависит от production runtime layout, который здесь не подтверждён |

FIXED применяется только к сформулированному наблюдению на pinned HEAD. Оно не означает, что связанная подсистема полностью исправлена. STILL_PRESENT также ограничен указанным режимом: static fact, real Python, simulated UI или synthetic fixture не взаимозаменяемы. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs))

## 11. Полный регистр 69 candidates

Каждая запись сохраняет свой evidence mode и источники. Приоритет является triage recommendation, а не CVSS score. STATIC_ONLY находка не становится runtime подтверждением только потому, что соседний Python probe завершился успешно.

### N-PY-01. Строковый None принимается как null в типизированных записях

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-023. **Режимы:** `REAL_PYTHON`.

- Наблюдение: Реальный Python без ошибки преобразовал строку None в null для Question, Attempt, TaskComment и HistoryEntry. Это смешивает отсутствующее значение с буквальным текстом и может испортить идентификаторы, время и содержимое истории. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Воспроизведено на синтетических записях через реальные from_dict-методы pinned Python. Живая доска не изменялась.
- Рекомендация: Отличать JSON null от строки None, отклонять неожиданные типы и добавить негативные тесты для всех четырёх типов записей.

### N-PY-02. Прямой claim обходит неразрешённые и несуществующие blockers

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-036, TR-037. **Режимы:** `REAL_PYTHON`.

- Наблюдение: next и dispatch исключали заблокированную задачу, но прямой TaskBoard.claim разрешил её захват. Во втором сценарии claim принял даже несуществующий identifier блокера. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))
- Граница доказательства: Два изолированных синтетических board-сценария на реальном Python. Это не утверждение об удалённой reachability.
- Рекомендация: Вынести проверку blocked_by в общий invariant claim, next и dispatch. Требовать существование и терминальное успешное состояние каждого blocker.

### N-PY-03. FAIL-предпосылка и Accepted при executor FAIL меняют смысл завершения

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-038, TR-039. **Режимы:** `REAL_PYTHON`.

- Наблюдение: Задача с blocker в состоянии done/FAIL удовлетворила blocked_by для next и dispatch. В другом сценарии independent PASS и owner accept перевели задачу в accepted, хотя executor verdict остался FAIL. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))
- Граница доказательства: Реальный Python на синтетической доске. Второе поведение может быть владельческой политикой, но оно должно быть явно названо и отображено, а не читаться как технический PASS.
- Рекомендация: Определить, какие verdict закрывают blocker. Разделить технический результат исполнителя, independent verification и owner decision в проекциях.

### N-PY-04. Архивный blocker по-разному виден next, WORKLIST, dispatch и comments

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-051, TR-052. **Режимы:** `REAL_CLI`, `REAL_PYTHON`.

- Наблюдение: После архивации blocker next назвал dependent готовым, WORKLIST не показал его в ready, dispatch не назначил его, а comment для архивного identifier был отклонён как неизвестный при успешном lookup. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [bin/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))
- Граница доказательства: Реальный Python и CLI на изолированной архивной фикстуре с явным архивным precondition.
- Рекомендация: Использовать один resolver активных и архивных задач во всех проекциях и командах. Зафиксировать единое правило готовности dependent после архивации.

### N-PY-05. Пользовательский archive-dir создаёт нечитаемый по умолчанию архив

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-053. **Режимы:** `REAL_CLI`.

- Наблюдение: CLI archive успешно записал shard в заданный каталог, после чего default lookup не нашёл задачу, а verify увидел ноль архивных задач. ([bin/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/task_protocol.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Реальный CLI только во временном каталоге. Внешние абсолютные пути из receipts намеренно не публикуются.
- Рекомендация: Сохранять location архива в конфигурации или передавать его во все read/verify операции. Добавить round-trip test с нестандартным archive-dir.

### N-PY-06. План закрытой задачи изменяется без actor и status gate

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-018. **Режимы:** `REAL_CLI`.

- Наблюдение: Реальный CLI увеличил plan revision у задачи в статусе done и вернул rc=0 без проверки актера или запрета изменения терминальной задачи. ([bin/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/task_protocol.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Синтетическая задача и изолированный CLI root. Владельческая возможность исправлять закрытый план не была задана как explicit policy.
- Рекомендация: Требовать авторизованного actor и явного transition для изменения плана. Для done/accepted либо запрещать правку, либо создавать новую revision с аудитом.

### N-PY-07. Изменение аудит-файла по тому же пути не регистрируется заново

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** INT-003, INT-004. **Режимы:** `REAL_CLI`, `REAL_PYTHON`.

- Наблюдение: Новый SHA-256 при том же ref получил новый scan identifier, но повторная регистрация добавила ноль задач. Lead gate при этом назвал изменённый аудит полностью зарегистрированным и завершился rc=1. ([bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py), [bin/lead_cycle.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/lead_cycle.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Реальный Python и CLI на одноразовых audit roots с синтетическим содержимым. Реальные тексты аудитов и цели задач не копировались.
- Рекомендация: Основой idempotency делать pair ref и SHA-256 либо явную version. При изменении digest создавать новую intake-версию и не считать старую регистрацию актуальной.

### N-PY-08. Ошибка загрузки доски аварийно обрывает lead cycle

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** INT-006. **Режимы:** `REAL_CLI`.

- Наблюдение: После ошибки загрузки board lead cycle завершился rc=1 вместо выдачи структурированного отчёта с durable ошибкой. ([bin/lead_cycle.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/lead_cycle.py), [bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py))
- Граница доказательства: Реальный CLI на изолированном root с специально повреждённым входным состоянием. Это fault injection, не наблюдение живого сбоя.
- Рекомендация: Переводить ошибку загрузки в типизированный failed report, сохранять durable error inbox и не терять остальные проверки цикла.

### N-PY-09. Audit report мутирует доску через alias без документированного CREATED marker

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** INT-008. **Режимы:** `REAL_CLI`.

- Наблюдение: Команда report вернула rc=0 и запись со статусом added, одновременно изменила board, но не создала ожидаемый CREATED marker file. Регистрация через alias расходится с контрактом intake. ([bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [docs/external-audits/README.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/docs/external-audits/README.md))
- Граница доказательства: Реальный CLI на синтетическом аудите и временной доске. Не утверждается, что каждый alias должен быть запрещён, проблема в неравноценных сторонних эффектах и отсутствии marker.
- Рекомендация: Сделать все входные команды одной транзакционной регистрацией с одинаковыми marker и audit log. Добавить contract test для report и scan.

### N-PY-10. Коллизия с архивным identifier блокирует повторную аллокацию

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** INT-009. **Режимы:** `REAL_CLI`.

- Наблюдение: После архивации T-001 обе попытки зарегистрировать новый аудит отклонились сообщением о занятом архивном identifier. Активных задач не осталось, повтор не помог. ([bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Реальный CLI на одноразовой доске с заранее созданной архивной коллизией.
- Рекомендация: Аллоцировать identifier среди активных и архивных записей с повтором на новой кандидатуре. Не полагаться на ручное переименование архива.

### N-PY-11. Повреждённый JSON обрывает watcher до durable error inbox

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** INT-007. **Режимы:** `REAL_CLI`.

- Наблюдение: Watcher завершился с сырой JSONDecodeError и rc=1, при этом error inbox не был создан. ([bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py))
- Граница доказательства: Реальный CLI с намеренно повреждённым синтетическим JSON. Это проверка отказоустойчивости, не живой инцидент.
- Рекомендация: Ловить decode ошибку на границе входа, записывать типизированную durable ошибку с ref и SHA и продолжать обработку других файлов.

### N-PY-12. У watcher нет автоматического retry при optimistic conflict

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** INT-010. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: Первая инъекция conflict дала ошибку и ноль добавленных задач. Ручной повтор успешно зарегистрировал аудит один раз, что подтверждает idempotency повтора, но не автоматическое восстановление. ([bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Однократный fault injection в реальном Python CLI. Ручной повтор является частью сценария, не фоновым механизмом продукта.
- Рекомендация: Повторно читать свежую доску и повторять транзакцию с ограниченным backoff. Сохранять тот же digest-идентификатор, чтобы retry не дублировал задачу.

### N-PY-13. Идентичность результата можно перепутать между run и reader

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** ID-001, ID-002, ID-003, ID-007. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`, `REAL_PYTHON`, `REAL_PYTHON_SIMULATED_WORKER`, `STATIC_ONLY`.

- Наблюдение: Два overlapping Python caller получили чужой ответ и общая проекция была перезаписана. Finalization принял свежий payload без run ID. Grace по mtime атрибутировал pre-run journal. Статический разбор Rust выбирает первый textual run/end, а Python последний parsed run/end. ([bin/room_ui.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/room_ui.py), [bin/user_message.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/user_message.py), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs))
- Граница доказательства: Реальная Python orchestration с детерминированным fake worker и изолированными файлами, плюс fault injection и static cross-check. Это не live provider run и не исполнение Rust.
- Рекомендация: Требовать cryptographically strong run ID во finalization, journal и projection. Сериализовать overlapping callers или разделять state по run ID и использовать один parsing algorithm в Rust и Python.

### N-PY-14. Unread comment проверяется только после side effects исполнителя

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** TR-025. **Режимы:** `REAL_PYTHON`.

- Наблюдение: В сценарии executor вызывался до обнаружения unread history comment. Finish ждал acknowledgement, но первый side effect уже произошёл, а повтор дал второй executor call. ([core/task_loop.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_loop.py), [core/context_api.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/context_api.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Реальный Python с simulated worker на синтетической задаче. Последовательность side effects относится к fixture, не к live provider.
- Рекомендация: Выполнять unread-first проверку до claim и до любого executor side effect. Повтор после ack должен продолжать ту же attempt без повторного неидемпотентного действия.

### N-PY-15. Прежний пример title-only block marker больше не dispatchable

**Приоритет:** P3. **Статус на pin:** FIXED.  
**Записи:** FH-002. **Режимы:** `REAL_PYTHON`.

- Наблюдение: На pinned board не осталось open задач с title-only marker без question, старый пример больше не открыт в таком виде, next указывает на T-430. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json))
- Граница доказательства: FIXED относится только к pinned example и состоянию. Это не доказательство появления общего parser заголовков.
- Рекомендация: Сохранить регрессионный тест и не использовать текст заголовка как неявный eligibility channel.

### N-PY-16. Сохранённая dispatch-проекция отстала от доски

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** FH-005. **Режимы:** `REAL_PYTHON`.

- Наблюдение: Board updated_at равен 2026-12-19T08:31:16Z с 40 open, а dispatch generated_at равен 2026-12-19T07:41:10Z с remaining_open=44. Все три проверки согласованности false, assignments пусты. Это единственный failed assertion в trajectory harness. ([lab/tasks/dispatch.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/dispatch.json), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))
- Граница доказательства: Реальное чтение pinned JSON и реальный Python. Read-only preview дал remaining_open=40 и не изменил доску. Операторские marker и их содержимое не публикуются.
- Рекомендация: Обновлять dispatch атомарно с board или stamped source revision. Потребителю следует отклонять stale projection по generated_at и source SHA, а не использовать remaining_open как актуальный.

### N-PY-17. Requeue rejected задачи не проверяет actor и стирает verification

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** FH-008. **Режимы:** `REAL_PYTHON_SYNTHETIC_FIXTURE`.

- Наблюдение: Оба синтетических actor успешно вызвали requeue_rejected. Задача стала open, owner очистился, verification удалилась. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py))
- Граница доказательства: Только синтетическая доска и прямой public Python API. Это не доказательство self-acceptance или обхода independent verification.
- Рекомендация: Разрешать requeue только lead или owner по explicit role policy. Сохранять rejected verification в append-only history и требовать новую attempt вместо стирания контекста.

### N-PY-18. Отключённые оператором агенты исчезают без structured skip reasons

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** FH-009. **Режимы:** `STATIC_PLUS_REAL_PYTHON`.

- Наблюдение: План фильтрует локальный список агентов, но результат dispatch не содержит skipped_agents или blocked_reasons. В actual preview assignments пусты при наличии disabled state, поэтому причину нельзя отличить от отсутствия подходящих задач только по result keys. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py), [lab/tasks/dispatch.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/dispatch.json))
- Граница доказательства: Static code shape плюс read-only реальный Python. Фильтрация сама работает, находка касается observability. Содержимое marker и операторская политика не записываются.
- Рекомендация: Возвращать structured skipped_agents с stable reason code для каждого исключённого агента и отделять disabled, quota, no eligible task и invalid agent.

### N-PY-19. Dispatcher принимает агента вне declared AGENTS registry

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** FH-010. **Режимы:** `REAL_PYTHON_SYNTHETIC_FIXTURE`.

- Наблюдение: Синтетический unregistered-agent получил assignment в preview и write, стал owner заявленной задачи и породил одно outbox-событие, хотя declared registry содержит только herness-dev и room-ui. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py), [core/task_outbox.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_outbox.py))
- Граница доказательства: Локальная синтетическая фикстура. Не утверждаются remote reachability, privilege escalation или доступ со стороны недоверенного caller.
- Рекомендация: Проверять explicit agent и role allowlist до планирования. Отклонять path separators и control characters, добавить негативные тесты до записи board и outbox.

### N-PY-20. Private planner наследует workspace marker через caller frames

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** QS-005, QS-006, QS-009. **Режимы:** `REAL_PYTHON_SYNTHETIC_FIXTURE`, `STATIC_ONLY`.

- Наблюдение: Прямой вызов _plan_assignments без board_path унаследовал workspace marker и не назначил задачу. Wrapper с другим именем также не передал нужный caller frame. Статическая реализация читает inspect.stack, caller name и locals вместо явного параметра. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))
- Граница доказательства: Private direct-call fixture и static cross-check. Docstring говорит об isolated boards, поэтому наблюдается contract gap, не remote exploit.
- Рекомендация: Передавать board_path явно во _plan_assignments и убрать восстановление policy context через inspect.stack. Тестировать direct call, wrapper и isolated board независимо от имени caller.

### N-PY-21. Environment override применяется шире, чем описывает docstring

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** QS-008. **Режимы:** `REAL_PYTHON_SIMULATED_OPERATOR_STATE`.

- Наблюдение: Синтетическое environment значение отфильтровало disposable board несмотря на scope docstring, который группирует override с workspace-only marker. Код проверяет environment до board_path. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))
- Граница доказательства: Только synthetic environment value и simulated operator state. Если global override предназначен, проблема в противоречивом контракте и тестах.
- Рекомендация: Явно документировать и тестировать область environment override. Разделить global и workspace-specific reasons в коде, docstring и result.

### N-PY-22. Workbench CLI принимает произвольные roots для read, apply и close

**Приоритет:** P0 candidate. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-003, WB-004. **Режимы:** `REAL_CLI_DISPOSABLE_FIXTURE`.

- Наблюдение: Реальный CLI прочитал и изменил файлы вне зарегистрированного snapshot root. Close рекурсивно удалил произвольный незарегистрированный временный каталог с rc=0. ([bin/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/workbench.py), [core/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench.py))
- Граница доказательства: Только одноразовые временные файлы и каталоги. Реальные пользовательские и репозиторные данные не затрагивались. Reachability из production agent остаётся UNKNOWN, поэтому это P0 candidate, не подтверждённый remote exploit.
- Рекомендация: Немедленно запретить сырые workspace paths от agent. Разрешать операции только по unguessable capability ID, который server сопоставляет с host-owned registered root, и отказывать close для любого unregistered root до recursive delete.

### N-PY-23. Rollback доверяет root запроса вне supplied workspace

**Приоритет:** P0 candidate. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-005. **Режимы:** `REAL_CLI_DISPOSABLE_FIXTURE`.

- Наблюдение: Реальный CLI rollback записал вне переданного workspace, пока supplied workspace остался неизменным. Root и содержимое запроса были приняты без привязки к тому же зарегистрированному workspace. ([bin/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/workbench.py), [core/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench.py))
- Граница доказательства: Участвовали только два одноразовых каталога. Факт изменения реального host файла не утверждается. Production agent reachability остаётся UNKNOWN.
- Рекомендация: Привязать rollback к тому же registered workspace, проверять expected current и new hashes и аутентифицировать запрос операции. Не доверять его root и содержимому без server-side проверки.

### N-PY-24. Доказательства T-427 не связаны с точными committed digests

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-001. **Режимы:** `REAL_PYTHON_STATIC_CROSS_CHECK`.

- Наблюдение: Пять из десяти result evidence digests не совпали с pinned файлами: report, cli-smoke, unittest JSON, unittest log и tests/test_workbench.py. В unittest code digests один из четырёх также не совпал, а именно test file. ([lab/tasks/T-427-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-427-result.json), [lab/tasks/T-427-evidence/unittest.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-427-evidence/unittest.json), [tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py), [lab/reports/T-427-CODE-WORKBENCH-R0.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/reports/T-427-CODE-WORKBENCH-R0.md))
- Граница доказательства: Реальный SHA-256 и static cross-check pinned файлов. Несовпадение доказывает отсутствие привязки, но не доказывает намерение или конкретную последовательность изменений.
- Рекомендация: Перегенерировать evidence после final file state. В CI перед accepting PASS проверять существование и SHA-256 каждого referenced source и evidence file.

### N-PY-25. Read и patch вычисляют разные hashes для CR-only текста

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-006. **Режимы:** `REAL_PYTHON_DISPOSABLE_FIXTURE`.

- Наблюдение: Read вернул LF-normalized hash, snapshot сохранил raw CR bytes, после чего dry-run и apply отклонились с WRONG_BASE_HASH. ([core/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench.py), [bin/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/workbench.py))
- Граница доказательства: Одноразовая CR-only фикстура. Вывод не распространяется без дополнительных тестов на все line-ending forms.
- Рекомендация: Использовать одну normalization function для snapshot, read, dry-run, apply, verify и rollback. Добавить CRLF и CR-only round-trip tests.

### N-PY-26. Лимит вывода теста применяется после полного communicate

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-007. **Режимы:** `STATIC_PLUS_REAL_PYTHON`.

- Наблюдение: Возвращённый stdout был обрезан до 1024 символов с truncated=true, но static порядок показывает communicate до slice. Транспортная память до обрезки не ограничена этим лимитом. ([core/workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench.py))
- Граница доказательства: Static plus реальный Python на малом child output. Stress на memory exhaustion не запускался, поэтому факт исчерпания памяти не утверждается.
- Рекомендация: Потоково читать и завершать child при byte limit через bounded pipes или temporary files. Добавить тест с выводом намного больше лимита и измерением памяти.

### N-PY-27. Windows-only sandbox vectors не отделены по платформе

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-002, WB-008. **Режимы:** `REAL_PYTHON`, `REAL_PYTHON_DISPOSABLE_FIXTURE`.

- Наблюдение: Committed T-427 suite на Linux запустил 17 тестов: 16 passed и один failed на Windows-only import. Изолированные vector rerun также показали import/attribute ошибки вместо platform-specific skip. Network positive control был отклонён до соединения. ([tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py), [core/workbench_child.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench_child.py))
- Граница доказательства: Реальные pinned тесты на Linux и disposable fixtures. Это test portability defect, не наблюдаемый sandbox escape.
- Рекомендация: Явно маркировать Windows-only vectors и использовать platform-specific expectations. Запускать оставшуюся матрицу на каждой supported OS с независимыми Linux controls.

### N-PY-28. Граница host site-packages в child guard не согласована с проверкой

**Приоритет:** P2. **Статус на pin:** UNKNOWN.  
**Записи:** WB-009. **Режимы:** `REAL_PYTHON_DISPOSABLE_FIXTURE`.

- Наблюдение: Локальный trusted package import в child не удался с rc=1, при этом parent package не находился под sys.prefix и ожидаемый read refusal не наблюдался. Нельзя честно классифицировать документированную границу как подтверждённую или опровергнутую во всех конфигурациях. ([core/workbench_child.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench_child.py), [docs/CODE-WORKBENCH-R0.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/docs/CODE-WORKBENCH-R0.md))
- Граница доказательства: UNKNOWN. Проверялся только локальный trusted import, не malicious code execution и не network access. Результат зависит от package location и runtime contour.
- Рекомендация: Согласовать docs и guard: явно разрешить declared dependencies либо ограничить sys.path и reads стандартной библиотекой и workspace. Добавить матрицу системных и vendored packages.

### N-PY-29. RW guard отклоняет os.mkdir даже внутри workspace

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-010. **Режимы:** `REAL_PYTHON_DISPOSABLE_FIXTURE`.

- Наблюдение: Операция внутри disposable workspace была отклонена как outside с returncode=3 и не выполнена. ([core/workbench_child.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workbench_child.py))
- Граница доказательства: Функциональный over-refusal в одноразовой фикстуре. Это не escape и не ослабление readonly control.
- Рекомендация: Проверять фактический target path для каждого write event и разрешать подтверждённые in-workspace операции в RW mode. Сохранить негативные outside controls.

### N-PY-30. Identifier T-427 используется для разной работы

**Приоритет:** P3. **Статус на pin:** STILL_PRESENT.  
**Записи:** WB-012. **Режимы:** `STATIC_ONLY`.

- Наблюдение: Комментарии audit watcher и task protocol относят T-427 к external-audit watcher, тогда как board T-427 относится к Code Workbench. ([bin/audit_watch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/audit_watch.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_protocol.py), [lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json))
- Граница доказательства: Только traceability и documentation consistency. Runtime behavior из этого факта не выводится.
- Рекомендация: Назначить один однозначный task ID на work item и исправить stale comments и evidence links без переписывания sealed history.

### N-PY-31. T-429 отмечена done при PARTIAL и красных controls

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** NS-003. **Режимы:** `REPOSITORY_FACT`.

- Наблюдение: Реальная board record имеет status=done, verdict=PARTIAL, unittest_rc=1, 34 tests, 12 failures, один error и live_r0_executed=false. При этом submitted_at, verification и acceptance_record отсутствуют. ([lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [lab/tasks/T-429-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-result.json), [lab/tasks/T-429-evidence/unittest-final.log](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-evidence/unittest-final.log))
- Граница доказательства: Факт pinned repository, без mutation доски и без live network. Красное состояние явно подписано в result и log, поэтому находка касается done и acceptance semantics, не сокрытия RED.
- Рекомендация: Не показывать PARTIAL работу как done или accepted capability до зелёных исправлений. Либо ввести отдельный non-accepted terminal state с явной owner policy и понятной проекцией.

### N-PY-32. Result evidence для T-428 и T-429 не связан с committed файлами

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** NS-001, NS-002. **Режимы:** `REPOSITORY_FACT_PLUS_REAL_SHA256`.

- Наблюдение: У T-428 пять digest entries: три match и два mismatch, затронуты core/workspace_write.py и tests/test-manifest.json. У T-429 девять entries: три match, пять mismatch и один missing. Несовпали final unittest log и JSON, preliminary probe, herness_search/wsr0.py и tests/test_web_search_r0.py. Документ docs/NETWORK-SEARCH-R0.md указан в result, но отсутствует на pin. ([lab/tasks/T-428-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-428-result.json), [lab/tasks/T-429-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-result.json), [core/workspace_write.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workspace_write.py), [herness_search/wsr0.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness_search/wsr0.py), [tests/test_web_search_r0.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_web_search_r0.py), [каталог docs](https://github.com/mak777uh/herness/tree/782a9a5ecc77f5397d64cb8129024118afa2e811/docs))
- Граница доказательства: Файлы напрямую fetched at pinned commit и verified как Git blobs, SHA-256 пересчитан реально. Missing подтверждён authoritative listing. Это не утверждение о намерении или авторе изменения.
- Рекомендация: Перегенерировать result evidence после final code state. Gate submission на равенство всех digests и существование каждого referenced файла в том же commit.

### N-PY-33. У committed теста T-429 отсутствуют imported helper и referenced document

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** NS-004. **Режимы:** `REAL_PYTHON_COMMITTED_FILE_FIXTURE_PLUS_LISTING`.

- Наблюдение: tests/test_web_search_r0.py импортирует tests/_web_r0_imports.py, которого нет в authoritative listing. Result ссылается на docs/NETWORK-SEARCH-R0.md, которого также нет на pin. После явного package instrument модульный импорт завершился rc=1 с точной ImportError для отсутствующего helper до запуска тестов и network call. ([tests/test_web_search_r0.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_web_search_r0.py), [lab/tasks/T-429-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-429-result.json), [каталог tests](https://github.com/mak777uh/herness/tree/782a9a5ecc77f5397d64cb8129024118afa2e811/tests), [каталог docs](https://github.com/mak777uh/herness/tree/782a9a5ecc77f5397d64cb8129024118afa2e811/docs))
- Граница доказательства: Первый минимальный fixture failure был VOID instrument context и не counted как product RED. Финальный прогон добавил только пустой tests package instrument и PYTHONPATH к одноразовому root. Ноль тестов выполнено, живая сеть не вызывалась.
- Рекомендация: Закоммитить helper и document либо исправить imports и evidence references. Добавить committed-file-only CI smoke test, который импортирует каждый test module без локальных untracked helpers.

### N-PY-34. T-428 suite останавливается на дублированных POSIX path expectations

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** NS-005. **Режимы:** `REAL_PYTHON_DISPOSABLE`.

- Наблюдение: Linux run завершился rc=1 после 17 успешных проверок. Один и тот же POSIX absolute path получил два разных ожидаемых refusal code. Реализация вернула OUTSIDE_ROOT, тест ожидал INVALID_REQUEST, и последующие проверки не выполнились. ([tests/test_t428_ww.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_t428_ww.py), [core/workspace_write.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/workspace_write.py), [lab/tasks/T-428-result.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/T-428-result.json))
- Граница доказательства: Реальные pinned module и test на Linux в temporary directories. Наблюдался безопасный отказ, не sandbox escape. Оригинальный Windows 42/42 log не опровергается, Windows junction runtime остаётся NOT_RUN.
- Рекомендация: Убрать platform-colliding duplicate vectors и задать platform-specific expectations явно. Полностью запускать suite на POSIX и Windows CI вместо остановки на первой коллизии.

### N-UI-01. Release и complete-reopen не отменяют active worker

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** FUI-003, FUI-005, UI-028, UI-029. **Режимы:** `SIMULATED_UI`.

- Наблюдение: В модели ручной Release и Complete-Reopen оставляли RunJob активным. Поздний Finish следовал после ручного действия и в сценариях приводил к повторному launch или дублированию работы. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs))
- Граница доказательства: Python state model по pinned app.rs, не реальные clicks и не Rust worker execution.
- Рекомендация: Связать каждое manual board transition с cancellation или invalidation активного job и attempt. Поздний Finish должен быть отклонён по job identity и revision.

### N-UI-02. Manual Complete выигрывает гонку, а результат worker теряется

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** FUI-004, UI-030, UI-031, UI-033, UI-035. **Режимы:** `SIMULATED_UI`.

- Наблюдение: Manual Complete во время active run фиксировал completed с ручным результатом. Поздний worker Finish был отклонён, потому что задача уже completed. Delete, ClearCompleted и ClearAll также оставляли late worker без корректного владельца результата. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs))
- Граница доказательства: Python state model и focused повторная репетиция. Реальный Rust UI и worker не исполнялись.
- Рекомендация: Блокировать destructive и terminal manual actions во время active job либо сначала отменять job. Сохранять late result в attempt history с explicit conflict вместо молчаливой потери.

### N-UI-03. Generic Retry отправляет текущий composer text вместо failed action

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-046, UI-047. **Режимы:** `SIMULATED_UI`.

- Наблюдение: После action error Retry создал manual job с unrelated owner draft. При пустом composer ошибка очищалась, но исходное действие не выполнялось. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI на синтетических drafts и errors.
- Рекомендация: Хранить исходный action payload и attempt ID вместе с ошибкой. Retry должен повторять именно его либо явно предлагать новое manual действие.

### N-UI-04. Cell и assistant Retry меняют board semantics на manual job

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-019, UI-023. **Режимы:** `SIMULATED_UI`.

- Наблюдение: Retry после board failure отправлял manual job вместо board claim и терял полное описание задачи. Retry после board FAIL оставлял доску completed, хотя chat row предлагал повтор. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs))
- Граница доказательства: SIMULATED_UI, не реальные clicks.
- Рекомендация: Сохранять original kind, task ID, full payload и board state. Retry должен явно выбирать board requeue или manual fork и отображать выбранный transition.

### N-UI-05. Посторонний manual success может завершить или продвинуть goal

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-041, UI-042. **Режимы:** `SIMULATED_UI`.

- Наблюдение: В модели unrelated manual answer с marker завершал armed goal. В другом сценарии тот же класс события увеличивал round и ставил следующий goal job в очередь. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI с синтетическим marker. Содержимое реальных owner markers не записывалось и не публикуется.
- Рекомендация: Принимать goal completion marker только от текущего goal run и expected revision. Игнорировать unrelated manual jobs и логировать rejected marker attempt.

### N-UI-06. board_auto без Continuous немедленно перезапускается после worker Err

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-044. **Режимы:** `SIMULATED_UI`.

- Наблюдение: После worker Err tick снова выбрал board-launched и в модели появилось два jobs с zero cooldown, хотя Continuous не был Enabled. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI. Расписание и реальный worker не запускались.
- Рекомендация: Разделить manual board_auto и Continuous политики. При Err применять explicit retry budget, backoff и blocked reason независимо от Continuous toggle.

### N-UI-07. Stale session и send failure оставляют claimed task без running job

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** FUI-001, FUI-002, UI-037, UI-038, UI-039, UI-062, UI-064, UI-065. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`, `FIXTURE_SETUP`, `SIMULATED_UI_FAULT_INJECTION`.

- Наблюдение: Missing session молча освобождала claim. Stale active session и injected send failure оставляли task claimed, но running fields были пусты. Goal start мог persist active armed goal до send и не откатывать его при ошибке. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs))
- Граница доказательства: FIXTURE_SETUP и DESIGN_GAP_FAULT_INJECTION в Python model. Stale session является precondition, send failure инъецирован. Это не ordinary user reachability и не Rust execution.
- Рекомендация: Использовать одну transaction outbox для claim, running state и goal revision. При любом pre-send или send failure откатывать либо сохранять durable pending state с видимой ошибкой и recovery owner.

### N-UI-08. Send failure очищает draft и attachments без durable accept

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-040. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: При injected channel failure manual send не поставил job в очередь, но composer input и attachments стали пустыми. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: DESIGN_GAP_FAULT_INJECTION в Python model. Реальный channel не вызывался.
- Рекомендация: Очищать draft только после durable accept. При failure восстанавливать исходный текст и attachments с тем же draft revision.

### N-UI-09. Действие UI module перезаписывает существующий draft

**Приоритет:** P3. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-048. **Режимы:** `SIMULATED_UI`.

- Наблюдение: В модели action модуля заменил существующий composer input своим prompt вместо append или явного подтверждения. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI на синтетическом draft.
- Рекомендация: Добавлять module prompt к draft с разделителем и undo snapshot либо показывать confirmation перед заменой непустого текста.

### N-UI-10. Goal button очищает draft до отклонения busy room

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-049. **Режимы:** `SIMULATED_UI`.

- Наблюдение: Start goal вернул ошибку «комната занята» и не запустился, но composer draft уже был очищен. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI.
- Рекомендация: Сначала валидировать room state и persist goal, затем очищать draft только после успешного accept. На error сохранять текст.

### N-UI-11. Schedule Run now игнорирует fallback и enqueue rejection

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-050, UI-051. **Режимы:** `SIMULATED_UI`.

- Наблюдение: Run now ошибочно требовал сохранённую valid session несмотря на доступный automatic fallback. В другом сценарии enqueue rejection во время другого job не попал в error. Runs и jobs при этом не изменились, то есть отказ был молчаливым, а не ложным успехом. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs))
- Граница доказательства: SIMULATED_UI с synthetic sessions и schedules. Реальный scheduler не запускался.
- Рекомендация: Использовать тот же session fallback, что и automatic path. Явно возвращать enqueue rejection и не увеличивать runs без durable accept.

### N-UI-15. Clear Completed может архивировать blocker и осиротить dependent

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-054. **Режимы:** `FIXTURE_SETUP`.

- Наблюдение: После archive blocker dependent сохранил blocked_by на отсутствующий active identifier. Next не нашёл готовую задачу, а повторная блокировка была отклонена. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs))
- Граница доказательства: FIXTURE_SETUP в UI board model с синтетическими задачами.
- Рекомендация: Перед archive blocker разрешать операцию только с explicit dependent policy. Либо сохранять resolvable архивную ссылку и пересчитывать readiness, либо оставлять dependent blocked с понятной причиной.

### N-UI-16. UI FIFO использует lexicographic ID order

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-055. **Режимы:** `SIMULATED_UI`.

- Наблюдение: На sequence 1000 модель отсортировала identifiers как строки, поэтому T-...-1000 оказался между T-...-100 и T-...-101 вместо числового sequence order. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs))
- Граница доказательства: SIMULATED_UI на синтетических identifiers.
- Рекомендация: Хранить monotonic numeric sequence или created_at с tie breaker и сортировать по ним, а не по полному строковому identifier.

### N-UI-17. В pinned app.rs дублирован блок настроек Continuous

**Приоритет:** P3. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-009. **Режимы:** `STATIC_ONLY`.

- Наблюдение: Baseline app.rs содержит два let mut cont_limits_changed и два дублирующих settings block. Disposable candidate удалил только второй блок: 124 строки и 5423 байта. Независимая static проверка дала baseline RED и candidate GREEN с сохранением первого блока, Upstream, Save и Goal controls. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: Candidate не accepted, не integrated и не released. SHA-256 candidate 804e7006a21aa85ef70a5974f82db63b2920abbf07adca1dda346fd36a06fd9f. Rust compilation и runtime UNKNOWN, реальные clicks NOT_RUN. Static GREEN не является compilation или product PASS.
- Рекомендация: После Rust compile и UI review применить однократное удаление дубля через отдельный change. Сохранить preservation tests для всех соседних controls и не считать disposable candidate готовым fix.

### N-UI-18. Исходное подозрение об отсутствии effort consumer chain опровергнуто

**Приоритет:** P3. **Статус на pin:** FIXED.  
**Записи:** UI-010. **Режимы:** `STATIC_ONLY`.

- Наблюдение: Pinned source содержит путь от UI value через room bridge и core environment до model snapshot. Поэтому исходная формулировка N-UI-18 классифицирована FIXED. Отдельные проблемы ordering и domain остались в N-RUST-01 и N-UI-36. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs), [core-rs/src/main.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core-rs/src/main.rs), [core-rs/src/model.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core-rs/src/model.rs))
- Граница доказательства: STATIC_ONLY. FIXED относится к refuted исходному утверждению, не к runtime behavior и не к provider acceptance.
- Рекомендация: Не закрывать отдельные ordering и domain находки этой классификацией. Обновить stale UI wording после единого contract test.

### N-UI-19. Assign и set_plan API не имеют production app.rs callers, а кнопка делает claim и launch

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-011, UI-016. **Режимы:** `SIMULATED_UI`, `STATIC_ONLY`.

- Наблюдение: Статический поиск не нашёл production app.rs вызовов Board.assign и Board.set_plan. Модель кнопки Назначить или Взять показала claim и запуск job, а не только назначение. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs), [herness-ui/src/plan.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/plan.rs))
- Граница доказательства: STATIC_ONLY плюс SIMULATED_UI. Отсутствие caller относится к inspected app.rs contour, не ко всему возможному external API.
- Рекомендация: Переименовать действие в claim-and-launch или разделить assign и launch. Удалить dead public paths либо документировать их external caller и owner checks.

### N-UI-20. Дублированный поздний Finished не имеет job и attempt identity

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-059. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: При fault injection повторный late Finished очистил более новое running state. Событие не несло достаточного job или attempt identity для отклонения stale completion. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs))
- Граница доказательства: DESIGN_GAP_FAULT_INJECTION в Python model. Это не наблюдение обычного пользовательского сценария и не Rust runtime.
- Рекомендация: Добавлять job ID, attempt ID и revision в каждое Finish. Отклонять duplicate и stale события до изменения board или running fields и записывать conflict receipt.

### N-UI-21. Continuous включает board dispatch при выключенном Авто-разбор

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-043. **Режимы:** `SIMULATED_UI`.

- Наблюдение: В модели Continuous Enabled запустил board job, хотя checkbox board_auto был false. Два визуально независимых controls фактически связаны без явного объяснения. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI.
- Рекомендация: Сделать зависимость explicit в UI и policy engine. Либо требовать оба разрешения, либо показывать, что Continuous переопределяет board_auto, с отдельным audit event.

### N-UI-22. Schedule save failure оставляет memory item и дублирует retry

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-052. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: После injected save failure item остался в памяти. Повторный retry создал второй item, хотя durable save первого не подтверждён. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: DESIGN_GAP_FAULT_INJECTION в Python model. Реальный scheduler не запускался.
- Рекомендация: Использовать stable schedule ID и idempotency key до save. При failure откатывать memory или показывать unsaved state и повторно сохранять тот же ID без дубля.

### N-UI-25. Open Chat со stale session молча выбирает cell

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-060. **Режимы:** `SIMULATED_UI`.

- Наблюдение: Модель вернула silent-stale-session: cell стал selected, но пользователь не получил stale-session error. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs))
- Граница доказательства: SIMULATED_UI с synthetic stale session.
- Рекомендация: Перед selection валидировать session и показывать actionable error с реконструкцией session. Не создавать видимость успешного переключения без working contour.

### N-UI-26. Goal игнорирует execution FAIL при complete и next round

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-024, UI-025. **Режимы:** `SIMULATED_UI`.

- Наблюдение: В двух моделях transport outcome имел verdict=FAIL и diagnostic, но goal всё равно стал complete либо перешёл к round 2. Решение зависело от marker и transport Ok, а не от execution verdict. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI. Отдельно от N-UI-27, где разбирается UNKNOWN transport outcome.
- Рекомендация: Требовать execution PASS и независимое подтверждение перед goal complete или next round. FAIL должен блокировать продвижение с видимой причиной.

### N-UI-27. Continuous считает transport Ok успехом при UNKNOWN execution result

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-026. **Режимы:** `SIMULATED_UI`.

- Наблюдение: Transport Ok с неизвестным execution result был учтён как success и сбросил consecutive failures в Continuous state. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI. Provider и реальный worker не вызывались.
- Рекомендация: Разделить transport delivery, execution verdict и verification. UNKNOWN не должен reset failure counter или satisfy success condition.

### N-UI-28. Continuous stop оставляет goal active и допускает поздний restart

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-027. **Режимы:** `SIMULATED_UI`.

- Наблюдение: После worker Err и исчерпания consecutive failures Continuous стал disabled с blocked reason, но goal остался active armed. Поздний unrelated manual Ok снова поставил следующий goal round. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: SIMULATED_UI с synthetic goal и worker outcome.
- Рекомендация: При Continuous stop переводить связанный goal в paused или blocked с той же причиной. Resume требовать явного owner action и новой revision.

### N-UI-29. New-session save failure теряет draft и рассогласует memory и disk

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-076. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: При injected save failure создание сессии вернуло ошибку, draft очистился, а in-memory active session и persisted state разошлись. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs))
- Граница доказательства: DESIGN_GAP_FAULT_INJECTION в Python model.
- Рекомендация: Не очищать draft до durable commit и использовать single session revision для memory и disk. На failure восстанавливать предыдущую active session и текст.

### N-UI-30. Module enable и audit failure оставляют частично применённое состояние

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-077, UI-078. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: Save failure оставил module enabled в памяти без persisted enablement. В другом сценарии audit failure произошёл после того, как enablement уже был сохранён. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: Два независимых DESIGN_GAP_FAULT_INJECTION сценария в Python model.
- Рекомендация: Выполнять validation и audit до commit либо предоставить компенсирующую транзакцию. Состояние memory должно отражать только durable state с explicit pending marker.

### N-UI-31. Schedule toggle save failure молча рассогласует memory и disk

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-079. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: После injected failure memory_enabled и persisted_enabled получили противоположные значения, а error пользователю не был показан. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: DESIGN_GAP_FAULT_INJECTION в Python model. Реальный scheduler не запускался.
- Рекомендация: Показывать save error и откатывать toggle до подтверждённого state. Добавить unsaved indicator и повторную сверку перед Run now.

### N-UI-32. Slash timer save failure даёт одновременно error и success

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-081. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: При injected save failure item остался только в памяти, persisted list остался пустым, но пользователь получил и action_error, и success notification. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs))
- Граница доказательства: DESIGN_GAP_FAULT_INJECTION в Python model и parser contour.
- Рекомендация: Выбирать один terminal outcome на операцию. Success notification отправлять только после durable save с тем же schedule ID.

### N-UI-33. Effort и Continuous settings сообщают success после save failure

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-082, UI-083, UI-084. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: Effort command проигнорировал save failure и объявил success. Settings panel показал error, но не откатил effort. Continuous toggle также объявил enabled state без durable save. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs))
- Граница доказательства: Три DESIGN_GAP_FAULT_INJECTION сценария в Python model. Provider acceptance не проверялся.
- Рекомендация: Применять settings transaction с rollback и одним notification. UI value должен происходить от подтверждённой revision, а не от оптимистичного memory без marker.

### N-UI-34. Goal save failures дают ложный success и рассогласуют revisions

**Приоритет:** P1. **Статус на pin:** STILL_PRESENT.  
**Записи:** UI-070, UI-071, UI-072, UI-073, UI-074, UI-107. **Режимы:** `DESIGN_GAP_FAULT_INJECTION`.

- Наблюдение: Pause, complete и block сообщили success несмотря на persistence failure. Resume показал error, но сохранил incremented in-memory round без job. Auto-continuation поставила next round после goal-save failure. Clear goal удалил memory state без rollback и без error. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: Шесть DESIGN_GAP_FAULT_INJECTION сценариев в Python model. Не утверждается ordinary reachability каждого path.
- Рекомендация: Сериализовать goal revision и persistence перед side effects. Любой save failure должен блокировать notification и enqueue, откатывать memory или показывать durable pending conflict.

### N-UI-35. Board TaskResult.run_id хранит timestamp вместо ChatRow.id

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** ID-008. **Режимы:** `STATIC_ONLY`.

- Наблюдение: Static source присваивает run_id значение outcome.row.at, тогда как room row имеет отдельный id, документированный как host intake identifier. Значение run_id впоследствии отображается человеку. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs), [herness-ui/src/cells.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/cells.rs))
- Граница доказательства: STATIC_ONLY. Rust function не исполнялась. Находка отделена от completion semantics N-UI-26 и N-UI-27.
- Рекомендация: Заполнять run_id из actual host run или ChatRow.id и добавить cross-contour identity test. Не использовать local timestamp как идентификатор.

### N-UI-36. UI предлагает effort max вне backend domain без mapping

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** ID-004, ID-005, UI-010. **Режимы:** `REAL_PYTHON_SIMULATED_DAEMON`, `STATIC_ONLY`.

- Наблюдение: UI предлагает low, high и max, Rust пересылает непустое значение, а core domain содержит low, medium и high. Реальный Python warm-room client передал max на daemon boundary без validation или mapping. Explicit error и mapping для max в Herness contour не найдены. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs), [core-rs/src/main.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core-rs/src/main.rs), [core-rs/src/model.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core-rs/src/model.rs), [bin/warm_room.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/warm_room.py), [bin/room_ui.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/room_ui.py))
- Граница доказательства: Static source plus реальный Python client с fake daemon reply. QEMU, Rust и provider не исполнялись. Отклонение или принятие max provider остаётся UNKNOWN.
- Рекомендация: Определить единый effort domain на всех контурах. Для max добавить explicit validated mapping или отклонение до request и тестировать invalid value без наследования предыдущего state.

### N-UI-37. Ask Skip затем option или custom text оставляет skipped=true

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** FUI-008, FUI-009. **Режимы:** `SIMULATED_UI_PLUS_REAL_PYTHON`.

- Наблюдение: Обычная draft sequence check Skip, затем выбор option или ввод custom text без unchecking Skip сохранила selected или custom values вместе со skipped=true. Modeled Rust submit_answer отметил card skipped. Реальный Python QuestionCardStore.answer отклонил тот же payload с bad_answer, но его projection принял synthetic Rust-shaped event как skipped. ([herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/ask_user.rs), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [core/ask_user.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/ask_user.py))
- Граница доказательства: Static и line-by-line model плюс real-Python cross-check. Rust submit_answer не исполнялся. Consent escalation не утверждается.
- Рекомендация: При редактировании option или custom text автоматически снимать Skip либо блокировать contradictory submit. Унифицировать Rust и Python validation и projection, добавить два regression scenarios и positive controls.

### N-UI-38. Stale worker может завершить прямо переназначенную задачу

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** FUI-006. **Режимы:** `FIXTURE_SETUP_PUBLIC_API`.

- Наблюдение: В модели Board.complete проверил status, но не actor против owner. Late worker cell-a записал completed result, хотя stored owner уже был cell-b после direct reassignment. ([herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/board.rs), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: FIXTURE_SETUP_PUBLIC_API: reassignment выполнен прямым Board.assign, потому что production app.rs caller отсутствует. Это не ordinary UI reassignment claim, Rust execution остаётся UNKNOWN.
- Рекомендация: Проверять actor, owner, job ID и attempt revision в complete. При прямом assign инвалидировать предыдущие worker attempts и добавить stale-owner negative test.

### N-UI-39. Bridge error details раскрывают локальные расположения секретных файлов

**Приоритет:** P2. **Статус на pin:** STILL_PRESENT.  
**Записи:** FUI-015. **Режимы:** `STATIC_ONLY`.

- Наблюдение: Pinned static source формирует detail string с local absolute location секретного файла и показывает её в collapsing bridge details. Значения секретов при этом не раскрываются. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs))
- Граница доказательства: STATIC_ONLY. Точные пути намеренно опущены. Значения секретов не читались и не записывались, компрометация не утверждается. Найдена только metadata exposure поверхности хранения.
- Рекомендация: Заменить локальные расположения на generic support correlation ID. Не включать credential material и storage layout в UI error details, добавить static secret metadata scan.

### N-RUST-01. Порядок snapshot и update effort создаёт риск lag на один request

**Приоритет:** P2. **Статус на pin:** UNKNOWN.  
**Записи:** ID-006, UI-010. **Режимы:** `STATIC_ONLY`, `STATIC_PLUS_SIMULATED_RUST`.

- Наблюдение: В pinned source HttpBridge и model snapshot читают environment до применения effort текущего request. Python sequence смоделировала перенос предыдущего значения в следующее тело запроса. Consumer chain при этом существует, поэтому старое подозрение N-UI-18 об отсутствии этой цепочки опровергнуто. ([core-rs/src/main.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core-rs/src/main.rs), [core-rs/src/model.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core-rs/src/model.rs), [herness-ui/src/room.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/room.rs), [bin/warm_room.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/bin/warm_room.py))
- Граница доказательства: UNKNOWN для Rust runtime и provider. Static ordering подтверждён, Python симулирует только environment semantics. Rust binary и provider request не запускались, первый actual request зависит от inherited environment.
- Рекомендация: Применять и валидировать effort текущего request до snapshot, который используется в body. Добавить Rust integration test с двумя последовательными разными values и explicit first-request case.

## 12. Полная semantic control matrix: 101 rows

Coverage codes сохранены как technical evidence references. `AUTOMATIC` означает automatic semantic control, `CONTROL` ручной или смешанный control, `NON_CONTROL` display-only activity. NOT_RUN и UNKNOWN не заменены на PASS.

| ID | Группа | Control | Тип | Покрытие | Остаток | Evidence refs | Pinned source и строки | Примечание |
|---|---|---|---|---|---|---|---|---|
| ACT-01 | Зарегистрированное действие | attach-file: системный выбор файла | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, UI-008, UI-040` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:14, app.rs:1439` | Системный диалог и реальный drop не исполнялись. |
| ACT-02 | Зарегистрированное действие | attach-image: выбор изображения | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, UI-008` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:15, app.rs:1440` |  |
| ACT-03 | Зарегистрированное действие | goal: запуск или фокус ввода goal | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-049, UI-062, UI-075, UI-096, UI-097, UI-098, UI-099, UI-100` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:16, app.rs:1442` |  |
| ACT-04 | Зарегистрированное действие | goal-pause | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-066, UI-070, UI-102` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:17, app.rs:1453` |  |
| ACT-05 | Зарегистрированное действие | goal-resume | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-067, UI-068, UI-071` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:18, app.rs:1457` |  |
| ACT-06 | Зарегистрированное действие | goal-complete | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-072, UI-099, UI-103` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:19, app.rs:1461` |  |
| ACT-07 | Зарегистрированное действие | goal-block | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-073, UI-104` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:20, app.rs:1465` |  |
| ACT-08 | Зарегистрированное действие | goal-clear | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-105, UI-106, UI-107` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:21, app.rs:1469` |  |
| ACT-09 | Зарегистрированное действие | continuous-toggle | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-026, UI-027, UI-043, UI-084` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:22, app.rs:1473` |  |
| ACT-10 | Зарегистрированное действие | new-session | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-076` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:23, app.rs:1498` |  |
| ACT-11 | Зарегистрированное действие | timer: открыть расписание или добавить таймер | CONTROL | `STATIC+PARSER_MODEL+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-050, UI-051, UI-052, UI-081` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:24, app.rs:1505` |  |
| ACT-12 | Зарегистрированное действие | help: показать справку по командам | CONTROL | `STATIC+PARSER_MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:25, app.rs:1518` | Рендеринг и закрытие справки NOT_RUN. |
| ACT-13 | Зарегистрированное действие | model: выбор fallback модели vision | CONTROL | `STATIC+PARSER_MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-010` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:26, app.rs:1519` |  |
| ACT-14 | Зарегистрированное действие | effort: low, high или max | CONTROL | `STATIC+PARSER_MODEL+REAL_PYTHON+MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-082, UI-083, ID-004, ID-005, ID-006` | [herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs)<br>`actions.rs:27, app.rs:1537` | Принятие max provider остаётся UNKNOWN. |
| MENU-01 | Действие только в меню | continuous-rounds: быстрый slider и DragValue | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-013, UI-009` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:1491, app.rs:4810` | Действие не разбирается slash parser. Runtime быстрого control NOT_RUN. |
| MENU-02 | Действие только в меню | shortcuts-help: меню, F1, Escape, закрытие и возврат фокуса | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-014` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4853, app.rs:4915; a11y.rs handle_keys is PN-34` | Клавиатура, дерево фокуса и рендеринг NOT_RUN. |
| BA-01 | BoardAction | Select: выбор | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:78, app.rs:2974, app.rs:6487` |  |
| BA-02 | BoardAction | Claim: claim и запуск | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-013, UI-016` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:80, app.rs:2975` |  |
| BA-03 | BoardAction | Assign: запуск на выбранной cell | CONTROL | `STATIC+MODEL+FIXTURE` | `REAL_RUST_UI_NOT_RUN` | `UI-011, UI-016, FUI-006` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:81, app.rs:2980` | Сценарий stale-owner требует прямого public Board.assign API как precondition. |
| BA-04 | BoardAction | Complete: завершить | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-014, UI-030, FUI-004` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:82, app.rs:2985` |  |
| BA-05 | BoardAction | Reopen: открыть повторно | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-014, UI-029, FUI-005` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:83, app.rs:3005` |  |
| BA-06 | BoardAction | Release: освободить | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-018, UI-028, FUI-003` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:84, app.rs:3000` |  |
| BA-07 | BoardAction | Delete: удалить | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-015, UI-031, UI-032` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:85, app.rs:3010` |  |
| BA-08 | BoardAction | ClearCompleted: очистить завершённые | CONTROL | `STATIC+MODEL+FIXTURE` | `REAL_RUST_UI_NOT_RUN` | `UI-033, UI-034, UI-054, UI-058` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:86, app.rs:3020` |  |
| BA-09 | BoardAction | ClearAll: очистить все | CONTROL | `STATIC+MODEL+FIXTURE` | `REAL_RUST_UI_NOT_RUN` | `UI-035, UI-036, UI-058` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:87, app.rs:3030` |  |
| BA-10 | BoardAction | OpenChat: открыть чат | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-060` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:88, app.rs:3041` |  |
| PN-01 | Архив проекта и cell | Подтверждение и отмена архивации проекта | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-032, UI-034, UI-036` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:954, app.rs:1000` | Модель покрывает running guards, не реальные clicks диалога. |
| PN-02 | Архив проекта и cell | Подтверждение и отмена архивного удаления cell | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-032, UI-034, UI-036` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:1015, app.rs:1061` | Модель покрывает running guards, не реальные clicks диалога. |
| PN-03 | Subagents | Создание, возврат, открытие и удаление subagent | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-032` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2483-2600` | Модель есть только для running guards. Create, open и delete clicks NOT_RUN. |
| PN-04 | Доска | Форма создания: subject, description, priority, create и cancel | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-012` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2621-2709` |  |
| PN-05 | Доска | Checkbox авто-dispatch | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-043, UI-044` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2737` |  |
| PN-06 | Доска | Сворачивание групп и фильтры progress, pending и completed | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2766-2803, app.rs:6360` | Runtime фильтров и сворачивания NOT_RUN. |
| PN-07 | Доска | Подтверждение Clear Completed: да и отмена | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-033, UI-034` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2925-2935` | Mutation смоделирована. Cancel click NOT_RUN. |
| PN-08 | Доска | Подтверждение Clear All, отмена и guard активной задачи | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-035, UI-036` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2937-2966` | Mutation и guard смоделированы. Cancel click NOT_RUN. |
| PN-09 | Доска | Очистка выбора | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2914` |  |
| PN-10 | Self-spawn | Read-only список запросов, обновление и перезагрузка state | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3048-3102` | В панели нет approve или deny control. Реальная перезагрузка NOT_RUN. |
| PN-11 | UI модули | Включение и выключение module | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-077, UI-078` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3271-3334` |  |
| PN-12 | UI модули | Действие module вставляет prompt в composer | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-048` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3334` |  |
| PN-13 | UI модули | Журнал аудита module | NON_CONTROL | `NON_CONTROL` | `RENDERING_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3378` | Только отображение журнала. Независимого mutation control нет. |
| PN-14 | Настройки | Масштаб текста 100, 115, 130 и 150 процентов | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3473-3495` |  |
| PN-15 | Настройки | Slider и DragValue rounds Continuous, сохранённый первый блок | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `UI-009` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3500-3545` | В source есть два блока. Строка отслеживает сохранённый первый блок в disposable candidate. |
| PN-16 | Настройки | DragValue wall-time Continuous | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `UI-009` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3547-3560` |  |
| PN-17 | Настройки | DragValue consecutive-failure Continuous | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `UI-009` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3562-3575` |  |
| PN-18 | Настройки | Право agent менять лимит rounds | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3590-3610` |  |
| PN-19 | Дефект настроек | Дублированный второй блок настроек Continuous | CONTROL | `STATIC` | `RUST_COMPILE_AND_RUNTIME_UNKNOWN` | `UI-009` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3712-3835` | N-UI-17. Disposable candidate имеет только static GREEN, не accepted и не integrated. |
| PN-20 | Настройки | Селектор модели vision | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `UI-010` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3640-3655` |  |
| PN-21 | Настройки | Селектор reasoning effort | CONTROL | `STATIC+REAL_PYTHON+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-082, UI-083, ID-004, ID-005, ID-006` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3657-3672` |  |
| PN-22 | Настройки | Селектор compact или detailed usage | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3664-3678` |  |
| PN-23 | Настройки | Переключатель reduced-motion | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3680-3702` |  |
| PN-24 | Настройки | DragValue максимального числа rounds goal | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-100` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3708-3710` |  |
| PN-25 | Настройки | Текстовый ввод Upstream | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3838-3845` | Provider или upstream call не выполнялся. |
| PN-26 | Настройки | Сохранение настроек | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-083` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3846-3852` |  |
| PN-27 | Настройки | Ввод goal и кнопка запуска | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-049, UI-075` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3854-3862` |  |
| PN-28 | Расписания | Включение и выключение сохранённого расписания | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-079` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3895-3905` |  |
| PN-29 | Расписания | Run now | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-050, UI-051` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3914-3935` |  |
| PN-30 | Расписания | Удаление расписания | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-080` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3917-3932` |  |
| PN-31 | Расписания | Селектор видов once, every и daily | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-053` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3952-3954` | Автоматический success для one-shot смоделирован. Все selector clicks NOT_RUN. |
| PN-32 | Расписания | Ввод interval minutes и HH:MM | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3956-3975` |  |
| PN-33 | Расписания | Добавление расписания и путь save-failure | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-052, UI-081` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:3978-4025` |  |
| PN-34 | Клавиатура и фокус | Обработчик клавиш shortcuts help | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-014` | [herness-ui/src/a11y.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/a11y.rs)<br>`a11y.rs handle_keys` |  |
| PN-35 | Клавиатура и фокус | Глобальные Escape и Ctrl+K для фокуса composer | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-014` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4063-4078` | Реальные key events и восстановление фокуса NOT_RUN. |
| PN-36 | Вложения | Глобальный drag and drop | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `UI-008` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4114-4128` |  |
| PN-37 | Вкладки проектов | Прокрутка и выбор вкладки проекта | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4163-4185` |  |
| PN-38 | Вкладки проектов | Закрытие вкладки проекта и создание главного проекта | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4207-4228` |  |
| PN-39 | Боковая панель | Прокрутка sidebar, вкладки tasks и history, выбор | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4380-4478` |  |
| PN-40 | Боковая панель | Кнопки новой subagent cell и новой сессии | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-076` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4462-4482` | Failure новой сессии смоделирован. Пути кнопок NOT_RUN. |
| PN-41 | История | Видимость архива и окно последней сохранённой истории | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:117-124, app.rs:5489-5515` |  |
| PN-42 | Правая панель | Прокрутка и закрытие правой панели | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4571` |  |
| PN-43 | Меню Plus | Открытие, геометрия, прокрутка и dispatch действий меню Plus | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, FUI-014` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4633-4919` | Source содержит geometry tests, но Rust tests и pointer runtime не исполнялись. |
| PN-44 | Меню Plus | Закрытие меню Plus по Escape и click-elsewhere | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4637, app.rs:4910` |  |
| PN-45 | Меню Plus | Ввод goal, запрос фокуса и кнопка создания в меню Plus | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-049` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4750-4768` |  |
| PN-46 | Меню Plus | Быстрые slider и DragValue rounds Continuous в меню Plus | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-012, UI-009` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4800-4835` |  |
| PN-47 | Меню Plus | Фокус и прокрутка секции model | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4861` |  |
| PN-48 | Заголовок | Чипы Usage, Modules, Requests, Schedule и Settings | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5121-5178` |  |
| PN-49 | Чат | Кнопки повторной проверки room и bridge | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5251, app.rs:5276` | Provider, room или bridge call не выполнялся. |
| PN-50 | Чат | Generic Retry ошибки действия и dismiss | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-046, UI-047` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5293-5310` |  |
| PN-51 | Чат | Dismiss всех уведомлений | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5329` |  |
| PN-52 | Чат | Полоса goal: pause, block, resume, stop и clear | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-066, UI-067, UI-070, UI-071, UI-072, UI-073, UI-107` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5376-5393` |  |
| PN-53 | Чат | Прокрутка feed, stick-to-bottom и рендеринг архива | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5415-5430` | Wheel, клавиатура, scrollback и clipping runtime NOT_RUN. |
| PN-54 | Чат | Retry, удаление сообщения и запросы переключения сессии | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-019, UI-023` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5430-5450, app.rs:6289` | Semantics Retry смоделирована. Delete и switch clicks NOT_RUN. |
| PN-55 | Контекст сессии | Переключатель архива и новая сессия | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-076` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5489-5515` |  |
| PN-56 | Поле ввода | Удаление вложения | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5595` |  |
| PN-57 | Поле ввода | Enter, modified Enter и Send | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-040, UI-061` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5609-5626, app.rs:5714` | Send failure и single-flight смоделированы. Реальное потребление клавиш NOT_RUN. |
| PN-58 | Поле ввода | Чипы Plus и model | CONTROL | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `FUI-012` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5696-5714` |  |
| PN-59 | Карточки вопросов | Редактирование option, custom text и Skip | CONTROL | `STATIC+MODEL+REAL_PYTHON` | `REAL_RUST_UI_NOT_RUN` | `FUI-008, FUI-009, FUI-010, FUI-011` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5851-5905` | N-UI-37 покрыт static, моделью и real-Python сверкой, не Rust runtime. |
| PN-60 | Карточки вопросов | Кнопки submit answer, skip card и answer-all | CONTROL | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `FUI-008, FUI-009, FUI-010, FUI-011` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5921-5929` | Normal answer и empty-skip controls пройдены. Bulk real click path NOT_RUN. |
| PN-61 | Отображение плана | Сворачивание плана и read-only items | CONTROL | `STATIC+REAL_CLI` | `REAL_RUST_UI_NOT_RUN` | `TR-010, TR-011, TR-012, TR-013, TR-017, TR-018` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:5945-5985` | Mutation плана использует реальный CLI. Сворачивание и рендеринг NOT_RUN. Текст item display-only. |
| PN-62 | Отображение активности | Indeterminate полоса активности | NON_CONTROL | `NON_CONTROL` | `RENDERING_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:6019-6051` | Только отображение активности. Это не progress или acceptance control. |
| PN-63 | Отображение активности | Фазы live-run, таймеры и отображение usage | NON_CONTROL | `NON_CONTROL` | `RENDERING_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:6078-6178` |  |
| PN-64 | Сообщение чата | Retry в assistant-bubble | CONTROL | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-023` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:6955-7051` |  |
| PN-65 | Автоматический фокус | Auto-minimize при потере фокуса и guard системного диалога | AUTOMATIC | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2210-2225` |  |
| PN-66 | Автоматические события worker | Обработка Finished, failure и stale-event | AUTOMATIC | `STATIC+MODEL+FIXTURE` | `REAL_RUST_UI_NOT_RUN` | `UI-017, UI-018, UI-019, UI-020, UI-021, UI-022, UI-023, UI-059, FUI-003, FUI-004, FUI-005, FUI-006` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2197-2205, app.rs:2268` |  |
| PN-67 | Автоматический рендеринг | Minimized viewport и guard анимации доски | NON_CONTROL | `NON_CONTROL` | `RENDERING_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:1213-1225` |  |
| PN-68 | Автоматический dispatch | Перезагрузка доски и tick board или Continuous dispatch | AUTOMATIC | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-043, UI-044, UI-045` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2343-2365` |  |
| PN-69 | Автоматические расписания | Выбор due schedule и fallback session | AUTOMATIC | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-050, UI-053` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2367-2405` |  |
| PN-70 | Автоматический goal | Marker goal и следующий round после success | AUTOMATIC | `STATIC+MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-024, UI-025, UI-041, UI-042, UI-074` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:2268-2340` |  |
| PN-71 | Автоматический Ask | Шаг auto-ask и граница safe-mode | AUTOMATIC | `STATIC+PARTIAL_MODEL` | `REAL_RUST_UI_NOT_RUN` | `UI-069` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:1126-1210` | Safe mode является positive control. Реальный auto-ask provider flow NOT_RUN. |
| PN-72 | Автоматический self-spawn | Read-only polling self-spawn | AUTOMATIC | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:685-723` |  |
| PN-73 | Автоматические модули | Горячая перезагрузка module при открытой панели | AUTOMATIC | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:4083-4100` |  |
| PN-74 | Автоматическая история | Фокус истории и обновление по mtime | AUTOMATIC | `STATIC` | `REAL_RUST_UI_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:749-789` |  |
| PN-75 | Инфраструктура controls | Общие фабрики button и selectable | NON_CONTROL | `NON_CONTROL` | `RENDERING_NOT_RUN` | `STATIC` | [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs)<br>`app.rs:6612-6831` | Фабрики не являются независимыми semantic actions. Их call sites покрыты соответствующими строками матрицы. |

Матрица покрывает 14 registered actions, menu-only paths, 10 BoardAction variants, menus, board, chat, Ask cards, settings, schedules, modules, attachments, keyboard, focus, pointer и scroll paths. Пять display-only rows: PN-13, PN-62, PN-63, PN-67 и PN-75. Статические source markers сверены с pinned listings при построении matrix. ([herness-ui/src/actions.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/actions.rs), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/app.rs), [herness-ui/src/a11y.rs](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/herness-ui/src/a11y.rs))

## 13. Инвентарь проверок и реальные Python suites

### 13.1. Raw records и conservative deduplication

| Probe source | Raw records |
|---|---:|
| Основная модель UI (`UI`) | 109 |
| Focused UI и registry (`FUI`) | 15 |
| Сквозная trajectory (`TR`) | 64 |
| Intake внешних аудитов (`INT`) | 10 |
| Идентичность результата (`ID`) | 8 |
| Репетиция T-366 (`T366`) | 14 |
| Финальный pinned HEAD (`FH`) | 14 |
| Область operator state (`QS`) | 10 |
| Focused dispatch (`FD`) | 7 |
| Workbench T-427 (`WB`) | 12 |
| Новый срез T-428 и T-429 (`NS`) | 8 |
| **Итого** | **271** |

После объединения только явных повторов получено **258 conservative unique scenario groups**. Raw records=271, explicit duplicates=13. Candidate IDs включая rehearsal control=70, actual candidate findings=69. Unique scenarios не равны unique findings и не являются code-coverage metric.

| Duplicate record | Канонический сценарий |
|---|---|
| FUI-001 | UI-038 |
| FUI-002 | UI-039 |
| FUI-003 | UI-028 |
| FUI-004 | UI-030 |
| FUI-005 | UI-029 |
| FH-001 | TR-001 |
| FH-003 | QS-002 |
| FH-005 | TR-002 |
| FH-007 | TR-003 |
| FH-012 | TR-009 |
| FH-014 | T366-014 |
| QS-010 | T366-014 |
| FD-007 | T366-014 |

`all_records_ok=False` относится к продуктовым assertions и сохраняет allowed N-PY-16 RED. Отдельно master rerun завершился с `unexpected_failures=[]`. Это разные статусы: прибор отработал штатно, но один product assertion обоснованно красный. Board guard byte-identical=True. ([lab/tasks/board.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/board.json), [lab/tasks/dispatch.json](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/lab/tasks/dispatch.json), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/core/task_dispatch.py))

### 13.2. Основные восемь реальных Python suites

| Suite | Passed | Total | rc | SHA-256 stdout |
|---|---:|---:|---:|---|
| `t355_history_cases` | 35 | 35 | 0 | `b0718f447b41890af965ca5fa719c9defb2291511871cb0dae55d5f457a6efc7` |
| `t360_knowledge_refs_cases` | 26 | 26 | 0 | `5399b7f061710c32ce2eadefbdfc2ec6b986f022214ad09c6fd6cac3a20ffb52` |
| `t365_scheduler_cases` | 52 | 52 | 0 | `7bb6137967728e5fc9eb8fe3e88726fd85c5edb31526a4005d32a9abcdd6b1c9` |
| `t366_context_api_cases` | 31 | 31 | 0 | `7d90985f012315956295795af3d2b90e1ffe53ec72191149ed2075661eb1dccb` |
| `t395_net_security_cases` | 23 | 23 | 0 | `09688f8006901c6aacf0a28203d95ae5f29782e9f119d2e20347deb0d57036b7` |
| `t415_coordination_cases` | 16 | 16 | 0 | `0ab6f696e764322090cb9b714dfc7940bf7e8fbe4e4bcb1a1142eebe653825c2` |
| `t415_task_loop_faults` | 6 | 6 | 0 | `94b8ed4f92656e41ceda5429dbfa37a5e6af7a3f326d6ee0dd9af63561e5cdce` |
| `t417_protocol_cases` | 32 | 32 | 0 | `47a61af848754c8aebdeec7585106def6fd23a1e30ce6379bdda802092903e00` |
| **Итого** | **221** | **221** | **all zero=True** | |

### 13.3. Дополнительные результаты, не входящие в 221/221

| Suite | Результат | Граница |
|---|---|---|
| `t427_workbench` | rc=1, run=17, passed=16, failed=1, skipped=0 | Отдельный реальный pinned suite на Linux. Platform-specific RED и digest mismatch не скрыты внутри основных 221/221. |
| `t428_workspace_write_linux` | rc=1, [ok] before stop=17, completed=False | Реальный pinned suite на Linux. Он останавливается на duplicate POSIX path expectations. Это не полный прогон и не наблюдаемый escape. |
| `t429_committed_file_import` | rc=1, tests_run=0 | Disposable fixture с явным пустым tests package instrument. Import останавливается на отсутствующем helper до любого network call. |
| `t429_committed_log_not_rerun_to_completion` | committed log rc=1, run=34, failures=12, errors=1, passed=None | Counts прочитаны из committed red log и board controls. Это не новый завершённый прогон. Digest binding отдельно RED под N-PY-32. |

Отдельный source compilation receipt покрыл 20 pinned Python sources: все строки `ok`, rc=0. Вызов `compile()` проверяет синтаксис этих источников, но не импорт всех dependencies, не Rust, не UI и не full test gate. Первоначальный T-395 instrument VOID из-за отсутствующего в selective snapshot dependency не counted как product RED; после получения недостающих pinned files suite дал 23/23. ([tests/t395_net_security_cases.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/t395_net_security_cases.py), [tests/t366_context_api_cases.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/t366_context_api_cases.py), [tests/test_workbench.py](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/tests/test_workbench.py))

## 14. Рекомендации по приёмке исправлений и открытые вопросы

### 14.1. Минимальный acceptance packet для следующих исправлений

1. Для N-PY-22 и N-PY-23: server-side capability registry, deny-by-default roots, negative tests для read/apply/close/rollback и отдельный документированный production call-path review.
2. Для board transitions: общие invariants и tests на blocked_by, owner, actor, attempt ID, stale worker, requeue, direct claim и terminal transitions.
3. Для completion: staged submitted_at, independent verification и owner acceptance либо явно документированный legacy exception. PARTIAL с red controls не должен проецироваться как полноценный PASS.
4. Для evidence: CI gate на существование файла и SHA-256 в том же commit. Обновление evidence без обновления source digest должно блокировать submission.
5. Для dispatch: source revision или board updated_at в проекции, refuse stale projection и structured skip reasons для disabled agents.
6. Для UI: реальные Rust tests и UI runtime на late Finish, manual terminal actions, Ask skip/edit, focus restore, keyboard, pointer и scroll. Static model остаётся достаточным только для static finding.
7. Для T-427, T-428 и T-429: исправить platform expectations и отсутствующие files, затем повторить полные suites до завершения. Zero-tests import и неоконченный suite нельзя записывать в passed.
8. Для публикации: полный `python bin/hs.py gates` на clean repository и фактический CI result. Локальный selective snapshot не заменяет clean-clone gate.

### 14.2. Открытые вопросы для владельца и triage agent

- Достижимы ли arbitrary Workbench roots из production agent tool call path, и какие capabilities намеренно разрешены?
- Является ли owner accept при executor FAIL осознанной политикой? Если да, где она отображается отдельно от технического verdict?
- Существуют ли off-board review records для шести listed done tasks? Они не были выведены из отсутствия board полей.
- Какой runtime layout предполагается для child guard и host site-packages, чтобы разрешить N-PY-28?
- Отсутствующие T-429 helper и design document ошибка упаковки или намеренное удаление? Нужен owner disposition, не молчаливое удаление finding.
- Какой компонент обязан обновлять stored dispatch после board update и как блокируется устаревшая projection?
- Какие Rust и UI runtime проверки должны быть обязательным gate перед закрытием UI findings?

### 14.3. Правила публикации внешнего аудита

На момент финальной повторной проверки `docs/external-audits/` содержал: README.md. README требует один файл на audit, сохранение original name, source SHA-256 в triage или commit и disposition без dropping findings. Normalization пути допускается только с note и unchanged assertions. ([docs/external-audits/README.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/docs/external-audits/README.md), [каталог docs/external-audits](https://github.com/mak777uh/herness/tree/782a9a5ecc77f5397d64cb8129024118afa2e811/docs/external-audits))

`AGENTS.md` требует prescribed reading и green `python bin/hs.py gates` перед publication. Полный local gates здесь не run. Поэтому repository route должен использовать отдельный sanitized branch и draft PR, чтобы CI мог выполнить full gates на clean repository. Direct push в main, merge и заявление об успешном CI без фактического результата запрещены этим audit plan. ([AGENTS.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/AGENTS.md), [docs/external-audits/README.md](https://github.com/mak777uh/herness/blob/782a9a5ecc77f5397d64cb8129024118afa2e811/docs/external-audits/README.md))

Публикуемый packet должен содержать этот Markdown под оригинальным именем, sanitized triage с report SHA-256 и pinned source HEAD, а также disposition для каждой находки. Raw receipts, absolute paths, real goals, prompts, provider и quota details, schedules, owner-policy text, marker contents, node names и operational commit-message details в Zone A не входят.

SHA-256 этого файла вычисляется только после финального content write и sanitation scan. Он должен быть перенесён во внешний triage или commit metadata, а не дописан в сам файл постфактум, иначе digest снова изменится.

## 15. Zone A sanitation statement

Этот отчёт ограничен public-safe Zone A. В нём сохранены relative repository paths, task IDs, synthetic IDs, code identifiers и SHA-256 digests, необходимые для воспроизведения. Реальные цели, prompts, provider и quota детали, schedules, owner-policy текст, marker contents, абсолютные пути, IP addresses, node names и операционные commit-message детали исключены.

Для N-UI-39 точные credential-file paths не включены. Нет записанного secret value и нет заявления о compromise. Публичные GitHub URLs неизбежно содержат repository owner name `mak777uh`; это часть канонического public source link, а не добавленное операционное раскрытие.

Санитарный scanner различает raw substring и standalone word. Например, кириллическая подстрока внутри форм слов «исключать» или «выключать» не является отдельным sensitive term. Итоговый receipt хранит separate body и final counts, включая термины, которые намеренно появляются один раз в этой таблице объяснения.

| Проверка | Правило для publishable body |
|---|---|
| Absolute Unix и Windows paths | Не допускаются |
| IP addresses и node names | Не допускаются |
| Em dash и en dash | Не допускаются |
| `bootstrap`, `onion`, `proxy`, `token` | Не допускаются в publishable body |
| Standalone `ключ` | Не допускается; raw substring внутри других слов анализируется отдельно |
| Missing source URL | Generator останавливается, ссылка не выдумывается |
| Stale final HEAD recheck | Generator останавливается при возрасте более 900 секунд или изменённом HEAD |

---

Конец отчёта. Evidence pin: `782a9a5ecc77f5397d64cb8129024118afa2e811`. Финальная повторная проверка: `2026-12-19T08:52:54.211Z`. Все NOT_RUN и UNKNOWN сохранены намеренно.
