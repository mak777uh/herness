# NEXUS-EVIDENCE-CLASSES-R0 — классы свидетельств, свежесть и необратимость (T-556)

**Статус: S0 research brief / docs-only.** Синтезирует локальные [AUDIT-01](AUDIT-01.md), [NEXUS-LANE-R0](NEXUS-LANE-R0.md) (T-554) и протокол [T-553](../../lab/reports/T-553-nexus-benchmark-design.md) с [NEXUS-01-BENCHMARK-DESIGN.md](NEXUS-01-BENCHMARK-DESIGN.md). Ничего не запускает, не меняет рантайм, не использует live-сеть/браузер/ФС вне репо; QF-hold не тронут. Все примеры — синтетический фикстур из `core/nexus_lane.py`, не результат реальной системы. Не является сертификацией или утверждением о реальном мире.

## Зачем это ядро (AUDIT-01 §0)

Настоящая новизна — эпистемический слой: типизация свидетельств (**наблюдено / выведено / доказано / предсказано**) и отказ считать гипотезу фактом. L1: полная причинная модель произвольной системы невычислима → нужна калиброванная граница применимости модели (ярусы доверия: доказанный контракт → выученный с оценкой → непрозрачный). L2: каждый контракт обязан нести дату последней верификации и механизм самопроверки (дрейф делает контракт старым). L3: **обратимость важнее стоимости**: обратимое — делай и проверяй; необратимое — симулируй, доказывай или спрашивай.

## 1. Четыре класса свидетельства

| Класс | Что означает | Кто источник (примеры в scaffold) | Доверие / ярус |
|---|---|---|---|
| **observed** (наблюдено) | прямое наблюдение состояния/эффекта в мире на момент события (UIA-снимок, вывод инструмента) | synthetic UIA source (`ev-observed-perm`) | базовый факт с TTL; устаревает |
| **inferred** (выведено) | вывод/гипотеза, что состояние таково, полученная из косвенных данных или модели | synthetic LLM (`ev-inferred-perm`) | **belief с TTL, provenance и классом**; не факт; не удовлетворяет пол «observed» |
| **proved** (доказано) | проверенное по контракту/формальному или исчерпывающему свидетельству утверждение | формальный вывод / исчерпывающая проверка контракта | сильнее observed: удовлетворяет пол `observed` (tier `proved`) |
| **predicted** (предсказано) | предсказание будущего/скрытого состояния | модель/план | **никогда** не удовлетворяет требование `observed`; только предсказание, не факт |

Правила из scaffold/тестов (T-554, `tests.test_nexus_lane` 16/16 offline):
- событие несёт `evidence_class ∈ {observed, inferred, proved, predicted}`, `ttl_s ≥ 0`, `payload_digest` (64 hex или пусто); неизвестный класс — fail-closed (исключение при конструировании);
- контракт объявляет `evidence_class_required` (по умолчанию `observed`);
- `predicted` отклоняется везде, где требуется `observed`; `inferred` не проходит пол `observed` → `evidence_insufficient`;
- `proved` удовлетворяет полу `observed` (tier `proved`).
- Класс — это про доказательство, а не про «уверенность модели»: слова модели не повышают класс.

## 2. Свежесть: TTL и verification_at (fail-closed)

- **Event.ttl_s**: событие `expired(now) = True`, когда `elapsed ≥ ttl_s` (точная граница включена) **или** событие датировано будущим. В фикстуре события 03:59:00Z ttl 600s: usable 04:08:59Z, expired 04:09:00Z.
- **ActionContract.verification_at + calibration_ttl_s > 0**: контракт `stale(now) = True`, когда `now ≥ verification_at + calibration_ttl_s` (граница включена) **или** верификация датирована будущим. В фикстуре delete верифицирован 03:45:00Z ttl 1800s → stale ровно в 04:15:00Z (tier `unknown`); rename ttl 3600s свеж до 04:45:00Z.
- **now — детерминированный входной UTC-параметр**, не системные часы: валидатор stateless, без журнала/лока/персистентности.
- Fail-closed типы отказов (`ValidationFailure{code, contract_id, event_id, detail}`): `verification_stale`/`evidence_expired` (+ `tier_unknown`), `evidence_missing`, `unknown_evidence_class`, `capability_missing`, `precondition_unmet`, `postcondition_unmet`; `ok` только если **все** контракты admitted; отсутствие грантов = пустое множество (capability unknown = нет).
- Смысл: TTL/verification_at — это не «кеш для скорости», а условие доверия; протухшее свидетельство не доказывает ничего и обязано отказать, а не тихо использоваться.

## 3. Irreversible guard

- `ActionContract.reversibility ∈ {irreversible, compensable, reversible}`; **по умолчанию irreversible** (забыть указать = необратимо).
- **Irreversible-контракт обязан требовать `observed` или `proved`** — не `inferred` и не `predicted` (иначе ошибка конструирования / отказ `evidence_insufficient` + `tier_unknown`).
- В фикстуре `delete_doc_a` (irreversible, capability `fs.delete`): при одном только `ev-inferred-perm` оба контракта отклоняются — delete по `evidence_insufficient`, rename по своему требованию observed; при `predicted` — отказ; при `proved` — допуск (tier proved).
- L3-принцип: обратимое (`rename` reversible) можно сделать и проверить; необратимое (`delete`) — только при доказанном/наблюдённом свидетельстве, иначе симуляция/вопрос владельцу.
- `capabilities=None` → пустые гранты → отказ `capability_missing` (описание capability не равно гранту).

## 4. Как это связано с T-553 (протокол бенчмарка) — только метаданные

[NEXUS-01-BENCHMARK-DESIGN.md](NEXUS-01-BENCHMARK-DESIGN.md) / [JSON](NEXUS-01-BENCHMARK-DESIGN.json) и отчёт [T-553](../../lab/reports/T-553-nexus-benchmark-design.md) задают **протокол S0** (32 task instances, 8 workflow families, контракт A0 screenshot-CUA vs A1 UIA-tree, planted discrepancy, pinned versions, prereg приора) — **NEXUS-01 НЕ запускался**, чисел/данных нет. Классы свидетельств R0 задают словарь, которым в этом протоколе должны маркироваться наблюдения (UIA/скриншот = observed; вывод модели о состоянии = inferred; прогон контракта = proved/predicted в границах) и условия допуска (TTL/verification_at/irreversible) — без переноса scaffold-тестов на реальные приложения.

Scaffold [NEXUS-LANE-R0](NEXUS-LANE-R0.md) (T-554, `core/nexus_lane.py`) — pure-stdlib S0-валидатор синтетического документа-фикстура (move/delete report); не рантайм, не executor, не журнал; QF-hold не затронут.

## 5. Честные границы (non-claims)

- Документ — S0 brief; реализация — только `core/nexus_lane.py` scaffold, проверенный на синтетическом фикстуре (16 тестов offline, temp dirs, без сети).
- Нет доказательств о реальных ОС/приложениях, OSWorld, benchmark-результатах; нет claim, что проверки предсказывают исходы реального мира; нет safety-сертификации.
- Нет universal causal model; нет runtime; нет нового журнала (HSJ2/HSJ3 — лишь существующий формат, упомянутый в lane R0).
- Классы/TTL/guard описаны по коду/тестам/докам; отдельный аудит реального рантайма не проводился (его и нет).
- Никакой live-сети, браузера, письма/действий в реальном мире; только локальные файлы `docs/nexus/*`.

## 6. Ссылки

- [AUDIT-01.md](AUDIT-01.md) — концепция и prereg-план (S0 design, не тест).
- [NEXUS-LANE-R0.md](NEXUS-LANE-R0.md) — T-554 lane scaffold (`core/nexus_lane.py`): Event/Precondition/ActionContract/validate_lane, коды отказов, 16 тестов.
- [T-553-nexus-benchmark-design.md](../../lab/reports/T-553-nexus-benchmark-design.md) — протокол A0/A1, planted discrepancy, prereg.
- [NEXUS-01-BENCHMARK-DESIGN.md](NEXUS-01-BENCHMARK-DESIGN.md) и [JSON](NEXUS-01-BENCHMARK-DESIGN.json) — машиночитаемый дизайн (не выполнены).
- [NEXUS-01-PREREG-MANIFEST.json](NEXUS-01-PREREG-MANIFEST.json) — манифест пререгистрации.
- Evidence T-554: `lab/tasks/T-554-evidence/final-tests.log` (16 passed), `determinism-run2/3.log`; `tests/test_nexus_lane.py`, `core/nexus_lane.py`.
