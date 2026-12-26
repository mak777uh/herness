# AGENT-ENV-HERNESS-T366-T429-AUDIT-TRIAGE-20261219

## 1. Резолюция

Источник: `docs/external-audits/AUDIT-EXTERNAL-2026-12-19-HERNESS-T366-T427-T428-T429.md`.

Pinned source HEAD: `782a9a5ecc77f5397d64cb8129024118afa2e811`.

Publication base notice: перед публикацией в `2026-12-19T08:56:09.720Z` `main` указывал на [`8248860080e29735f7a87a3f49119e6a3e48349e`](https://github.com/mak777uh/herness/commit/8248860080e29735f7a87a3f49119e6a3e48349e). Ветка publication создана от этого commit, чтобы diff PR содержал только два документа.

Весь evidence и все статусы этого packet относятся только к pin `782a9a5ecc77f5397d64cb8129024118afa2e811`. Commit `8248860080e29735f7a87a3f49119e6a3e48349e`, более поздние состояния `main`, включая T-430/triad, не проверялись. Для них статусы находок UNKNOWN, а не STILL_PRESENT или FIXED. Содержимое отчёта и его SHA-256 не менялись.

SHA-256 отчёта: `60bef4d1e7c8b1125445391b0b09c901384e97f1ba607a636c03ef73d32cea69`.

Размер и структура: 189724 байт, 1123 строк, 69 candidates, 101 semantic control rows.

Это sanitized external audit и triage packet. Он не содержит code fixes, не изменяет live board и не закрывает реальные задачи. Синтетические workers, reviewers, fixtures и disposable code остаются явно отделёнными от repository facts.

Полный локальный `python bin/hs.py gates` не запускался. Rust compilation и runtime, реальные UI clicks, provider calls, clean-clone verification и full CI также не выполнялись. Draft PR предназначен для review и фактического CI на clean repository. Merge до зелёных required gates запрещён.

## 2. Правила disposition

- Ни одна находка не отбрасывается без обоснования.
- STILL_PRESENT означает OPEN только в указанном режиме доказательства.
- FIXED относится к сформулированному наблюдению на pinned HEAD и требует регрессионного контроля.
- UNKNOWN означает OPEN_EVIDENCE_REQUIRED, а не PASS и не опровержение.
- Локальный selective snapshot не заменяет clean-clone gates и фактический CI result.

## 3. Disposition для 69 candidates

| ID | Приоритет | Статус на pin | Disposition | Требуемое действие |
|---|---|---|---|---|
| N-PY-01 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Отличать JSON null от строки None, отклонять неожиданные типы и добавить негативные тесты для всех четырёх типов записей. |
| N-PY-02 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Вынести проверку blocked_by в общий invariant claim, next и dispatch. Требовать существование и терминальное успешное состояние каждого blocker. |
| N-PY-03 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Определить, какие verdict закрывают blocker. Разделить технический результат исполнителя, independent verification и owner decision в проекциях. |
| N-PY-04 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Использовать один resolver активных и архивных задач во всех проекциях и командах. Зафиксировать единое правило готовности dependent после архивации. |
| N-PY-05 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Сохранять location архива в конфигурации или передавать его во все read/verify операции. Добавить round-trip test с нестандартным archive-dir. |
| N-PY-06 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Требовать авторизованного actor и явного transition для изменения плана. Для done/accepted либо запрещать правку, либо создавать новую revision с аудитом. |
| N-PY-07 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Основой idempotency делать pair ref и SHA-256 либо явную version. При изменении digest создавать новую intake-версию и не считать старую регистрацию актуальной. |
| N-PY-08 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Переводить ошибку загрузки в типизированный failed report, сохранять durable error inbox и не терять остальные проверки цикла. |
| N-PY-09 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Сделать все входные команды одной транзакционной регистрацией с одинаковыми marker и audit log. Добавить contract test для report и scan. |
| N-PY-10 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Аллоцировать identifier среди активных и архивных записей с повтором на новой кандидатуре. Не полагаться на ручное переименование архива. |
| N-PY-11 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Ловить decode ошибку на границе входа, записывать типизированную durable ошибку с ref и SHA и продолжать обработку других файлов. |
| N-PY-12 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Повторно читать свежую доску и повторять транзакцию с ограниченным backoff. Сохранять тот же digest-идентификатор, чтобы retry не дублировал задачу. |
| N-PY-13 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Требовать cryptographically strong run ID во finalization, journal и projection. Сериализовать overlapping callers или разделять state по run ID и использовать один parsing algorithm в Rust и Python. |
| N-PY-14 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Выполнять unread-first проверку до claim и до любого executor side effect. Повтор после ack должен продолжать ту же attempt без повторного неидемпотентного действия. |
| N-PY-15 | P3 | FIXED | VERIFY_FIXED. Сохранить регрессионный контроль. Закрытие после независимой проверки. | Сохранить регрессионный тест и не использовать текст заголовка как неявный eligibility channel. |
| N-PY-16 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Обновлять dispatch атомарно с board или stamped source revision. Потребителю следует отклонять stale projection по generated_at и source SHA, а не использовать remaining_open как актуальный. |
| N-PY-17 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Разрешать requeue только lead или owner по explicit role policy. Сохранять rejected verification в append-only history и требовать новую attempt вместо стирания контекста. |
| N-PY-18 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Возвращать structured skipped_agents с stable reason code для каждого исключённого агента и отделять disabled, quota, no eligible task и invalid agent. |
| N-PY-19 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Проверять explicit agent и role allowlist до планирования. Отклонять path separators и control characters, добавить негативные тесты до записи board и outbox. |
| N-PY-20 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Передавать board_path явно во _plan_assignments и убрать восстановление policy context через inspect.stack. Тестировать direct call, wrapper и isolated board независимо от имени caller. |
| N-PY-21 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Явно документировать и тестировать область environment override. Разделить global и workspace-specific reasons в коде, docstring и result. |
| N-PY-22 | P0 candidate | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Немедленно запретить сырые workspace paths от agent. Разрешать операции только по unguessable capability ID, который server сопоставляет с host-owned registered root, и отказывать close для любого unregistered root до recursive delete. |
| N-PY-23 | P0 candidate | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Привязать rollback к тому же registered workspace, проверять expected current и new hashes и аутентифицировать запрос операции. Не доверять его root и содержимому без server-side проверки. |
| N-PY-24 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Перегенерировать evidence после final file state. В CI перед accepting PASS проверять существование и SHA-256 каждого referenced source и evidence file. |
| N-PY-25 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Использовать одну normalization function для snapshot, read, dry-run, apply, verify и rollback. Добавить CRLF и CR-only round-trip tests. |
| N-PY-26 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Потоково читать и завершать child при byte limit через bounded pipes или temporary files. Добавить тест с выводом намного больше лимита и измерением памяти. |
| N-PY-27 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Явно маркировать Windows-only vectors и использовать platform-specific expectations. Запускать оставшуюся матрицу на каждой supported OS с независимыми Linux controls. |
| N-PY-28 | P2 | UNKNOWN | OPEN_EVIDENCE_REQUIRED. Нужен runtime или production evidence. PASS по умолчанию запрещён. | Согласовать docs и guard: явно разрешить declared dependencies либо ограничить sys.path и reads стандартной библиотекой и workspace. Добавить матрицу системных и vendored packages. |
| N-PY-29 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Проверять фактический target path для каждого write event и разрешать подтверждённые in-workspace операции в RW mode. Сохранить негативные outside controls. |
| N-PY-30 | P3 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Назначить один однозначный task ID на work item и исправить stale comments и evidence links без переписывания sealed history. |
| N-PY-31 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Не показывать PARTIAL работу как done или accepted capability до зелёных исправлений. Либо ввести отдельный non-accepted terminal state с явной owner policy и понятной проекцией. |
| N-PY-32 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Перегенерировать result evidence после final code state. Gate submission на равенство всех digests и существование каждого referenced файла в том же commit. |
| N-PY-33 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Закоммитить helper и document либо исправить imports и evidence references. Добавить committed-file-only CI smoke test, который импортирует каждый test module без локальных untracked helpers. |
| N-PY-34 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Убрать platform-colliding duplicate vectors и задать platform-specific expectations явно. Полностью запускать suite на POSIX и Windows CI вместо остановки на первой коллизии. |
| N-UI-01 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Связать каждое manual board transition с cancellation или invalidation активного job и attempt. Поздний Finish должен быть отклонён по job identity и revision. |
| N-UI-02 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Блокировать destructive и terminal manual actions во время active job либо сначала отменять job. Сохранять late result в attempt history с explicit conflict вместо молчаливой потери. |
| N-UI-03 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Хранить исходный action payload и attempt ID вместе с ошибкой. Retry должен повторять именно его либо явно предлагать новое manual действие. |
| N-UI-04 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Сохранять original kind, task ID, full payload и board state. Retry должен явно выбирать board requeue или manual fork и отображать выбранный transition. |
| N-UI-05 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Принимать goal completion marker только от текущего goal run и expected revision. Игнорировать unrelated manual jobs и логировать rejected marker attempt. |
| N-UI-06 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Разделить manual board_auto и Continuous политики. При Err применять explicit retry budget, backoff и blocked reason независимо от Continuous toggle. |
| N-UI-07 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Использовать одну transaction outbox для claim, running state и goal revision. При любом pre-send или send failure откатывать либо сохранять durable pending state с видимой ошибкой и recovery owner. |
| N-UI-08 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Очищать draft только после durable accept. При failure восстанавливать исходный текст и attachments с тем же draft revision. |
| N-UI-09 | P3 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Добавлять module prompt к draft с разделителем и undo snapshot либо показывать confirmation перед заменой непустого текста. |
| N-UI-10 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Сначала валидировать room state и persist goal, затем очищать draft только после успешного accept. На error сохранять текст. |
| N-UI-11 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Использовать тот же session fallback, что и automatic path. Явно возвращать enqueue rejection и не увеличивать runs без durable accept. |
| N-UI-15 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Перед archive blocker разрешать операцию только с explicit dependent policy. Либо сохранять resolvable архивную ссылку и пересчитывать readiness, либо оставлять dependent blocked с понятной причиной. |
| N-UI-16 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Хранить monotonic numeric sequence или created_at с tie breaker и сортировать по ним, а не по полному строковому identifier. |
| N-UI-17 | P3 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | После Rust compile и UI review применить однократное удаление дубля через отдельный change. Сохранить preservation tests для всех соседних controls и не считать disposable candidate готовым fix. |
| N-UI-18 | P3 | FIXED | VERIFY_FIXED. Сохранить регрессионный контроль. Закрытие после независимой проверки. | Не закрывать отдельные ordering и domain находки этой классификацией. Обновить stale UI wording после единого contract test. |
| N-UI-19 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Переименовать действие в claim-and-launch или разделить assign и launch. Удалить dead public paths либо документировать их external caller и owner checks. |
| N-UI-20 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Добавлять job ID, attempt ID и revision в каждое Finish. Отклонять duplicate и stale события до изменения board или running fields и записывать conflict receipt. |
| N-UI-21 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Сделать зависимость explicit в UI и policy engine. Либо требовать оба разрешения, либо показывать, что Continuous переопределяет board_auto, с отдельным audit event. |
| N-UI-22 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Использовать stable schedule ID и idempotency key до save. При failure откатывать memory или показывать unsaved state и повторно сохранять тот же ID без дубля. |
| N-UI-25 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Перед selection валидировать session и показывать actionable error с реконструкцией session. Не создавать видимость успешного переключения без working contour. |
| N-UI-26 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Требовать execution PASS и независимое подтверждение перед goal complete или next round. FAIL должен блокировать продвижение с видимой причиной. |
| N-UI-27 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Разделить transport delivery, execution verdict и verification. UNKNOWN не должен reset failure counter или satisfy success condition. |
| N-UI-28 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | При Continuous stop переводить связанный goal в paused или blocked с той же причиной. Resume требовать явного owner action и новой revision. |
| N-UI-29 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Не очищать draft до durable commit и использовать single session revision для memory и disk. На failure восстанавливать предыдущую active session и текст. |
| N-UI-30 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Выполнять validation и audit до commit либо предоставить компенсирующую транзакцию. Состояние memory должно отражать только durable state с explicit pending marker. |
| N-UI-31 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Показывать save error и откатывать toggle до подтверждённого state. Добавить unsaved indicator и повторную сверку перед Run now. |
| N-UI-32 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Выбирать один terminal outcome на операцию. Success notification отправлять только после durable save с тем же schedule ID. |
| N-UI-33 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Применять settings transaction с rollback и одним notification. UI value должен происходить от подтверждённой revision, а не от оптимистичного memory без marker. |
| N-UI-34 | P1 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Сериализовать goal revision и persistence перед side effects. Любой save failure должен блокировать notification и enqueue, откатывать memory или показывать durable pending conflict. |
| N-UI-35 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Заполнять run_id из actual host run или ChatRow.id и добавить cross-contour identity test. Не использовать local timestamp как идентификатор. |
| N-UI-36 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Определить единый effort domain на всех контурах. Для max добавить explicit validated mapping или отклонение до request и тестировать invalid value без наследования предыдущего state. |
| N-UI-37 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | При редактировании option или custom text автоматически снимать Skip либо блокировать contradictory submit. Унифицировать Rust и Python validation и projection, добавить два regression scenarios и positive controls. |
| N-UI-38 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Проверять actor, owner, job ID и attempt revision в complete. При прямом assign инвалидировать предыдущие worker attempts и добавить stale-owner negative test. |
| N-UI-39 | P2 | STILL_PRESENT | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. | Заменить локальные расположения на generic support correlation ID. Не включать credential material и storage layout в UI error details, добавить static secret metadata scan. |
| N-RUST-01 | P2 | UNKNOWN | OPEN_EVIDENCE_REQUIRED. Нужен runtime или production evidence. PASS по умолчанию запрещён. | Применять и валидировать effort текущего request до snapshot, который используется в body. Добавить Rust integration test с двумя последовательными разными values и explicit first-request case. |

## 4. Disposition для ранее известных наблюдений

| ID | Статус на pin | Область | Disposition |
|---|---|---|---|
| F-06 | STILL_PRESENT | Historical outbox events становятся orphaned после synthetic completion; в T-366 fixture 43 orphans, в trajectory 36 | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. |
| F-18 | STILL_PRESENT | Legacy direct finish instruction остаётся в source; пустая stored projection не удаляет code path | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. |
| F-42 | STILL_PRESENT | Только для listed real tasks T-366, T-395, T-415, T-427, T-428 и T-429: done без staged board records. Off-board review не отрицается | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. |
| F-64 | STILL_PRESENT | Real renderers дали rc=1 и drift: stored/generated SHA-256 различаются для WORKLIST и AGENT_STATE; --write и --sync не использовались | OPEN. Подтвердить владельцем и исправить отдельным изменением. В этом PR кода fixes нет. |

## 5. Проверки перед любым merge

1. Запустить полный `python bin/hs.py gates` на clean repository и сохранить фактический результат.
2. Выполнить требуемые Rust и UI runtime проверки. STATIC и MODEL не заменяют их.
3. Повторить отдельные красные или незавершённые suites для T-427, T-428 и T-429 до завершения.
4. Проверить production reachability для P0 candidates N-PY-22 и N-PY-23 без заявления о compromise без evidence.
5. Сверить report SHA-256 и pinned HEAD после любого изменения файла. При изменении содержимого обновить triage digest.
6. Рассмотреть каждую строку disposition. Молчаливое удаление находки запрещено.
7. Отдельно решить, нужен ли новый аудит для `8248860080e29735f7a87a3f49119e6a3e48349e` и более поздних состояний `main`. Текущий packet эту проверку не закрывает.

## 6. Publication receipt

Readback SHA-256 подтверждён: `60bef4d1e7c8b1125445391b0b09c901384e97f1ba607a636c03ef73d32cea69`.

Санитарный scanner отчёта: PASS. В publishable body абсолютные пути=0, Windows paths=0, IP addresses=0, em dash=0, en dash=0.

Отчёт ограничен Zone A. Операционные детали, реальные цели, prompts, provider и quota сведения, schedules, owner-policy текст, marker contents, node names и точные credential-file paths не включены. Объяснение отдельных служебных терминов находится в разделе 15 самого отчёта.

Шаблон PR в pinned repository не найден. Описание PR поэтому содержит явные summary, evidence limits, sanitation и required CI sections.

