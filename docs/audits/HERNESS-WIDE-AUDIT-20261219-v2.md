# Herness: широкий аудит, системные риски и первые принципы совместной работы

**Объект:** монорепозиторий `mak777uh/herness`, pinned commit `a05f11d0e872ec8e2c4f372d4c65dd74f6a37995`, 19.12.2026 01:32:29 UTC.  
**Режим:** чтение, статический анализ и безвредные синтетические микропроверки вне исходного дерева. Репозиторий не изменялся, коммиты, push, PR и публикации изменений не делались.  
**Важно:** это не построчная сертификация всех 6181 файлов и не runtime-аудит. Полнота покрытия и непроверенные контуры явно указаны ниже.

## 1. Как я понял запрос

Нужен не только список ошибок в отдельных функциях. Нужен взгляд сверху на код, задачи, инструкции, документацию, состояния, границы доверия, доказательства, выпуск, интерфейс и принципы Harness. Отдельно нужны идеи от первых принципов о совместной работе человека и агента, без автоматического переноса привычных представлений о человеке, чате или детерминированном инструменте.

Поэтому отчёт разделяет пять разных вещей:

1. что непосредственно видно в pinned-коде;
2. что воспроизведено в изолированной synthetic-проверке;
3. что остаётся риском до runtime-проверки;
4. что является инженерной или продуктовой оценкой;
5. что предлагается как фальсифицируемая гипотеза.

## 2. Главные выводы

1. **Эпистемическое ядро важнее количества функций.** Формально поддержанный `PASS` сейчас не равен воспроизведённому факту: проверка evidence может подтвердить формат ссылки и хэша, но не исполнение команды, байты артефакта или независимость свидетеля. Нужны разные состояния `asserted / stored / hash-verified / reproduced / accepted`, а не один зелёный статус. Это находка F-41. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [lab/tasks/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/README.md))
2. **Есть fail-open границы и ложный зелёный автоматизации.** В scoped synthetic-проверках неизвестный Python tool уходил в shell, `GrepTool` читал запрещённые `.env` и `credentials.yaml`, malformed tool call превращался в пустую команду, `flail` и часть `SKIP` давали `rc=0`. Это не доказательство remote exploit или обхода Rust `admit()`, но достаточное основание для fail-closed regression tests. F-01, F-02, F-03, F-20, F-52, F-60. ([core/tools.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/tools.py), [core/live.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/live.py), [bin/hs.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/hs.py), [bin/verify_claims.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_claims.py), [tests/test_contracts.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/test_contracts.py))
3. **Общий системный риск: нет согласованной transaction boundary и authenticated principal.** Повреждённое состояние может стать пустым, конкурентные writers теряют append-only записи, crash окно теряет wakeup, задача распределена по нескольким файлам, а роли verifier/lead/owner в object API задаются вызывающей стороной. Атомарный rename одного JSON эти проблемы не решает. F-05, F-07, F-27, F-30, F-32, F-33. ([core/coordination.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/coordination.py), [core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py))
4. **Принятый процесс расходится с исполняемым контуром и инструкциями.** T-347 добавил `submit → verify → accept`, но прямой `finish → done` ещё доступен, dispatcher и документация продолжают учить старому пути. Новые D-145…D-152 и задачи триажа не видны в проверенных public entrypoints и generated projections. Это дрейф текущей рамки, а не доказательство того, что локальная более новая доска пуста. F-18, F-47, F-64. ([lab/tasks/T-347-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-347-result.json), [docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md), [docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md))
5. **Воспроизводимость и provenance нужно чинить до расширения способностей.** Найдены absolute refs, duplicate-hash evidence, рекорд верификации без digest артефакта, пропуск удаления последнего journal event, mutable action tags, `curl ... | sh` и rolling build, который мутирует repository. Исторический mismatch не назван фальсификацией, а unresolved reference не названа отсутствующим доказательством. F-43, F-45, F-46, F-51, F-53, F-54. ([lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks), [bin/verification_record.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verification_record.py), [bin/verify_journal.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_journal.py), [.github/workflows/gates.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/gates.yml), [.github/workflows/ui-daily.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-daily.yml))
6. **UI должен различать утверждение, проверку, согласие и отмену.** Одиночное удаление не имеет confirm/archive/undo, schedule deletion игнорирует ошибку сохранения, batch answer смешивает разные классы согласия, а `completed` смешивает ручное закрытие владельцем и независимую проверку. Отдельно статически видны риски overwrite повреждённой доски, stale lock takeover и рассогласования tasks/log/archive. F-65…F-70. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs), [herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/ask_user.rs))
7. **Фундамент сохранять, big-bang не начинать.** Сильны явные принципы независимого свидетельства, `Organization > agent`, negative tests, `not_claimed`, лексикографический приоритет истины и безопасности над скоростью, а также триаж, который прямо запрещает искусственные связи и обязательный unified event log. Сначала минимальные механизмы: strict schemas, single-writer или CAS, idempotency keys, recovery/saga, typed `UNKNOWN/CONFLICT`, fault injection. ([docs/PRINCIPLES.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRINCIPLES.md), [docs/PRODUCT.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRODUCT.md), [docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md))

## 3. Метод, восстановление и фактическое покрытие

### 3.1 Сохранность после Retry

Рабочая база не потеряна. Перед написанием этого отчёта восстановительный снимок повторно проверен: **1416/1416 файлов**, все размеры и Git blob SHA совпали, missing, extra и mismatches пустые. Два пустых `.gitkeep` placeholders были восстановлены из уже проверенных записей пустого Git blob, содержательный код не менялся.

Отдельно сохранён восстановительный архив **herness-full-audit-recovery-2026-12-19.tar.gz**, 8.0 MiB, 2243 archive entries. SHA-256: `8369d85e9725279abe9bc70609704e05beab8616129c98b614c13464946ddd74`. Это контрольная точка до финального связного отчёта, а не новый релиз репозитория.

### 3.2 Что означает покрытие

| Мера | Результат | Как читать |
|---|---:|---|
| Весь pinned manifest | 6803 записи, 6181 файл, 63 479 788 байт | Инвентарь дерева, не объём прочитанного |
| Получено и SHA-проверено | 1416 файлов, 15 810 469 байт, 270 733 строки | Содержимое сверено с pinned Git blob |
| Выбранный primary universe | 882/882 | Выбранная задача покрытия закрыта, но это не построчное чтение каждого файла |
| Только binary metadata | 10 файлов | Путь, размер и SHA проверены, содержимое не ревьюилось как source |
| Содержимое не получено | 4755 файлов | Выводы об этих файлах не делаются |
| Result-файлы задач | 192/192 SHA-проверены | 176 PASS, 16 PARTIAL, 2589 evidence items, без повторного исполнения |
| Synthetic microchecks | 49/49 ожидаемых наблюдений | Включены negative controls и design-limit checks, это не 49 дефектов и не full suite |
| Регистр находок | F-01…F-71, всего 71 | У каждой есть приоритет, статус, граница доказательства и рекомендация |

Из полного manifest остаётся **4765 файлов без содержательного ревью**: 4755 не получены и 10 учтены только по binary metadata. Основные неполные области: `parts` 2084 не полученных файла, `lab` 1180, `research` 1160, `runs` 190, `accept` 141. Поэтому название отчёта намеренно говорит «широкий аудит», а не «проверен весь код».

Полный `lab/tasks/board.json` через inspected retrieval methods не получен. Выводы о доске опираются на generated projections, result-файлы и доступные фрагменты. Из этого нельзя заключать, что локальная более новая доска не содержит спорных задач.

### 3.3 Классы доказательств

- **CONFIRMED-MICRO:** поведение воспроизведено на SHA-проверенном snapshot в temporary dirs. Это не production exploit и не Windows/QEMU/UI E2E.
- **STATIC:** вывод непосредственно следует из pinned-кода или данных, но полный runtime-сценарий не запускался.
- **RISK:** результат зависит от конфигурации, writer boundary, прав или runtime. Указан нужный тест.
- **ASSESSMENT:** инженерная или продуктовая оценка, а не измеренный факт.
- **HYPOTHESIS:** идея с экспериментом и условием опровержения.
- **N/A, NOT_RUN, UNKNOWN:** не PASS. Отсутствие запуска не превращается в зелёный результат.

### 3.4 Чего этот аудит не делал

Нет Windows desktop, Rust/cargo, graphical display и UI automation. Приложение не запускалось, кнопки не нажимались, скриншоты не делались. Не запускались полный test suite, clean-clone, repository gates и QEMU. Synthetic microchecks не доказывают производственную эксплуатируемость. Ни одна static-находка ниже не должна читаться как выполненный click-through.

## 4. Карта системы и контуров работы

- **Владелец и конституция.** Цель R5 описывает живую проверяемую организацию сотрудничества, где у владельца и агента-посредника есть собственные среды, задачи и границы, а общий контур является импактной координацией. При этом QF T-317 зафиксирован как NO-GO/BLOCKED 0/4, новые способности удержаны. ([docs/GOAL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GOAL.md))
- **Модель и provider bridge.** Вероятностный ответ модели превращается в tool calls, сообщения и решения. Риск начинается не после «плохой модели», а на границе парсинга, схемы, identities и полномочий. F-02, F-10, F-28, F-40, F-58, F-59. ([core/live.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/live.py), [provider/server.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/server.py))
- **Инструменты и изоляция.** Python `core`, Rust `core-rs`, room build, QEMU и sandbox образуют несколько разных контуров. Нельзя переносить вывод об одном диспетчере на другой без отдельной проверки. F-01 прямо scoped к Python/`hs live`, а F-14 фиксирует честные ограничения audit hooks и Landlock probe. ([core/tools.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/tools.py), [core-rs/src/admit.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/admit.rs), [core/cell_sandbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/cell_sandbox.py))
- **Задачи и организационная память.** Board, attempts, questions, comments, history, leases, outbox, coordination и UI stores хранят связанное состояние в разных файлах. Главный вопрос не «какой JSON надёжнее», а «где начинается и заканчивается одна recoverable operation». F-05…F-09, F-27, F-32, F-33, F-62, F-65…F-67. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs))
- **Доказательства и приёмка.** Evidence, journals, result-файлы, verification records, accept и owner decision должны образовывать цепочку provenance. Сейчас формальная связность местами сильнее фактической воспроизводимости. F-41…F-44, F-51…F-54. ([bin/verification_record.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verification_record.py), [bin/verify_journal.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_journal.py), [lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks))
- **UI и выпуск.** Public pinned source, local implementation и deployed binary должны связываться immutable HEAD, dirty state и source archive. Rolling channel и stable release нельзя смешивать. F-44…F-46, F-68…F-70. ([.github/workflows/ui-daily.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-daily.yml), [.github/workflows/ui-release.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-release.yml), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs))
- **Lab, задачи и документация.** Это не второстепенный архив, а часть runtime эпистемологии: именно здесь решение превращается или не превращается в проверяемое обязательство. F-18, F-42, F-43, F-47, F-62…F-64. ([lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md), [AGENTS.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/AGENTS.md), [README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/README.md))

## 5. Сквозной диагноз

Многие находки являются разными проявлениями одной проблемы: **намерение, полномочие, эффект, доказательство и суждение записаны, но не всегда связаны одной типизированной операцией с идентичностью, схемой, автором и восстановлением**.

Отсюда следуют пять проектных выводов:

1. **Atomic file write ≠ atomic operation.** `os.replace` защищает отдельный файл от torn write, но не сохраняет два комментария от разных writers и не связывает board, history, question и audit. ([core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [core/task_comments.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_comments.py), [core/coordination.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/coordination.py))
2. **Append-only prefix check ≠ независимое свидетельство.** Копия того же файла и запись того же write-closure не становятся независимыми свидетелями от повторения. ([core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks))
3. **Role name ≠ authenticated principal.** Строка `lead` в вызове API не доказывает, что вызывающий процесс действительно lead. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/owner_auth.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/owner_auth.py))
4. **Формат хэша не равен проверке хэша.** Наличие поля `sha256` не доказывает, что байты прочитаны и совпали. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [bin/verification_record.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verification_record.py))
5. **Instruction ≠ enforcement.** Markdown может задавать контракт, но direct API, UI write path и automation обязаны независимо отклонять запрещённый переход. ([docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py))

Это **ASSESSMENT**, синтезирующий находки, а не новая отдельная уязвимость. Правильная реакция не unified event log по умолчанию, а серия минимальных механизмов с fault-injection и измерением сложности.

## 6. Аудит задач и evidence

Проверены 192 result-файла: 176 `PASS`, 16 `PARTIAL`, 2589 evidence items. У всех есть limitations; `PARTIAL/VOID/N-A` без reason и `PASS` без protocol support в проверенной форме не найдены. Это сильная сторона дисциплины записи. Но проверена **форма поддержки**, а не независимое воспроизведение каждого утверждения. ([lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks))

| Проверка | Результат | Граница интерпретации |
|---|---:|---|
| Evidence kinds | 255 command, 2106 file, 216 test, 6 report, 4 log, 2 ci | Количество ссылок не равно количеству независимых witnesses |
| Reference resolution | 576 manifest_exact, 195 manifest_mapped, 1345 unresolved_not_in_manifest, 473 non-file assertion | mapped и unresolved не доказывают match или falsification |
| Content comparison | 171 match, 294 mismatch, 306 not_downloaded, 1345 unresolved | Mismatch может быть исторической версией, не обвинением |
| Absolute references | 298 в 64 задачах | Снижают переносимость и независимую воспроизводимость |
| Duplicate-hash groups | 30 групп в 26 задачах | Copy или empty file нельзя автоматически считать независимым witness |
| Narrative conflicts | T-195 и T-196 | Structured `PARTIAL` расходится с narrative `PASS` |
| Unknown result keys | correction, old_verdict, ui_commit, ui_repo | Потребляемая схема молча игнорирует часть исправлений и provenance |
| Worklist cross-check | 19 match, 1 missing result | Для T-338 отсутствует public result packet, но работа не объявляется невыполненной |
| Questions | 53 open questions, 56 blocked tasks | Сырое неравенство само по себе не дефект, нужны typed reasons и lifecycle links |

Отдельно T-338: WORKLIST относит задачу к closed PASS, но T-338-result.json (lab/tasks result, absent in audit snapshot) отсутствует в pinned manifest, при этом существуют report и design document. Это разрыв публичного result packet, не доказательство ложности PASS. ([lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md), [lab/reports/T-338-BLOCKCHAIN-AUDIT.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/reports/T-338-BLOCKCHAIN-AUDIT.md), [docs/BLOCKCHAIN-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/BLOCKCHAIN-HERNESS-R0.md))

## 7. Принципы Harness: сохранить, уточнить, проверить

### 7.1 Сильная рамка, которую не стоит выбрасывать

`PRINCIPLES.md`, `PRODUCT.md`, `GOAL.md` и актуальный план содержат редко встречающуюся настолько явную связку: истина и свидетельство, независимые каналы, негативные тесты, append-only история, `not_claimed`, Boundary/Bridge/Evidence, замена исполнителя без потери организации и принятый владельцем результат вместо числа зелёных гейтов. ([docs/PRINCIPLES.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRINCIPLES.md), [docs/PRODUCT.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRODUCT.md), [docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md))

`VISION.md` сам помечен историческим манифестом от 29.10.2026, поэтому его нельзя использовать как текущее состояние. Актуальная рабочая рамка от 18.12.2026 находится в `HERNESS-OPTIMAL-PLAN-2026-12-18.md`, а более новые направления 19.12 требуют отдельной публикации в current entrypoint. ([docs/VISION.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/VISION.md), [docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md))

Технические положительные контроли тоже важны: `enforcement_matrix` ограничивает eval алфавитом, `cell_sandbox` честно объявляет audit hooks не OS isolation, Landlock probe не выдаётся за применённый ruleset. На каноническом последовательном HSJ3 от Rust `loopmod` проекция `ask_user` и `todo_write` в microcheck была корректна. Остаточный риск относится к malformed/unpaired stream и отдельному test oracle, а не к доказанной misattribution на каноническом пути. F-14, F-24, F-61. ([bin/enforcement_matrix.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/enforcement_matrix.py), [core/cell_sandbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/cell_sandbox.py), [core-rs/src/loopmod.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/loopmod.rs), [tests/plan_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/plan_cases.py))

### 7.2 Как D-145…D-152 сталкиваются с найденным кодом

Триаж 19.12 принимает восемь принципов как direction, но прямо не объявляет их реализованными. Ниже моя системная карта, а не утверждение о выполнении задач. ([docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md))

| Принцип | Что аудит подтверждает как нужное усиление | Связанные находки |
|---|---|---|
| D-145 Durable Intent | Raw intent должен сохраняться до LLM, с stable ID, idempotency и conflict handling | F-05, F-27, F-33 |
| D-146 Context on Demand | Freshness по содержимому и revisions, bounded relevant context вместо всей истории | F-16, F-39, F-47 |
| D-147 Deterministic Boundaries | Strict tool/schema validation, authenticated principal, CAS/single-writer на каждом write path | F-01, F-03, F-29, F-30, F-32 |
| D-148 Verified Progress | Submit, verify и accept должны быть интегрированы в controller, UI и docs | F-18, F-41, F-68 |
| D-149 Interruptible Work | Safe boundaries, operation IDs, recoverable wakeup и lock ownership | F-33, F-38, F-66, F-67 |
| D-150 Minimal Cognitive Overhead | Детерминированные проверки не перекладывать на модель, ограничить meta-work и дубли контуров | F-48, F-64 |
| D-151 Epistemic Integrity | Fact, assertion, hypothesis, unknown, conflict и accepted должны быть различимы в данных и UI | F-41, F-42, F-52, F-59 |
| D-152 No Artificial Organization | Duplicate copies и формальные links не считать независимостью или смысловой связью | F-43, F-47, F-64 |

### 7.3 QF-hold и открытое решение владельца

F-71 остаётся открытым решением владельца. `GOAL.md` и README фиксируют QF NO-GO/BLOCKED и требование отдельного owner-approved prereg для новых способностей. Триаж 19.12 одновременно сохраняет QF-hold и принимает направления для scheduler, Knowledge, refs, Inbox и UI. Это может быть легитимный `substrate_repair`, но в проверенных entrypoints нет постатейной классификации `substrate_repair / measurement / new_capability` и required gate для каждой спорной задачи. До решения нельзя ни объявлять нарушение QF, ни молча считать новые возможности разрешёнными. ([docs/GOAL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GOAL.md), [README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/README.md), [docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md))

## 8. Совместная работа человека и агента от первых принципов

### 8.1 Исходная посылка

Следующая формулировка является **HYPOTHESIS**, не доказанным законом:

> Единица совместной работы: не сообщение в чате и не изолированная задача, а цепочка `intent → bounded delegation → observable execution → evidence → human decision → reversible commitment → continuation`.

Чат может быть одним из входов. Задача может быть одной из проекций. Но ни то, ни другое само по себе не гарантирует сохранность намерения, ограничение эффекта, проверку результата или возможность отмены.

Для агента предлагается модель не человека и не обычного детерминированного инструмента, а **вероятностного заменяемого исполнителя с ограниченными capabilities, собственной средой и durable memory**. От человека его отличает не «меньший интеллект», а другая природа ошибок: правдоподобная интерпретация может быть неверна, контекст может устареть, один и тот же вход может дать другой stream, а заявление о действии не равно действию.

### 8.2 Четыре вопроса нельзя сливать в один статус

| Вопрос | Владелец ответа | Пример состояния |
|---|---|---|
| Чего я хочу? | Владелец, с Durable Intent и revision | `intent captured / ambiguous / superseded` |
| Что агент имеет право и возможность сделать? | Deterministic policy и authenticated authority | `allowed / denied / unknown / expired` |
| Что фактически произошло? | Observable execution и independent evidence | `asserted / stored / hash-verified / reproduced / conflict` |
| Что считать принятым результатом? | Владелец или независимый authorised gate | `submitted / verified / accepted / rejected / owner_closed` |

Один бейдж `PASS` не может одновременно отвечать на все четыре вопроса. Один `completed` не должен скрывать разницу между «владелец закрыл вручную», «агент submitted», «проверка reproduced» и «владелец accepted».

### 8.3 Интерфейс как поверхность полномочий и обратимости

Из этого следуют шесть интерфейсных инвариантов:

1. **Authority visible.** Перед действием видны actor, action, object, scope, expected effects, expiry и required evidence.
2. **Видно текущее состояние.** Показываются revision, freshness, blockers и next safe action, а не только последнее сообщение.
3. **Proof state visible.** Пользователь видит, кто утверждает, кто хранит, кто хэш-проверил, кто воспроизвёл и кто принял.
4. **Uncertainty visible.** `UNKNOWN`, `CONFLICT`, `NOT_RUN` и stale context не схлопываются в успех или нейтральный серый текст.
5. **Reversibility visible.** До необратимого действия показаны preview, archive, undo и цена отмены. После действия виден результат сохранения.
6. **Attention bounded.** По умолчанию owner tasks, results и joint progress, internals по запросу. Это согласуется с D-124, но не оправдывает скрытие proof state или consent. ([docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md))

### 8.4 Consent как специфичное ограниченное полномочие

Предлагаемая минимальная форма согласия:

`consent = (authenticated_principal, action, object, scope, expected_effects, required_evidence, expiry, reversibility)`.

Из неё следуют практические правила:

- пустой ответ означает skip, не согласие;
- dry-run allow не означает authorization granted для оценённого действия;
- batch допустим только для одинакового consent-класса, с preview каждого итога;
- изменение object, scope или expected effects создаёт новую revision и требует повторной авторизации;
- отзыв должен действовать на активные leases, а не только запрещать новые запуски;
- агент должен иметь typed `refuse` и typed `ask`, а не выбирать между молчаливым действием и бесконечным вопросом.

Это напрямую связано с F-10, F-40, F-55…F-59 и F-70, но формулируется как общий продуктовый принцип.

### 8.5 Память, контекст и прерывание

Три разных хранилища нельзя подменять одно другим:

- **Durable record:** raw intent, обязательства, ограничения, артефакты и доказательства переживают модель.
- **ContextPack:** ограниченная проекция для текущего исполнителя, с revisions, sources, unread items и fingerprint.
- **Conversation:** исторический транспорт и интерфейс наблюдения, не обязательная память организации.

Перед claim или действием свежесть ContextPack проверяется по содержимому и revisions. При critical change контекст перестраивается, а начатая операция либо останавливается на safe boundary, либо получает явный conflict. Handoff должен вычисляться из task state, submissions, verification, evidence, dependencies и lease, а агентское summary быть только дополнительным источником. Это продолжает принятый триаж, но добавляет требование измерять stale execution и стоимость восстановления. ([docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md))

### 8.6 Метрики, которые соответствуют первой принципиальной модели

В качестве основной метрики не подходят ни `pass@1`, ни число автономных шагов. Предлагаемый вектор:

- доля принятых владельцем полезных исходов без правки;
- время до **правильного** решения владельца;
- false-green rate и доля unauthorized effects, последняя обязана быть нулевой;
- потеря и duplication intent/effects после fault injection;
- успешность undo/recovery и время до safe continuation;
- правильность понимания consent, включая отказы;
- стоимость прерывания владельца и число ненужных вопросов;
- размер ContextPack, stale execution rate и полезный прогресс на единицу compute;
- стоимость поддержания доказательств и доля external rescue.

Единый score здесь вреден: он может усреднить нулевое нарушение границы с удобством и снова спрятать критический отказ.

### 8.7 Предварительно зарегистрированные эксперименты и условия остановки

Пороги по времени и стоимости нужно зафиксировать до прогона на исходном замере. Ниже заданы основная метрика и условия остановки, без выдуманных p95.

| Гипотеза | Минимальный эксперимент | Основная метрика | Условие остановки |
|---|---|---|---|
| H1. Явные состояния доказательства снижают ложное принятие | Сравнить текущий `completed/PASS` с многоуровневыми proof states на специально подготовленных задачах с заведомо ложными или устаревшими доказательствами | Доля false-green и время до правильного решения | Нет улучшения основной метрики или растёт доля ошибочных accepted при том же budget |
| H2. Специфичное согласие безопаснее пакетного | Смешанные по классу действия, сравнить batch и per-class preview на одинаковых задачах | Случайные approvals и правильные refusals | Любой unauthorized effect останавливает контур; нет отличия от batch при измеримой дополнительной стоимости внимания |
| H3. Durable capture до LLM сохраняет intent | Crash injection до и после capture, interpretation и placement | Потерянный intent, duplicate effects и успешность recovery | Исходный вариант не теряет intent в representative fault matrix либо overhead превышает prereg limit без пользы |
| H4. Context on Demand лучше полной истории | Одинаковые задачи, модель и budget, сравнить full history и revisioned ContextPack | Правильное next action, stale execution и tokens | Full history не хуже при равной стоимости либо ContextPack чаще теряет required constraints |
| H5. Reversible commitment реально восстанавливает | Destructive operations только в sandbox, отказ на каждой стадии save/log/archive | Успешность restore и data loss | Undo создаёт ложную уверенность, не восстанавливает bytes/state или дублирует эффекты |
| H6. Фоновая работа полезна только при известном owner state | Host-confirmed absence против unknown presence, bounded slices и owner interrupt | Полезный accepted progress и owner interruption cost | Любой effect при unknown authority или рост прерываний без принятых исходов |
| H7. Предложенные агентом варианты UI улучшают совместную работу | Сравнить fixed UI и 2-4 agent-proposed variants на реальных owner tasks | Accepted outcome на единицу owner attention и compute | Больше meta-work и вариантов без улучшения accepted outcome после prereg числа итераций |

## 9. Приоритизированный план исправлений

Каждая волна начинается с regression test, который падает на pinned code. Исправление не считается закрытым, пока негативный тест не доказывает отсутствие side effect, а не только наличие сообщения об ошибке.

### Волна 0. Решения владельца и заморозка расходимостей

- Классифицировать спорные задачи по F-71 и назначить required gate.
- Назначить один current entrypoint с owner, `source_revision` и `generated_at`.
- Зафиксировать trust boundary для same-user processes, local services и UI writer.
- Решить canonical task ID, `T-*` versus `tq-*`, и конфликт D-143 min-1-link с `unplaced`.
- Не добавлять новые способности и не делать big-bang migration.

**Выход:** каждая активная задача имеет класс, владельца, gate и видимую current projection.

### Волна 1. Fail-closed tool, schema и automation boundaries

F-01, F-02, F-03, F-10, F-20, F-22, F-28, F-29, F-30, F-40, F-52, F-59, F-60.

- Неизвестный tool и malformed arguments дают typed refusal до side effect.
- Общий deny policy применяется ко всем read path, с byte/time/regex budgets.
- Strict answer/actor/callId validation на Python и Rust write paths.
- `flail`, budget exhaustion, `SKIP`, `UNKNOWN` и not-runnable без expectation не дают зелёный parent result.
- Caller-supplied role больше не считается authenticated principal.

**Выход:** negative tests доказывают отсутствие файла, сетевого эффекта, мутации и ложного `rc=0`.

### Волна 2. Content freshness, transaction recovery и journal integrity

F-05…F-07, F-16, F-17, F-27, F-32, F-33, F-38, F-51, F-53, F-54, F-55, F-65…F-67.

- Freshness stamp покрывает все inputs содержимым, extra files отклоняются.
- Corrupt state уходит в `CONFLICT/quarantine`, не в empty.
- Single-writer или CAS, idempotency keys и recovery/saga для cross-file operations.
- Nonce reservation и lock release атомарны, owner token и compare-before-delete.
- Verification record содержит artifact digest, commit, controls и environment.
- Journal имеет external signed head с event count, valid prefix отделён от final chain.

**Выход:** fault-injection matrix показывает ноль молчаливых потерь и duplicates, restart идемпотентен, повреждённый оригинал сохранён.

### Волна 3. Staged acceptance и эпистемическая модель результата

F-18, F-31, F-34, F-41…F-43, F-62, F-68.

- Direct `finish → done` невозможен без authorised acceptance во всех API и UI.
- `reported / submitted / stored / hash-verified / reproduced / verified / accepted / rejected / owner_closed` разведены.
- Rejected видим, с reason, revision и явным resubmit или terminal archive.
- Исправления result оформляются append-only `supersedes` с hash старого result, author, reason и evidence.
- Absolute refs заменяются переносимыми content-addressed refs, independent witness отличается от copy.
- Question lifecycle связывается с task lifecycle операционным ID.

**Выход:** один и тот же результат даёт одинаковый proof state в core, dispatcher, UI, WORKLIST и public result packet.

### Волна 4. Воспроизводимая поставка и provenance

F-44…F-46, F-50, F-58.

- Actions по SHA, toolchain по версии, installer по immutable expected hash.
- Build не мутирует repository, asset содержит actual HEAD, dirty state и source archive.
- Rolling и stable channels разделены, `--clobber` не стирает provenance.
- Для каждой vendored part собственный pin, coverage, test command и R-уровень.
- Capability и decision receipt связаны с digest исполняемого engine/policy code.

**Выход:** clean-clone воспроизводит asset или явно объясняет отличие, recorded commit описывает фактический asset tree.

### Волна 5. Интерфейсные эксперименты после ремонта субстрата

F-49, F-69, F-70 и H1…H7.

- Сначала безопасное удаление: confirm с именем, archive/undo, propagate save errors.
- Затем proof-state и per-class consent, не смешивая их с новыми полномочиями.
- После этого Context on Demand, interruptible background и agent-proposed variants как отдельные prereg experiments.

**Выход:** улучшение принятых исходов и безопасности при измеримой стоимости внимания. Иначе эксперимент останавливается, а не масштабируется.

## 10. Открытые решения владельца

1. **QF scope:** какие задачи являются `substrate_repair`, `measurement` или `new_capability`, и какой gate required для каждой?
2. **Principal:** какой процесс и ключ доказывают owner, lead, verifier и UI writer? Что считается доверенным same-user domain?
3. **Proof policy:** для каких risk classes достаточно owner assertion, а где обязательны hash-verified, reproduced и independent verification?
4. **Current truth:** какой public commit, local implementation и deployed binary сейчас canonical? Где публикуется current board и onboarding projection?
5. **Knowledge placement:** сохраняется ли D-143 min-1-link или разрешается visible `unplaced` без выдуманных связей?
6. **Identity:** board `T-*` canonical, а `tq-*` projection с explicit migration-map, или нужна другая модель?
7. **Background work:** какой host signal доказывает owner absence, какая quiet window допустима и почему unknown должен вести в interactive hold?
8. **Consent и undo:** какие действия никогда не батчатся, какой retention у archive и какие операции truly irreversible?
9. **Audit boundary:** какие `parts`, `research`, `runs` и `accept` входят в выпускаемый и проверяемый продукт, а какие являются историческим архивом?

## 11. Рекомендуемый следующий шаг

Если выбирать только один контур, я бы начал с **волны 1**, добавив **минимальный proof-state contract из волны 3**: fail-closed tools/schema, authenticated principal, честный `UNKNOWN` в automation и запрет direct acceptance без authorised path. Это не требует новых способностей, непосредственно усиливает G1-G3 и создаёт основание для всех последующих интерфейсных экспериментов.

Параллельно владельцу достаточно решить F-71 и назначить current entrypoint. Не нужно ждать unified event log, новой БД или полного переписывания Rust/Python контуров. Сначала один вертикальный срез с падающим regression test, fault injection и измеримым критерием закрытия.

## 12. Сквозные ролевые прогоны: человек, главный агент и сабагенты

**Статус дополнения:** `HYPOTHESIS` и `ASSESSMENT`. Ниже восемь мысленных прогонов типичных задач через роли человека, главного агента, host, исполнителя и независимого проверяющего. Это не runtime-запуск, не UI click-through и не доказательство того, что такой контур уже работает end-to-end. Сценарии S1…S8 не пополняют формальный регистр F-01…F-71. Ссылки на pinned-код показывают только точку стыковки воображаемого маршрута с содержимым проверенного pinned-источника.

### 12.1 Сначала разделить роли и виды работы

В разговоре обычно три участника: человек, главный агент и сабагенты. Для проектирования полезно явно отделить ещё host и независимого верификатора, иначе одна и та же строка `lead` начинает одновременно означать модель, процесс, роль и доказательство полномочия.

| Роль | Оптимальная ответственность | Чего роль не должна делать |
|---|---|---|
| Человек, owner | Задавать intent, выбирать риск, отвечать на специфичные вопросы, принимать owner-gated решения и видеть фактическое состояние продукта | Реконструировать внутреннюю переписку агентов или нажимать `done` как замену проверке |
| Главный агент, lead-модель | Уточнять результат, декомпозировать только при пользе, выдавать bounded brief, отслеживать зависимости, получать пакеты, организовывать проверку и синтез | Выдумывать недостающий контекст, принимать свою же работу или выдавать chat `done` за accepted |
| Host и UI orchestrator | Аутентифицировать вызывающую сторону, делать claim, lease, lock, retry, idempotent routing, durable storage и понятные проекции | Подменять рассуждение lead-модели набором механических переходов или считать транспортное `ack` приёмкой |
| Сабагент, worker | Выполнять ограниченную задачу в выданных границах и возвращать типизированный пакет с артефактами, ограничениями и блокерами | Расширять scope, менять свои полномочия, принимать собственный результат или напрямую публиковать продукт |
| Независимый verifier | Проверять утверждения и воспроизводить evidence под отдельной идентичностью, возвращать `PASS`, `FAIL`, `NEEDS_REVISION` или `UNKNOWN` | Быть копией того же witness, молча чинить работу исполнителя или принимать релиз без необходимых полномочий |

Если перевести это во внутреннюю логику, она должна звучать примерно так:

- **Человек:** «Мне нужен полезный принятый исход и возможность остановить работу. Количество агентов само по себе мне не нужно».
- **Главный агент:** «Сначала пойму результат и границы. Не буду плодить сабагентов ради вида бурной деятельности. Результат жду durable packet, а спорное решение подниму владельцу».
- **Сабагент:** «У меня есть ревизия контекста и ограниченный grant. Если контекст устарел, доступ закончился или проверка не запускается, верну `needs_context`, `blocked` или `UNKNOWN` с фактическими артефактами, а не выдуманный `done`».

Ключевой принцип: **детерминированный host должен держать механику, вероятностный lead должен держать смысл**. Не надо заставлять LLM в промпте вручную реализовывать lock, lease и retry. Но и host не должен выдавать механическое `completed` за независимое суждение.

### 12.2 Что статически видно в текущем pinned-коде

Здесь важны несколько разных контуров, которые нельзя смешивать.

1. **Host-level распределение в UI уже статически видно.** В `tick_schedules` при `board_auto` или `continuous_on`, вне `safe_mode`, при свободной ячейке и готовых room/bridge выбирается `next_pending_for`, затем ячейка проекта по round-robin и вызывается `launch_board_task`. Этот вызов делает `board.claim`, формирует `RunJob` и ставит его в очередь. При `WorkerEvent::Finished` host обновляет чат и при наличии `task_id` вызывает `board.complete`, а `Board::complete` ставит `completed`. Это не основание говорить, что распределения нет вообще. Но это host-механика, а не доказанный когнитивный цикл lead-модели. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs))
2. **Возврат результата в host не равен возврату пакета главному агенту.** В проверенном UI path `WorkerEvent::Finished` обновляет ряд чата исходной ячейки и доску. Отдельного durable inbox, в который main lead получает типизированные результаты всех сабагентов для независимой проверки и семантической сборки, в проверенных entrypoints не видно. Чат и `ChatRow` полезны как проекция для человека, но не обязаны быть canonical result packet. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs), [herness-ui/src/cells.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/cells.rs))
3. **Task protocol описывает другой контур.** `task_dispatch` заявляет готовые задачи и готовит prompt/outbox payload, но отправку и исполнение оставляет внешним участникам. `deliver()` только возвращает idempotent payload, а `ack` означает доставку, не acceptance. `task_loop` вызывает внешний executor и по action `finish` напрямую вызывает `board.finish`. `lead_cycle` является диагностикой, не оркестратором финальной сборки. ([core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py), [core/task_outbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_outbox.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [core/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/lead_cycle.py))
4. **Python room path тоже не доказывает сквозную lead-сборку.** В `room_ui.run_task` видны pending intake, вызов `accept-run`, чтение fresh journal и запись DONE/history. `user_message` отдельно хранит raw answer, verdict, evidence и display message. Это полезные проекции ответа человеку, но они не превращают отображаемый текст в независимо проверенный результат и не доказывают интеграцию с Rust UI contour. ([bin/room_ui.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/room_ui.py), [bin/user_message.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/user_message.py))

Поэтому ниже **главный агент** означает целевую рассуждающую роль, а не утверждение, что текущий host уже реализует её полностью. Отдельно важно: в проверенном UI path финальным действием является обновление чата и доски, а не merge, build или deploy. Для изменения кода финальная интеграция требует отдельного контура и отдельного доказательства.

### 12.3 Эталонный маршрут и пакет возврата

Оптимальный сквозной маршрут я бы записал так:

`intent → clarify → bounded passport → claim/lease → execute → submitted → independent verify → authorized accept → integrate → verify integrated HEAD → release или ответ человеку`

Рядом всегда существуют безопасные выходы: `needs_context`, `waiting_owner`, `blocked`, `FAIL`, `NEEDS_REVISION`, `CONFLICT`, `UNKNOWN`, `cancelled`. Они не являются неудачей интерфейса. Они предотвращают ложный зелёный исход.

Особенно важны четыре неравенства:

- `ack` ≠ `submitted`: транспорт подтвердил получение, исполнитель ещё не сдал результат.
- `submitted` ≠ `verified`: исполнитель утверждает готовность, независимая проверка ещё не выполнена.
- `accepted` ≠ `integrated`: уполномоченный actor согласовал результат, но продукт ещё мог не измениться.
- `integrated` ≠ `released`: изменения собраны в candidate, но публикация и доступность пользователю требуют отдельного состояния и provenance.

Возврат сабагента должен быть **durable typed packet**, а не только сообщением в чате. Минимальный пакет, который я бы ожидал:

1. `task_id`, `attempt_id`, `parent_intent_id`, `idempotency_key` и версия схемы пакета.
2. Ревизии intent, goal и ContextPack, на которых основана работа.
3. Base HEAD и dirty state, если результат является patch или артефактом репозитория.
4. Authenticated worker principal и ссылка на capability/grant, в рамках которого выполнена работа.
5. Ссылки на deliverable и их content digests, а не только имена файлов.
6. Фактически выполненные команды, `rc`, число реально executed tests, ссылки на journal/log и proof state каждого ключевого утверждения.
7. `limitations`, `not_claimed`, неразрешённые вопросы и явный список того, что не проверялось.
8. Запрошенный следующий переход: `verify`, `needs_context`, `owner_decision`, `revise` или `cancel`.

Главный агент потребляет такой пакет idempotently. Чат остаётся удобной проекцией, но не единственным каналом, от которого зависит целостность результата.

### 12.4 S1. Read-only вопрос о противоречии в документации

- **Задача:** «Почему `TASK-PROTOCOL` говорит, что отдельного ревьюера нет, хотя T-347 добавил `submit → verify → accept`? Ничего не меняй, объясни с ссылками».
- **Человек:** ожидает короткий ответ, разделение факта и предположения, а также явное `NOT_RUN`, если текущее runtime-поведение не проверялось.
- **Главный агент:** классифицирует работу как read-only research. Если два источника уже известны, отвечает сам. Если нужна независимая сверка, создаёт одного bounded researcher с pinned commit, списком разрешённых источников и `done_when`: объяснить drift и процитировать actual code. Три агента для такого вопроса не нужны.
- **Сабагент и возврат:** читает документацию, domain API и result T-347, возвращает пакет с точными ссылками, покрытием и ограничениями. Он не редактирует документацию и не выдаёт себя за runtime-верификатора.
- **Проверка и финальный продукт:** lead сверяет цитаты и отвечает: нормативный документ устарел относительно staged domain API, при этом основной цикл и dispatcher ещё учат прямому `finish`. Финальным продуктом является ответ. Новая задача на исправление документации создаётся отдельно и не выполняется молча. ([docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [lab/tasks/T-347-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-347-result.json))
- **Оценка:** оптимальны Context on Demand и прямой ответ с несколькими источниками. Не оптимальны автоматическое редактирование документации, команда агентов для простого вопроса и формулировка `PASS` как доказательство текущего production-поведения. Это проявления F-18 и F-47.

### 12.5 S2. Небольшой code fix с regression test

- **Задача:** «Исправить F-08 так, чтобы отклонённый direct `finish` не оставлял частичную мутацию task. Добавить regression test. Push не делать».
- **Человек:** разрешает ограниченную локальную ветку и конкретные файлы, но не публикацию. Ожидает patch, фактически выполненный тест и список ограничений.
- **Главный агент:** пишет passport с base HEAD, инвариантом «полный snapshot task до и после rejected finish совпадает», разрешёнными файлами и `out_of_scope`: push, release и большой рефакторинг. Implementation и independent verification разделяются по роли, но не обязаны создавать двух постоянных агентов.
- **Сабагент и возврат:** делает claim, читает код и тесты, возвращает diff, base HEAD, digest изменённых файлов, фактическую команду теста, `rc`, число executed cases, before/after snapshot и limitations. Фраза «тесты прошли» без этих данных недостаточна.
- **Проверка и финальный продукт:** lead валидирует схему пакета и idempotency key, затем независимый verifier на clean copy применяет тот же patch, повторяет тест и negative control. Уполномоченный lead может принять рутинный patch. Интегратор применяет его к integration branch и запускает проверки уже на merged HEAD. Push и release остаются отдельным consent. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [tests/test_contracts.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/test_contracts.py))
- **Оценка:** оптимальны маленький vertical slice, test-first и повторная проверка после интеграции. Не оптимальны direct `finish → done`, self-acceptance, смешивание fix с рефакторингом и принятие `rc=0` при zero executed tests. Связанные риски уже записаны в F-08, F-18, F-23, F-41 и F-60.

### 12.6 S3. UI изменение статусов и приёмки

- **Задача:** «Показать на доске `submitted`, `verified`, `accepted` и `rejected` отдельно, чтобы человек понимал, кто и что именно подтвердил».
- **Человек:** видит не только цвет, но actor, proof state, evidence и причину блокировки. Кнопка acceptance недоступна с объяснением, если у текущего principal нет authority.
- **Главный агент:** сначала фиксирует state machine и полномочия, затем UI. Passport содержит `ui_impact=yes`, required screenshots, accessibility checks, actual build HEAD и запрет считать дизайн скриншотом работающего продукта. Domain contract и UI лучше интегрировать последовательно, потому что UI зависит от контракта.
- **Сабагент и возврат:** возвращает diff, фактический build ref, тесты, screenshots и `ui_evidence` с digest, а также явный список сценариев, которые не удалось проверить. Дизайн-макет не выдаётся за live CUA.
- **Проверка и финальный продукт:** независимый verifier на clean build проходит роли owner, lead и worker, проверяет rejected queue, запрет self-acceptance и поведение при ошибке сохранения. После объединения domain и UI проверки повторяются на integrated HEAD. Только затем owner решает release, если этот класс изменения требует owner acceptance.
- **Дополнительное статическое наблюдение:** этот прогон усиливает F-68. В `app.rs` ветка `Ok(mut outcome)` при наличии `task_id` вызывает `board.complete`; в `TaskResult` answer обрезается до 600 символов, а evidence становится строкой с путём чата и длительностью в секундах. `Board::complete` при этом ставит `completed`, а staged `verify/accept` не вызывает. Verdict сохраняется внутри result, но сам по себе не превращается в независимое принятие. Здесь не присваивается новый F-номер и не утверждается runtime click-through, но именно такой разрыв сценарий обязан поймать targeted test. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py))
- **Оценка:** оптимально показывать proof state и actor рядом с результатом. Не оптимально просто добавить новые цветные метки, оставив прямой `complete` без authority и evidence semantics.

### 12.7 S4. Независимое исследование и review доказательств

- **Задача:** «Проверить, что действительно подтверждено в 192 result-файлах, и отделить хранимые утверждения от воспроизведённых фактов».
- **Человек:** хочет видеть знаменатели, покрытие, список невоспроизведённого и понятный ответ о том, можно ли опираться на каждый класс утверждений.
- **Главный агент:** до просмотра исходов регистрирует sampling plan. Одному read-only worker даёт inventory и hash coverage, другому даёт independent reproduction sample. Запрещает правку исходных result-файлов и подмену unresolved ссылок на ложь.
- **Сабагенты и возврат:** первый возвращает полные counts и unresolved refs. Второй возвращает фактически выполненные команды, environment, `rc`, executed cases и отличия от expected. Независимый reviewer проверяет sample selection и negative controls, а не только красоту отчёта.
- **Проверка и финальный продукт:** lead объединяет результаты по отдельным claims, а не голосованием агентов. Конфликтующие свидетели сохраняются рядом. Итоговый отчёт показывает `asserted`, `stored`, `hash-verified`, `reproduced`, `accepted` и `NOT_RUN` с знаменателями. Кодовый релиз здесь не требуется. ([lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [bin/verification_record.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verification_record.py))
- **Оценка:** оптимальны preregistered sample и независимые каналы. Не оптимальны чтение `176 PASS` как `176 reproduced facts`, счёт копии того же файла за независимого witness и вывод «файл отсутствует» из `unresolved_not_in_manifest`. Это прямо связано с F-41…F-43 и с границей текущего аудита.

### 12.8 S5. Неоднозначная или owner-gated задача

- **Задача:** «Включи автопул и пусть агенты сами дорабатывают продукт».
- **Человек:** сформулировал широкий intent, но ещё не дал специфичного consent на новых постоянных агентов, сетевой доступ, расход ресурса, запись в product branch или публикацию.
- **Главный агент:** не должен сразу нарезать задачу на исполнение. Он возвращает конкретные вопросы: какие ветки и инструменты разрешены, какой бюджет, сколько workers, какие writes и network допускаются, кто принимает результат, какая stop condition и какой именно slice одобряет owner. До ответа допускается только безопасный design или read-only сбор опций.
- **Сабагент и возврат:** если его уже попросили подготовить design, он возвращает `needs_context` с вариантами, рисками и required decisions. Он не пишет «я предположил, что можно всё» и не создаёт себе дополнительные права.
- **Проверка и финальный продукт:** owner одобряет конкретный reversible pilot или отказывает. Lead фиксирует decision revision, после чего host выдаёт ограниченный grant. В текущем коде self-spawn request остаётся pending до owner-auth approval, но создание ячейки само по себе не является протоколом возврата результата, а runtime-tool/UI интеграция в inspected slice прямо не подключена. ([core/self_spawn.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/self_spawn.py), [bin/self_spawn.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/self_spawn.py))
- **Оценка:** оптимальны специфичное согласие и маленький обратимый pilot. Не оптимальны широкое «делай хорошо» как неограниченная authority и batch consent на разные классы действий. `AUTO-POOL-R1` сам относит execution к будущему owner-approved срезу, а `GTD-HERNESS-R0` является дизайном, не доказательством работающего автопула. Полезное правило: **право создать ячейку ≠ право получить задачу ≠ право изменить продукт ≠ право опубликовать**. ([docs/AUTO-POOL-R1.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AUTO-POOL-R1.md), [docs/GTD-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GTD-HERNESS-R0.md))

### 12.9 S6. Crash после работы и повторная доставка результата

- **Задача:** исполнитель завершил работу, но lead или host упал до записи результата. Нельзя ни потерять работу, ни выполнить её повторно с дублированными side effects.
- **Человек:** видит `recovering` или `UNKNOWN`, а не зелёный `done`. Ему показывают, что уже durable сохранено и нужно ли его вмешательство.
- **Главный агент и host:** ищут attempt по `idempotency_key`, затем восстанавливают проекцию из durable journal и применяют недостающий переход тем же operation ID.
- **Четыре разные точки сбоя:**
  1. После execution до `submit`: если durable journal и артефакты есть, восстановить submission без нового LLM call. Если пакета нет, оставить `UNKNOWN` и безопасно повторить попытку.
  2. После `submit` до `verify`: verifier повторно обрабатывает тот же `submission_id`, не запуская второго worker.
  3. После `accept` до `integrate`: integration повторяет ту же операцию и не создаёт duplicate commit или artifact.
  4. После `integrate` до уведомления: продукт уже изменён, поэтому recovery отправляет уведомление из durable integrated record, а не интегрирует повторно.
- **Положительный паттерн в коде:** `accept_finish.recover_delivery` перестраивает message, done и stream из уже выполненного journal и явно не вызывает `warm_room`, accept или LLM. Это хорошая модель recovery как проекции. Но F-06, F-27 и F-38 показывают, что такой паттерн ещё не стал общим решением для outbox, board, attempts и locks. ([bin/accept_finish.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/accept_finish.py), [core/task_outbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_outbox.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py))
- **Оценка:** оптимальны at-least-once delivery с idempotent consumer и recovery без повторного выполнения side effects. Не оптимальны слепой retry всей задачи, удаление чужого stale lock и вывод `PASS` из свежего mtime.

### 12.10 S7. Параллельные сабагенты и конфликт изменений

- **Задача:** два исполнителя должны ускорить работу: один меняет код, другой документацию, либо оба случайно затрагивают один и тот же протокол.
- **Человек:** согласен подождать дольше ради coherent result, если параллельность создаёт конфликт или непроверенную сборку.
- **Главный агент:** до dispatch строит dependency graph, назначает file ownership и фиксирует base HEAD и context revision в каждом passport. Параллелит независимые research или disjoint slices, а интеграцию сериализует.
- **Сабагенты и возврат:** каждый возвращает свой base HEAD, diff, tests и известные конфликты. Отсутствие merge conflict по тексту не доказывает семантическую совместимость.
- **Проверка и финальный продукт:** при disjoint changes lead применяет их последовательно и запускает combined tests. При конфликте выдаёт `CONFLICT`, останавливает auto-merge и создаёт новую attempt с контекстом обоих diff. Verifier повторяет проверку после разрешения, а не складывает два старых зелёных бейджа. Финальным доказательством является actual integrated HEAD.
- **Оценка:** оптимальна параллельность независимых частей и последовательная семантическая сборка. Не оптимальны last-write-wins, параллельность ради числа задач и вывод «документация и код не пересекаются по файлам, значит протокол совместим». Cross-file transaction риски описаны в F-27, F-32, F-33 и F-67, а неполные WIP классы в F-34. ([core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [core/coordination.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/coordination.py), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs))

### 12.11 S8. Принятый результат должен стать финальным продуктом

- **Задача:** patch уже `accepted`, и человек спрашивает: «Где это теперь реально работает?».
- **Человек:** ожидает различия между «задача принята», «изменение интегрировано», «артефакт собран» и «новая версия доступна мне».
- **Главный агент:** проверяет acceptance authority, integration operation ID, actual HEAD и dirty state, digest артефакта, evidence на integrated HEAD, release channel и требуемый owner consent. Он не отвечает «готово» только потому, что worker закончил чат.
- **Integrator и верификатор:** собирают immutable candidate, прикладывают source archive и artifact SHA-256. Верификатор делает clean build и требуемый UI E2E либо честно ставит `NOT_RUN`. Worker не должен сам переводить rolling candidate в stable release.
- **Финальный продукт и обратимость:** owner видит actual release ref, channel, digest и rollback/archive path. Если integrated HEAD изменился после verification, состояние возвращается в `needs_reverification`, а не остаётся зелёным по инерции.
- **Оценка:** текущий `lead_cycle` является диагностикой, а F-35 и F-36 показывают, что свежий FAIL по mtime и недоступный UI могут дать вводящий в заблуждение `OK`. F-44 и F-46 отдельно фиксируют разрыв source, local implementation, deployed binary и actual build ref. Оптимальны immutable candidate и повторная проверка integrated HEAD, не оптимальны выбор последнего result по mtime и rolling upload как доказательство release. ([bin/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/lead_cycle.py), [.github/workflows/ui-daily.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-daily.yml), [.github/workflows/ui-release.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-release.yml))

### 12.12 Короткие пути, которые тоже нужно проиграть

| Ситуация | Что видит человек | Что делает lead | Что возвращает worker | Запрещённый shortcut |
|---|---|---|---|---|
| Не хватает контекста | Конкретный вопрос и причину паузы | Исправляет passport и повышает revision | `needs_context` с недостающими полями | Выдумать недостающий факт |
| Нужно решение owner | Options, последствия и required authority | Удерживает execution до decision | `waiting_owner`, не `done` | Считать молчание согласием |
| Тест упал | Failing command и невыполненный критерий | Маршрутизирует revision или owner decision | `FAIL` с log и digest | Повторять без изменений до случайного green |
| Timeout или crash | `UNKNOWN` и состояние recovery | Восстанавливает по attempt и operation ID | Partial packet и durable refs | Превратить `rc=0` или mtime в `PASS` |
| Конфликт параллельных работ | `CONFLICT` и затронутые артефакты | Сериализует интеграцию и назначает новую attempt | Base HEAD и ссылки на оба diff | Last-write-wins |
| Человек отменил или изменил intent | Новую revision и точку остановки | Прекращает новые выдачи и помечает старый passport stale | Partial result и безопасную stop point | Продолжать только потому, что claim уже получен |
| Верификатор не согласен | Оба мнения и их evidence | Сохраняет dissent и эскалирует по authority | Свой independent packet | Удалить неудобное свидетельство или решить голосованием |

Отдельный полезный совет: **отмена должна быть такой же типизированной операцией, как claim и submit**. Иначе интерфейс будет честно показывать `cancelled`, пока worker продолжает писать по старому passport.

### 12.13 Что я считаю оптимальным и что нужно изменить в первую очередь

**Оптимальная модель в одном абзаце.** Человек формулирует полезный исход и держит риск. Lead уточняет и синтезирует, но не подменяет host-механику и не принимает собственную работу. Host гарантирует identity, claim, durable routing и recovery. Workers возвращают bounded typed packets. Независимый verifier проверяет доказательства. Авторизованный acceptor принимает результат. Интегратор меняет продукт, после чего проверки повторяются на actual integrated HEAD. Владельцу показывают исключения, решения и принятые исходы, а не поток служебных сообщений.

**Что выглядит не оптимальным сейчас:**

1. Один статус или chat message смешивает транспорт, утверждение исполнителя, независимую проверку, acceptance и иногда закрытие владельцем.
2. Host UI умеет механически распределять задачи, но это не даёт lead-модели durable result inbox, семантической сборки и независимого acceptance.
3. Staged protocol существует в domain API, но основной loop, dispatcher, UI и документация не образуют один согласованный путь. Это F-18, F-30, F-31, F-34 и F-68, а не просто недостаток красивых экранов. ([docs/INDEPENDENT-ACCEPTANCE-R1.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/INDEPENDENT-ACCEPTANCE-R1.md), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py))
4. Параллельность и количество агентов легко принять за прогресс, хотя полезная метрика другая: доля принятых полезных исходов, время до independent verification, доля возвратов на revision, число owner interrupts, rollback rate и стоимость внимания человека.

**Порядок изменений, если превращать эти прогоны в инженерные задачи:**

1. **Зафиксировать glossary и state machine.** Разделить owner, lead-модель, host, worker, verifier, acceptor и integrator. Разделить `submitted`, `verified`, `accepted`, `integrated` и `released`. Legacy `finish` оставить только как явный compatibility path, не как маршрут для новых задач.
2. **Добавить минимальный typed submission packet.** Task/attempt IDs, intent и context revisions, authenticated principal, grant reference, idempotency key, base HEAD, artifact digests, evidence, limitations и proof state. Сделать lead inbox idempotent. Обязательный unified event log для этого не нужен.
3. **Соединить существующие контуры.** Перевести `task_loop`, dispatcher instructions и UI на `submit → verify → accept`, убрать direct `finish` из новых инструкций, сделать `rejected` и `needs_revision` видимыми и учитывать awaiting review в WIP. Сначала characterization и negative tests, затем refactor.
4. **Перенести authority в host boundary.** Caller-supplied строки `lead`, `owner` и `verifier` не считать authenticated principals. Проверять principal и capability на каждой verify, accept, integrate и release операции.
5. **Добавить recovery matrix до масштабирования.** Crash после execute, submit, verify, accept, integrate и notify. Повтор операции обязан быть idempotent. Переиспользовать идею projection recovery из `accept_finish`, а не слепо перезапускать агента.
6. **Сделать integration отдельным доказательством.** Combined HEAD, clean build, actual artifact digest, source archive и повторный UI E2E при `ui_impact=yes`. `lead_cycle` не должен давать overall green при fresh FAIL, unavailable check или `NOT_RUN`.
7. **Только потом расширять параллельность и UI эксперименты.** Начать с одного вертикального slice и preregistered kill criteria из H1…H7. Новые постоянные агенты и новый класс автономии требуют отдельного owner decision и классификации F-71, а не следуют автоматически из успешного demo.

Главный практический вывод прогонов простой: **не надо сначала строить большую организацию агентов. Надо сделать так, чтобы результат одного агента можно было надёжно получить, независимо проверить, авторизованно принять, интегрировать и восстановить после сбоя**. Когда этот один контур работает честно, добавление второго сабагента становится инженерным масштабированием, а не новой эпистемической опасностью.

## Приложение A. Полный регистр 71 находки

Ниже сохранены все находки, включая scoped и отрицательные результаты. Приоритет отражает импакт и распространённость, не доказанную эксплуатируемость. Рекомендации являются предлагаемыми действиями, а не внесёнными изменениями.

### A. Инструменты, модельный протокол и границы доверия

- **F-01, P1, scoped, CONFIRMED-MICRO.** Python `ToolRouter.dispatch` направляет неизвестное имя в `ShellTool`; synthetic unknown tool создал файл. Относится к Python/`hs live`, не к core-rs `admit()`. В `hs live` shell и так явно exposed, поэтому это не автоматическое повышение привилегий, а fail-open семантика и риск для других callers. ([core/tools.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/tools.py), [core-rs/src/admit.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/admit.rs)) **Рекомендация:** Неизвестный инструмент обязан давать typed refusal до вызова ShellTool. Добавить негативный тест, который проверяет отсутствие файла и побочного эффекта.

- **F-02, P1, CONFIRMED-MICRO.** `LiveProvider` сохраняет только первый tool call, malformed arguments превращаются в `{"command":""}`, `observe()` пишет `tool_call_id="call"` вместо фактического ID. Fake client подтвердил все три поведения. ([core/live.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/live.py), [core/provider.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/provider.py)) **Рекомендация:** Сохранять все tool calls и их IDs, а malformed arguments превращать в protocol error. Зафиксировать fake-client тестом с двумя вызовами и битым JSON.

- **F-03, P1, scoped, CONFIRMED-MICRO.** Python `GrepTool` не применяет `_denied`: synthetic `.env` и `credentials.yaml` прочитаны и секреты возвращены, хотя `ReadTool` тот же `.env` отклонил. Плюс чтение файлов целиком, caller glob/max_results и regex без общего time budget. ([core/tools.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/tools.py)) **Рекомендация:** Применить общий deny policy ко всем read path, ограничить байты, время regex и caller-controlled параметры. Проверить .env и credentials.yaml негативными тестами.

- **F-04, P1, explicit opt-in, STATIC.** CDP-контур копирует Cookies/Login Data/Web Data/Local State и открывает debug port; help упоминает обход капчи. Не утверждать silent default; проверить вызывающие контуры и legal/privacy boundary. ([bin/_browser_cdp.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/_browser_cdp.py), [bin/_cdp_live.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/_cdp_live.py)) **Рекомендация:** Вывести копирование браузерных профилей и обход капчи за отдельный owner-approved contour с legal/privacy review. По умолчанию не копировать Cookies и Login Data.

- **F-11, P1, declared boundary, STATIC.** Owner-auth не защищает от malicious same-user process; setup игнорирует chmod errors, verify без throttling/max length. Сопоставить с реальной изоляцией каждого контура. ([core/owner_auth.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/owner_auth.py)) **Рекомендация:** Задать реальную trust boundary для same-user processes, проверять chmod, ограничивать длину и скорость verify. Не считать owner-auth защитой от любого локального процесса.

- **F-14, P2, VERIFIED SAFE-LOOKING.** enforcement_matrix ограничивает eval алфавитом; cell_sandbox честно объявляет audit hooks не OS isolation; core-rs Landlock probe не применяет ruleset. Сохранить от ложных срабатываний. ([bin/enforcement_matrix.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/enforcement_matrix.py), [core/cell_sandbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/cell_sandbox.py), [core-rs/src/sandbox.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/sandbox.rs)) **Рекомендация:** Сохранить текущие ограничения как негативные контроли. Отдельно тестировать, что audit hooks не выдаются за OS isolation и что Landlock probe не считается применённым ruleset.

- **F-22, P1/P2 resource, CONFIRMED-MICRO.** webfetch.fetch (core webfetch module, audit pin) передаёт caller-controlled `max_bytes+1` прямо в `response.read`; synthetic max_bytes=10^12 дал read(1,000,000,000,001). Верхнего clamp нет; `ToolRouter` пробрасывает model-supplied integer. ([core/webfetch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/webfetch.py), [core/tools.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/tools.py)) **Рекомендация:** Задать серверный верхний лимит байтов и времени независимо от model-supplied max_bytes. Чтение вести bounded chunks, негативный тест с огромным значением.

- **F-24, P3, сужено, NORMAL PATH VERIFIED + RESIDUAL RISK.** Round-4 journal-level microcheck: на каноническом последовательном HSJ3 от Rust `loopmod` `ask_user` и `todo_write` не попадают в tool actions и отдельно проецируются корректно. Присваивание `last_tool="todo_write"` в ветке `ask_user` остаётся хрупким местом для malformed/unpaired stream, но user-facing misattribution на каноническом пути не подтверждена. Отдельный дефект test oracle вынесен в F-61. ([bin/stream_base.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/stream_base.py), [core-rs/src/loopmod.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/loopmod.rs)) **Рекомендация:** Не исправлять неподтверждённую misattribution. Сохранить canonical positive control и добавить malformed/unpaired stream cases вокруг last_tool.

- **F-26, P1 RISK, STATIC, trust boundary required.** `build_room.py` интерполирует пути из manifest/root в `wsl bash -lc` без shell quoting и использует общие временные каталоги и имена образов; при менее доверенном writer manifest возможны command injection и collisions при параллельном запуске. Это риск на границе доверия, не подтверждённый host escape. ([bin/build_room.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/build_room.py)) **Рекомендация:** Не интерполировать пути в bash -lc без строгого quoting и trust boundary. Использовать argv, уникальные per-run directories и тест с hostile manifest writer.

- **F-37, P1/P2 audit boundary, CONFIRMED-MICRO round 2.** `activation_guard.load_matrix(root)` делает compile+exec top-level кода из audируемого root; synthetic marker создан. Для trusted pinned root это способ избежать pyc, для untrusted submission это execution, а не независимый static audit. Нужен sandboxed parser/process без credentials. ([bin/activation_guard.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/activation_guard.py)) **Рекомендация:** Для untrusted submission не делать compile+exec в audируемом root. Использовать sandboxed parser/process без credentials и с explicit execution consent.

- **F-55, P1, scoped concurrency, CONFIRMED-MICRO round 4.** `KeyBroker.issue_subkey`: проверка `_seen_nonces` и последующее `add` не атомарны, а TCP server threaded. Barrier microcheck заставил два запроса с одинаковым owner-approved nonce пройти проверку до записи; оба получили разные grant, sequential replay затем отклонён. Synthetic crypto stubs, проверена orchestration, не криптография и не remote exploit. Нужен lock/CAS с reserve nonce до выдачи и concurrency regression. ([crypto/keybroker.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/crypto/keybroker.py)) **Рекомендация:** Резервировать nonce атомарно до выдачи grant через lock/CAS. Barrier regression должен оставлять ровно одного победителя при одном owner-approved nonce.

- **F-56, P1/P2 local DoS, declared prototype boundary, CONFIRMED-MICRO round 4.** TCP `op="revoke_grant"` требует только `grant_id`, без owner-signed approval/capability. Loopback request отозвал grant, последующий `use_grant` дал `revoked_or_unknown`. Любой local process с доступом к service и ID может вызвать DoS; remote key theft не утверждается, отсутствие transport auth явно документировано. Нужна authenticated revocation и authorization regression. ([crypto/keybroker.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/crypto/keybroker.py)) **Рекомендация:** Требовать authenticated owner approval или capability для revoke на каждой операции. Добавить local negative test без подписи и rate/length limits.

- **F-57, P1 design limit, DESIGN-LIMIT CONFIRMED-MICRO round 4.** `target_project`/scope проверяются при issue и хранятся в grant, но `use_grant` возвращает raw subkey; optional expected checks можно опустить, после чего broker не посредничает операциям. Текущий contract ожидает source project в `expected_project`, поэтому это не переквалифицируется в cross-project exploit. Architectural gap: metadata scope не равен operation enforcement. Нужен relying-party capability check на каждое действие или broker-mediated use. ([crypto/keybroker.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/crypto/keybroker.py), [provider/server.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/server.py)) **Рекомендация:** Не считать scope metadata enforcement. Проверять capability на relying party для каждого действия либо медиировать использование ключа через broker.

- **F-58, P1/P2 reproducibility/consent binding, CONFIRMED-MICRO round 4 + STATIC.** `law_stack_digest` включает commit strings, statement hash и metadata, но не bytes nomos/lexspec/provider code. Synthetic изменение engine code оставило digest тем же; изменение statement hash его изменило. Imports используют global `sys.path`/`sys.modules` без origin/content verification. Возможны разные решения под тем же digest; remote exploit не утверждается. Нужен engine/policy code digest в capability и decision receipt. ([provider/law.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/law.py), [provider/server.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/server.py), [bin/norms_pipeline.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/norms_pipeline.py)) **Рекомендация:** Включить engine/policy code digest и import origin в capability и decision receipt. Одинаковый law_stack_digest обязан означать одинаковую исполняемую семантику.

- **F-59, P2 semantic risk, dry-run only, SEMANTIC-RISK CONFIRMED-MICRO round 4.** `policy_evaluate` проверяет capability для `herness.policy.evaluate`, отдельно оценивает body `action`, затем возвращает `decision` и `capability_verified:true`. Synthetic cap на evaluate + evaluated action `write` дал dry-run allow с этим флагом. Исполнения и auth bypass нет: `dry_run:true` обязателен. Риск неверного прочтения consent; нужны отдельные `capability_scope`, `evaluated_action`, `authorization_granted:false`. ([provider/server.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/server.py)) **Рекомендация:** Разделить capability_scope, evaluated_action, dry_run и authorization_granted. Dry-run allow никогда не должен рендериться как consent на evaluated action.


### B. Состояние, конкурентность и восстановление

- **F-05, P1, CONFIRMED-MICRO + STATIC.** Coordination corrupt state превращается в empty `seen`: synthetic сообщение повторно стало `new`, events продублировались. State пишется до events/report, fixed `.tmp`, нет interprocess lock; raw subject подтверждено вставляется в Markdown без escaping. Модуль честно не исполняет inbox. ([core/coordination.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/coordination.py)) **Рекомендация:** Повреждённое состояние переводить в CONFLICT/quarantine, а не в empty. Ввести single-writer или CAS, idempotent event ID и escaping Markdown, затем повторить fault injection.

- **F-06, P1, CONFIRMED-MICRO.** Outbox recovery после нормального claim → event → ack → finish помечает историческое событие `orphaned`, `ok=false`, а repair отказывается его трогать. Active control до finish был `ok=true`. Expected IDs строятся только из active tasks. ([core/task_outbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_outbox.py)) **Рекомендация:** Recovery должен распознавать завершённые исторические события и не объявлять их orphaned. Добавить end-to-end object test claim, event, ack, finish, recovery.

- **F-07, P1, CONFIRMED-MICRO.** Lease `reap_expired` коммитит requeued board до `append_audit`; injected audit failure оставил на диске `open` без owner и без audit файла. Отдельного recovery/rollback нет. ([core/task_lease.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_lease.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py)) **Рекомендация:** Связать board commit и audit append операционным ID и recovery/saga. При отказе audit состояние обязано оставаться восстанавливаемым, а не молча open без владельца.

- **F-08, P2, API, CONFIRMED-MICRO.** Direct `TaskBoard.finish` при validation error ставит `claimed` вместо previous `running`, не откатывает `prereg`, `controls`, `board.updated_at`. Standard `TaskBoard.mutate` не сохраняет board при exception, поэтому persistent CLI impact ниже, чем у голого object API. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py)) **Рекомендация:** Валидацию выполнять до мутации либо откатывать все поля в finally. Тест должен сравнивать полный board snapshot до и после отклонённого finish.

- **F-09, P2, CONFIRMED-MICRO.** `Task.from_dict` через `str(...)` превращает JSON null в literal `"None"`; synthetic task с null title/goal/acceptance/created_at и `[None]` в blocked_by прошёл validate. `Evidence.ref=None` также стал accepted `"None"`. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py)) **Рекомендация:** Запретить str(...) как схему: null, отсутствующие поля и wrong types должны давать validation error. Отдельно закрыть Evidence.ref=None.

- **F-12, P1/P2, STATIC.** Self-spawn state без interprocess lock/CAS; request status пишется отдельно; UI owner path имеет другие лимиты. Не называть UI owner action agent bypass. ([core/self_spawn.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/self_spawn.py), [bin/self_spawn.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/self_spawn.py)) **Рекомендация:** Для self-spawn ввести interprocess lock или CAS и единый transaction boundary для request status. Развести owner и agent пути по отдельным авторизованным операциям.

- **F-13, P2, STATIC.** UI Store.save использует фиксированные temp names и игнорирует LKG write/rename errors. Runtime fault-injection остаётся нужен. ([herness-ui/src/cells.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/cells.rs)) **Рекомендация:** Убрать фиксированные temp names, пробрасывать все LKG/write/rename ошибки и добавить fault-injection тест на каждой стадии сохранения.

- **F-16, P1, CONFIRMED-MICRO.** `build_room.stamp_fresh()` игнорирует `CLAIMS.md`, `NOT-CLAIMED.md`, lab failures evidence area (external), `runs/dump`, history gitlog evidence area (external), хотя `lab/room.json` копирует их в образ. Synthetic newer changes оставили stamp fresh=true; docs change control дал false. `accept-run.ps1` может пропустить preflight и запустить stale room. ([bin/build_room.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/build_room.py), [lab/room.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/room.json), [core-rs/accept-run.ps1](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/accept-run.ps1)) **Рекомендация:** Freshness stamp обязан хэшировать все inputs, включая CLAIMS, NOT-CLAIMED, failures, runs и history. accept-run должен падать на stale room до side effects.

- **F-17, P1/P2, CONFIRMED-MICRO.** `build_room.check()` проверяет declared files и forbidden paths, но не отклоняет extra files; synthetic `unexpected.txt` прошёл с rc=0 и создал success stamp, хотя вывод утверждает совпадение по составу и содержимому. ([bin/build_room.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/build_room.py)) **Рекомендация:** Сравнивать фактический и declared наборы файлов в обе стороны. Лишний файл обязан давать nonzero и не создавать success stamp.

- **F-21, P2/P3, CONFIRMED-MICRO.** `build_room.check`: `path.strip().lstrip("./")` снимает любые leading `.` и `/`; synthetic matching `.env` превратился в key `env` и дал false missing/rc=1. Это в основном false-negative, не доказанный fail-open. ([bin/build_room.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/build_room.py)) **Рекомендация:** Заменить lstrip("./") каноникализацией пути и явной проверкой компонентов. Добавить тесты для .env, ./file, ../ и абсолютных путей.

- **F-23, P2, API, CONFIRMED-MICRO.** `TaskBoard.submit`: `Evidence.from_dict` может raise после mutations UI/verdict, но до rollback `try`; direct object остался изменён. Standard mutate CLI не сохраняет при exception. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py)) **Рекомендация:** Перенести rollback try до первой мутации и валидировать Evidence до изменения UI/verdict. Тест должен проверять объектный API, не только persistent CLI.

- **F-25, P2/P3, STATIC.** `accept-run.ps1` комментарии говорят «старый журнал не удаляется → прогон не начат», но первое удаление на line 133 не проверяется; повторная проверка после QEMU kill. Итог fail closed перед extract, но side effects уже могли произойти и сообщение не соответствует порядку. ([core-rs/accept-run.ps1](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/accept-run.ps1)) **Рекомендация:** Проверять удаление старого журнала до любых side effects и приводить сообщение в соответствие с фактическим порядком. Добавить тест отказа первого remove.

- **F-27, P1 RISK, STATIC.** Task loop и protocol распределяют attempt/question/stuck/board/history по разным files без общей transaction: `AttemptLog.append` и `QuestionQueue.ask` могут записать до `board.save`; fixed temp/no lock/fsync в нескольких stores. Crash windows согласуются со сквозной гипотезой, нужен fault-injection matrix. ([core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md)) **Рекомендация:** Построить fault-injection matrix для attempt, question, board и history. Затем ввести operation ID, single-writer/CAS и recovery, а не полагаться на atomic rename одного файла.

- **F-32, P1 organizational memory, CONFIRMED-MICRO round 2.** TaskHistoryStore и TaskCommentsStore делают append-only prefix check затем replace без interprocess lock/CAS. Два synthetic writer одновременно прошли проверку; последняя запись потеряла комментарий другого. Атомарный temp file не предотвращает lost update. ([core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [core/task_comments.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_comments.py)) **Рекомендация:** Для append-only store нужен не только prefix check, но и CAS/single-writer с повторным чтением под lock. Воспроизвести двухписательскую потерю в regression test.

- **F-33, P1 lost wakeup, CONFIRMED-MICRO round 2.** Coordination сохраняет seen state до events/report. Injected failure на events оставил сообщение в seen; после удаления причины retry вернул `new=[]`, event отсутствует. Обратная сторона F-05: corruption даёт replay, crash window даёт потерю уведомления. ([core/coordination.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/coordination.py)) **Рекомендация:** Менять seen только в одной recoverable transaction с event/report либо использовать idempotent outbox и retry. Проверить потерю wakeup после injected failure.

- **F-38, P2 availability, CONFIRMED-MICRO round 2.** Task loop lock на O_EXCL не различает живой и stale lock; synthetic старый PID навсегда блокирует запуск до ручного удаления. Нужны owner nonce/heartbeat и безопасный recovery protocol. ([core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs)) **Рекомендация:** Добавить owner nonce, heartbeat и compare-before-delete для lock recovery. Тест с paused old owner обязан исключать взаимное удаление чужих lock.

- **F-39, P2 context/resource, CONFIRMED-MICRO round 2.** `build_context_pack` включает все комментарии без item/byte budget; synthetic 1000 комментариев дал >1 MB JSON. История долговечна, но model context и environment для SubprocessExecutor ограничены. Нужна bounded relevance projection с ссылками на полную память. ([core/task_comments.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_comments.py), [core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py)) **Рекомендация:** Сделать bounded relevance projection с item/byte budget и ссылками на полную память. Измерять размер ContextPack и поведение при 1000 комментариев.


### C. Задачи, согласие и планирование

- **F-10, P1 integrity/consent, exploitability scoped, CONFIRMED-MICRO + BOUNDARY RISK.** Ask-user: `bool("false")=True`; valid JSON answer с `actor="agent"` и пустыми answers меняет projection на answered без schema/actor validation; malformed JSON молча пропускается; injected failure на втором batch write оставляет первый answered, второй open. UI Rust write path повторяет tolerant projection и имеет собственную неполную валидацию. Нужно не обобщать на guest→host write: в показанных core-rs QEMU args host share не найден. ([core/ask_user.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/ask_user.py), [herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/ask_user.rs), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs)) **Рекомендация:** Строго типизировать answer event и actor, отклонять malformed JSON и чужие callId. Batch применять атомарно либо с явным per-card preview и recovery.

- **F-18, P1 process, CONFIRMED-MICRO + STATIC, code+docs.** T-347 добавил `submit→verify→accept`, но текущий `core/task_loop.py` по-прежнему action `finish` вызывает `board.finish` и напрямую переводит задачу в `done`; `core/task_dispatch.py` также предписывает исполнителю использовать `finish`; `lab/tasks/README.md` учит агента `next→claim→работа→finish`; `docs/TASK-PROTOCOL.md` §5, §6 и §8 всё ещё утверждает, что отдельного ревьюера нет, а `finish` является единственным способом перевода в `done`. Микропроверка раунда 2 подтвердила прямой переход в `done` без verification/acceptance. Независимое принятие в основном автономном контуре не интегрировано, инструкции противоречат новому контракту. ([core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py), [docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md), [lab/tasks/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/README.md), [lab/tasks/T-347-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-347-result.json)) **Рекомендация:** Интегрировать submit, verify и accept в task_loop, dispatch, UI и TASK-PROTOCOL. Direct finish должен быть невозможен без authorised acceptance, с regression test на pinned code.

- **F-28, P2, STATIC.** Rust UI `submit_answer` не повторяет Python validation selected labels, answer IDs, multi_select, allow_custom, MAX_CUSTOM; Python `_state` и `pending_deliveries` затем доверяют stored event. Нормальный draft ограничивает часть ввода, но stale drafts/card replacement и tolerant store расширяют риск. ([herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/ask_user.rs), [core/ask_user.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/ask_user.py), [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs)) **Рекомендация:** Повторять полную валидацию selected labels, answer IDs, multi_select, allow_custom и MAX_CUSTOM на Rust write path и при чтении stored event.

- **F-29, P1, CONFIRMED-MICRO round 2.** D-136 UI-impact легко обходится в голом TaskBoard: `next_task` и `claim` admit `ui_impact=unknown`, хотя dispatcher фильтрует yes/no; direct `finish` закрывает unknown в done. Microcheck подтвердил все три перехода. Граница: это API/основной task-loop contour, не доказанный remote UI bypass. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py)) **Рекомендация:** Перенести D-136 eligibility в саму domain state machine: unknown не должен проходить next, claim или finish ни через один API.

- **F-30, P1 trust boundary, CONFIRMED-MICRO round 2.** Независимые verifier/lead/owner являются caller-supplied строками, не authenticated principals. Synthetic caller вызвал verify как `lead`, затем accept как `lead`; API принял. Это не доказывает удалённый обход UI, но ролевое разделение не защищает от writer того же trust domain. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py)) **Рекомендация:** Заменить caller-supplied роль на authenticated principal и проверять полномочие на каждой verify/accept операции. Добавить negative test для caller, выдающего себя за lead.

- **F-31, P1/P2 process, CONFIRMED-MICRO round 2.** `rejected` отсутствует во всех секциях WORKLIST/AGENT_STATE (active/awaiting/blocked/closed), а `submit` не принимает rejected. Synthetic FAIL → rejected скрыл ID из worklist и не дал resubmit. Нужен видимый rejection queue и явный revision/resubmit или terminal archive. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md), [lab/tasks/AGENT_STATE.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/AGENT_STATE.md)) **Рекомендация:** Сделать rejected видимым очередью с reason, owner и revision. Явно выбрать resubmit или terminal archive и включить rejected в WIP/closed projections.

- **F-34, P1/P2 scheduling, CONFIRMED-MICRO round 2.** ACTIVE_STATUSES исключает submitted/verified/needs_revision/rejected. Dispatcher с лимитом 1 назначил новую задачу тому же agent при уже submitted задаче; lead_cycle counts и task_loop active check используют то же неполное множество. WIP лимит не покрывает работу, ожидающую проверки/приёмки. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py), [core/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/lead_cycle.py)) **Рекомендация:** Определить единые WIP классы и использовать их в dispatch, lead_cycle и task_loop. Submitted, verified и needs_revision должны занимать лимит до final acceptance.

- **F-40, P1 integrity/consent, scoped, CONFIRMED-MICRO round 2.** `pending_deliveries` доверяет вложенному `delivery` без проверки actor/schema/callId/answers. Synthetic event actor=agent с forged delivery actor=owner и чужим callId попал в pending. Граница: writer JSONL/store, не доказанный remote guest→host path. ([core/ask_user.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/ask_user.py), [herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/ask_user.rs)) **Рекомендация:** Валидировать actor, schema, callId и answers у вложенного delivery до pending projection. Forged owner event обязан давать refusal/quarantine.

- **F-49, P2 collective work, STATIC design.** Priority sort impact/cost/tie/id не содержит age/fairness, eligibility UI/question отличается между next и dispatch, Inbox может голодать. Нужны eligibility перед priority, aging/fair shares и явные WIP классы для человека и агента. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py), [coordination/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/coordination/README.md)) **Рекомендация:** Сначала считать eligibility, затем priority с aging и fair shares. Отдельно измерять время ожидания owner question и Inbox, чтобы не голодали человеческие решения.

- **F-62, P1/P2 task governance, STATIC + pinned data.** `TaskBoard.finish` меняет board, но не связано транзакцией или lifecycle-событием с отдельным `QuestionQueue`. В pinned WORKLIST 53 open questions; `Q-0035/T-235` и `Q-0040/T-240` остаются open, хотя соответствующие result-файлы уже имеют verdict PASS. Полная board недоступна, а closed list усечён, поэтому текущий board status и обязанность автозакрытия не утверждаются. Нужны явные `answered/superseded/not_applicable` с reason/result link и типизированные причины block: owner question, dependency, policy hold. Сырое неравенство 56 blocked и 53 questions само по себе не дефект: часть blocked прямо помечена «вопрос не в очереди» или QF-hold. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md), [lab/tasks/questions.jsonl](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/questions.jsonl), [lab/tasks/T-235-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-235-result.json), [lab/tasks/T-240-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-240-result.json)) **Рекомендация:** Связать task lifecycle и question lifecycle операционным ID. Ввести answered/superseded/not_applicable с reason/result link и типизированные причины block.

- **F-71, P1 governance / QF scope, OPEN OWNER DECISION, не доказанное нарушение.** `docs/GOAL.md` и README фиксируют QF NO-GO/BLOCKED и запрет новых способностей до отдельного owner-approved prereg. Триаж 19.12 одновременно сохраняет QF-hold и принимает direction/tasks для scheduler T-365, Knowledge T-356, refs T-360, Inbox/UI T-368…T-378. Это может быть законным substrate repair, но в pinned entrypoints нет постатейной классификации `substrate_repair / measurement / new_capability` и требуемого gate для каждой задачи. До решения владельца нельзя ни объявлять нарушение, ни молча считать все новые задачи разрешёнными. ([docs/GOAL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GOAL.md), [README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/README.md), [docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md), [docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md), [docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md), [docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md)) **Рекомендация:** Владельцу классифицировать каждую спорную задачу как substrate_repair, measurement или new_capability и указать required gate. До решения не считать ни нарушение, ни разрешение доказанными.


### D. Доказательства, верификация и автоматизация

- **F-20, P1 automation, CONFIRMED-MICRO.** `bin/hs.py:cmd_live` после loop всегда `return 0`; synthetic `status="flail"` дал rc=0. `budget` имеет тот же path. Automation может принять незавершённый/failed run за successful process. ([bin/hs.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/hs.py)) **Рекомендация:** Возвращать nonzero для flail, budget exhaustion, incomplete и internal error. Automation должна читать machine-readable run verdict, а не только process rc.

- **F-35, P1 automation, CONFIRMED-MICRO round 2.** `_last_e2e` выбирает последний `result.json` только по mtime и не читает verdict. Изолированный main со свежим synthetic FAIL вернул rc=0 и e2e ok=true при остальных проверках-заглушках. Нужны content validation, run identity и policy freshness+verdict. ([bin/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/lead_cycle.py)) **Рекомендация:** Выбирать E2E result по run identity и content, проверять verdict и freshness policy. Свежий FAIL обязан давать not-green независимо от mtime и заглушек.

- **F-36, P2 observability, CONFIRMED-MICRO round 2.** Non-Windows UI process и missing UI repo дают ok=true/info; overall lead OK не означает deployed UI проверен. Отдельно Check(ok=True, severity=warn) не попадает в warnings и render показывает `[ok]`. Сам report честно не называется release gate. ([bin/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/lead_cycle.py), [core/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/lead_cycle.py)) **Рекомендация:** Разделить ok, info, warn, unknown и not_run в machine-readable Check. Overall OK не должен возникать, если deployed UI фактически не проверен.

- **F-41, P0 epistemic/core, STATIC + 192 result audit.** Evidence.validate проверяет формат rc/sha256, но не исполнение команды, существование/байты файла или независимость witness. Поэтому formal PASS support ≠ reproduced fact. Нужны явные proof states asserted/stored/hash-verified/reproduced/accepted и content-addressed execution receipts. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [lab/tasks/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/README.md), [lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks)) **Рекомендация:** Ввести proof states asserted, stored, hash-verified, reproduced и accepted. PASS может опираться только на явно достижимый state с content-addressed receipt.

- **F-42, P1 evidence governance, STATIC + result audit.** T-195/T-196 structured verdict исправлен на PARTIAL, но narrative limitations начинается с PASS; correction/old_verdict/ui_commit/ui_repo не входят в потребляемую схему и молча игнорируются. Нужен append-only supersedes с old result hash/author/reason/evidence, а не правка verdict в том же JSON. T-259 как хороший прецедент честного понижения. ([lab/tasks/T-195-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-195-result.json), [lab/tasks/T-196-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-196-result.json), [lab/tasks/T-259-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-259-result.json), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py)) **Рекомендация:** Исправления оформлять append-only supersedes с hash старого result, author, reason и evidence. Схема обязана reject или сохранять unknown keys, narrative и structured verdict должны совпадать.

- **F-51, P1 evidence provenance, CONFIRMED-MICRO round 3.** `verification_record.py` self-seal покрывает metadata, но record не содержит artifact digest; `validate` проверяет только существование artifact. Synthetic изменение байтов closure после построения паспорта оставило `validate=[]`. Commit/controls также не сверяются с текущими при validate. ([bin/verification_record.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verification_record.py)) **Рекомендация:** Включить artifact digest, commit, controls и environment в signed verification record. Validate обязан пересчитывать байты и отклонять stale metadata.

- **F-52, P1/P2 vacuous verification, CONFIRMED-MICRO round 3.** `verify_claims.py` для not-runnable команды без expectation печатает символ пропуска, но не увеличивает failed и возвращает 0 с `провалено: 0`. Синтетический claim подтвердил поведение. Нужны отдельный счётчик UNKNOWN и nonzero или не-green результат suite. ([bin/verify_claims.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_claims.py)) **Рекомендация:** Not-runnable без expectation давать UNKNOWN и not-green suite result. Summary обязан показывать eligible, executed, skipped, unknown и failed отдельно.

- **F-53, P1 journal integrity, CONFIRMED-MICRO round 3.** `verify_journal.py` не обнаруживает удаление полного последнего события: shorter chain остаётся valid, rc=0. Отсутствующий `events.jsonl` также возвращается как legacy/ok и пропускается CLI. Torn tail помечен quarantine в object, но ok=True и CLI молча возвращает 0. Docstring «удаление событий видны» слишком сильный без external signed head+count. ([bin/verify_journal.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_journal.py), [core-rs/src/journal.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/journal.rs)) **Рекомендация:** Добавить external signed head с event count и отличать valid prefix от final chain. Missing file и torn tail не могут молча возвращать ok/rc0.

- **F-54, P1/P2 journal schema, CONFIRMED-MICRO round 3.** Если первая запись legacy без hash/prev, `verify_run` сразу возвращает legacy ok и не проверяет остальные записи. Synthetic mixed legacy-prefix + chained-suffix прошёл. Нужен exact mixed-schema refusal и независимый final anchor. ([bin/verify_journal.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_journal.py)) **Рекомендация:** Mixed legacy и chained schema явно отказывать или проверять каждую зону по своей схеме. Legacy prefix не должен отключать проверку suffix.

- **F-60, P1 automation/proof state, CONFIRMED-MICRO round 4 actual entrypoints.** Без `cryptography` пять suites (`provider`, `crypto`, `gas_bridge`, `gas_compat`, `law_bridge`) напечатали SKIP и вернули 0; executed cases = 0. `test_contracts.py` проверяет только rc==0. CI ставит `cryptography==46.0.5`, поэтому это не утверждение о текущем CI PASS, а разрыв proof-state в local/alternate automation. Нужен distinct SKIP/UNKNOWN exit или machine-readable summary, который parent не принимает за PASS. ([tests/test_contracts.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/test_contracts.py), [tests/provider_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/provider_cases.py), [tests/crypto_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/crypto_cases.py), [tests/gas_bridge_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/gas_bridge_cases.py), [tests/gas_compat_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/gas_compat_cases.py), [tests/law_bridge_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/law_bridge_cases.py), [.github/workflows/gates.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/gates.yml)) **Рекомендация:** SKIP/UNKNOWN должен иметь distinct exit или machine-readable summary, который parent не принимает за PASS. Публиковать executed cases рядом с rc.

- **F-61, P2/P3 test oracle, TEST-GAP CONFIRMED-MICRO round 4.** `tests/plan_cases.py` использует noncanonical `tool/call c1 todo_write`, тогда как Rust `loopmod` пишет `{name} {arg}`. Старый assertion проверяет только absence имени `todo_write`; microcheck получил лишние `tool_call`/`tool_result` с именем `c1`, и assertion всё равно прошёл. Canonical path при этом чист (F-24). Нужен canonical fixture и exact expected event list, не negative-only assertion. ([tests/plan_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/plan_cases.py), [bin/stream_base.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/stream_base.py), [core-rs/src/loopmod.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/loopmod.rs)) **Рекомендация:** Использовать canonical Rust fixture и точный expected event list. Negative-only assertion дополнить положительным контролем на ask_user и todo_write.


### E. Воспроизводимость, поставка и provenance

- **F-43, P1/P2 reproducibility, STATIC + result audit.** 298 absolute refs в 64 задачах, 30 duplicate-hash групп в 26 задачах. Absolute local paths снижают переносимость; copies/empty files нельзя считать независимыми witnesses. Historical mismatch не называется фальсификацией; not_in_manifest не называется отсутствием файла. ([lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks), [bin/check_abs_paths.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/check_abs_paths.py)) **Рекомендация:** Заменить absolute local paths переносимыми content-addressed refs и различать independent witness от copy. Публиковать resolution report с match, mismatch, not_downloaded и unresolved denominators.

- **F-44, P1 source of truth, STATIC, pinned tree + task reports.** Pinned public herness-ui source area (external UI repo) не содержит goal_map/gtd/taskqueue modules, которые описывают local UI commits в T-339/T-340/T-354/T-361; часть manual live CUA pending. Это разрыв public pinned source ↔ local implementation ↔ deployed UI, не доказанный обман. Release asset обязан содержать actual HEAD/dirty state и source tarball. ([herness-ui/src](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src), [lab/tasks/T-339-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-339-result.json), [lab/tasks/T-340-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-340-result.json), [lab/tasks/T-354-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-354-result.json), [lab/tasks/T-361-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-361-result.json), [.github/workflows/ui-release.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-release.yml)) **Рекомендация:** Связать public source, local implementation и deployed binary через immutable HEAD, dirty state и source archive. Manual CUA оставить explicitly UNVERIFIED до воспроизведения.

- **F-45, P1 CI supply chain, STATIC.** Workflows используют mutable action tags и `curl .../elan/master/elan-init.sh | sh`; ui-daily имеет contents:write/publish. Exploit не утверждается. Нужны SHA-pinned actions, versioned toolchain и installer с immutable expected hash. ([.github/workflows/gates.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/gates.yml), [.github/workflows/ui-daily.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-daily.yml), [.github/workflows/ui-release.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-release.yml)) **Рекомендация:** Закрепить actions по SHA, toolchain по версии и installer по immutable expected hash. Разделить publish permission от build job и добавить supply-chain negative controls.

- **F-46, P1/P2 release provenance, STATIC.** ui-daily строит, затем коммитит README и делает `git pull --rebase`, затем package; BUILD_INFO/release notes сохраняют исходный github.sha, rolling upload использует --clobber. Записанный commit может не описывать фактический asset tree. Нужны immutable build ref/dirty state, separate rolling channel и no mutation inside build. ([.github/workflows/ui-daily.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-daily.yml), [.github/workflows/ui-release.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-release.yml)) **Рекомендация:** Не мутировать repository внутри build. Фиксировать actual build ref и dirty state, вкладывать source tarball и разделить immutable releases от rolling channel.

- **F-50, Boundary, STATIC.** `parts/README.md` описывает разные R-уровни и flaky relay; ни одна vendored part не сертифицирована R3-R5. Аудит pinned root нельзя распространять на все parts как на проверенный код. ([parts/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/parts/README.md), [docs/PRINCIPLES.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRINCIPLES.md)) **Рекомендация:** Сохранить явную границу аудита root и vendored parts. Для каждой part публиковать свой pin, coverage, test command и R-уровень без переноса вердикта.


### F. Документация, очередь и сопровождаемость

- **F-15, P2/P3, RISK, сужено.** Root `TASKS.md` absent, есть только пять docstring-ссылок. `coordination/external/TASKS.md` research-only EXT-001…EXT-007, не доказанная замена общего queue. Формулировать как stale references/ambiguity, не широкий сломанный контур. ([coordination/external/TASKS.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/coordination/external/TASKS.md), [coordination/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/coordination/README.md), [docs/GTD-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GTD-HERNESS-R0.md)) **Рекомендация:** Убрать старые ссылки на отсутствующий общий TASKS.md или явно объявить канонический queue и его owner. Research-only список не выдавать за общую очередь.

- **F-19, P2, CONFIRMED-MICRO.** Комментарий `_save_locked` заявляет `Board has a 1 MiB gate`, но проверки `len(payload)` нет; synthetic board 1,100,504 bytes сохранён успешно. Pinned tree также сообщает размер текущего `lab/tasks/board.json` 1,078,163 bytes, но полный файл connector не отдал из-за size limit. ([core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md)) **Рекомендация:** Реализовать объявленный 1 MiB gate до записи и тестировать границу ровно на лимите и на байт выше. Размер current board вынести в machine-readable health metric.

- **F-47, P1/P2 documentation drift / onboarding, STATIC.** `AGENTS.md` предписывает читать `docs/WHERE-I-STOPPED.md` как текущий handoff, а сам файл помечен как HISTORICAL ROLLING MAP, NOT CURRENT, со snapshot 26.11. `GOAL-MAP-R0` говорит «не реализовано», `GTD-HERNESS-R0` называет Goal Map R1 реализованной; README содержит ссылку «план v5» рядом с v29; TASK-PROTOCOL после T-347 устарел (F-18). Нужна одна машинно проверяемая текущая точка входа с владельцем и CI-проверка дрейфа нормативных docs, а не только numbers. ([AGENTS.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/AGENTS.md), [docs/WHERE-I-STOPPED.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/WHERE-I-STOPPED.md), [docs/GOAL-MAP-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GOAL-MAP-R0.md), [docs/GTD-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GTD-HERNESS-R0.md), [README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/README.md), [docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md)) **Рекомендация:** Назначить один current entrypoint с owner, source_revision и generated_at. CI должен проверять drift нормативных docs, а не только числа README.

- **F-48, P2 maintainability, STATIC scan.** Сложные монолитные validators/controllers (`bin/accept.py::_rows` ~342 строки, `core/task_protocol.py::validate` ~178, `core/task_loop.py::run_loop` ~230) смешивают scheme, transitions, projections и policy. Это не само по себе defect, но увеличивает риск дрейфа контуров; нужны shared state machine и contract tests. ([bin/accept.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/accept.py), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py)) **Рекомендация:** Выделить shared state machine и schema validators с contract tests. Рефакторинг начать с characterization tests, не смешивать его с новыми возможностями.

- **F-63, P2 public evidence completeness, STATIC + pinned manifest.** WORKLIST относит `T-338` к closed PASS, но T-338-result.json (lab/tasks result, absent in audit snapshot) отсутствует в pinned manifest. При этом существуют `lab/reports/T-338-BLOCKCHAIN-AUDIT.md` и `docs/BLOCKCHAIN-HERNESS-R0.md`; остальные 19 проверенных WORKLIST/result пар совпали. Это разрыв публичного result packet, не доказательство отсутствия работы или ложности PASS. Нужен result artifact либо явная hashed ссылка на внешний result. ([lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md), [lab/reports/T-338-BLOCKCHAIN-AUDIT.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/reports/T-338-BLOCKCHAIN-AUDIT.md), [docs/BLOCKCHAIN-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/BLOCKCHAIN-HERNESS-R0.md), [lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks)) **Рекомендация:** Для T-338 опубликовать result artifact либо hashed ссылку на внешний result с тем же verdict и evidence schema. Не делать вывод о невыполненной работе из одного отсутствующего файла.

- **F-64, P1 current instruction propagation, STATIC + pinned cross-check.** Принятые в triage 19.12 принципы D-145…D-152 и задачи T-362…T-378 отсутствуют в `AGENTS.md`, `README.md`, `docs/GOAL.md`, `docs/WHERE-I-STOPPED.md`, основном плане и generated WORKLIST/AGENT_STATE; имена четырёх triage-документов также не найдены в этих entrypoint/projection файлах. WORKLIST от 19.12 00:56 UTC по-прежнему next T-360, active T-361, 256 задач. Полная board недоступна, поэтому нельзя доказать, что задачи не созданы в локальной более новой доске; доказан разрыв публичных проекций и онбординга. Triage не должен быть единственным носителем текущей обязательной рамки: нужна атомарно публикуемая current projection с source revision и generated_at. ([docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md), [docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md), [docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md), [docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md), [AGENTS.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/AGENTS.md), [lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md), [lab/tasks/AGENT_STATE.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/AGENT_STATE.md)) **Рекомендация:** Атомарно публиковать current projection после triage: source_revision, generated_at, accepted decisions, active tasks и omissions. Onboarding и WORKLIST должны потреблять её, а не параллельную память.


### G. UI, данные и обратимость

- **F-65, P1 UI data loss, STATIC + test-intent cross-check.** В `herness-ui/src/board.rs` `Board::load` действительно показывает warning и не перезаписывает corrupt `tasks.json`, но следующий успешный `locked()` при ошибке чтения копирует файл с игнорируемым результатом, начинает с empty state и затем `write_state` заменяет исходник. Тест прямо называет перезапись после предупреждения осознанной, однако UI не требует отдельного подтверждения сброса, а ошибка копирования не блокирует запись. Пустой файл также читается как `Ok(None)` без warning. Нужен explicit recovery mode: preserve original, require verified backup и owner-confirmed reset; не называть весь контур fail-closed. ([herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs)) **Рекомендация:** Сделать explicit recovery mode: preserve original, verified backup и owner-confirmed reset. Ошибка backup обязана блокировать overwrite, empty file давать warning.

- **F-66, P1 UI concurrency, STATIC, runtime race не воспроизведён.** `acquire_lock` в UI board удаляет lock только по возрасту >15 s, без проверки живого owner, heartbeat и nonce; `LockGuard::drop` безусловно удаляет путь. Если старый процесс paused/stalled, новый может забрать lock, после чего старый guard способен удалить уже чужой lock. Fixed `tasks.json.tmp` усиливает последствия. Существующий test доказывает только два быстрых claim, не stale takeover. Нужны owner token, liveness/heartbeat, compare-before-delete и fault-injection с paused process. ([herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs)) **Рекомендация:** Добавить owner token, liveness/heartbeat и compare-before-delete. Fault-injection тест с paused процессом должен предшествовать изменению lock protocol.

- **F-67, P1/P2 UI cross-file atomicity, STATIC.** В UI board `log_event` вызывается до `write_state`, а archive append выполняется внутри той же closure до замены `tasks.json`. Ошибка финальной записи оставляет журнал или архив без соответствующего состояния; повтор archive operation может дублировать записи. Atomic rename одного JSON не даёт транзакции по tasks/log/archive. Нужны operation ID, idempotent apply/recovery и fault-injection на каждой границе записи. ([herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs)) **Рекомендация:** Ввести operation ID и idempotent apply/recovery для tasks, log и archive. Тестировать отказ на каждой границе и повтор операции без duplicates.

- **F-68, P1/P2 UI proof semantics, STATIC.** UI `BoardTask` имеет только `pending/in_progress/completed`; ручной `BoardAction::Complete` создаёт `TaskResult` с пустыми `verdict`, `run_id`, `evidence` и answer «завершено вручную». Один status `completed` смешивает утверждение владельца и результат агента, без submitted/verified/accepted/rejected и без связи с staged acceptance T-347. Само ручное завершение может быть намеренным; дефект семантики в том, что UI не различает «владелец закрыл» и «независимо проверено». ([herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs), [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py), [lab/tasks/T-347-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-347-result.json)) **Рекомендация:** Разделить owner_closed, submitted, verified, accepted и rejected. Ручное завершение сохранить как явное owner assertion, но не как independent verification.

- **F-69, P1/P2 UI reversible consent, STATIC.** Одиночное `BoardAction::Delete` вызывается прямо кнопкой «Удалить», без подтверждения, archiving или undo; `board.delete` сразу делает `state.tasks.remove`. У schedule deletion сразу `retain`, затем `let _ = self.store.save()`, поэтому ошибка сохранения не показывается. Bulk clear имеет confirmation и archive, что полезно сохранить как паттерн. Нужны confirm с названием объекта, archive/undo и propagate save errors. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs), [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs)) **Рекомендация:** Для одиночного Delete добавить confirm с именем объекта, archive/undo и propagate save errors. Переиспользовать подтверждение и archive из bulk clear.

- **F-70, P1/P2 batch consent UI, STATIC.** Кнопка «Ответить все открытые (пустые = пропуск)» отправляет все open cards одной операцией; пустые поля означают skip, не consent. Это не доказывает автоматическое согласие на execution, но batch action смешивает разные вопросы и может создать attention/consent debt. Нужна группировка только совместимых по required consent решений, preview итогов и отдельный explicit submit для каждого класса действия. ([herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs), [herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/ask_user.rs)) **Рекомендация:** Группировать batch только совместимые по required consent решения, показывать preview итогов и разделять классы действий. Пустой ответ остаётся skip, не согласием.


## Приложение B. Что сохранено для продолжения

- SHA-проверенный snapshot и manifest с покрытием по каталогам и типам.
- Регистр F-01…F-71 и рекомендации для каждой находки.
- Сводка 192 result-файлов и 2589 evidence items.
- Скрипты и результаты 49 synthetic microchecks, включая negative controls.
- Восстановительный архив `herness-full-audit-recovery-2026-12-19.tar.gz` с SHA-256 `8369d85e9725279abe9bc70609704e05beab8616129c98b614c13464946ddd74`.

Этих материалов достаточно, чтобы продолжить аудит или подготовить отдельный approved patch без повторного сбора уже проверенной базы. Они не заменяют недостающие runtime-прогоны и неполученные области полного дерева.

## Source Notes

Оценка ниже относится к надёжности источника **для данного аудита**, а не к истинности каждого утверждения внутри него. `5/5` для кода означает точное свидетельство о статическом pinned-содержимом, не о runtime-поведении. Result-файлы являются self-reported и не были повторно исполнены. Исторические документы надёжны как история, но не как текущее состояние. В колонке даты указан pinned snapshot, а не выдуманный file mtime. Полные ссылки также локализованы в соответствующих разделах и находках.

| Источник | Достоверность | Последнее обновление |
|---|---|---|
| [.github/workflows/gates.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/gates.yml) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [.github/workflows/ui-daily.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-daily.yml) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [.github/workflows/ui-release.yml](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/.github/workflows/ui-release.yml) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [AGENTS.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/AGENTS.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/README.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [bin/_browser_cdp.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/_browser_cdp.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/_cdp_live.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/_cdp_live.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/accept.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/accept.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/accept_finish.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/accept_finish.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/activation_guard.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/activation_guard.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/build_room.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/build_room.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/check_abs_paths.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/check_abs_paths.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/enforcement_matrix.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/enforcement_matrix.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/hs.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/hs.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/lead_cycle.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/norms_pipeline.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/norms_pipeline.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/room_ui.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/room_ui.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/self_spawn.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/self_spawn.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/stream_base.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/stream_base.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/user_message.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/user_message.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/verification_record.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verification_record.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/verify_claims.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_claims.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [bin/verify_journal.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/bin/verify_journal.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [coordination/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/coordination/README.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [coordination/external/TASKS.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/coordination/external/TASKS.md) | 3/5, generated projection или research-only список | Снимок 19.12.2026 01:32:29 UTC |
| [core-rs/accept-run.ps1](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/accept-run.ps1) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core-rs/src/admit.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/admit.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core-rs/src/journal.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/journal.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core-rs/src/loopmod.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/loopmod.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core-rs/src/sandbox.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core-rs/src/sandbox.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/ask_user.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/ask_user.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/cell_sandbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/cell_sandbox.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/coordination.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/coordination.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/lead_cycle.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/lead_cycle.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/live.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/live.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/owner_auth.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/owner_auth.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/provider.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/provider.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/self_spawn.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/self_spawn.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_comments.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_comments.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_dispatch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_dispatch.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_history.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_history.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_lease.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_lease.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_loop.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_loop.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_outbox.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_outbox.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/task_protocol.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/task_protocol.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/tools.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/tools.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [core/webfetch.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/core/webfetch.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [crypto/keybroker.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/crypto/keybroker.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/AUTO-POOL-R1.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/AUTO-POOL-R1.md) | 3/5, будущий owner-approved design, не реализация | Снимок 19.12.2026 01:32:29 UTC |
| [docs/BLOCKCHAIN-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/BLOCKCHAIN-HERNESS-R0.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/GOAL-MAP-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GOAL-MAP-R0.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/GOAL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GOAL.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/GTD-HERNESS-R0.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/GTD-HERNESS-R0.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/INDEPENDENT-ACCEPTANCE-R1.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/INDEPENDENT-ACCEPTANCE-R1.md) | 4/5, pinned design и описание минимального среза, не независимый runtime proof | Снимок 19.12.2026 01:32:29 UTC |
| [docs/PRINCIPLES.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRINCIPLES.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/PRODUCT.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/PRODUCT.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/TASK-PROTOCOL.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/TASK-PROTOCOL.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [docs/VISION.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/VISION.md) | 2/5 для текущего состояния, 5/5 как история | Снимок 19.12.2026 01:32:29 UTC |
| [docs/WHERE-I-STOPPED.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/docs/WHERE-I-STOPPED.md) | 2/5 для текущего состояния, 5/5 как история | Снимок 19.12.2026 01:32:29 UTC |
| [herness-ui/src](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src) | 4/5, pinned-список каталога | Снимок 19.12.2026 01:32:29 UTC |
| [herness-ui/src/app.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/app.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [herness-ui/src/ask_user.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/ask_user.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [herness-ui/src/board.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/board.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [herness-ui/src/cells.rs](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/herness-ui/src/cells.rs) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [lab/reports/T-338-BLOCKCHAIN-AUDIT.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/reports/T-338-BLOCKCHAIN-AUDIT.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [lab/room.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/room.json) | 3/5, generated projection или research-only список | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks](https://github.com/mak777uh/herness/tree/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks) | 4/5, pinned-список каталога | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/AGENT_STATE.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/AGENT_STATE.md) | 3/5, generated projection или research-only список | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/README.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-195-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-195-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-196-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-196-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-235-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-235-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-240-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-240-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-259-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-259-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-339-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-339-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-340-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-340-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-347-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-347-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-354-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-354-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/T-361-result.json](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/T-361-result.json) | 3/5, self-reported result, не переисполнен | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/WORKLIST.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/WORKLIST.md) | 3/5, generated projection или research-only список | Снимок 19.12.2026 01:32:29 UTC |
| [lab/tasks/questions.jsonl](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/lab/tasks/questions.jsonl) | 3/5, generated projection или research-only список | Снимок 19.12.2026 01:32:29 UTC |
| [parts/README.md](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/parts/README.md) | 4/5, pinned-содержимое, не доказательство реализации | Снимок 19.12.2026 01:32:29 UTC |
| [provider/law.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/law.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [provider/server.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/provider/server.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/crypto_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/crypto_cases.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/gas_bridge_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/gas_bridge_cases.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/gas_compat_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/gas_compat_cases.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/law_bridge_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/law_bridge_cases.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/plan_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/plan_cases.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/provider_cases.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/provider_cases.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |
| [tests/test_contracts.py](https://github.com/mak777uh/herness/blob/a05f11d0e872ec8e2c4f372d4c65dd74f6a37995/tests/test_contracts.py) | 5/5, статическое pinned-содержимое | Снимок 19.12.2026 01:32:29 UTC |