# AUDIT-VERIFY-F-AUD-345 — проверка находок F-AUD-3/4/5

**Дата:** 2026-12-21
**Источник:** `docs/AUDIT-TRIAGE-20261218.md` (F-AUD-3 candidate, F-AUD-4/F-AUD-5 confirmed)
**Метод:** чтение кода и конфигов на текущем HEAD; каждая находка проверена по первоисточнику.

## Вердикты

| Находка | Вердикт | Основание |
|---|---|---|
| F-AUD-3 NetRestrict/guestfwd/SLIRP | **REJECTED** — не баг, задокументированная граница | `docs/ARCHITECTURE.md:14`, `NOT-CLAIMED.md` NC-017/NC-018, `bin/warm_room.py:206` |
| F-AUD-4 UI freshness по mtime | **PARTIALLY CONFIRMED** — UI deploy check на mtime; E2E уже на sha256 | `bin/lead_cycle.py:86-111` vs `:179-253` |
| F-AUD-5 диспетчер игнорирует специальность | **REJECTED** — семейства уже реализованы в executor-контуре | `lab/tasks/executors.json`, `bin/subagent_executor.py:93-106,348-433` |

## F-AUD-3 — REJECTED

- `bin/warm_room.py:206` использует стандартный QEMU user-net (`hostfwd`), без `restrict=on` — новых сетевых полномочий относительно cold loop-bridge нет.
- `docs/ARCHITECTURE.md:14` и `NOT-CLAIMED.md` NC-017/NC-018 явно фиксируют: на Windows uid **не является** сетевой границей; `guestfwd`/`restrict=on` на Windows не поднимается (инцидент F-0084).
- Сетевые S4-гейты (transport/egress) закрыты до отдельного owner-approved transport — это граница, а не дыра.
- «Кандидатный фикс» из аудита (инверсия hostfwd→guest + restrict=on) — архитектурное предложение, требующее prereg; в коде его нет и не должно быть без одобрения.

## F-AUD-4 — PARTIALLY CONFIRMED

- UI deploy freshness в `bin/lead_cycle.py:86-111` действительно сравнивает mtime исходников и exe (допуск 2 с, комментарий ссылается на T-135 false-positive).
- E2E-проверка результатов (`lead_cycle.py:179-303`, T-422/F-35/F-36) уже использует content identity: sha256 + verdict + run_id + freshness; mtime — только вторичный критерий.
- Переход UI deploy check на sha потребует либо build-manifest, либо хеширования ~20–50 исходников на каждый прогон; это изменение гейта — только через prereg. Срочности нет: ложноположительный сценарий (touch без изменения) безопасен, ложный негатив закрыт допуском.

## F-AUD-5 — REJECTED

- `lab/tasks/executors.json`: три исполнителя с `families` (`code`, `ui`, `research`+`security`) и `strict_family: true`.
- `bin/subagent_executor.py:93-106` `_task_family()` выводит семейство из title/goal/acceptance + `kind == "research"`; `claim_next()` (`:348-433`) фильтрует по семействам, с fallback при выключенном strict.
- `core/task_dispatch.py` — legacy-диспетчер для двух фиксированных агентов (herness-dev/room-ui); round-robin там осознанный, это не контур исполнения задач.
- Аудит смотрел legacy-диспетчер и не увидел executor-контур. Особенность уже реализована.

## Следующие шаги

- F-AUD-3: ничего. Граница задокументирована; ужесточение — отдельный prereg + owner approval.
- F-AUD-4: опционально — prereg на sha-based UI freshness; не срочно.
- F-AUD-5: ничего. При желании можно пометить legacy `task_dispatch.py` как deprecated в доке.
