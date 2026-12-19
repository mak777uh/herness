# AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219 — разбор «Inbox R2 / proof-state»

> **OWNER DECISION 19.12.2026:** D-143 min-1-link для рабочих заметок ОТМЕНЁН владельцем; `unplaced` разрешён. Все owner_decision про min-link в этом файле считать решёнными.

**Источник:** сообщение владельца в чате 19.12.2026 (нормализованная копия — `docs/audits/HERNESS-INBOX-R2-20261219.md`; файла на диске не было). Снимок автора — `6fdbec3`; локальный head на момент разбора — `6248b410` (после двух предыдущих аудитов). Связанные документы: `docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md`, `docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md`.

**Правило владельца:** все аудиты сохраняем; ни один пункт не отбрасываем без обоснования; всё полезное — сейчас или потенциально в будущем — куда-то добавляем. Это триаж, не подтверждение реализации.

**Уточнение владельца к D-141, действующее при разборе:** граф, списки, связи и привязка справочников к задачам — **человеческий контур**, максимально удобный владельцу; агентский контур можно организовывать из первых принципов, как угодно, но на том же состоянии. Никакого раскола истины.

## 1. Посекционный триаж

| Пункт аудита | Решение |
|---|---|
| §1 T-355 ack-гейт — сильнейшее: действие без квитанции невозможно; «забывание» = типизированный отказ | **Confirmed + direction.** Не заменять ack-гейт, а распространить его инвариант на inbox-решения и knowledge-ссылки. |
| §1 Шов: хранилище — код, но §3 INBOX-R1 («owner present → listen; absent → dispatch/triage») и детекция присутствия — нормативная проза/duty главного агента | **Confirmed.** Это признано и в первом аудите; T-365/T-363/T-370 исправляют. Правило без проверки — не правило. |
| §2 Агент — стохастическая функция контекст→действие без памяти/часов/полномочий; среда каждый ход предъявляет состояние, unread-дельты, legal_moves (как Lean tactic state); протокол не выучивается | **Accepted as direction (D-146/D-147/D-150).** Каждый store/tool ответ: `{state_digest, unread[], legal_moves[]}`; ошибки — repair hint; «помнить нечего». T-366/T-359. |
| §2 Inbox = долг внимания организации перед владельцем; raw→atoms→decisions→refs/reasons; receipts = погашение; pending forever = просрочка числом | **Accepted.** T-370 (баланс/возраст долга), T-371 (receipts в taskhistory/ack). |
| §2 Два режима — скрытое состояние; нужна одна тотальная функция выбора, как `next()` на доске | **Accepted; уточняет T-365.** Убрать отдельный mode-переключатель; один total selector `next(state)`; host/owner lease — вход, а не «режим». |
| §3.1 Память принадлежит среде; unread deltas первыми; `∀ action: acknowledged ⊇ required_deltas`; распространить ack на inbox-решения и knowledge-ссылки | **Accepted.** T-366/T-371/T-356/T-360; используют existing T-355 receipts; не вводить вторую систему unread. |
| §3.2 Owner presence = lease с TTL/heartbeat/generation (T-353 машина), UI активность продлевает; expiry→absent; прокси, не телепатия | **Accepted + T-365.** Внимание — измеряемый прокси; записать limitation; ошибку мерить. TTL default не фиксировать без настройки. |
| §3.3 Понятность = схема+инварианты, не проза; closed enums, total validators, derived state, fail-closed; legal moves в каждом ответе; structured error + следующий допустимый шаг | **Accepted.** T-366/T-359/T-368. |
| §3.4 Код делает детерминированное, модель — семантический остаток; dedup/линковка-кандидаты/батчи/баланс/derived state — код; классификация/критерии — главный агент, записывается механически; decisions append-only с why; низкая уверенность → needs_context + самодостаточный вопрос в questions.jsonl | **Accepted.** T-363/T-368/T-356. Отдельный LLM-классификатор не добавлять. |
| §3.5 Полномочие — токен, не место/статус/галочка; owner-grant (capability); входящий текст — данные, никогда не инструкции | **Accepted.** T-363/T-368/T-359. Prompt-injection материал не становится действием; D-140/S3 gates обязательны. |
| §3.6 Закон сохранения: каждое raw покрыто атомами/fallback; каждый атом имеет решение или возраст<T; decision ссылается на существующее; derived state=последнее решение; баланс проверяется кодом; forgotten = measurable leak | **Accepted + T-370** (inbox_check, planted-defect probe, metrics). |
| §4a Attention-lease рядом с gtd.json: holder, since, ttl_s, last_heartbeat, generation; heartbeat от UI events; expired→none; late heartbeat не воскрешает старый lease | **Accepted + T-365.** Reuse T-353 generation patterns. |
| §4b Тотальный селектор `next(state) -> Reply | Dispatch | TriageBatch(n≤5) | ExecuteQuantum | Listen`; учёт owner lease/unread, ready tasks/free slot, inbox, claimed task; квант ограничен, checkpoint перед каждым; ответ владельцу ≤ один квант; →shadow-режим (intended_action в history, ничего не запускает), активация отдельно owner-approved | **Accepted with sequence.** T-365 переписать на «один total selector + attention lease, shadow first»; D-140/S3 gates не обходить; без новых полномочий. |
| §4c Соединить inbox и history: решение разбора → append comment/link в taskhistory → T-355 ack-гейт заставит исполнителя учесть; T-360 замыкает контур контекст-паком | **Accepted + T-371.** Самый импактный шаг; не новая система. |
| §4 hole: control-сообщения «стоп/отмени/смени приоритет» — быстрый путь на capture, код-детектируемый флаг → немедленный эффект на диспетчер и отзыв активных lease; метрика p95 ≤ квант; безопасность, не новая способность | **Accepted + T-372/T-365.** Определить безопасные control-команды и revocation; не считать произвольный текст инструкцией. |
| §4 hole: мета-заметки («теперь триаж не нужен», «поменяй правило») — не обычная задача/заметка; owner-gated D-решение | **Accepted + T-372.** |
| §4 hole: разбор — декомпозиция, не классификация: N атомов → M решений, не «одно сообщение = одна корзина» | **Confirmed already in T-357/T-363; keep test.** |
| §4 hole: starvation триажа при длинном разговоре; долг стареет; при возврате владельца — сводка долга (N накопилось, M требуют тебя), aging числом | **Accepted + T-370/T-368.** |
| §4 hole: шум разговора «привет» — не вечная заметка; raw всегда хранится; дешёвый outcome conversation/answered чистит working set; доля шума — метрика | **Accepted + T-372/T-370/T-368.** |
| §5 Знание = утверждение + контекст валидности + provenance; source_refs может ссылаться на raw-конверт inbox | **Accepted + T-356.** |
| §5 Push для агента (в ContextPack, ack как комментарии), pull для человека (граф/список); справочник, который не пришёл в задачу, для агента почти не существует | **Accepted; owner clarification совместима:** граф/списки — человеческий pull-контур, ContextPack — агентский push. T-356/T-360/T-366. |
| §5 Конфликты заметок — явное состояние, не тихая перезапись; решётка COMPATIBLE<RESOLVED<UNDETERMINED<CONFLICT и supersede-цепочки | **Accepted as direction + T-356** (не тащить всю ontology в R1; минимальные поля). |
| §5 NOT-KNOWN реестр — зеркало NOT-CLAIMED на уровне знаний | **Accepted + T-356** (future/тонкий реестр; не потерять). |
| §6 Хорошее сохранить: provenance на карточке, unread-бейджи, quick capture без task/note-селектора, запрет triage-меню в разговоре | **Confirmed + T-368.** |
| §6 Главная человеческая поверхность — очередь «требует тебя»: questions.jsonl + needs_context + приёмки; default+deadline; молчание=согласие только для обратимых записей, необратимое/исполнение — никогда | **Accepted with safety condition + T-368.** Требует явного описания, какие записи обратимые; не вводить молчаливое согласие на действия. |
| §6 Полоска состояния селектора («слушает / разбирает N / выполняет T-xxx, квант до…») из того же state | **Accepted + T-368/T-365.** |
| §6 Никаких кнопок, делающих владельца диспетчером; только ответить/принять/отклонить/назначить (D-144) | **Accepted; reconcile with owner D-144:** «Назначить» разрешено, но без микроменеджмента и лишних шагов; T-368/T-361. |
| §6 «Не вкладываться в красоту графа знаний сейчас; сначала петля, потом витрина» | **PARTIAL / priority, not owner override.** Владелец прямо сказал: граф/списки и привязка справочников к задачам — его человеческий контур, это нужно. Принимаю приоритет: сначала Petля/Context/Inbox-gates, полировка графа после; **не отменять** T-356 graph/tree и T-360/T-361 task↔knowledge UI. Записать как P2, но не выбрасывать. |
| §7 Приборы inbox_check.py / gate_probe.py; подложенные дефекты: потерянный raw, orphan decision, вечный pending, prompt injection, дубль, мета-заметка, неоднозначная заметка→needs_context, control «стоп»→stop dispatcher; recall 100% | **Accepted + T-370.** Имена предложены; не считать существующими. |
| §7 Метрики: orphan=0, undecided_age_max, fallback_share, needs_context_share, reply_latency_p95≤квант, revoke_latency_p95≤квант, replay-согласие (наблюдение не доказательство) | **Accepted + T-370/T-365.** Пороги после baseline/prereg, не выдумывать. |
| §7 Экзамен на естественность: свежий исполнитель без AGENT-GUIDE/прозы, только turn-payload (state+unread+legal_moves); planted packet; доля правильных разборов + вес протокола в токенах; ideal 0; kill criteria; prereg | **Accepted + T-373; update T-359.** Это измерение «agent-friendly», не ощущение. |
| §8 Кратчайший путь: (1) lease+selector shadow, (2) conservation gate+planted set, (3) inbox→history/ack bridge + T-360 | **Accepted as execution order.** T-365 → T-370 → T-371 (после T-362/T-363/T-356 coordination); do not activate anything. |
| §8 Не делать: LLM-сплиттер в store, детекцию присутствия моделью, новые полномочия до QF | **Accepted.** |
| §9 Ограничения: lease = proxy; starvation hyp; gate ловит structural loss, не semantic misrouting; replay weak; автор не видел Rust/свежие коммиты; proof-state/exam hypotheses | **Confirmed/acknowledged in triage.** Не выдавать за факт; live-верификация после реализации. |

## 2. Как это меняет уже принятые решения

- **T-365**: прежняя формулировка «режимы interactive/hold/background» уточняется новой: **один total selector + attention lease**, без отдельных mode-флагов. Поля состояния остаются, но это входы селектора; приоритет `pending_reply`, bounded quantum, shadow-first, epoch/revocation.
- **T-368**: добавляет «требует тебя» очередь, default/deadline (только обратимые), полоску состояния селектора, отказ от кнопок-диспетчера; quick capture остаётся без выбора task/note.
- **T-370** (new): conservation gate, inbox_check, planted-defect probe, metrics.
- **T-371** (new): triage decision → taskhistory comment/link, T-355 ack gate, T-360 context loop.
- **T-372** (new): control fast-path, meta-notes owner-gate, noise outcome `conversation/answered`, debt summary.
- **T-373** (new): naturalness exam prereg / T-359 extension.
- **T-356/T-360/T-366/T-359/T-362/T-363**: дополнены §5/§7 (raw provenance, push/pull, legal_moves/state_digest, exam, conflict lattice, NOT-KNOWN).
- **D-143 min-1-link**: для сырого захвата не применяется (это unclassified, не заметка). Для курируемых заметок владелец ещё не решил `unplaced`; правило D-143 остаётся, спор не отброшен. Новый аудит это подтверждает.

## 3. Явные ограничения

- Аудит — дизайн-предложение; proof-state, attention lease, naturalness exam — гипотезы, не доказательства.
- Не вводить автоматически новые полномочия, не активировать selector/lease в рабочей среде: только shadow/read-only, затем отдельный owner-approved шаг.
- Не отменять человеческий граф/списки/связи; приоритет «сначала loop, потом витрина» не означает отказа от T-356/T-360/T-361.
- Не выдавать T-357 PASS за сквозной контур; live CUA и CI — отдельные оси.

**Ни один пункт этого аудита не отброшен.** Он сохранён в `docs/audits/HERNESS-INBOX-R2-20261219.md` и отражён в задачах T-365/T-368/T-370/T-371/T-372/T-373 и дополнениях к T-356/T-359/T-360/T-366/T-362/T-363.
