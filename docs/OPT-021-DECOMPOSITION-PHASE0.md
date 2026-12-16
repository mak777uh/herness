# OPT-021 path B Phase 0 — host-side task decomposition/scope guard (T-172)

**Статус:** Phase 0 prototype, opt-in, host-only, 2026-12-16. Основание:
`docs/OPT-021-ARCH-DECISION.md`, prereg E-0194 `lab/prereg/OPT-021-DECOMPOSITION-R1.json`.
Никаких изменений `core-rs/src/loopmod.rs`, `core-rs/src/main.rs`, sealed R16/R17,
room image, W03/W18, accept.py или gates нет.

## Что добавлено

- `core/task_scope.py` — детерминированный rule-based splitter + синтез:
  - `decompose_task(task, enabled=None)`; opt-in через `enabled=True` или
    `HERNESS_TASK_DECOMPOSE=1`; **по умолчанию OFF** — возвращается исходная
    задача (`decomposed:false`, `subtasks:[]`, `parent_task` без изменений).
  - Явно названные `/mnt/...` файлы (regex, без догадок по имени): при >=2
    файлах и наличии глагола чтения (прочитай/read/изучи…) создаются <=3
    подзадач; для 2–3 файлов — по одному файлу на подзадачу, для >3 — 3
    сбалансированные группы. Для одного файла/без файлов/без read-глагола split
    не делается (исходная задача возвращается как есть).
  - Каждая подзадача: `id = <parent_sha>:part-N`, `parent_sha256`, `files`,
    `scope`, `prompt` с явной рамкой «ТОЛЬКО эти файлы», «другие файлы НЕ
    читай», «не повторяй read», «после цитат DONE», ссылкой на исходный запрос;
    parent/provenance сохраняются в плане.
  - `synthesize(plan, subanswers)` — только host-side детерминированная
    конкатенация ответов (без LLM/нового чтения); PASS только если все
    подзадачи присутствуют, непусты, verdict PASS и stop_reason не
    stall/steps_exhausted/truncated/provider-empty/model-error; иначе
    PARTIAL/FAIL; provenance subask→parent сохраняется.
- `bin/task_decompose.py` — CLI `plan` (по умолчанию OFF, `--enable-decomposition`
  для явного opt-in, `--task`/`--task-file`, `--out`) и `synthesize`
  (`--plan`, `--answers`, `--out`). Никаких сетевых/активных путей.
- `tests/task_scope_cases.py` — 20 проверок: B1/B5 split, <=3 подзадач,
  scope/no-reread/DONE, opt-in OFF/включение/обратимость, детерминизм,
  >3 файлов, negative (1 файл/без файла/без read), синтез PASS/PARTIAL/FAIL,
  stop_reason->не PASS, пустой/отсутствующий ответ, non-decomposed plan,
  CLI; `tests/test_contracts.py` включает T-172 case.
- `docs/OPT-021-DECOMPOSITION-PHASE0.md` — этот документ.

## Границы и обратимость

- Прототип opt-in: без флага/переменной не меняет поведение; отключение
  — не вызывать splitter/CLI. Исходный task хранится в `parent_task`/
  `parent_sha256`; подзадачи не заменяют его в host-хранилище.
- Только host/temp. В Phase 0 не подключён к активному `room_ui`/UI/очереди,
не работает с активным root/intake/state/ключами; live-проверка — отдельный
temp-стенд 8792/8797 + ops/harness.lock, без новых агентов/сети/секретов.
- Sealed R16/R17/loopmod, `main.rs`, room image, W03/W18/accept/gates не
  изменяются. Путь A (sealed R17) остаётся fallback после owner/lead decision.

## Критерии (E-0194)

Primary: B1 и B5 (2 контрольные исходные задачи) после host-декомпозиции дают
полный ответ с цитатами; ни подзадача, ни синтез не заканчиваются
stall/steps_exhausted/truncated; суммарно на исходную задачу calls <=24,
seconds <=300; provenance сохранён. Иначе — честный PARTIAL/FAIL и решение о
A/R17 за владельцем/лидом; 1/2 — не PASS. Negative: baseline без split
остаётся FAIL (T-162/T-164/T-167), невозможность split → исходная задача,
неполный ответ → не PASS, потеря provenance/подмена цитат → RED.

## Live-результат T-172 (temp 8792/8797, 20261217-000531)

4 подзадачи (B1: README/ NOT-CLAIMED, B5: UNION-LAYER/ COMPATIBILITY-GAS), по
одному `/ask`: B1 part1 FAIL `truncated` (7 calls/40.5 с), part2 PASS
(3/18.8); B5 part1 PASS (12/44.7), part2 FAIL `stall` (9/41.2). Суммарно B1
10 calls/59.3 с, B5 21/85.9 с — в лимите 24/300, но **0/2 исходных задач
PASS** (2/4 подзадач PASS, синтез честно PARTIAL). Primary E-0194 не выполнен:
один файл на подзадачу не гарантирует завершение (README truncated,
COMPATIBILITY-GAS reread/stall). Прототип opt-in/обратим, тесты 20/20;
OPT-021 остаётся OPEN; следующий шаг — owner/lead решение (усилить бюджет/
декомпозицию или рассмотреть A/R17). Evidence: `lab/tasks/T-172-evidence/`.
