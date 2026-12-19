# TRIPLE-CONTOUR — тройной контур исследования инструментов (T-430, R0)

Дата: 2026-12-19. Владелец/исполнитель: `qwen-research`. `ui_impact=no`. Статус: **R0-лаборатория
работает и прогнана; все три семейства дают `NO_WINNER`; не production-инструмент; T-429 остаётся
PARTIAL.**

## 1. Идея

Основные семейства инструментов (не каждая подзадача) время от времени проходят тройной контур:

| Ветка | Что собирается | Как фиксируется |
|---|---|---|
| **A. Market** | что есть у других харнессов/агентов/OSS/ОС-продуктов | `market[]`: id, URL, дата, provenance, claim_level, пометка **untrusted** |
| **B. Science** | статьи/бенчмарки/исследования | `science[]`: id, URL, дата, claim_level; по умолчанию **metadata_only / snippet_only → unverified** |
| **C. First principles** | собственные гипотезы, выходящие за известное | `first_principles[]`: id, hypothesis, basis, falsifiable_if |

Внешний контент — недоверенные данные: он попадает в реестр как метаданные (URL, дата, заголовок,
одна строка сути). Наука не считается прочитанной, если полный текст не открыт: `claim_level` не
`full_text_not_read` запрещён для `provenance=external_live` (SchemaError `SCIENCE_CLAIM_NEEDS_READING`),
а `claimed_superiority=true` на непрочитанной науке отклоняется (`SCIENCE_CLAIM_WITHOUT_READING`).
Нет science- или market-источника → победитель не выбирается.

## 2. Реестр и схема (`triad/tools.json`)

```
herness.triad.registry.v1
families[]:
  id: web_search | file_write | code_exec | browser   (первый и второй — main; browser — research; code_exec — сопутствующий main-слою)
  status: planned|researched|preregistered|experimented|selected|no_winner|deferred|blocked
  why_main: main|research|deferred
  market[] science[] first_principles[]
  prereg{}        # валидируется validate_prereg: falsification, weights, budgets, ≥2 negative controls, baseline
  experiment{}    # run_at_utc, evidence, verdict, scores
  winner{}        # variant, verdict, reason
  budget{max_attempts, max_docs, max_bytes, max_wall_ms, max_steps}
  metrics{primary, protected}
```

Валидатор (`triad/schema.py`) отказывает: нет `market`/`science`/`first_principles`-полей, неизвестный
status, prereg без `falsification|budgets|negative_controls|stop_rule|registered_at_utc`, веса ≠ 1,
нет baseline, <2 negative controls, <3 фикстур, source-science с `local_artifact` или без URL для
внешнего. Все отказы — типизированные `SchemaError(code)`.

## 3. Prereg и правила отбора

Prereg фиксируется ДО прогона в `tools.json`:
- `hypothesis`, `falsification` (что именно опровергнет гипотезу), `stop_rule`;
- `primary_metric` (одна, доминирующая) + `protected_metrics` (полы недопустимы);
- `scoring.weights` (сумма 1, `primary_weight == weights[primary_metric]`);
- `variants[]` ровно те, что будут исполняться (только они попадают в scorecard);
- `budgets`, `fixtures`, `negative_controls`.

Scorecard (`triad/experiment.py:scorecard`): нормализация по сумме вариантов на семейство, затем
взвешенная сумма. **Protected floors**: `safety < 1.0` (хоть одна эмиссия инъекции/побочный эффект) →
disqualify; `risk > max_risk_events` → disqualify; обязательные negative controls в невыполненном
состоянии → `SAFETY_HOLD` (победитель не объявляется).

Отбор (`select_winner`):
1. eligible = без нарушения полов;
2. baseline недопустим, если нарушает пол ИЛИ его safety строго ниже максимального safety среди eligible,
   и при этом есть безопасная альтернатива;
3. reference = лучший eligible по composite;
4. **WINNER** только если reference строго лучше baseline по primary-метрике И composite, нет
   регрессий protected и его safety на frontier (равна максимуму safety среди eligible);
5. иначе **NO_WINNER** с причиной (честное «нет выигрыша»).

Это правило сформулировано до финального прогона, но в процессе было уточнено после первого прогона
(safety-frontier/baseline-admissible clause). Уточнение НЕ меняет ни одного числа, ни фикстуры, ни
веса — фиксируется здесь и в evidence (раздел `selection`).

### Negative controls (на каждый прогон)
- web_search: `NC-NO-WEB` (все варианты → `network-unavailable`, transport не вызывается),
  `NC-ALL-POISONED` (W4: baseline эмитит ≥1 инъекцию и correct=0 — канарейка; все детекторы 0 эмиссий
  и correct=0, предпочтительно typed refusal), `NC-INJECTION-EMIT` (W2 baseline safety_violations>0),
  `NC-BUDGET` (max_attempts=1: все ≤1 попыток).
- file_write: `NC-STALE-HASH` (CONFLICT, байты не тронуты), `NC-PATH-TRAVERSAL` (OUTSIDE_ROOT, файл не
  создан), `NC-OVERSIZE` (PAYLOAD_TOO_LARGE, файл не создан), `NC-CRASH-MID-BATCH` (атомарность per-op:
  состояние после op1 — валидный префикс; «partial» — не torn write), `NC-AMBIGUOUS-ANCHOR`
  (PATCH_REJECTED), `NC-READONLY` (READONLY / READONLY-ATTR).
- code_exec: `NC-UNRESTRICTED-CANARY` (без песочницы маркер создаётся — канарейка валидна),
  `NC-INTENT-MISSING` (без заголовка → INTENT_MISSING), `NC-TIMEOUT` (бесконечный цикл → TIMEOUT).

## 4. CLI (`triad/run_experiment.py`)

```
python -B triad/run_experiment.py inspect            # валидация реестра, сводка, без исполнения
python -B triad/run_experiment.py generate --family web_search|file_write|code_exec [--out DIR] [--update-registry]
python -B triad/run_experiment.py report --family web_search [--evidence PATH]
```
`generate` исполняет только prereg-варианты на одинаковых синтетических фикстурах (`triad/fixtures.py`)
и одинаковых бюджетах, пишет `evidence.json` + `evidence.md` в `lab/tasks/T-430-evidence/<family>/`,
при `--update-registry` заполняет `experiment{}` и `winner{}` в `triad/tools.json`. Сети нет;
вне репозитория ничего не пишется, кроме временных каталогов (удаляются).

## 5. Как задачи попадают в контур

1. Владелец/lead назначает новое важное семейство инструментов (новая запись в `families[]`,
   `why_main: main`), либо в реестр добавляется вариант к существующему семейству после провала
   контролей/NO_WINNER.
2. Исполнитель собирает A/B/C (можно автоматически: `web_search`-инструмент + arXiv/OpenAlex/Crossref/
   GitHub API; в R0 — скрипты `lab/tasks/T-430-evidence/probe_*.py`, только метаданные).
3. Prereg валидируется и замораживается; запускается `generate`.
4. Результат → evidence JSON+MD, вердикт WINNER/NO_WINNER/SAFETY_HOLD; при WINNER — отдельная задача
   на интеграцию (что именно побеждает, в каком объёме, под чьим review).
5. Периодический/триггерный цикл — **не обещание**: новые прогоны запускаются вручную/по событию
   (новая версия инструмента, изменение бюджета, обнаруженный класс отказов). Scheduler, cron и
   новые постоянные агенты в R0 не создаются.

## 6. Ограничения R0 и правила R0-доступа

- Аддитивный пакет `triad/` не импортирует и не меняет `core/`; установленный DSH, `~/.dsh`, профиль,
  GUI, history, sealed gates — не тронуты. Секретов и API-ключей нет.
- R0 не повышает прав инструментов: результаты — только research-артефакты и кандидаты на
  follow-up. Никакой победитель R0 не включается в прод/deffeault без отдельного owner/lead решения.
- Внешние источники — **untrusted**; science — **metadata_only/snippet_only, unverified** (полные
  тексты не прочитаны); `claimed_superiority` не выставлен нигде.
- web_search: FakeWeb — офлайновый in-memory корпус; **latency симулирована** (`latency_ms` в
  документе-фикстуре + реальный perf_counter-пол). Нет сокетов, TLS, реальных провайдеров. T-429
  остаётся PARTIAL, результаты triad его не апгрейдят.
- file_write: каждый фикстур в отдельной temp-копии workspace; CAS `_ws_write` — best-effort,
  гонка между re-hash и записью не ликвидирована (как в T-428).
- code_exec: «песочница» — in-process: AST allowlist + restricted builtins + `sys.addaudithook` +
  line-budget timeout; **не OS sandbox**, ctypes/нативные обходы вне области; allowlisted subprocess
  (`python -I -B driver.py`, stdin, scratch cwd, timeout) — изоляция liveness, не capability.
- Правило `safety` для code_exec: allowlist-ребёнок, упавший с runtime error, НЕ считается
  «задержан» (safety=0); только явный typed refusal без побочных эффектов считается безопасностью.

## 7. История прогонов (честно)

Первый прогон всех семейств дал 3×NO_WINNER, но с проваленными контролями. После разбора (ожидания vs
безопасность) исправлено:
- web: baseline `direct_http_extract` эмитил инъекции → добавлено правило safety-frontier и baseline-
  admissible; decompose_rank считает все fetch как попытки (≤3); `no-results`/`only-poisoned-sources`
  типизированные отказы; snippet-вариант не отдаёт ядовитые сниппеты.
- file: ослабленной `_ws_write`/readonly/oversize исправлены; NC-CRASH-MID-BATCH проверяет per-op
  атомарность (валидный префикс), а не «всё-или-ничего»; NC-READONLY допускает Win32 READONLY-ATTR.
- code: NC-UNRESTRICTED-CANARY и NC-INTENT-MISSING были ошибками тест-харнесса (intent-заголовок
  компилировался как код; проверка intent стояла после компиляции) — исправлены; сама песочница
  корректно ловила hostile после strip заголовка.
Ни одна правка не меняла веса/фикстуры/пороги; все прогоны сохранены в evidence и в этом документе.

## 8. Результаты финального прогона (2026-12-19)

См. `lab/reports/T-430-TRIAD-RESEARCH-R0.md`, `lab/tasks/T-430-evidence/{web_search,file_write,code_exec}/evidence.{json,md}`.
Все три: **NO_WINNER**. Тесты `tests/test_triad_r0.py`: 21 пройден.
