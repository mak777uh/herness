# План автономной разработки herness (для внешних аудитов)

> **ARCHIVAL PLAN (04.12.2026) — NOT CURRENT (T-305).** Superseded by owner redirect D-103…D-116 and docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md; current lab plan status: C:/111/herness-lab/STATUS.md; Audit 2 facts: lab/reports/AUDIT-2-CODE-SECURITY-20261217.md. Preserved for history; numbers/statuses below are not current.

Обновлён 04.12.2026 (архив; T-305 banner 17.12.2026). Владелец: ilia vladimirov (mak777uh). Ведущий агент: Vibe (Mistral/GLM).
Актуальный полный список задач ведётся агентом вне репо (сквозная нумерация 1–56, фазы A–K);
в репо его зеркала — носители состояния: `lab/registry.json` (`lab/registry.json`) (реестр
экспериментов со статусами), `docs/WHERE-I-STOPPED.md` (`docs/WHERE-I-STOPPED.md`) (блок на каждый
закрытый C-claim, новейший сверху), `docs/PROBLEMS.md` (`docs/PROBLEMS.md`). Этот документ — сжатая
карта для внешнего аудитора: что делается, в каком порядке, чем проверяется и где смотреть
свидетельства.

## Как читать репо за 10 минут

| Что смотреть | Файл |
| --- | --- |
| Реестр утверждений (371 шт.) | `CLAIMS.md` (`CLAIMS.md`) — каждая строка = тип свидетельства + артефакт + машинное ожидание (`python bin/check_artifacts.py C-XXXX`) |
| Реестр экспериментов (110) | `lab/registry.json` (`lab/registry.json`) + лабораторные прогоны |
| Пре-регистрации (99) | `lab/prereg/` (`lab/prereg/`) — критерий/arms/sensitivity/stopping_rule; запечатано 99/99 sha256-sidecar'ами, из них 12 ретроактивно 04.12.2026 — триаж J-02 SEAL-COVERAGE-R1 выполнен (disposition sealed-retro в `lab/prereg-coverage.json`, код NC-020 в NOT-CLAIMED.md; ретро-печать не восстанавливает «ДО RED») |
| Артефакты закрытий | `research/outputs/` (`research/outputs/`) — `*-CLOSURE.txt` (вердикт + граница «что это не доказывает») + `*-FINAL-REVIEW.txt` + паспорта проверки `*.verification-record.json` (E-0102) |
| Где остановились | `docs/WHERE-I-STOPPED.md` (`docs/WHERE-I-STOPPED.md`) — блок на каждый C-claim, новейший сверху |
| Производный реестр инструментов | `lab/tools/registry.state.json` (`lab/tools/registry.state.json`) — выведен из append-only `registry.events.jsonl` (`lab/tools/registry.events.jsonl`), допуск ≠ JSON-поле |
| Полный цикл проверок | `python bin/hs.py selftest`, `python bin/verify_claims.py --fast` (334/0: быстрый контур — только claims с дешёвыми командами, остальные покрыты гейтами/coverage), `python bin/hs.py gates auto windows` |

Инвариант: ни один зелёный вердикт не публикуется без запечатанной prereg, RED-прогона,
негативных контролов и артефакта с границей. Полный CI-PASS не заявляется; N/A ≠ PASS;
проваленный контроль = void, не failed.

## Текущее состояние (04.12.2026)

- Закрыты: E-0096 (activation guard), E-0098 (карточка list + матрица enforcement), E-0099
  (guard покрывает head+list, covered_tools, по-инструментные классификации), E-0101 (карта list
  привязана к реестру инструментов: событие card, tamper-детекция rc=1, list остаётся quarantined).
- L-05+K-00 (05.12.2026): selftest в CI разделён — known-residual netns (C-0358) прогоняется
  отдельным non-blocking шагом с честной меткой; hs.py selftest получил `--skip ID`
  (исключённый suite честно печатается как N/A-строка). Бейдж gates у заголовка README.
- HEAD: см. `git log` — цепочка baseline → candidate → closure → follow-up на каждый срез.
- CI: единственный стабильный failed suite — residual C-0358 (test_bridge_net_namespace,
  положительный контроль B в CI-контейнере); новых дефектов нет; raw failed логи коммитятся
  follow-up'ами в `runs/exp-ci-residuals/` (`runs/exp-ci-residuals/`).

## План (фазы A–K; детальный список у агента, артефакты статусов в репо)

1. **A. Текущее** — закрываемое сейчас (E-0101, E-0102 закрыты; далее №4–6).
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
10. **J. Приборы: область, квантор, свежесть (№45–56)** — из внешнего аудита
   04.12 (`cross-audit/2026-12-04-principles-and-instruments-audit.md`): класс
   «область прибора ≠ область предмета» (домены/кванторы/empty-семантика 34
   гейтов, печати ∀, указатели, вакуумный ноль, скан `runs/`, калибровка
   гейтов, независимость свидетельств, синтез-индекс, subject_hash, оси
   автономии, мосты). План и prereg: `docs/PLAN-AND-PREREGS-2026-12-04.md`.
   Волны: 0+1 ≈ 13 ч, 2 ≈ 13 ч, 3 ≈ 20 ч; волны 2–3 не начинать до закрытия
   волны 1.
11. **K. Внешний разбор №3 — 4 ракурса (№57–65)** — из обзора 04.12
   (`cross-audit/2026-12-04-external-review-3lenses.md`): зелёный CI/known-residual
   (K-00, приоритет 1), HSJ3 digest-цепочка + хост-якорь (K-01), совместимость пулов
   как тип (K-02), SSRF-hardening (K-03), single-source политики (K-04, разведка),
   храповик strict-доли (K-05), эпислой как ячейка (K-06), verify-leaderboard (K-07),
   свой README как демо (K-08). Волны K не начинаются до закрытия волны 1 J.
12. **L. CI-скорость (№66–75)** — из четвёртого разбора 04.12
   (`cross-audit/2026-12-04-ci-speedup-review.md`): рамка L-00 (detection-храповик,
   раздельные бейджи fast/full), затем кэши, параллельные гейты, инкрементальный
   fast-профиль с N/A-счётчиком, split selftest, профили CI. Запреты: QEMU (F-0085),
   кэш журналов, отказ от disposable_copy (E-0087), смешение бейджей. Фаза L не
   открывается до закрытия волны 1 J; L-05+K-00 — срез доверия сразу после неё.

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
python bin/hs.py selftest                 # все suite'ы манифеста (99 Python + 4 Rust)
python bin/verify_claims.py --fast        # сверка 366 утверждений с артефактами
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
