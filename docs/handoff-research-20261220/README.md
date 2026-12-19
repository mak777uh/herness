# HerNess — пакет исследовательской передачи главному агенту

**Срез репозитория:** `main`, commit `3949ec383b87a50a4448443fd42b21031dceb437` (19.12.2026 22:58:38 UTC).  
**Подготовлено:** 20.12.2026.  
**Назначение:** передать главному агенту карту текущего состояния, полезные переносы из Marfagenez и следующий доказательный исследовательский маршрут.

## Состав

1. [`00_AGENT_BRIEF.md`](00_AGENT_BRIEF.md) — краткое поручение главному агенту: что важно, чего не делать, первые действия.
2. [`01_SYSTEM_MAP_AND_CURRENT_STATE.md`](01_SYSTEM_MAP_AND_CURRENT_STATE.md) — карта herness: цель, архитектура, границы доказанности, текущие блокировки и разрывы.
3. [`02_TRANSFER_FROM_MARFAGENEZ.md`](02_TRANSFER_FROM_MARFAGENEZ.md) — перенос математической идеи организации и методов проверки из Marfagenez в Herness и обратный перенос инженерных механизмов.
4. [`03_HIGH_IMPACT_RESEARCH_PLAN.md`](03_HIGH_IMPACT_RESEARCH_PLAN.md) — порядок работ, дизайн динамического эксперимента на организационную жизнеспособность и критерии приёмки.

## Важное ограничение аудита

Это целевой анализ актуальных документов, архитектурных узлов, реестров, недавних коммитов и отдельных реализаций. Это **не** построчный аудит всех 12 536 объектов репозитория и **не** запуск CI, QEMU, Lean, E2E или Windows-проб. Любые статические выводы, для которых не выполнена команда на зафиксированном commit, помечаются как состояние по документам/коду, а не как независимо подтверждённое поведение.

## Главный вывод

Herness уже содержит сильную исследовательскую рамку: организация важнее отдельного агента; полномочия, действие, доказательство и приёмка разделены; негативные контроли и preregistration являются частью метода. Но текущая цель R5 — проверяемое сотрудничество владельца и агента — остаётся гипотезой. Предыдущие QF-ворота дали `NO-GO / BLOCKED 0/4`; новые полномочия и жизненный объект удерживаются. Ближайший импакт — не наращивание автономии, а укрепление корня свидетельств, enforcement передачи данных, реального восстановления и измерения принятой владельцем пользы.

## Основные источники внутри репозитория

- [GOAL.md](https://github.com/mak777uh/herness/blob/main/docs/GOAL.md)
- [AGENTS.md](https://github.com/mak777uh/herness/blob/main/AGENTS.md)
- [План v29](https://github.com/mak777uh/herness/blob/main/docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md)
- [RESEARCH-UNIVERSAL-ORGANIZATION](https://github.com/mak777uh/herness/blob/main/docs/RESEARCH-UNIVERSAL-ORGANIZATION.md)
- [Архитектура](https://github.com/mak777uh/herness/blob/main/docs/ARCHITECTURE.md)
- [Полный аудит 19.12](https://github.com/mak777uh/herness/blob/main/docs/audits/HERNESS-FULL-AUDIT-20261219.md)
- [Триаж полного аудита](https://github.com/mak777uh/herness/blob/main/docs/AGENT-ENV-FULL-AUDIT-TRIAGE-20261219.md)
- [Статус субагентов](https://github.com/mak777uh/herness/blob/main/docs/SUBAGENT-CONTINUOUS.md)
- [Текущий WORKLIST](https://github.com/mak777uh/herness/blob/main/lab/tasks/WORKLIST.md)

## Как использовать

Сначала прочитать `00_AGENT_BRIEF.md`, затем `01` и `02`; `03` использовать как план постановки отдельных preregistered задач. Не копировать предложения напрямую в доску, не создавать дубли существующих реестров и не открывать write/shell/network/browser без действующих owner-gates.
