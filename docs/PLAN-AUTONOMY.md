# План автономной разработки herness (для внешних аудитов)

Обновлён 04.12.2026. Владелец: ilia vladimirov (mak777uh). Ведущий агент: Vibe (Mistral/GLM).
Актуальный полный список задач с журналом закрытий: [TASKS.md](TASKS.md) (сквозная нумерация 1–37,
9 фаз A–I). Этот документ — сжатая карта для внешнего аудитора: что делается, в каком порядке,
чем проверяется и где смотреть свидетельства.

## Как читать репо за 10 минут

| Что смотреть | Файл |
| --- | --- |
| Реестр утверждений (364–365 шт.) | [CLAIMS.md](CLAIMS.md) — каждая строка = тип свидетельства + артефакт + машинное ожидание (`python bin/check_artifacts.py C-XXXX`) |
| Реестр экспериментов (101) | [lab/registry.json](lab/registry.json) + лабораторные прогоны |
| Пре-регистрации (90) | [lab/prereg/](lab/prereg/) — критерий/arms/sensitivity/stopping_rule запечатаны sha256-sidecar'ами ДО RED |
| Артефакты закрытий | [research/outputs/](research/outputs/) — `*-CLOSURE.txt` (вердикт + граница «что это не доказывает») + `*-FINAL-REVIEW.txt` |
| Где остановились | [WHERE-I-STOPPED.md](WHERE-I-STOPPED.md) — блок на каждый C-claim, новейший сверху |
| Производный реестр инструментов | [lab/tools/registry.state.json](lab/tools/registry.state.json) — выведен из append-only [registry.events.jsonl](lab/tools/registry.events.jsonl), допуск ≠ JSON-поле |
| Полный цикл проверок | `python bin/hs.py selftest`, `python bin/verify_claims.py --fast` (333/0), `python bin/hs.py gates auto windows` |

Инвариант: ни один зелёный вердикт не публикуется без запечатанной prereg, RED-прогона,
негативных контролов и артефакта с границей. Полный CI-PASS не заявляется; N/A ≠ PASS;
проваленный контроль = void, не failed.

## Текущее состояние (04.12.2026)

- Закрыты: E-0096 (activation guard), E-0098 (карточка list + матрица enforcement), E-0099
  (guard покрывает head+list, covered_tools, по-инструментные классификации), E-0101 (карта list
  привязана к реестру инструментов: событие card, tamper-детекция rc=1, list остаётся quarantined).
- HEAD: см. `git log` — цепочка baseline → candidate → closure → follow-up на каждый срез.
- CI: единственный стабильный failed suite — residual C-0358 (test_bridge_net_namespace,
  положительный контроль B в CI-контейнере); новых дефектов нет; raw failed логи коммитятся
  follow-up'ами в [runs/exp-ci-residuals/](runs/exp-ci-residuals/).

## План (фазы A–I, полный текст в [TASKS.md](TASKS.md))

1. **A. Текущее** — закрываемое сейчас (E-0101 закрыт; далее №2–6).
2. **B. Срезы (№2–6)** — E-0101 REGISTRY-CARD-LIST-R1 (✅), E-0102 VERIFICATION-RECORD-R1
   (машиночитаемый паспорт проверки в артефактах закрытия), E-0104 ALLOWLIST-AUTOMATION-R1,
   E-0103 PARAPHRASE-RECALL-R1 (парафраз-мутации recall-экзамена), негативный контроль
   «live_numbers --fix не пишет в строки-утверждения».
3. **C. Приборы (№7–12)** — починка прибора замыканий CLOSURE-PROBE-R2 (fail-open → fail-closed,
   «0 нарушений = дефект прибора»), POLICY-HYGIENE-R1, JOURNAL-TYPED-R1, BRIDGE-POLICY-R1,
   WRITE-CLOSURE-R1 (write_closure.py), RULE-GENESIS-R1.
4. **D. Честная семантика (№13–15)** — SCAN-COVERAGE, PATH-MATRIX, CLAIM-REPLAY.
5. **E. Компилятор (№16–17)** — ADMIT-R1 (admit+clippy-замыкание на уровне компилятора),
   CALLGRAPH-R1.
6. **F. Constitutional Autonomy (№18–23)** — assurance graph, массовое расширение матриц,
   самозащита гейтов; Main Experiment строго после C–D.
7. **G. Долг (№24–29)** — восходит к ревью независимости (композиционная верификация, ось
   «происхождение»).
8. **H. Владелец/blocked (№30–33)** — QUESTIONS A1–A16, роадмап, OWNER-KEY, REPLAY.
9. **I. Паттерны (№34–37)** — из обзора Agent Harnesses.

## Канал моделей (внешние LLM, НЕ входят в запечатанный периметр)

Реальные API моделей используются только как ручные smoke-проверки и будущий модельный шаг;
в suite'ах и gates их нет (недетерминизм, миграция моделей).

- OpenRouter: ключ валиден, бесплатные модели перечитываются при каждом прогоне
  (04.12: 12 из 436; рабочий кандидат `nvidia/nemotron-3-ultra-550b-a55b:free`).
- OpenCode Zen: список моделей читается; free-модели через API закрыты лимитом
  (FreeUsageLimitError) — работают только внутри приложения OpenCode.
- Ключи хранятся вне дерева репо (`C:\111\harness-keys.env`, вне git); при утечке — ротация.

## Корпус журналов других харнессов

На машине владельца есть логи прогонов других харнессов (DeepSeek-харнес — часто,
Qwen Coder — реже). Использование: (1) источники реальных примеров задач для
парафраз-recall (№5) и bench-корпуса; (2) сравнение выполнения одинаковых задач разными
харнессами — кандидаты в `lab/exp-discipline/` по прецеденту E-0001/E-0002. Правило то же:
чужие логи — входные данные с указанием происхождения, не свидетельства.

## Как воспроизвести проверки

```bash
python bin/hs.py selftest                 # все suite'ы манифеста (96 Python + 4 Rust)
python bin/verify_claims.py --fast        # сверка 365 утверждений с артефактами
python bin/coverage.py                    # покрытие утверждений live-числами
python bin/hs.py gates auto windows       # гейты (32/34 + 2 N/A платформенных)
python bin/registry_state.py --check      # цепочка событий + привязка карт
python bin/seal.py verify-all             # 78 запечатанных prereg/артефактов
python bin/check_artifacts.py C-0372      # машинное ожидание одного утверждения
```

CI: GitHub Actions workflow `gates` на каждый пуш в main; якорь проверки — заголовок
коммита (`gh run list`); raw failed логи хранятся в репо.

Харнессу: план — карта для внешнего аудитора; каждая фаза усиливает посредничество
(policy/mediator/closure), а не количество обещаний.
