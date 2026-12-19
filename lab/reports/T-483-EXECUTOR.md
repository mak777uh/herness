# T-483 — ORCA adoption P2: `core/lease_consent.py` explicit per-agent/per-cell consent store (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure in-memory + append-only JSONL, **8/8 OK**; без сети; не подключён к runtime. Идея Orca capability+consent (T-469), clean-room.

## Сделано (`core/lease_consent.py`, schema `herness.lease-consent.v1`)
- **`ConsentRecord(agent, cell, capability, status pending|granted|revoked, granted_at, expires_at, granted_by, reason, generation, asked_at, revoked_at, revoked_by)`** + `as_dict()`, `is_active(now)`.
- **`ConsentStore(path=None, *, clock=time.time)`** — in-memory или append-only JSONL (`path`; файл только дописывается, никогда не перезаписывается; события `ask|grant|revoke` с schema; при старте `_replay` восстанавливает состояние, `corrupt-log` при битой строке/чужой schema). Thread-safe (RLock).
- **`ask(agent, cell, capability, reason="")`** → `{status: pending|already-granted, record}`; повторный ask при pending — тот же pending; при активном grant — already-granted; после expiry/revoke — новый pending (generation сохраняется).
- **`grant(agent, cell, capability, granted_by, *, ttl_s=3600, reason="")`** — только явный owner id string: отклоняются пустые/короче 2/`system/auto/none/null/anonymous/root/bot/agent/self`/не-строки → `ConsentError("owner-required")`; ttl>0 не-bool; активный grant → `already-granted`; повторный grant после expiry/revoke — разрешён, generation++ (granted_at/expires_at/granted_by/reason, asked_at сохраняется/создаётся).
- **`revoke(agent, cell, capability, by="owner")`** → generation++, status revoked, `revoked_at/by`; неизвестная запись → `not-found`.
- **`check(agent, cell, capability, *, lease=None, now=None, lease_check=None)`** → `{allowed, code, generation, expires_at}`: `no-consent` / `consent-pending` / `consent-revoked` / `consent-expired`; **валидный unexpired grant НЕ достаточен без валидного lease** — поддерживаются `lease_check` callable → `{"allowed", "code"}` (например, обёртка T-461 `LeaseTable.check`), `lease`-dict/объект с `.allowed/.code`; без leases → `lease-required` (fail-closed); исключение lease_check → `lease-error:<Type>` не выходит наружу; истёкший lease code пробрасывается (e.g. lease-expired).
- **`pending()`** — список всех pending-запросов; `record(...)`, `records()`; всё под lock.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t483_lease_consent.py` → `lab/tasks/T-483-evidence/unittest-t483.log` | 0 | **8/8 OK**: ask pending + grant requires explicit owner (9 bad owners refused owner-required; granted by owner:alice, generation 1, expiry 1100); check requires valid lease too (lease_check ok / no lease lease-required / denied lease-expired / dict / object / Bad lease-revoked / lease_check exception lease-error); expiry (ttl 10 → consent-expired, re-grant generation 2); revoke increments generation + consent-revoked + not-found + re-grant generation++; double-grant/already-granted + other agent no-consent; append-only JSONL (prior lines unchanged, ops ask/grant, replay restores record + expiry/asked_at/generation, continues after restart, revoke persists); corrupt log → corrupt-log; bad inputs/ttl 0/True; grant without ask auto-creates; record/records |
| 2 | sample → `sample-consent.json` | — | ask pending → check consent-pending; grant (owner:alice) → check ok; no lease → lease-required; revoke generation 2 → consent-revoked; JSONL lines 3 (ask/grant/revoke) |

sha256 — `lab/tasks/T-483-evidence/summary.json`.

## Честный ход
- Тесты прошли с первого прогона (8/8); перед прогоном аккуратно разобрана replay-логика grant (двойное присваивание полей в коде безвредно — финальные значения корректны; отмечено, что grant восстанавливает asked_at/generation/expires_at).

## Границы
- Pure helper, **не подключён** к runtime/T-461 `LeaseTable` напрямую (принимает `lease_check`-адаптер — вызывающий передаёт `lease_table.check(lease_id,...)` обёртку) и к ToolRouter; `granted_by` — строковый идентификатор владельца (декларация, не крипто-аутентификация); JSONL-файл не защищён от внешнего редактирования (нет HMAC/подписи), `_replay` ловит только структурную порчу; `grant без ask` разрешён (explicit owner) и создаёт запись; `generation` — счётчик версий на пару (agent,cell,capability); сеть/секреты не использовались.
