# AUDIT-TRIAGE-20261218 — разбор присланных аудитов без отбрасывания

**Правило владельца:** все аудиты сохраняем; ни одну находку не отбрасываем без обоснования. Здесь три входа: (A) evidence/readiness review из `Downloads` (пин 4775fc68); (B) security/autonomy audit «из первых принципов» (F-AUD-1..6); (C) предложение «Дом агента» (propriocept, shadow rooms, UI-инварианты). Это **триаж**, не подтверждение выводов: статусы `confirmed` — проверил по коду/файлам; `candidate` — правдоподобно, нужна проверка/негативный контроль; `direction` — принимаем как принцип; `rejected` — не принимаем как безусловное, причина указана.

## A. Evidence / readiness / documentation review

- **A1 снимок 4775fc68 устарел по части handoff:** после него T-344 закрыт (живой CUA/ui_evidence, board), T-345 развёрнут (Очередь D-138), PR #4 смержен. **Confirmed нота:** замечания к снимку корректны; текущие факты — новее.
- **A2 README plan labels v5/v3:** были устаревшими; **fixed** — v29/18.12. README date now 18.12. **Confirmed**.
- **A3 README исторические pass@1 0.72 vs текущий UNJUDGED:** **confirmed**, разделение по датасетам/датам не сделано. Открыто; нужно вычистить/metrics scope.
- **A4 STATUS mixes timescales:** **confirmed** (исторический фокус + auto facts + старый HEAD); генератор `update_status.py` использует точный SHA, но per-section as-of неясен. Открыто.
- **A5 Board/result атомарность:** для T-344/T-345 теперь same commit board/result/live evidence (исправлено после снимка). Исторический случай snapshot остаётся фактом. 
- **A6 Public UI source not reproducible:** **confirmed** — herness-ui remote archived/403; публикуем patch/evidence, не полную историю. Открыто; нельзя выдавать за публично воспроизводимый исходник.
- **A7 QF NO-GO 0/4 и 56 blocked:** **confirmed**; UI work was owner-authorised and did not claim to pass QF. UI-исключение не снимает hold.
- **A8 Security residuals (Audit 2):** **confirmed by project docs**; fresh independent dynamic re-check needed; не закрывать по task verdict.
- **A9 E1/owner accepted outcomes unmeasured:** **confirmed**. This is the top-value question; measurement plan remains.

## B. Security/autonomy audit «из первых принципов» (F-AUD)

- **F-AUD-1 AF_PACKET/неполный seccomp allowlist — P1, `confirmed` по коду:** `core-rs/src/sandbox.rs::program()` — blocklist только AF_INET/6 DGRAM/RAW; возврат ALLOW для остальных семейств. AF_PACKET/AF_NETLINK/AF_ALG/AF_VSOCK/AF_KEY не перечислены. Предложенный allowlist (AF_UNIX любой тип; AF_INET/6 только STREAM; остальное EACCES) — **candidate patch**, применять только с новой пробой/негативами и после прогона в госте; не трогать строки probe C-0141/C-0142. **T-348**.
- **F-AUD-2 Landlock не применяется, только ABI-проба — P1, `confirmed` по grep:** в core-rs не найдено landlock_create_ruleset/add_rule/restrict_self; main.rs печатает ABI. Комментарий, подразумевающий Landlock, вводит в заблуждение. Нужно либо применить ruleset, либо честно зафиксировать границу (openat2+seccomp) в NOT-CLAIMED. **T-349 candidate**. **T-349 (19.12, room-ui):** повторно подтверждено; Landlock в core-rs не применяется — зафиксирована граница NOT-CLAIMED NC-030, комментарий core-rs/src/lib.rs и тест core-rs/tests/t349_landlock_boundary.rs; ruleset не реализовывался (нужны гостевые негативные контроли), lead review.
- **F-AUD-3 NetRestrict на Windows/guestfwd -> throw, warm_room SLIRP без restrict=on — `rejected` (21.12 verify):** не баг — задокументированная граница (ARCHITECTURE.md:14, NC-017/018, F-0084); новых полномочий нет. Детали: `docs/audit-triages/AUDIT-VERIFY-F-AUD-345-20261221.md`. Инверсия моста — архитектурное предложение, требует prereg + owner approval.
- **F-AUD-4 UI freshness по mtime — `partially confirmed` (21.12 verify):** UI deploy check в lead_cycle:86-111 на mtime (осознанный trade-off, T-135); E2E-оценка уже на sha256+verdict+run_id (T-422). Переход на sha — отдельный prereg, не срочно. Детали: тот же verify-документ.
- **F-AUD-5 диспетчер не учитывает специальность — `rejected` (21.12 verify):** аудит смотрел legacy `core/task_dispatch.py`; executor-контур уже маршрутизирует по семействам (`executors.json` families/strict_family, `subagent_executor.py:_task_family`/`claim_next`). Детали: тот же verify-документ.
- **F-AUD-6 docs drift — direction**: лечение — генерируемый CURRENT.json/handoff (см. C), не ручные append-only простыни.
- **Главный вывод «дрейф цели к прокси-метрике» — `direction`:** QF/E1 не измерен, 56 blocked; UI-work дал поверхность, но не impact. Нужен E1-пилот на реальном внимании владельца (12 вопросов, one-click вердикт). Аудит — specimen №1. **Не является измерением, пока владелец не дал вердикт.**
- **Повторяемый audit_matrix — `direction`:** гейт полноты классов (семейство×тип×syscall, путь×класс, инструмент×грант) как часть приборной панели; не заявлять реализованным.

## C. «Дом агента» (propriocept / shadow rooms / инварианты UI)

- **C1 propriocept()/get_state: машинное состояние (CURRENT.json) + генерируемый handoff — `direction`.** Совпадает с A6/F-AUD-6; полезно для агента и человека. Не дублировать ручные простыни. В очередь после security/lifecycle; нужна компактная схема (goal/QF/board/next/blockers/deploy/lastE2E) и источники.
- **C2 Shadow rooms/propose_mutation — `candidate research`, НЕ включать сейчас.** Идея изолированной песочницы идей полезная, но выдача агенту права отправлять патчи на хост — новые полномочия; QF NO-GO/owner-gated. Только отдельный owner-approved prereg; никаких T-400/T-401/T-402 без номера/решения владельца. (Предложенные номера T-400 конфликтуют с нашей нумерацией.)
- **C3 «UI — только проекция; пиксели не нужны, property-based достаточно» — `rejected as universal`.** Инварианты нужны, но владелец оценивает именно видимую оболочку; UI-тест как прокси-человек (D-136) обязателен. Property-based тесты — дополнение, не замена. «Если журнал append-only, интерфейс корректен по определению» — неверно: журнал не доказывает отображение/удобство.
- **C4 «Чат не нужен, только Mission Control» — `rejected`.** Владелец использует чат и просил комментарии/диалог; Mission Control — дополнение, не удаление существующего.
- **C5 Структурированные отказы (REFUSED/код/причина/подсказка) — `candidate quick win`**; проверить существующий refusal_codes и добавить без новых прав.
- **C6 Worktrees/OverlayFS/sandbox на Windows — `candidate`**, не обещать мгновенность без теста; текущие temp-locks — реальная боль, но приоритет после P1 безопасности.
- **C7 README policy pre-commit и get_metrics — `direction`**: часть уже есть; не заявлять как готовое.
- **C8 «У владельца не должно быть роли диспетчера» — `direction`:** согласуется с GTD; но value-adjudication остаётся владельцу. 

## Очередь и что уже сделано

- **T-346** (open/queued): lifecycle reliability — lock, atomic dispatch/outbox, lease/heartbeat, recovery. **T-347**: independent acceptance SUBMITTED→VERIFIED→ACCEPTED. **T-348**: F-AUD-1 safe verify+allowlist patch+negative guest test. 
- **T-345** (D-138 queue UI) done/live; **T-344** live; **PR #4** merged (99/99 contracts). 
- **Не делаем:** не применяем непроверенный seccomp-патч в рабочую среду; не активируем shadow rooms/propose_mutation; не ослабляем QF; не переписываем все хранилища; не считаем аудит за доказанный impact.
- **Следующее:** быстрый факт-чек F-AUD-1/2/3 с негативными прогонами и фиксацией в отдельном отчёте; затем — E1-пилот/владельческий вердикт по этому аудиту и generated CURRENT.json.
