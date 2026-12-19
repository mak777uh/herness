# Triage внешнего аудита будущих планов Herness (PR #6, 19.12.2026)

- Источник: PR #6 `external-audit-future-plans-20261219-6aaf38a` → docs/external-audits/AUDIT-FUTURE-PLANS-2026-12-19-HERNESS.md
- Оригинал сохранён байт-в-байт; SHA-256 `052179376e94f680a9012cb83884c465232b5a21a9248d74fb740ea5dfb6e448`, размер 946279 B, 10164 строки.
- Внешний triage (460 строк, 50KB) сохранён как docs/AGENT-ENV-HERNESS-FUTURE-PLANS-AUDIT-TRIAGE-20261219.md — это собственный разбор аудитора, мы его приложили и проверили SHA.
- Регистрация: `bin/audit_watch.py register` → **T-437** External audit intake (OPEN, impact5, costM, tie995); эта задача закрыта intake-триажем.

## Ключевые факты (из документов, READ ONLY intake)

- Zone A sanitized; full semantic rescan после research pin NOT_RUN; 4 delta документов fetched; 169 added text paths отсутствуют в старом marker scan — content UNKNOWN.
- Current+archive+proposed IDs 143+187+14=344; action cards 295 (все dispatchable_now=false по мнению аудитора); post-pin commits 40; changed tasks 39; new post-pin IDs T-432..T-436.
- Disposition counts (внешний triage): ALIAS_DO_NOT_DISPATCH 6, BLOCKED_OWNER_OR_DEPENDENCY 56, CLAIMED_ACTIVE 3, CLOSED_SCOPE 1, CLOSED_SCOPE_HISTORICAL 42, FOLLOW_UP_REQUIRED 40, FOLLOW_UP_REQUIRED_HISTORICAL 129, PARTIAL 31, PARTIAL_HISTORICAL 16, PROPOSED_NOT_ON_BOARD 14, STALE_QUESTION 3, VERDICT_SCOPE_CONTRADICTION_REVIEW 3.
- Находки, совпадающие с нашим собственным опытом: T-433 PASS при production reachability UNKNOWN/registry protection planned; T-434 PASS при implemented только slice 1/4 (остальные P1 invariants NOT implemented); T-436 PASS при remaining work; T-435 PARTIAL 1/3; T-419 known RED сохранён; T-424 disclosed v2 regression; dispatch projection stale (board open 0 vs dispatch open 44).
- Приоритетные предложения аудитора: clause ledger + verdict compiler N-014 (PROPOSED_NOT_ON_BOARD, сначала N-010 crosswalk/owner); canonical ID/crosswalk (коллизия T-432 между intake и document autodispatch); пересборка dispatch projection от stamped source revision.

## Disposition lead (по нашим правилам)

- Отчёт и 460-строчный аудит-триаж приняты в репозиторий дословно; ничего не отброшено.
- Никакие их вердикты не переписывают нашу доску; action cards dispatchable_now=false уважаем до снятия gates/fresh evidence.
- Наши существующие T-433/T-434/T-436 остаются done PASS в записанном узком scope (slice tests), НО их limitations прямо фиксируют остаток; конфликт «PASS vs full» = scope contradiction review. Решение lead: не менять исторические вердикты; завести/вести follow-up задачи на остатки (T-434 P1 invariants, T-436 остаток, T-435 остальные N-UI, T-433 registry protection/owner chmod) и уточнить scope в описании/README.
- Коллизия ID T-432 (внешний triage vs наш intake) НЕ переиспользует наши ID; canonical crosswalk N-010 и T-437 intake — отдельные записи; не dispatch алиасов.
- Dispatch projection устарела — согласуется с нашим наблюдением: board.json (open 0) vs старый dispatch.json; после новых задач требуется пересобрать артефакт (worklist уже переписан).
- P0/P1 actionable сейчас: T-433 production containment follow-up (реестр не chmod owner-only/не production reachability), T-434 остальные 7 P1 инвариантов, T-435 остальные N-UI, T-436 P2 остаток — предлагаю назначить executor-code/ui/research новыми задачами, но не в этом intake.

## Что НЕ сделано

- Полный semantic rescan документов (169 новых text paths) — NOT_RUN; это обязанность будущей работы, не заявляем PASS.
- CI/gates на чистом репо — failure; реальный merge PR #6 не выполнялся (отчёт принят через PR ref pr6, как PR #5).
- Live UI/CUA/сеть/provider calls — NOT_RUN.

Smoke: `python -c "from pathlib import Path; print(Path('docs/external-audits/AUDIT-FUTURE-PLANS-2026-12-19-HERNESS.md').stat().st_size)"` → 946279.
