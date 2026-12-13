# README-TRUTH-R1 closure-свидетельство (E-0171, №21, волна 1 очереди F1
# по внешнему аудиту 11.12.2026 — запуск по решению владельца об
# автономии, TASKS.md правило 1, строго после VITRINA-R2 №19)

Дата: 13.12.2026. Задача №21 (TASKS.md, очередь F1, первая волна):
проза README о CI истинна и машинно-сверяема. Основание: внешний
аудит 11.12 (снимок research/sources/AUDIT-EXTERNAL-2026-12-11.txt,
карта research/AUDIT-EXTERNAL-2026-12-11-PROCESSING.md, P-0010),
находка A2 ПОДТВЕРЖДЕНА нашим живым прогоном fast 3466 ДО любых
правок: python3 bin/live_numbers.py на HEAD f14d61a → rc=0,
«проблем: 0» при зелёном CI, а README.md:171 говорит «CI гоняет
шесть job'ов» СЛОВОМ при 7 job'ах в .github/workflows/gates.yml
(gates, claims, selftest, admission, rust, plugin, lean) —
COUNT_CLAIM матчит только цифры, слово ускользает от гейта
«живые числа». Сопутствующее (A2/A3): быстрый старт не называл
минимальный Python (PEP 701 в гейт-модулях, bin/verify_repo.py —
SyntaxError на 3.11 и старше до всякой сводки) и pip install
jsonschema, который CI ставит явно. Класс дефекта: doc-drift,
карточка F-0097; рецидив класса F-0094 на уровень глубже (№19
закрыл блок↔артефакты, проза↔контур — нет).

Что сделано (код-шаг мостов 3342/3344, БЕЗ коммита до candidate):

1. README.md: «CI гоняет 7 job'ов» ЦИФРОЙ; точная граница
   Lean-джобы: агрегат Proofs обязан собрать, четыре негатива
   (Proofs.Negative, Proofs.BridgeNegative,
   Proofs.PartBridgeNegative, Proofs.CompositionNegative) обязаны
   упасть с инверсией exit-кода; аксиомы теорем host-only
   (lean_wsl), вне CI; «Lean» убран из «что CI не проверяет» —
   теперь там живые прогоны, QEMU-комната и production activation;
   быстрый старт: Нужен Python ≥ 3.12 (CI гоняет 3.13; на более
   старом прибор отказывает поимённо кодом PYTHON_TOO_OLD,
   host-only, fail-closed, а не падает синтаксисом) и
   pip install jsonschema.
2. bin/live_numbers.py: METRIC-юнит «job» → метрика ci_jobs
   (UNIT_PATTERN job-семейство как сьют, UNIT_TO_KEY job→ci_jobs,
   tree_counts + ci_jobs, хелпер _ci_jobs: блок jobs: файла
   gates.yml, ключи с отступом ровно 2 пробела; нет файла/пустой
   блок → None → «нет источника счётчика ci_jobs» fail-closed).
   Живой прогон: ci_jobs 7.
3. bin/hs.py: MIN_PYTHON (3, 12) + python_version_refusal(version=
   sys.version_info) в ПЕРВОЙ строке main(), до argparse и загрузки
   гейт-модулей — именованный отказ PYTHON_TOO_OLD fail-closed
   (3.10/3.11 → код и слово «host-only»; 3.12+ → None).
4. Словарь отказов v3/28 байт-в-байт с baseline
   (bin/refusal_codes.py sha256
   3f12b79815102f57caa937fcb9a4a8fcda1b52893c7ba943245344368cf98885,
   lab/refusal-codes.json sha256
   8b90d9db73e2ad3e9da0215ae15a54b41c849a348003ed7235ede1c3ed3f5ed2):
   каскад staged-разведки 3330/3332 — r8-чек REPRO-SCHEMA-ENUM
   требует enum == словарь, enum схемы запечатан
   provenance.schema_digest карточек, карточки — card_sha256
   событий реестра; аддитивная регистрация PYTHON_TOO_OLD запрещена
   архитектурой. Код host-only: живёт только в bin/hs.py, НЕ
   регистрируется в словаре; refusal --check PYTHON_TOO_OLD честно
   rc=2 «нет такого кода»; check_policy_parity rc=0 (S13/S14 на
   месте). Регистрация кода в словаре — отдельный срез (NC-027).
5. suite tests/test_readme_truth.py 6/6 custom-main CRLF:
   T1 дрейф (мини-дерево «6 job'ов» против 7 в gates.yml →
   проблема ci_jobs), T2 свежий («7 job'ов» → 0 проблем + ci_jobs==7
   в tree_counts), T3 fail-closed (нет gates.yml → «нет источника
   счётчика ci_jobs», не молчание), T4 python_version_refusal
   ((3,10,5)/(3,11,9) → PYTHON_TOO_OLD; (3,12,0)/(3,14,4) → None),
   T5 синхронность VOCABULARY+json host-only (код назван в отказе
   hs.py и в слове «host-only»; в словаре кода НЕТ — v3/28
   нетронут), T6 проза README («7 job'ов» есть, «шесть job'ов»
   нет, «Lean, QEMU-комнату» нет в «не проверяет», 4 негатива
   поимённо, host-only, lean_wsl, команда джобы в бэктиках, 3.12,
   3.13, pip install jsonschema) + манифест 149 + entry после
   test_vitrina_r2.py + статика live_numbers без
   socket/urllib/requests/http.client (load_instrument = exec
   source bytes, префикс _rt21_instr).
6. Манифест 148→149 (entry test_readme_truth.py после
   test_vitrina_r2.py, runner custom-main, minimum_checks 6);
   пины 35 файлов 148→149 — ФАКТ 74 замены (PINREPL_FACTUAL=74,
   прогноз prereg 74 сошёлся), файлов с пином 149: 36, STALE_148=0,
   исторические строки НЕ тронуты («насчитывает 145», «насчитывает
   146 (не 147)», «насчитывает 147 (не 148)») — история не
   переписывается.
7. NOT-CLAIMED.md NC-027 (регистрация host-only кода в словаре —
   отдельный срез); lab/failures/F-0097.md (карточка doc-drift,
   класс P-0010 A2 внешнего аудита + fast 3466); отказов 89→90.

НЕ новый гейт (№56): гейты 44, гейт «живые числа» усилен юнитом
job/ci_jobs; БЕЗ новой пробы (артефакт проб не регенерируется:
набор 37, поймали 35 из 35, N/A 2 — журналы, индекс прогонов).
№21 БЕЗ Lean: proofs/ байт-в-байт, lake НЕ используется,
packages: [] инвариант; REFINEMENT.md НЕ тронут (scope_out).
readme_check 0 проблем: строка «7 job'ов» содержит METRIC-слово
гейта — бэктик-команда джобы в ±2 строках, мера ≥ 0.90.

Prereg: lab/prereg/README-TRUTH-R1.json, schema 2, запечатан ДО
кода в commit 7b64be70906d2b193c560a265fc83a9251551496 (CI 49131619790 completed success, печать seal.py см. sidecar
lab/prereg/README-TRUTH-R1.json.sha256, отпечаток
a87a5b8abc7e31ebb80b39f0fc7e35d7d8b7243fac67f54d96448389174024eb),
baseline f14d61a16488073180ed0a79849cb28dcd8d601f (candidate №19
VITRINA-R2). Прогнозы prereg сбылись: suite 6/6, RED 0/6,
манифест 149, пины 74 замены в 35 файлах, словарь v3/28 нетронут,
prereg 160, experiments 171, отказов 90, гейты 44/пробы 37 без
изменений, блок 459/0.48/90/«35 из 35» ОДИНАРНЫМ --fix (в closure
461/0.48/90/«35 из 35»), verify_claims --fast 427/0 (после staging
429/0), seals 296/0 в closure, паспорта 98/0 в closure, coverage
461/461.

RED: итог 0/6 rc=1 по прогнозу prereg (git archive baseline
f14d61a + копия ТОЛЬКО tests/test_readme_truth.py; артефакт
research/outputs/README-TRUTH-R1-RED.txt запечатан, отпечаток
12b6d749dd34351b458eac5b0b80b2d7d2400709b73321cc2898f82e46e2802b).
Ровно 6 красных честно TOOL-ABSENT по прецеденту №73/№74/№75/
№79/№76/№18/№19: на baseline нет метрики ci_jobs, нет отказа
PYTHON_TOO_OLD, prose-чеки и entry манифеста отсутствуют,
exists/MOD_OK-гварды красят честно, без traceback.

Код-шаг и батарея: код применён к живому дереву мостами 3342
(py_compile, suite 6/6 живое, live_numbers rc=0, refusal --check +
check_policy_parity живые) и 3344 (ext4-копия живого патченного
дерева: audit в копии, audit-report.txt скопирован в живое дерево
sha-идентично — урок №19 (3); readme_numbers --fix ОДИНАРНЫЙ;
повторная ext4-копия с финальным блоком; gates auto в копии
FAILS=0; verify_claims --fast 427/0 живое; БЕЗ коммита). Батарея
3346 зелёная (exit=0): 41 пин-suite прогон SUITE_FAILS=0 (35 bump
+ readme_truth + vitrina_r2 + tool_card/gates_w11/
policy_canonical/r8_repros), RUNS-артефакт
research/outputs/README-TRUTH-R1-RUNS.txt запечатан, отпечаток
5d9be3c67c48943074f33560fc6ba2f023472a07f7c473336747d8c2635e12eb,
verify_claims --fast 427/0 ПОЛНЫМ выводом (урок 3236), seals
295/0 = 292 + prereg + RED + RUNS, паспорта 97/0, prereg 160,
манифест --check 149+4, build_registry/rule_genesis (правил: 23)/
policy_hygiene/path_matrix PASS, lake-manifest packages: [].

Candidate: 71899493920bec700a199cc237a53da1fc235324 (CI 49156280120
completed success); gates auto перед candidate-коммитом (мост 3362,
ext4-worktree с оверлеем 47 файлов среза): FAILS=0 с первой
попытки.

## Дефекты среза (честно)

Разведка staged (3330) и prereg (3332) ДО запечатания; каждый
дефект — новым номером, повторы только новым номером (конвенция).
Дефекты разведки (все ДО запечатания): 3336/3337 гвард имени
поймал 5 легитимных планировочных упоминаний «README-TRUTH-R1» в
текстах №19/аудита — гвард уточнён allowlist'ом; 3342 транзиентный
OOM WSL (OSError Errno 12 на форках verify_claims 427 claims;
fast 3468: оба claims зелёные поодиночке, НЕ дефект дерева); 3344
drop_caches прогнан зелёным.
Candidate-полоса (все после батареи, гейты НЕ ослаблялись):
3348 ABORT — gates на живом drvfs убиты таймаутом 900 (rc=124);
3350 ABORT — git в worktree упёрся в dubious ownership (env-гвард
покрывал только живое дерево; фикс: GIT_CONFIG_COUNT=2, вторая
запись safe.directory на путь worktree); 3352 ABORT — два FAIL в
worktree: rust (артефакт старше sandbox.rs — mtime-артефакт
чекаута: checkout датит src свежее, copy2 сохранил старый mtime)
и «ссылки» (broken 168 против baseline 167); розыски 3354/3356:
свежий worktree+оверлей стабильно 167 ЗЕЛЁНЫЙ до и после полного
прогона гейтов, transient 168 = отказ Path.exists() (False при
OSError/ENOMEM под нагрузкой машины); 3358 ABORT — фикс rust
через copytree занёс 11 CRLF-расхождений (WT_PORCELAIN 58 против
47; WSL-гит чекаутит LF, живое дерево CRLF); фикс: os.utime —
только mtime, байты не тронуты; 3360 ABORT — оверлей и rust
ЗЕЛЁНЫЕ, но «ссылки» 168 в обеих попытках при чужой нагрузке
владельца (lane_529/534, loadavg 5-7); розыски 3477/3478/3479:
3477 — 168×2 сразу после гейтов, 3478 — инструментированный scan
167 (контент-дифф против baseline-дампов 3476 пуст: дефекта
дерева НЕТ), 3479 — pointers 0 проблем ×3 в спокойное окно,
виновных процессов cargo/rustc нет; вывод: флап среды, коррелирует
с нагрузкой, счётчик совпадает с baseline в зелёные окна; 3362
candidate — reuse тёплого worktree (повторный оверлей, сверка с
живым деревом, автоочистка мусора гейтов), preflight гейта
«ссылки» (зелёный с первой попытки), gates auto ЗЕЛЁНЫЕ с первой
попытки, push ретрай (первая попытка rc=128, вторая успех), CI
success. Транспорт: 3332 prereg, 3340 RED, 3342/3344 код, 3346
батарея, 3348/3350/3352/3354/3356/3358/3360 розыски-candidate,
3362 candidate; vsock/push-сбои задокументированы честно.

## Вердикт

Вердикт: PASS (срез закрыт по контракту prereg; границы ниже)

## ГРАНИЦА

1. Срез закрывает разрыв «проза↔число» для счётчика job'ов CI:
   число в README теперь цифрой под METRIC-юнитом job, дрейф
   ловится гейтом «живые числа» (метрика ci_jobs). Блок==артефакты
   — №19; семантическая адекватность остальной прозы README — за
   ревью (NC-027); readme_check покрывает строки с METRIC-словами,
   не всю прозу.
2. Код PYTHON_TOO_OLD host-only: живёт только в bin/hs.py, НЕ
   зарегистрирован в словаре tool-card v3/28 (байт-в-байт с
   baseline; каскад r8 REPRO-SCHEMA-ENUM). refusal --check
   PYTHON_TOO_OLD честно rc=2 «нет такого кода»; регистрация кода
   в словаре — отдельный срез (NC-027). Отказ порога проверен
   юнит-тестом T4 на интерпретаторах-моделях, не живыми 3.10/3.11.
3. Точность границы Lean-джобы заявлена в объёме прозаического
   описания: агрегат обязан собрать, 4 негатива обязаны упасть с
   инверсией exit-кода, аксиомы теорем host-only (lean_wsl), вне
   CI. №21 БЕЗ Lean-лейнов: proofs/ байт-в-байт, lake НЕ
   используется, packages: [] инвариант; соответствие Rust-кода
   Lean-модели не заявляется (№74/№47 НЕ передоказываются).
4. Гейты 44/пробы 37 без изменений: суб-юнит существующего гейта
   число покрытых гейтов не меняет (№56); артефакт проб не
   регенерировался (набор 37, поймали 35 из 35, N/A 2 — среда;
   N/A не PASS).
5. Полный CI-PASS не заявляется: residual C-0358 (netns
   non-blocking) остаётся. RED 0/6 — на baseline нет ни метрики
   ci_jobs, ни отказа PYTHON_TOO_OLD, ни entry: все 6 проверок
   красные честно TOOL-ABSENT (прецедент №73/№74/№75/№79/№76/
   №18/№19). Транспортные сбои среды (drvfs, dubious ownership,
   mtime чекаута, CRLF, флап Path.exists под чужой нагрузкой)
   задокументированы честно, гейты НЕ ослаблялись. Волна 1
   продолжается: следующий срез — по очереди TASKS.md в рамках
   автономии (правило 1).

## Seal

closed 2026-12-13; sidecar .sha256 рядом; паспорт верификации
README-TRUTH-R1-CLOSURE.verification-record.json (claim
C-0467, experiment E-0171).
