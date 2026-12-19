# AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219 — разбор HERNESS Agent Environment R0

> **OWNER DECISION 19.12.2026 (supersedes owner_decision below):** D-143 «минимум одна связь» для рабочих заметок ОТМЕНЁН владельцем; `unplaced` разрешён. Будущая отдельная научная система знаний может вернуть обязательность связи. Все owner_decision про min-link в этом файле считать решёнными.

**Правило владельца:** все аудиты сохраняем; ни один пункт не отбрасывается без обоснования; всё полезное — сейчас или потенциально в будущем — куда-то добавляем. Это **триаж**, а не доказательство, что описанное уже реализовано.

**Источник:** `docs/audits/HERNESS-AGENT-ENVIRONMENT-R0-20261219.md` (полная сохранённая копия из `C:\Users\Admin\Downloads\HERNESS-AGENT-ENVIRONMENT-R0-IMPLEMENTATION-BRIEF.md`), SHA-256 `55C2CCF97BEFFF4A440A0F6C8422DA4A1D16D281FBD33AB5A4B7880EF9A09A5B`, 1158 строк. Снимок аудита — до `6fdbec3c` (T-357); локальная сверка сделана на head `6fdbec3c` (T-357 PASS; T-354 closed PASS; T-356/T-358/T-359 open; T-360/T-361 claimed). История/статусы задач должны сверяться с живой доской, а не с этим снимком.

**Статусы:** `confirmed` — проверено по коду/отчёту; `direction` — принято как принцип/проектное направление; `candidate` — правдоподобно, нужно воспроизвести/прототипировать до обязательного gate; `owner_decision` — конфликт с прежним прямым требованием владельца, нельзя менять молча; `deferred` — полезно, но не сейчас. **Ни один смысловой пункт аудита не отвергнут.** Где рекомендуемая реализация отложена, указана причина и место хранения.

## 0. Общая резолюция

Аудит **принят целиком как основание Agent Environment R0**. Его главный тезис — «не удобная человеку система управления информацией, а вторая операционная среда, где намерения, обязательства, знания и доказательства имеют устойчивое машинное существование» — принимается как продолжение D-141. Никакой большой переписывающей миграции сейчас: сохраняем JSON-хранилища, T-352 outbox, T-353 leases, T-355 history/read receipts, T-357 Inbox; добавляем протоколы и проверяемые границы вокруг них.

Следующий обязательный шаг — **Фаза 0: карта покрытия/аудит зависимостей, без runtime-изменений** (T-362). Только после неё — минимальный вертикальный срез durable chat capture (T-363); Scheduler, Context API, Knowledge R1, Continuity и `agent_impact` — отдельными задачами. Не делать Capture+Scheduler+Knowledge+Context одним PR.

## 1. Принятые принципы (D-145…D-152)

Все восемь предложенных принципов добавлены как **direction** (текст аудита §15 сохранён; это не отменяет действующие owner-gates):

| ID | Принцип | Решение |
|---|---|---|
| D-145 | Durable Intent — намерение владельца живёт независимо от памяти агента | принято; ядро T-363 Capture |
| D-146 | Context on Demand — контекст собирается по актуальным объектам/связям/ревизиям, а не из всей истории | принято; T-366 |
| D-147 | Deterministic Boundaries — полномочия, переходы, блокировки, атомарность проверяет код, не модель | принято; использовать существующие gates, без нового parallel engine |
| D-148 | Verified Progress — заявление исполнителя ≠ подтверждённый результат | принято; T-347 уже фундамент |
| D-149 | Interruptible Work — фоновая работа прерывается на безопасной границе без потери состояния | принято; T-365 |
| D-150 | Minimal Cognitive Overhead — интеллект не тратить на то, что делает детерминированный код | принято; аудит `LLM necessity` каждой операции |
| D-151 | Epistemic Integrity — факт/гипотеза/мнение/предположение/противоречие различимы | принято; учесть в T-356 |
| D-152 | No Artificial Organization — не создавать ложные связи ради формального gate | принято; конфликт min-1-link → §5 ниже |

Также приняты предложенные в §3–§20 функциональные принципы: одна организация и две проекции; шесть функций (Capture, Interpretation, Organization, Context, Execution, Verification & Recovery) как **ответственности**, не шесть новых сервисов; никакой отдельной правды для человека и агента; модель — заменяемый исполнитель; owner-приоритет и ограниченные фоновые срезы; Useful progress per unit of compute.

## 2. Посекционный разбор — что подтверждено, что принимаем, что проверяем

| Раздел аудита | Триаж и решение |
|---|---|
| §0 инструкции (10 правил) | **Приняты все**: сначала аудит покрытия; не дублировать механизмы; одна задача — один срез; не менять очереди/owner gates; не расширять полномочия; не добавлять LLM-классификатор; не считать Markdown-инструкцию гарантией; не делать большую миграцию; live CUA для UI; сверять локальный head. |
| §1 цель/границы | **direction.** Нужна восстановимость после перезапуска/смены модели/контекста; НЕ новая автономия, не переписывание БД, не полный event sourcing, не универсальная онтология, не авто-назначение сверх D-140/S3, не обязательный граф. |
| §2 таблица состояния | **confirmed по отчётам и коду:** T-357 не перехватывает chat loop и не делает owner-presence/scheduler; T-355 не даёт универсального Context API; T-346 lock покрывает board, не все stores; T-352 outbox не отправляет; T-353 leases opt-in и не auto-reap; T-347 — единственный accept; T-351/D-140 — design-only; Knowledge R1 не реализован. Локально на 19.12: T-354/T-357 done PASS; T-360/T-361 claimed; T-356/T-358/T-359 open. T-360 уже стартовала до T-356 — см. §4 ниже. |
| §2.1 очередь | **confirmed.** Актуальная доска: T-360/T-361 в работе; T-356/T-358/T-359 готовы. Не перенумеровывать по аудиту. |
| §3.1 одна организация — две проекции | **direction, принято.** Общая авторитетная правда; человеческий контур — визуальный, агентский — типизированные операции/контекст; не отдельные базы. |
| §3.2 шесть функций | **direction.** Приняты как карта ответственности; не создавать шесть сервисов. |
| §3.3 первичные данные/проекции | **direction.** Сохранить `goalmap.json`, `board.json`, `gtd.json`, `taskhistory.json`, outbox, lease audit; Knowledge будет `knowledge.json`; taskqueue — отдельная проекция, её связь с board требует решения. НЕ объявлять общий event log истиной. |
| §3.3 критический вопрос ID `T-*` vs `tq-*` | **confirmed + задача T-362.** Нельзя молча склеивать. Предпочтение: один canonical task ID (board `T-*`), очередь — проекция порядка/назначения; явная migration-map для старых tq-* без молчаливого merge. Это надо проверить в Phase 0. |
| §4 инварианты I-01…I-14 | **direction, все приняты.** Текущий статус (по коду/отчётам, не заявлять больше): I-09 (unread-first) — реализовано T-355; I-11 (no self-acceptance) — T-347; I-05/I-06 частично (board lock, outbox; не все stores); I-02/I-03 частично (raw preservation/идемпотентность есть в T-357, но не pre-LLM capture); I-08 частично (ревизии/предупреждения есть, общего freshness gate нет); I-10 частично (UI/accept gates есть, единого eligibility engine нет); I-01, I-04 (в части pre-LLM), I-07, I-12, I-13, I-14 — не доказаны. Phase 0 оформит таблицу `implemented/partial/absent/unknown` с file:function:test. |
| §5 Capture: реальная точка интеграции | **confirmed:** T-357 — атомарный split по переданным атомам и raw, но не chat-ingress до LLM; owner-presence и scheduler отсутствуют. **Принято P0 → T-363.** Поток: host message → durable capture_raw → только потом LLM → ответ + структурированные атомы → validate → interpretation receipt → placement. Обязательны stable source_message_id/idempotency, conflict same-ID-different-text, raw-only capture до атомов, invalid → pending/failed без потери raw, fallback note, parent refs. Не выполнять задачи в capture. |
| §5.3 контракт capture_raw/interpret/resolve | **direction.** Имена — кандидаты; сверить с существующим `GtdStore` API; не создавать второй inbox. `CaptureReceipt` с source_message_id/raw_id/state/duplicate/received_at. |
| §5.4 дублирование raw в атомах | **candidate, deferred.** Не менять R1 автоматически. Сравнить full-raw duplication vs immutable raw + raw_id при реальной стоимости/размере; сохранить открытие полного исходника из каждой карточки. |
| §6 Interpretation / классификация | **direction.** `task|note` — базовые типы назначения; не раздувать `kind`; достоверность — отдельное поле. `epistemic_status`: fact/hypothesis/opinion/decision/assumption/unknown/conflicted; `unknown` не превращать в fact; не вводить непсевдоточный confidence. Можно несколько task/note из одного сообщения. |
| §6.2 атомарность | **direction.** Дробить только если единицу можно независимо использовать/обновить/проверить/связать/назначить; не дробить связный документ ради вида. |
| §6.3 неопределённость | **direction.** ambiguous/insufficient_context/conflicting_information/unclassified — полноценные состояния; не блокировать всё вопросами; safe fallback в note/pending. |
| §7.1 словарь объектов | **direction.** Message/Goal/Task/Knowledge/Decision/Evidence/Relation как общая семантика; не новый общий storage; не вводить онтологию глубже необходимого. |
| §7.2 типизированные отношения | **direction.** Начать с `derived_from`, `serves`, `uses`; `supports`/`contradicts`/`supersedes`/`related_to` — позже по реальным сценариям. Не все сразу. |
| §7.3 межфайловое размещение | **direction + T-364.** Несколько `save()` не транзакция. Идемпотентная saga: placement_operation с детерминированным ID → создать объекты с origin_message_id/operation_id → связи → append resolution → завершить; restart доигрывает недостающее без дублей. **Не переиспользовать T-352 dispatch outbox как универсальный inbox-outbox без доказательства семантики.** |
| §7.4 обязательная связь заметки / D-143 | **owner_decision.** Audit рекомендует `unplaced` (заметка есть, связь later, видна в очереди размещения). D-143 — прямое прежнее требование владельца «минимум одна связь». Не меняю молча: до явного решения сохраняется правило min-1-link; в бэклог добавлен пункт `owner-decision: allow unplaced?`. В любом случае связь нельзя выдумывать. |
| §8.1–8.3 Scheduler/FSM | **direction + T-365.** owner message → interactive/responding, background только при host-confirmed отсутствии pending turn + quiet window; неизвестно → interactive hold; captured event до LLM; фоновые срезы bounded; owner message прерывает на безопасной границе; не по одному таймеру. Поля mode/owner_turn_pending/assistant_response_pending/background_allowed/current_slice_id — candidate contract. |
| §8.4 dispatch/triage | **direction.** Во время общения — ответ; в background — сначала permitted ready-task dispatch/probe, затем bounded Inbox triage, потом listening. Не запускать новых workers, не отправлять внешние сообщения в scheduler R0; T-352 deliver — payload, не отправка. Справедливость: ограниченные порции, не «сначала все задачи навсегда»; между порциями проверять owner. |
| §9 Context API | **direction + T-366.** context.get(task_id, reader_id, budget) → ContextPack; A Required (ID/revision/status, цель и ancestry, deliverable/acceptance/constraints, eligibility, unread owner comments, blockers, knowledge refs); B Relevant (связанные справочники, evidence, недавние actions, decisions); C Optional (старые знания, история, похожие задачи). Не тащить всю историю в prompt; полный store остаётся. |
| §9.4 Freshness | **direction.** Pack хранит task/goal/knowledge revisions + unread IDs + generated_at; перед claim/действием проверять; critical change (deliverable/constraints/owner comment/capability/knowledge source) → rebuild/re-evaluate; на первом этапе консервативно любое critical изменение. |
| §9.5 comment acknowledgement | **direction.** Переиспользовать T-355 receipts и acknowledged_comment_ids; не вводить вторую систему unread. Receipt только после подтверждения обработки, не просто при чтении файла. Если комментарий меняет brief/plan — сначала revision, потом работа; если нет — краткое обоснование. |
| §10 priority ≠ eligibility | **direction.** Priority не отменяет блокировки/полномочия; eligibility — детерминированный код с `allowed`,`reason_codes`; переиспользовать D-136/T-347/D-140/T-351/T-352/T-353; не новый parallel eligibility engine. Проверки 1–10 приняты. |
| §10.3 прогресс/acceptance | **direction.** reported_progress / submitted_result / verified_progress / accepted_result различать; проценты без evidence не считать прогрессом; никакого нового `done` shortcut. |
| §11 Continuity/Recovery | **direction + T-367.** `continuation_state` — вычисляемая проекция из task state/history/submissions/verification/evidence/dependencies/lease, а не произвольное резюме. Поля: revisions, verified/reported progress refs, remaining_work, open_questions, blocking_conditions, next_safe_action, context_fingerprint. Агентское summary — только дополнительный источник. |
| §11.2 существующие механизмы | **confirmed.** T-346 board lock/digest; T-352 probe/repair; T-353 lease probe/explicit reap; T-347 acceptance; T-355 history. Отдельно: lease audit gap (board saved, audit not appended) не ремонтируется — до auto-reap нужен probe/reconciliation; **auto-reap не включаем**. |
| §11.3 concurrency T-355 | **candidate, воспроизвести → T-364.** Проверил исходник `core/task_history.py:257–275`: save делает validate→_assert_append_only→temp+fsync→os.replace, но без interprocess lock/optimistic digest. Значит lost update при двух writer правдоподобен; **ещё не воспроизведён** — не называть доказанным дефектом до теста. Нужны два конкурирующих writer, оба добавляют уникальную запись/receipt; результат — обе сохранены или явный conflict+retry; не silent last-writer-wins. Аналогично проверить gtd writer и knowledge writer до многопроцессных writer. |
| §12 Knowledge R1 | **direction + T-356.** Рабочие документы: stable knowledge_id, title/summary/body, tags/topic_tags/aliases, source_refs, author/timestamps/revision, explicit links/backlinks, goal_refs/task_refs, epistemic status для ключевых утверждений. Не только карточки; граф — проекция; список/дерево и граф из одних данных. |
| §12.2 T-360/T-356 dependency | **confirmed dependency ambiguity.** T-360 depends on knowledge IDs/schema. Решение: T-356 сначала делает минимальный **schema/read contract** (knowledge.json IDs/revision/search), затем T-360 — двусторонние refs/backlinks/deterministic suggestions/context; потом T-356 — UI (список/дерево/граф). T-360 уже claimed — не перезапускать/не прерывать молча; herness-dev предупреждён не создавать параллельную schema; Phase 0 T-362 подтвердит порядок. |
| §12.2 suggestions | **direction.** Только explicit refs + deterministic tags/aliases/normalized terms; без vector search в R1; suggestion ≠ confirmed relation; хранить `match_reason`; в Task inspector — «Справочники по теме» с title/ID/summary/source; в ContextPack — explicit refs first, suggestions optional hints. |
| §12.3 provenance | **direction.** Source: message/report/URL/file/revision или owner/agent-generated; без проверенного источника — hypothesis/opinion, не verified fact. Тяжёлый научный claim-evidence graph — future line, не R1. |
| §13 Agent Impact Gate | **direction + T-359.** `agent_impact` yes/no/unknown/legacy, `agent_note`, `agent_evidence`; unknown → fail-closed; yes → schema/contract + positive/negative tests + deterministic error + compatibility; no → объяснение; suspect warning; не дублировать ui_impact; можно оба yes. |
| §14 фазы 0–8 | **приняты по отдельности.** Phase 0 → T-362; Phase 1 → T-363; Phase 2 → T-364; Phase 3 → T-365; Phase 4 → T-366; Phase 5 → T-356 (обновлена); Phase 6 → T-360 (обновлена); Phase 7 → T-359 (обновлена); Phase 8 → T-367. Ни одна фаза не выдаётся за выполненную. |
| §15 порядок и T-361 | **принято:** T-361 продолжает свою активную работу, не перепланировать молча; её результат/контекст-контракт учитывается после review. T-352/T-353/T-347/T-355 переиспользуются, не заменяются. Автопул D-140 остаётся design-only до owner-approved rollout. |
| §16 test plan | **direction, обязательно в acceptance:** Capture matrix (10 сценариев), Scheduler matrix (8), Context/handoff (9), Storage reliability (4) — всё перечисленное сохранить в тестировании; не только happy path. |
| §17 metrics | **direction.** Capture loss=0, duplicate=0, capture-before-LLM 100%, context completeness, stale execution=0, recovery, unauthorized=0, unnecessary model calls min, owner interruption 0, knowledge retrieval separated, maintenance overhead, useful progress per compute. Точные пороги — после baseline; не выдумывать p95. |
| §18 антипаттерны | **все 14 приняты как ограничения.** Не одна БД/event sourcing/отдельный LLM classifier/таймер как owner presence/priority≠permission/submitted≠accepted/ложные связи/граф-центр/полная история в prompt/дубли task IDs/auto-reap/автозапуск workers/макет как live evidence/self-reported progress/поля без функции. |
| §19 открытые решения | **Приняты к решению:** (1) min-1-link vs `unplaced` — **owner_decision**, ждём явного слова владельца, пока действует D-143; (2) quiet window — lead default: host signal + configurable debounce, unknown → interactive hold; (3) canonical task identity — направление T-362: board T-* canonical, tq-* projection + explicit map without auto-merge; (4) capture scope — все owner-origin chat messages с source, system/tool — отдельный класс; (5) epistemic fields — включать минимальный `epistemic_status` в Knowledge R1 для сформулированных утверждений, без confidence score; (6) worker activation — design-only, owner approval. |
| §20 первый следующий шаг | **confirmed + T-362:** только Phase 0 coverage audit (ingress/call graph; claims; authors; concurrency; T-*/tq-*; сверка доски; recommendation exact files). No runtime changes. После — T-363 durable chat ingress; не начинать Scheduler/Knowledge graph вместо него. |
| §21 короткая формула | **direction.** Цепочка owner message→durable capture→interpretation→idempotent placement→state+relations→context by ID/revision→eligibility→bounded execution→submitted+independent verification→accepted+evidence→continuation. Итоговый критерий: модель может исчезнуть, намерение/обязательство/результат/ограничение — нет. |

## 3. Что нового создаём и какие существующие задачи меняем

**Новые задачи (в доску, после текущего снимка):**

- **T-362 / Phase 0 — Agent Environment coverage audit + canonical ID/dependency reconciliation.** P0, ui_impact=no. Без runtime changes. Требуется таблица coverage с file:function:test, call graph chat ingress→LLM→tools→GtdStore→task creation→history→dispatch→worker→accept, writers/ownership, T-* vs tq-*, проверка T-356/358/359/360/361, exact files для первого code slice. **Следующая задача после освобождения исполнителя.**
- **T-363 / Phase 1 — durable chat ingress capture before LLM.** P0; raw-only capture, stable message id/idempotency, conflict same ID/different text, invalid → pending, no lost raw, T-357 reuse; integration test through real ingress; no new inbox.
- **T-364 / Phase 2 — history/gtd concurrency integrity + cross-store placement saga.** P0/P1; reproduce T-355 lost update candidates; apply T-346 lock/digest only if reproduced; gtd/knowledge writer checks; idempotent placement_operation; lease audit gap visible. No DB.
- **T-365 / Phase 3 — runtime state + interactive/background scheduler R0.** P0 after capture; host-driven `owner_turn_pending`, `assistant_response_pending`, interactive hold, bounded slices, safe boundary, conservative unknown→interactive; no new worker/external send.
- **T-366 / Phase 4 — Unified Context API R0 / ContextPack + freshness + eligibility.** P0/P1 after scheduler; required/unread first, goal ancestry, constraints/deps, revisions/sources, bounded history, reuse T-355; no duplicate engagement.
- **T-367 / Phase 8 — Continuity Protocol / verified handoff.** P1/P2; computed continuation state, reported vs verified, next safe action, T-347/352/353/355 reuse, no auto-reap/spawn.

**Изменяем формулировки (не переписываяhistory):** T-356 (Knowledge R1 — schema first, epistemic_status, unplaced/pending decision, graph projection, working docs); T-360 (зависит от минимальной knowledge schema; explicit refs + deterministic suggestions, match_reason, context optional hints); T-359 (agent_impact fields/rules); T-358 (navigation as human projection; no ID overload to human; optional active running list D-143); T-361 (continue active; canonical IDs reviewed after T-362; no interference). T-357/T-355/T-354/T-350/T-352/T-353/T-346/T-347 remain implemented basis, not replaced.

## 4. Ограничения и явные запреты

- Никаких новых постоянных агентов/ячеек/полномочий, auto-reap, auto-send, автоматического запуска workers, сетевых/внешних действий, QF-hold T-317/T-318 не меняется.
- Не делать big-bang БД/event sourcing/vector DB/универсальный граф сейчас; только доказанные локальные протоколы.
- Не выдавать `PASS` среза за сквозной Agent Environment; живой CUA не подменять screenshots.
- Не менять прямое требование D-143 min-1-link без решения владельца; не выдумывать связи.
- Не перезаписывать текущие очереди/нумерацию задач; T-361 продолжает работу; T-360 не создаёт вторую Knowledge schema.

## 5. Следующее действие

1. Зафиксировать D-145…D-152 и этот триаж; сохранить аудит.
2. Выдать T-362 (Phase 0) первому освободившемуся исполнителю; не начинать Capture/Scheduler до его выводов. Параллельно herness-dev продолжает T-360 только в согласованной с T-356 schema границе; room-ui — T-361.
3. После T-362 — выбрать один минимальный срез (вероятно T-363 durable chat ingress) и дать точные files/functions/tests.
4. Решение по `unplaced` запросить у владельца отдельно; до ответа — hard min-1-link, не отбрасывая рекомендацию аудита.

**Ни один пункт исходного 1158-строчного брифа не отброшен.** Пункты, помеченные candidate/deferred/owner_decision, сохранены в этом файле и/или задачах T-356…T-367; они не заявляются реализованными.
