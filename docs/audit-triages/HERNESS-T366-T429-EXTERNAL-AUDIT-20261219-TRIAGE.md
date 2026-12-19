# Triage внешнего аудита Herness T-366/T-427/T-428/T-429 (внешний агент, 19.12.2026)

- Источник: PR #5 `external-audit-t366-t429-20261219-782a9a5` → docs/external-audits/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md
- Оригинальный файл в PR: docs/external-audits/AUDIT-EXTERNAL-2026-12-19-HERNESS-T366-T427-T428-T429.md
- SHA-256 оригинала (совпадает с локальной копией байт-в-байт): `60bef4d1e7c8b1125445391b0b09c901384e97f1ba607a636c03ef73d32cea69`
- Размер: 189724 байт, 1123 строки; pinned HEAD аудитора `782a9a5ecc77f5397d64cb8129024118afa2e811`
- Регистрация: `bin/audit_watch.py register` → задача **T-432** «External audit intake: HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md — read, triage, tasks» (OPEN, impact 5, cost M, tie 995).

## Сводка регистра: 69 идентификаторов

- Статусы на pin: STILL_PRESENT.=65, FIXED.=2, UNKNOWN.=2
- Приоритеты (рекомендация аудитора): P2.=41, P1.=21, P3.=5, P0 candidate.=2

## Чесная граница доказательств аудита

- Аудит НЕ запускал Rust compilation/runtime, реальные UI clicks/screenshots, provider calls, live network R0, полный gates/clean-clone/CI (см. §2 отчёта).
- Синтетическая репетиция T-366→parent T-9366+42 subtasks — это scripted simulated workers/reviewers, не autonomous product lead loop; real T-366 не изменена.
- P0 candidates N-PY-22/N-PY-23 воспроизведены на одноразовых fixtures; production agent reachability = **UNKNOWN** (не remote exploit, реальные данные не затронуты). Наш `devmode.registry` уже оборачивает workbench с server-side ws_id из `root/.herness-dev/wb/ws`, но это тоже не доказательство production reachability — нужна отдельная проверка `bin/workbench.py` CLI.
- Уже известные F-06/F-18/F-42/F-64, N-PY-16 STILL_PRESENT (не новы); FIXED только N-PY-15 и N-UI-18; UNKNOWN N-PY-28 и N-RUST-01.

## Triage по группам (все 69 сохранены; ни одна находка не отброшена)

| Область | ID | Disposition | Куда |
|---|---|---|---|
| **P0 Workbench roots/rollback** | N-PY-22, N-PY-23 | **P0 containment — принять, немедленно исправить.** В CLI разрешать только server-side registered ws_id (не raw root), close только зарегистрированного snapshot, rollback привязать к тому же registered workspace/ws_id + expected hashes; capability-токен. Перепроверить reachability через devmode/ToolRouter. | Новая задача **T-433** (P0, code) |
| **P1 protocol/dispatch/identity** | N-PY-02, N-PY-03, N-PY-07, N-PY-09, N-PY-10, N-PY-13, N-PY-14, N-PY-16, N-PY-17 | Принять. Единые invariants claim/blocked_by (существование + terminal success), явная семантика FAIL-предпосылки/executor FAIL vs accepted, watcher idempotency по (ref,SHA) + transactional report/marker, идентификатор среди active+archive, run_id/attempt_id сквозной в journal/board/UI, unread-first до side effects, dispatch projection stamped source revision, requeue actor+append-only verification. | Новая задача **T-434** (P1, code) |
| **P1 evidence honesty** | N-PY-24, N-PY-31, N-PY-32 | Принять: перегенерировать evidence после final state, gate submission на SHA/существование каждого referenced file в том же commit, не показывать PARTIAL (T-429) как accepted capability. | **T-424** (уже PARTIAL, executor-code) + **T-434** |
| **P1 UI race/cancellation/identity** | N-UI-01..11, N-UI-15, N-UI-19..22, N-UI-25..35, N-UI-37..39 | Принять (модель/статический Rust). Отмена/invalidation active job при manual terminal actions; Retry хранит исходный payload/kind/task/attempt; draft очищать только после durable accept; единый outbox claim/running/goal revision; late/duplicate Finished отклонять по job/attempt id; board_auto vs Continuous разделить; UNKNOWN transport≠success; goal только при execution PASS; stale worker actor/owner/job/attempt check; не раскрывать локальные пути секретов в detail. | Новая задача **T-435** (P1, ui) — для executor-ui после T-391; часть уже покрыта T-385/T-394/T-364/T-386; дубли объединять |
| **P1 search/test oracle** | N-PY-27, N-PY-33, N-PY-34 | Принять частично: T-427 Windows-only vectors без platform skip → Linux rc1 (исправить маркировку), T-428 POSIX path ожидания дубликаты/INVALID_REQUEST vs OUTSIDE_ROOT — портативность, не escape (escape отклонён реализацией); T-429 тест импортирует отсутствующий helper → исправить/задокументировать, T-429 честно PARTIAL. | **T-429** (PARTIAL) + **T-433**/executor-code |
| **P2 protocol/watcher/hygiene** | N-PY-01, N-PY-04, N-PY-05, N-PY-06, N-PY-08, N-PY-11, N-PY-12, N-PY-18, N-PY-19, N-PY-20, N-PY-21, N-PY-25, N-PY-26, N-PY-29, N-PY-30 | Принять как P2/P3 беклог: строгие string "None" ≠ null, единый resolver active+archived, archive-dir location, план закрытой задачи требует actor/status gate, lead_cycle durable error report при corrupt board, watcher JSON error inbox + retry/backoff, structured skipped_agents reasons, declared AGENTS registry (новые executor-* разрешены владельцем 19.12 — обновить registry!), убрать inspect.stack из _plan_assignments, документировать scope env override, одна normalization функция для CR-only hash, потоковый лимит вывода до communicate, явно platform-gate sandbox vectors, разобрать host site-packages boundary (UNKNOWN), разрешать os.mkdir внутри workspace в RW guard, исправить старые ID-комменты T-427. | **T-434**/**T-436** (P2 беклог) |
| **UI settings/hygiene** | N-UI-09, N-UI-10, N-UI-11, N-UI-16, N-UI-17, N-UI-23, N-UI-24, N-UI-36, N-RUST-01(UNKNOWN) | Принять: draft не перезаписывать module action, Goal не очищать draft до проверки busy, Schedule Run now fallback/enqueue rejection, FIFO по реальному порядку (не lexicographic id), дубль блока Continuous в app.rs (N-UI-17 — disposable patch suggestion, требует Rust compile), effort domain/ordering. N-UI-18 уже FIXED (effort consumer chain есть; label/order — N-UI-36/N-RUST-01). N-RUST-01 UNKNOWN — нужен Rust runtime тест. | **T-435** (ui P2) / отдельный follow-up |

## Полный регистр — disposition каждого ID (69)

| ID | Приоритет | Статус на pin | Заголовок | Disposition |
|---|---|---|---|---|
| N-PY-01 | P2. | STILL_PRESENT. | Строковый None принимается как null в типизированных записях | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-02 | P1. | STILL_PRESENT. | Прямой claim обходит неразрешённые и несуществующие blockers | P1 → T-434 (new) + T-424 |
| N-PY-03 | P1. | STILL_PRESENT. | FAIL-предпосылка и Accepted при executor FAIL меняют смысл завершения | P1 → T-434 (new) + T-424 |
| N-PY-04 | P2. | STILL_PRESENT. | Архивный blocker по-разному виден next, WORKLIST, dispatch и comments | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-05 | P2. | STILL_PRESENT. | Пользовательский archive-dir создаёт нечитаемый по умолчанию архив | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-06 | P2. | STILL_PRESENT. | План закрытой задачи изменяется без actor и status gate | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-07 | P1. | STILL_PRESENT. | Изменение аудит-файла по тому же пути не регистрируется заново | P1 → T-434 (new) + T-424 |
| N-PY-08 | P2. | STILL_PRESENT. | Ошибка загрузки доски аварийно обрывает lead cycle | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-09 | P1. | STILL_PRESENT. | Audit report мутирует доску через alias без документированного CREATED marker | P1 → T-434 (new) + T-424 |
| N-PY-10 | P1. | STILL_PRESENT. | Коллизия с архивным identifier блокирует повторную аллокацию | P1 → T-434 (new) + T-424 |
| N-PY-11 | P2. | STILL_PRESENT. | Повреждённый JSON обрывает watcher до durable error inbox | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-12 | P2. | STILL_PRESENT. | У watcher нет автоматического retry при optimistic conflict | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-13 | P1. | STILL_PRESENT. | Идентичность результата можно перепутать между run и reader | P1 → T-434 (new) + T-424 |
| N-PY-14 | P1. | STILL_PRESENT. | Unread comment проверяется только после side effects исполнителя | P1 → T-434 (new) + T-424 |
| N-PY-15 | P3. | FIXED. | Прежний пример title-only block marker больше не dispatchable | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-16 | P1. | STILL_PRESENT. | Сохранённая dispatch-проекция отстала от доски | P1 → T-434 (new) + T-424 |
| N-PY-17 | P1. | STILL_PRESENT. | Requeue rejected задачи не проверяет actor и стирает verification | P1 → T-434 (new) + T-424 |
| N-PY-18 | P2. | STILL_PRESENT. | Отключённые оператором агенты исчезают без structured skip reasons | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-19 | P2. | STILL_PRESENT. | Dispatcher принимает агента вне declared AGENTS registry | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-20 | P2. | STILL_PRESENT. | Private planner наследует workspace marker через caller frames | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-21 | P2. | STILL_PRESENT. | Environment override применяется шире, чем описывает docstring | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-22 | P0 candidate. | STILL_PRESENT. | Workbench CLI принимает произвольные roots для read, apply и close | P0 containment → T-433 (new) |
| N-PY-23 | P0 candidate. | STILL_PRESENT. | Rollback доверяет root запроса вне supplied workspace | P0 containment → T-433 (new) |
| N-PY-24 | P1. | STILL_PRESENT. | Доказательства T-427 не связаны с точными committed digests | P1 → T-424 (PARTIAL) / T-434 |
| N-PY-25 | P2. | STILL_PRESENT. | Read и patch вычисляют разные hashes для CR-only текста | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-26 | P2. | STILL_PRESENT. | Лимит вывода теста применяется после полного communicate | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-27 | P2. | STILL_PRESENT. | Windows-only sandbox vectors не отделены по платформе | P1 → T-427/T-428/T-429 portability fixes |
| N-PY-28 | P2. | UNKNOWN. | Граница host site-packages в child guard не согласована с проверкой | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-29 | P2. | STILL_PRESENT. | RW guard отклоняет os.mkdir даже внутри workspace | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-30 | P3. | STILL_PRESENT. | Identifier T-427 используется для разной работы | P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin) |
| N-PY-31 | P1. | STILL_PRESENT. | T-429 отмечена done при PARTIAL и красных controls | P1 → T-424 (PARTIAL) / T-434 |
| N-PY-32 | P1. | STILL_PRESENT. | Result evidence для T-428 и T-429 не связан с committed файлами | P1 → T-424 (PARTIAL) / T-434 |
| N-PY-33 | P1. | STILL_PRESENT. | У committed теста T-429 отсутствуют imported helper и referenced document | P1 → T-427/T-428/T-429 portability fixes |
| N-PY-34 | P2. | STILL_PRESENT. | T-428 suite останавливается на дублированных POSIX path expectations | P1 → T-427/T-428/T-429 portability fixes |
| N-UI-01 | P1. | STILL_PRESENT. | Release и complete-reopen не отменяют active worker | P1 UI → T-435 (new) |
| N-UI-02 | P1. | STILL_PRESENT. | Manual Complete выигрывает гонку, а результат worker теряется | P1 UI → T-435 (new) |
| N-UI-03 | P2. | STILL_PRESENT. | Generic Retry отправляет текущий composer text вместо failed action | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-04 | P2. | STILL_PRESENT. | Cell и assistant Retry меняют board semantics на manual job | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-05 | P1. | STILL_PRESENT. | Посторонний manual success может завершить или продвинуть goal | P1 UI → T-435 (new) |
| N-UI-06 | P2. | STILL_PRESENT. | board_auto без Continuous немедленно перезапускается после worker Err | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-07 | P1. | STILL_PRESENT. | Stale session и send failure оставляют claimed task без running job | P1 UI → T-435 (new) |
| N-UI-08 | P2. | STILL_PRESENT. | Send failure очищает draft и attachments без durable accept | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-09 | P3. | STILL_PRESENT. | Действие UI module перезаписывает существующий draft | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-10 | P2. | STILL_PRESENT. | Goal button очищает draft до отклонения busy room | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-11 | P2. | STILL_PRESENT. | Schedule Run now игнорирует fallback и enqueue rejection | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-15 | P2. | STILL_PRESENT. | Clear Completed может архивировать blocker и осиротить dependent | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-16 | P2. | STILL_PRESENT. | UI FIFO использует lexicographic ID order | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-17 | P3. | STILL_PRESENT. | В pinned app.rs дублирован блок настроек Continuous | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-18 | P3. | FIXED. | Исходное подозрение об отсутствии effort consumer chain опровергнуто | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-19 | P2. | STILL_PRESENT. | Assign и set_plan API не имеют production app.rs callers, а кнопка делает claim и launch | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-20 | P1. | STILL_PRESENT. | Дублированный поздний Finished не имеет job и attempt identity | P1 UI → T-435 (new) |
| N-UI-21 | P2. | STILL_PRESENT. | Continuous включает board dispatch при выключенном Авто-разбор | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-22 | P2. | STILL_PRESENT. | Schedule save failure оставляет memory item и дублирует retry | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-25 | P2. | STILL_PRESENT. | Open Chat со stale session молча выбирает cell | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-26 | P1. | STILL_PRESENT. | Goal игнорирует execution FAIL при complete и next round | P1 UI → T-435 (new) |
| N-UI-27 | P1. | STILL_PRESENT. | Continuous считает transport Ok успехом при UNKNOWN execution result | P1 UI → T-435 (new) |
| N-UI-28 | P2. | STILL_PRESENT. | Continuous stop оставляет goal active и допускает поздний restart | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-29 | P2. | STILL_PRESENT. | New-session save failure теряет draft и рассогласует memory и disk | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-30 | P2. | STILL_PRESENT. | Module enable и audit failure оставляют частично применённое состояние | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-31 | P2. | STILL_PRESENT. | Schedule toggle save failure молча рассогласует memory и disk | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-32 | P2. | STILL_PRESENT. | Slash timer save failure даёт одновременно error и success | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-33 | P2. | STILL_PRESENT. | Effort и Continuous settings сообщают success после save failure | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-34 | P1. | STILL_PRESENT. | Goal save failures дают ложный success и рассогласуют revisions | P1 UI → T-435 (new) |
| N-UI-35 | P2. | STILL_PRESENT. | Board TaskResult.run_id хранит timestamp вместо ChatRow.id | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-36 | P2. | STILL_PRESENT. | UI предлагает effort max вне backend domain без mapping | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-37 | P2. | STILL_PRESENT. | Ask Skip затем option или custom text оставляет skipped=true | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-38 | P2. | STILL_PRESENT. | Stale worker может завершить прямо переназначенную задачу | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-UI-39 | P2. | STILL_PRESENT. | Bridge error details раскрывают локальные расположения секретных файлов | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |
| N-RUST-01 | P2. | UNKNOWN. | Порядок snapshot и update effort создаёт риск lag на один request | P2 UI → T-435 backlog (some overlap T-385/T-394/T-364) |

## Что уже сделано/подтверждено и что дальше

- Все 69 ID сохранены в этом файле (таблица); исходник — дословно, байт-в-байт. Ни одна позиция не удалена.
- **T-432** — эта intake-задача (OPEN → переводится в done после коммита триажа).
- **T-433** — P0 Workbench containment (N-PY-22/23) — новая P0-задача, предлагаю назначить executor-code сразу.
- **T-434** — P1 protocol/dispatch/evidence invariants (N-PY-02/03/07/09/10/13/14/16/17/24/31/32 и P2-список) — новая задача.
- **T-435** — P1/P2 UI race/cancellation/late-Finished/settings hygiene (N-UI-*) — новая задача для executor-ui (после T-391).
- **T-436** — P2 hygiene (N-PY-01/04/05/06/08/11/12/18/19/20/21/25/26/28/29/30) — новая или подзадача T-434.
- Связанные существующие: T-424 (executor-code, PARTIAL — evidence digests/v2 regression), T-416 (executor-code, outbox), T-417 (packet/cancellation schema), T-370 (executor-research), T-391 (executor-ui), T-429 (PARTIAL search).
- Владелец: это внешний аудит, не приказывающий действовать в обход правил; следовать REPORT boundaries. Для исправлений сохранять evidence-цикл (реальные тесты на HEAD, staged records).

## Ограничения триажа

- На момент триажа live board/HEAD уже ушли вперёд pinned commit аудита (782a9a5e): часть находок могла быть исправлена позже (особенно T-429/T-424/T-431/T-430); перед реализацией каждой P0/P1 перепроверить на текущем HEAD.
- Это triage-документ, не принятие исправлений; раннеры/агенты (executor-code/ui/research) ещё не получили эти задачи кроме T-424 уже закрытой PARTIAL.

См. источник: [HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md](../external-audits/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md) · [PR #5](https://github.com/mak777uh/herness/pull/5)
