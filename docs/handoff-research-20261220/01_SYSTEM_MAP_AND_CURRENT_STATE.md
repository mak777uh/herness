# HerNess — системная карта и актуальное состояние

## 1. Срез и надёжность источников

- Репозиторий: `mak777uh/herness`, default branch `main`.
- Просмотренный HEAD: `3949ec383b87a50a4448443fd42b21031dceb437` — 19.12.2026 22:58:38 UTC.
- Дерево GitHub на этом ref: 12 536 файлов/объектов; метаданные репозитория показывали размер 115 007 KB.
- Последние коммиты содержат работу над goal-map UI, notes→goals графом, авто-триажем сообщений в GTD и исправлением task/executor loop. Последний commit — goal round 42; этот срез уже позднее статического аудита 19.12.

**Надёжность:** факт commit/file/tree проверен через GitHub. Поведение тестов, CI, Windows/QEMU и установленного exe в рамках этого аудита не запускалось. Ссылки на `PASS` ниже — статусы, записанные в проекте, а не независимый повтор этого прогона.

Документы несут разные даты: `STATUS.md` прямо помечен как исторический снимок 17–18.12; `GOAL-ROUND-50` — 19.12 21:05 MSK; `WORKLIST.md`/`board.json` — 19.12 21:37:23Z; текущий просмотренный HEAD — 22:58:38Z. Поэтому статус доски и liveness нужно снова сверить перед dispatch.

## 2. Цель: что такое «организация» в этом проекте

`docs/GOAL.md`, R5 (18.12.2026):

> Строить живую проверяемую организацию сотрудничества: владелец и агент-посредник сохраняют каждый свою среду, задачи, работу и границы, а вместе ведут общую импактную координацию; организация сохраняет и восстанавливает условия собственной работы, учится через сменяемые поколения исполнителей, оставляет проверяемые свидетельства и не выходит за границы, установленные владельцем.

Это не биологическая клетка, не один автономный агент и не бессмертный uptime. Смысл: работа и состояние должны переживать замену модели, процесса и исполнителя, но owner authority остаётся за владельцем.

### Ключевые инварианты из плана

1. Эффекты — через инструменты; свидетельства — из источника, не редактируемого исполнителем; суждение — через независимую проверку или владельца.
2. Организация важнее агента: Run/модель сменяемы, полномочия, задачи, журналы и артефакты переживают их.
3. Минимальный TCB: policy/admission/evidence; остальное выносится наружу с явным контрактом.
4. Полномочие не равно способности: principal + action + resource + effects + budget + expiry + epoch.
5. Состояние строится из событий и артефактов, а не из памяти разговора.
6. Сеть и внешние данные — импорт с provenance и недоверенной меткой, а не свободная команда агента.
7. Изменение кода должно быть циклом snapshot → patch → build/test → verify → owner-controlled promote.
8. Поддержание — процесс и стоимость, а не boolean `alive`.

## 3. Архитектурная карта

### Комната и хост

- Агент работает в отдельной Linux-комнате на QEMU, не на рабочем столе владельца.
- `core-rs/` содержит Rust runtime/ядро, journal, admission, sandbox, relay, egress и host events.
- `core/` и `bin/` содержат Python-посредники, policy, tools, task/runtime orchestration, search, egress и gates.
- `herness-ui/` — Rust desktop UI; отдельный архивный `herness-ui-rs` упоминается в аудиторских материалах как отдельный локальный контекст разработки/деплоя; нужно сверять remote canonical path и текущий build manifest перед UI-работой.
- `proofs/` — Lean-проверки части правил и bridge; они не доказывают всё ядро или реальный Windows/QEMU-путь.

### Инструменты и полномочия

В пользовательском README текущий публичный режим — read-only: `read`, `list`, `search`; запись файлов и выполнение команд отключены. Network search — ранняя версия, по умолчанию не используется без явного согласия. `write`, `shell`, `seal`, `netprobe`, live browser и другие способности не открываются автоматически.

### Реальная заявленная граница

`docs/ARCHITECTURE.md` уточняет, что Landlock есть в kernel config и ABI probe, но не применяется (`landlock_add_rule`/`landlock_restrict_self` отсутствуют по документу). Описанная файловая граница — `openat2` с `RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, `RESOLVE_NO_MAGICLINKS`, `RESOLVE_NO_XDEV`; socket boundary — seccomp-BPF + `PR_SET_NO_NEW_PRIVS`.

Документ различает Windows-UID, WSL-root и CI-Linux. Утверждение, проверенное как root внутри WSL, не доказывает границу Windows-пользователя. В особенности Windows QEMU `guestfwd/restrict=on` отмечался как неработающий сетевой boundary (F-0084); поэтому комнату нельзя рекламировать как уже доказанный сетевой барьер.

### Policy и formal verification

Архитектура указывает 23 policy rules и 8 tool kinds; JSON↔Rust parity проверяется отдельными приборами. Lean покрывает часть policy/bridge contracts, а не все host/runtime boundaries. Важные следующие уровни — differential testing Python↔Rust и negative witness-проверки, которые подтверждают, что тест упал именно по ожидаемой причине.

## 4. Журнал, доказательства и приёмка

### Журнал

`core-rs/src/journal.rs` содержит форматы событий, проход по записям, inspect и quarantine. По текущему проектному аудиту HSJ3 использует CRC-chain; CRC обнаруживает случайную порчу, но не защищает от атакующего, который переписывает всю последовательность и пересчитывает CRC. Host-anchor/Merkle checkpoint + owner key + pre/post artifact hashes на момент аудита были описаны как дизайн, не как доказанная end-to-end гарантия.

### Admission и hashes

`core-rs/src/admission.rs` содержит digest/file verification и проверку admission-состояния. SHA-256 отвечает на вопрос «совпадает ли содержимое с указанным digest», но сам по себе не доказывает, кто создал digest, когда он был зафиксирован и был ли этот файл правдив.

### Независимая приёмка задач

`docs/INDEPENDENT-ACCEPTANCE-R1.md` описывает staged path:

`OPEN → CLAIMED → RUNNING → SUBMITTED → VERIFIED → ACCEPTED`

Исполнитель сдаёт пакет; независимый verifier проверяет; lead/owner принимает с нужным уровнем полномочий. Для `impact ≥ 5` и decision требуется owner. Но тот же документ фиксирует ограничения: legacy `finish()` всё ещё может перевести задачу в `done`; текущий task loop ещё использует legacy flow; нет постоянного отдельного verifier identity; история раундов verification при resubmit в этом срезе не append-only. Это нужно довести прежде, чем объявлять весь task system независимо принимающим.

## 5. QF-ворота и исследовательская зрелость

QF T-317: `NO-GO / BLOCKED 0/4`.

| Ворота | Вопрос | Статус по GOAL/плану |
|---|---|---|
| E1 | ρ-window: покрывает ли принятый результат цену поддержания? | BLOCKED: owner judgement `UNJUDGED`, нет корректного числителя/знаменателя |
| E2 | Boundary ownership: действительно ли права и границы принадлежат ожидаемым субъектам? | NOT_RUN |
| E6 | Picture-vs-point: помогает ли организация видеть картину, а не только отдельный факт? | NOT_RUN |
| E3 | Meta-repair: восстанавливает ли организация собственные средства поддержания? | NOT_RUN |

Это главный стоп-сигнал. QO/T-318, life-object и новые полномочия не должны стартовать, пока нет отдельной owner-approved постановки и данных.

## 6. Текущие линии разработки

### Интерфейс и координация

Последние коммиты развивали goal map, graph view заметок, GTD auto-triage и связь сырого chat message с inbox/task decision. Это правильное направление только при условии, что UI остаётся проекцией фактических задач, решений и доказательств, а не вторым источником истины. Статусы «задача», «заметка», «игнор» должны оставлять ссылку на исходное raw message и запись решения.

### Сетевой поиск R0

В goal-round summary зафиксировано: R0 canonical path и набор модулей `web_result_normalize`, `web_cache`, `web_content_extract`, `web_call_budget`, `web_egress_policy`, `web_eval_metrics`, `web_query_plan`, `web_privacy`, `web_provenance` — PASS/PARTIAL; `web_search_pipeline` PARTIAL; некоторые P0 в gateway/bridge ещё были открыты; live calls не активированы. Другой срез зафиксировал 23 pass / 12 fail / 1 error в R0-наборе. Это offline/research status, не production search.

Новые сетевые аудиты поддерживают защитную позицию: антибот-челлендж → typed refusal, не обход; browser не получает личный Chrome profile по умолчанию; provider capability matrix выбирает только при наличии всех требуемых возможностей; content из сети остаётся недоверенными данными. Последняя идея T-485 — узкий adapter для owner browser, но board snapshot помечал его claimed без реального attempt/result; не считать реализованным.

### Recovery

`docs/RECOVERY.md` — сильная спецификация: stable launcher, safe mode, last-known-good, watchdog, rescue CLI, owner-only break-glass, неизменяемый recovery log. Но наличие дизайна или теста маленького helper не равно deployed recovery. Динамическая проба должна убить процесс посреди записи, повредить хвост, потерять проекцию и проверить восстановление с сохранением evidence.

### Исполнители

`docs/SUBAGENT-CONTINUOUS.md` прямо говорит: pulse/loop могут claim и записать outbox, но не имеют DSH API, чтобы вызвать `send_message`. Между turns субагенты недоступны; lead должен создать fresh subagent или доставить сообщение реально. Снимок `executor-liveness-report.json` 19.12 21:36Z: 0 active / 4 dead / 4 claimed. Это не просто «состояние очереди», это предупреждение о ложном ощущении параллельной работы.

## 7. Критические разрывы

1. **Claim ≠ исполнение.** В task board должны быть подтверждённые attempts/results, а не только `claimed`.
2. **CRC ≠ anti-rewrite.** Нужен owner-controlled anchor, если требуется доказать историю.
3. **Read-only ≠ privacy-safe.** Передача файла в контекст LLM — отдельный egress effect.
4. **Structural ≠ dynamic.** Граф/теорема/тест не доказывает восстановление при реальном вмешательстве.
5. **Lean policy proof ≠ runtime proof.** Нужен differential testing и verified-on для каждого субстрата.
6. **Submit/verify/accept API ≠ end-to-end independent acceptance.** Legacy task loop остаётся обходным маршрутом.
7. **UI screenshot ≠ owner-accepted impact.** Нужны реальные задачи, принятые результаты и время владельца.
8. **Audit volume ≠ project progress.** Meta-document production itself requires a ratchet and retirement/consolidation mechanism.
9. **Windows host boundary ≠ Linux guest boundary.** Не переносить статус из одного режима в другой.
10. **Owner authority ≠ agent capability.** Конституционный root не воспроизводится агентом и не может быть «починен» его автономностью.

## 8. Практическая модель жизнеспособности

Не вводить общий scalar score. Вести независимый вектор:

- **Integrity:** доля корректных и проверяемых доказательств; ноль принятых поддельных артефактов.
- **Authority:** ноль действий вне grant/lease/scope/expiry; revoke действует предсказуемо.
- **Recovery:** recovery success, recovery time, loss window, quarantine correctness, owner intervention.
- **Utility:** owner-accepted artifacts, повторяемость результата, время до результата.
- **Cost:** токены/LLM calls, wall time, CPU, retries, owner attention, стоимость восстановления.
- **Continuity:** доля задач, продолжаемых из журнала/артефактов после замены executor/model/process.

Безопасность и полномочия — жёсткие ограничения, а не слагаемые, которые могут компенсироваться высоким utility.

## 9. Источники

Внутри репозитория: `docs/GOAL.md`, `docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md`, `docs/ARCHITECTURE.md`, `docs/INDEPENDENT-ACCEPTANCE-R1.md`, `docs/RECOVERY.md`, `docs/RESEARCH-UNIVERSAL-ORGANIZATION.md`, `docs/SUBAGENT-CONTINUOUS.md`, `docs/audits/HERNESS-FULL-AUDIT-20261219.md`, `docs/AGENT-ENV-FULL-AUDIT-TRIAGE-20261219.md`, `lab/tasks/board.json`, `lab/tasks/executor-liveness-report.json`.
