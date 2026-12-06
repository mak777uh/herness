# АУДИТ ВИТРИНЫ README — 06.12.2026 (принят в план, задача №45 VITRINA-R1)

Источник: внешняя ревизия репозитория 06.12.2026 (README, `AGENTS.md`, `bin/hs.py`,
`bin/readme_numbers.py`, `bin/verify_repo.py`, CI, `NOT-CLAIMED.md`, `parts/`),
артефакты протестированы ревизией в её песочнице. Вердикт владельца 06.12.2026:
**«все правильное — в план»**. Дисциплина прежняя: **prereg ДО кода**; эта запись —
досье, не пре-регистрация и не closure.

## Находки ревизии (класс дефекта, не разовая правка)

1. **Проза README разошлась с собственным блоком чисел**: «41 гейтов» в тексте против
   `35` в блоке; «32 из 32 оценённых» против `33 из 33`; «383 утверждения / strict 0.58»
   против `374 / 0.59`. Блок генерируется и защищён гейтом README, проза вокруг — ничем.
2. **F-0094 воспроизведён дословно**: `verify_repo` на текущей прозе — 7 чисел,
   0 команд рядом, доля 0.0. Собственный README не проходит собственную мерку.
3. `41` в `gate_circuits()` (19+22) и `35` в артефакте — возможно, разные знаменатели
   (всего vs оценено в auto-профиле). **Не угадывать**: сверка вынесена в задачу T4.
4. По пути ревизия поймала и исправила собственное ложное срабатывание прибора
   (ID `F-0088` захватывался как значение покрытия) — урок F-0088: прибору нужен
   свой прибор (у прибора есть `--self-test`).

## Прогоны (запись ревизии, её песочница; финальные — на дереве владельца в WSL)

- `readme_check.py --self-test`: **10/10** (8 негативных пойманы, 2 позитивных не краснеют).
- На реконструкции прозы текущего README: **9 дефектов** — дрейф 41/35, 32/33, 383/374,
  0.58/0.59, числа без команд, мерка F-0094 доля 0.0.
- На прозе нового README: **0 дефектов, доля мерки 1.0**.
- Ложное срабатывание закрыто: backtick исключён из зазора + страж «покрытие ≤ 1.0».

**Важно**: числа в артефакте 1 (374 утверждений, 35 гейтов и т.д.) — снимок дерева на
момент ревизии; на 06.12.2026 дерево уже другое (claims 384, prereg 117, seals 152).
Перед коммитом T1 блок перегенерируется `python bin/readme_numbers.py --fix` из
артефактов машины; сверка 41/35 — задача T4 (исполнить, не выбирать правдоподобное).

**Правка досье от репо** (единственная, 06.12.2026): в артефакте 1 бейдж лицензии
`[![license](…)](LICENSE)` заменён на абсолютную ссылку
`https://github.com/mak777uh/harness/blob/main/LICENSE` — относительный `(LICENSE)`
из research/ не резолвится и красит гейт «ссылки» (блок `plan`-коммита fc0752e,
run 47635962748); в корневом README обе формы работают одинаково.

## Артефакты (4 файла, применяются одним коммитом T1)

### Артефакт 1 — `README.md` (замена целиком)

````markdown
# herness

[![гейты](https://github.com/mak777uh/herness/actions/workflows/gates.yml/badge.svg)](https://github.com/mak777uh/herness/actions/workflows/gates.yml)
[![release](https://img.shields.io/github/v/release/mak777uh/harness)](https://github.com/mak777uh/harness/releases)
[![license](https://img.shields.io/github/license/mak777uh/harness)](https://github.com/mak777uh/harness/blob/main/LICENSE)

Харнесс — не один репозиторий, а **сеть атомарных безопасных ячеек**. Ячейка — это изолированная
комната с объявленными границами; отношения между ячейками **формально доказаны**, поэтому части
взаимозаменяемы: ядро можно вынуть и заменить, сохранив остальное. Мост между двумя ячейками
**не соединяется**, если их пулы законов несовместимы — не «проверка при соединении», а
невозможность соединения.

Подробно — `docs/VISION-0001-harness-as-cell.md`.

> **EN.** Herness is an agent harness built as a network of atomic safe cells: an isolated room
> (own Linux kernel + QEMU + Rust PID1), declared closures, a policy mediator proved in Lean,
> and bridges that refuse to connect when law pools are incompatible. Every number in this
> README is reproducible by a command shipped in the repo. Research, not a product.
> This block is a translation of the pitch; the Russian text is authoritative.

## Статус

- **Исследование, не продукт.** Релиз `v0.1.0` есть; выполненных внешних заданий нет —
  ноль пользователей и ноль чужих прогонов. Чем это честно мерить — раздел «Честная оценка».
- Известные остатки: netns positive B (`C-0358`) — non-blocking шаг, не смешивается с блокирующим
  контуром; `guestfwd`/`restrict=on` на Windows канал не поднимает (`F-0084`).
- Границы — `NOT-CLAIMED.md`; отброшенное — `docs/eliminations.md`; отказы — `lab/failures/`.
- Как читать репозиторий — `AGENTS.md` (порядок чтения); где остановились — `docs/WHERE-I-STOPPED.md`.
- Правила этой витрины и её обновления — `docs/README-POLICY.md`; прибор — `python bin/readme_check.py`.

## Идея

Инструмент — не функция, а **договор между агентом и харнессом**. Договор отвечает на три вопроса:

- **что разрешено** — политика;
- **кто принимает решение** — посредник;
- **что доказано, а что только измерено** — замыкание.

Из этого выводится всё остальное. Отсюда три уровня, и их нельзя смешивать:

| уровень | что | доказуемо | где |
|---|---|---|---|
| **A. Политика** | кто, какое действие, над каким ресурсом | **да**, проверкой | `lab/tools/policy.json` |
| **B. Посредник** | код, который исполняет политику | **да**, для малого кода | `core-rs/src/loopmod.rs` |
| **C. Замыкание** | что ничто не пройдёт мимо посредника | **нет**, только измеряется | `lab/tools/registry.jsonl` |

Правило: **A и B — доказательство. C — измерение.** Утверждать больше, чем доказано, здесь нельзя.

## Что уже работает

| слой | что это | проверка |
|---|---|---|
| **ядро** | свой Linux 6.18.60, `tinyconfig`, без модулей; namespaces, cgroups, Landlock, seccomp; стены — 25 из 29 по конфигу | `python bin/kernel_audit.py` |
| **комната** | QEMU + `init`/PID1 на Rust; **нет shell и coreutils**; инструменты не выходят из каталога | `python bin/build_room.py --build` |
| **изоляция записи** | `openat2` + `RESOLVE_BENEATH`/`RESOLVE_NO_SYMLINKS` — симлинк наружу не проходит (`F-0083`) | `python bin/closure_probe.py` |
| **изоляция сети** | SSRF-фильтр исходящих URL, `netprobe` проверяет адрес; на Windows — честный отказ (`F-0084`) | `python bin/net_policy.py` |
| **цикл** | модель отвечает одной строкой: `TOOL <имя> <аргумент>`, `DONE <итог>`, `BLOCKED <почему>` | `python bin/hs.py execute "задача"` |
| **политика** | 23 правила для восьми инструментов; четыре класса дефектов проверяются | `python bin/policy.py --check` |
| **посредник** | решение о доступе принимает политика, а не код; её спрашивает каждый инструмент | `python bin/policy_sync.py` |
| **журнал** | HSJ2, append-only; CRC покрывает `kind` — подмена `Data↔Commit` детектируется; оборванный хвост карантинится (`ADR-0056`, `F-0086`) | `python bin/hs.py gates --circuit a` |
| **приёмка** | read-only **с копии** образа, SHA-256 до == после; критерий объявлен **до** прогона; живая приёмка комнаты HSJ2 — PASS (`F-0085`, `F-0087`) | `pwsh core-rs/accept-run.ps1` (живая среда) |
| **гейты** | два контура (механизм / целостность); число гейтов и знаменатель — в блоке «Где мы сейчас» | `python bin/hs.py gates` |
| **пробы гейтов** | явный probe-runner: подложенный дефект обязан быть пойман; оценённые/N/A — в блоке чисел | `python bin/gate_probe.py --profile full` |

## Инструменты и их замыкания

Замыкания объявлены в `lab/tools/registry.jsonl`; код против объявления сверяет `python bin/closure_probe.py`.

| инструмент | что делает | замыкание |
|---|---|---|
| `search` | ищет подстроку в файлах каталога | чтение `/mnt`, 2 с, 32 МБ |
| `list` | перечисляет содержимое каталога | чтение `/mnt`, 200 мс, 8 МБ |
| `read` | читает файл с номерами строк | чтение `/mnt`, 100 мс, 4 МБ |
| `write` | пишет файл внутри рабочего каталога | запись `/mnt/work`, 200 мс |
| `seal` | отпечаток содержимого до маркера | чтение `/mnt`, запись `/mnt/work` |
| `netprobe` | проверяет доступность адреса | только мост провайдера |
| `net` | HTTP-поиск через мост провайдера (`search`/`open`/`links`/`follow`) | только мост провайдера; адрес и токен решает политика |
| `head` | читает начало файла с sha256-сверкой по manifest | чтение `/mnt` через `openat2` (RESOLVE_BENEATH), до 200 строк, 64 КБ выдачи, 8 МиБ предел хеша |

## Где мы сейчас

Числа пересобираются командой `python bin/readme_numbers.py --fix` из артефактов проверок;
сверка — `python bin/readme_numbers.py` (гейт README). Проза не дублирует эти числа:
расхождение прозы с блоком — дефект витрины, его ловит `python bin/readme_check.py`.

<!-- numbers:begin -->
| показатель | значение |
|---|---|
| утверждений | 374 |
| ядро | 17 |
| покрытие | 1.0 |
| строгое покрытие | 0.59 |
| гейтов | 35 |
| проб гейтов | 33 из 33 |
| журналов в индексе | 135 |
| отказов | 87 |
| решений | 45 |
| pass@1 | 0.72 |
| pass^2 | 0.50 |
| ложных «готово» | 0.03 |
| цена принятого | 0.0052 |
| серия 50 задач | 49 из 50 |
<!-- numbers:end -->

Что дало сдвиг — каждое с замером, а не с верой. Снимки «было/стало» — исторические,
артефакты в `research/outputs/` и `lab/`; текущие значения — в блоке выше.

| что | было | стало |
|---|---|---|
| петля по информации (тот же вызов + тот же результат) | 84 % прогонов без исхода | застой останавливает прогон с причиной |
| правило «сколько разных — бери из N» | задача не решалась, 19 шагов | решена за 3 шага |
| правило «собери ответ из нескольких результатов» | цепочка не решалась | решена за 6 шагов из 20 |
| поиск | регистрозависимый, окно 160 символов | регистронезависимый, окно сдвигается к совпадению |
| пробы гейтов | 2 из 28 | полный набор оценённых — в блоке чисел |

## Как проверяется

Каждая проверка — со своим отрицательным контролем (подложенный дефект обязан быть пойман).
Результаты живут в артефактах и блоке чисел, не в этой таблице: таблица даёт способ, не вердикт.

| проверка | что ловит | команда |
|---|---|---|
| политика | противоречие, неявное разрешение, цикл делегирования, правило без уровня | `python bin/policy.py --check` |
| синхронизация политики | политика в коде разошлась с политикой в файле | `python bin/policy_sync.py` |
| замыкание | код выходит за объявленное замыкание | `python bin/closure_probe.py` |
| реестр инструментов | реестр без хеша среды, без примеров, повтор версии | `python bin/registry_probe.py` |
| пробы гейтов | гейт не замечает подложенный дефект | `python bin/gate_probe.py --profile full` |
| дифференциальная сверка | две реализации одной функции расходятся | `python bin/policy_diff.py` |
| Lean: политика | доказательство не собирается или опирается на аксиому | `python bin/lean_check.py` |
| Lean: мост | мост нарушает адрес, токен или тело ответа | `python bin/bridge_lean.py --check` |
| коды отказа | код отказа не из словаря | `python bin/refusal_codes_probe.py` |
| аудит утверждений | ожидание утверждения нельзя проверить | `python bin/claims_audit.py` |
| витрина | проза README разошлась с блоком чисел; число без команды; битая команда | `python bin/readme_check.py` |

## Быстрый старт

```
python bin/hs.py gates --profile auto  # все гейты, два контура; профиль по умолчанию
python bin/audit.py               # повторяемый аудит: числа, долги, инварианты
python bin/policy.py --check      # политика: четыре проверки
python bin/policy_sync.py         # политика в коде против файла
python bin/closure_probe.py       # код против замыкания
python bin/kernel_audit.py        # стены ядра
python bin/gate_probe.py --profile full  # полный набор проб гейтов; auto — FAST
python bin/judge_metrics.py       # pass@1, pass^2, ложное «готово»
python bin/readme_numbers.py --fix # пересобрать блок чисел README из артефактов
python bin/readme_check.py        # витрина: скелет, числа, команды, собственная мерка
python bin/lean_check.py          # формальная проверка политики в Lean
python bin/bridge_lean.py --check # формальная проверка моста
python bin/policy_diff.py         # сверка Rust и Lean
python bin/refusal_codes.py --list # коды отказа
```

Обычный `gates` не запускает mutation probes и не перезаписывает probe-report.
Отрицательные контроли запускаются явно через `python bin/gate_probe.py`; флаг
`--no-probes` сохранён только для совместимости старых команд. W11/E-0087 закрыт:
root передаётся явно, validators исполняют только source bytes, FAST claims и probes идут
в disposable copies, tracked-ignored исключаются fail-closed, а lock/unknown/all-N/A и
cleanup сохраняют первичную ошибку. Реальный snapshot сверяется побайтово (bytes/mtime/status);
cleanup после SIGKILL/power loss не заявляется.

Профиль `auto` (по умолчанию) — для чистого клона и CI: гейты, которым нужны `runs/` или
`core-rs/target/` (этих каталогов нет в git), печатаются как **N/A с причиной** и считаются
отдельно, а не молча пропускаются. Профиль `full` считает отсутствие данных провалом — он для
машины, где есть журналы прогонов и собранное ядро:

```
python bin/hs.py gates --profile full  # перед выпуском: N/A не допускается
```

CI гоняет шесть job'ов: гейты (`auto`), `verify_claims --fast`, selftest, admission/test-only
репетицию, Rust-тесты ядра и плагин кадров HSJ2. Что CI не проверяет: живые прогоны
(нужны VPN, ключи и Chrome), Lean, QEMU-комнату и production activation; Rust проверяется
тестами крейта и отдельными smoke targets, но не всем живым контуром комнаты.

Прогон в своём ядре (закалённом, `hardened2`) и живая приёмка комнаты:

```
python bin/bridge.py              # хост-мост к модели
python bin/build_room.py --build  # собрать образ комнаты по манифесту
pwsh core-rs/run.ps1
pwsh core-rs/accept-run.ps1 -Mode loop-bridge -Kernel vmlinuz-own-hardened2 -Net -Criteria accept/room-smoke.json
pwsh core-rs/crash-resume.ps1 -KillAfterSec 30
```

Токен моста скрипты читают в рантайме из файла вне репозитория; значение не попадает в контекст
и в git. `guestfwd`/`restrict=on` на Windows канал не поднимает (`F-0084`) — изоляция сети
обеспечивается SSRF-фильтром и проверкой адреса, а не `restrict=on`.

## herness verify (первый внешний инструмент)

Отвечает на один вопрос о **чужом** репозитории: какие числа в README можно воспроизвести.

```
python bin/verify_repo.py https://github.com/microsoft/markitdown --out research/verify
```

Выход: `<имя>.md` (отчёт), `<имя>.json` (машинный), `<имя>.receipt.json` (квитанция: sha256 входа,
версия инструмента, команда сверки). Читается только проза README: таблицы, бейджи, код и `docs/`
не разбираются, и это написано в каждом отчёте. Отчёты по пяти репозиториям — `research/verify/INDEX.md`.

К себе мерка применяется тем же прибором: `python bin/verify_repo.py .` — доля чисел с командой
рядом обязана быть не ниже порога, объявленного в `docs/README-POLICY.md`; проверяет `python bin/readme_check.py`.

## Чего это не доказывает

- **Не работающий продукт.** Релиз `v0.1.0` есть, но нет ни одного выполненного внешнего задания:
  ноль пользователей и ноль чужих прогонов.
- **Не «умнее».** Разница не в правильности ответов, а в том, что остаётся, чем проверить.
- **Не полная изоляция.** Нет shell, инструменты не выходят из каталога, Landlock включён, но это
  не защита от целевого обхода.
- **Не «задача решена».** Приёмка проверяет объявленные условия; если критерий неполон, `PASS`
  этого не покажет.
- **Уровень C не доказан.** Замыкание измеряется пробами, а не доказывается формально
  (`python bin/closure_probe.py`).
- **Ядро не верифицировано.** Стены закрыты по конфигу (`python bin/kernel_audit.py`), но
  **код ядра не доказан** — ошибка в нём остаётся возможной.
- **Проба ловит известный дефект, не неизвестный.** Полный набор проб и доля пойманных — в блоке
  «Где мы сейчас»; N/A печатаются с причиной (`python bin/gate_probe.py --profile full`).
  Аудит покрытия проб сам ошибался (`F-0088`) — прибор прибора `python bin/check_probe_coverage.py`
  ловит регрессию этого счёта, а не произвольную ошибку измерения.
- **Мерка читает только прозу.** Таблицы, бейджи и код `verify_repo` не судит — их закрывают
  гейт README, `CLAIMS.md` и таблицы с колонкой «проверка» (`python bin/verify_repo.py .`).
- **Покрытие «якорено» — не «строго проверяемо».** Anchored означает: у утверждения есть команда,
  артефакт и ожидание; строгое покрытие — в блоке чисел, разрыв виден в
  `research/outputs/audit-report.txt` (`python bin/audit.py`). Прибор покрытия льстил себе
  (`F-0089`) — теперь он показывает обе меры рядом и понижает вердикт до `ANCHORED_WEAK`;
  регрессию этой честности ловит `python bin/check_coverage_verdict.py`.
  Strict меряет форму ожидания (число/путь/код), не истинность.

Границы — `NOT-CLAIMED.md`, отброшенное — `docs/eliminations.md`, отказы — `lab/failures/`.

## Структура репозитория

```
core-rs/          ядро, init/PID1, цикл, посредник; сборка и прогоны в QEMU
  src/loopmod.rs  цикл и ПОСРЕДНИК: политика, проверка доступа, инструменты
  src/journal.rs  журнал HSJ2: CRC покрывает kind, карантин оборванного хвоста
  kernel/         конфиги ядра: minimal, hardened, hardened2, net, rng
  build.ps1       musl-сборка hs-core; accept-run.ps1 / crash-resume.ps1 — прогоны
bin/              гейты и проверки (хост)
  hs.py           все гейты одной командой (два контура)
  policy.py       политика: сборка и четыре проверки
  policy_sync.py  политика в коде против политики в файле
  closure_probe.py код против объявленного замыкания
  net_policy.py   SSRF-фильтр исходящих URL
  kernel_audit.py аудит стен ядра
  gate_probe.py   пробы гейтов (подложенный дефект)
  audit.py        повторяемый аудит репозитория
  readme_numbers.py числа README из артефактов
  readme_check.py витрина под контрактом (docs/README-POLICY.md)
  verify_repo.py  мерка воспроизводимости чисел README (своя и чужая)
  build_room.py   сборка образа комнаты по манифесту
  extract_journal.py read-only извлечение журнала с копии
  bridge.py       хост-мост к модели
lab/              отказы, склад решений, пре-регистрации, манифест комнаты
  tools/          policy.json, registry.jsonl, contracts.json
  prereg/         пре-регистрации с порогом ДО прогона
  registry.json   реестр опытов и гипотез
  failures/       находки F-XXXX: отрицательный результат остаётся
proofs/           Lean-доказательства политики и моста
accept/           критерии приёмки — в комнату не попадают
docs/             ADR, видение, план аудита, README-POLICY.md, журнал решений
research/         склады источников, артефакты прогонов, задания на ресёрч
parts/            части харнесса: независимые ячейки (flowguard-spec, lexspec, VecDHT, nomos)
CLAIMS.md         реестр утверждений: тип свидетельства, команда проверки, граница
```

## Куда движемся

Порядок выведен из того, что доказуемо, а не из интереса.

**Сделано:**

1. **Посредник для всех восьми инструментов** — политику спрашивает каждый (`python bin/closure_probe.py`).
2. **Стены ядра** — 25 из 29 в конфиге, ещё 3 работают без опции, 1 не нужна; недостающих нет
   (`python bin/kernel_audit.py`).
3. **Формальная верификация политики и моста** — 6 + 6 теорем в Lean, только стандартные аксиомы
   (`python bin/lean_check.py`, `python bin/bridge_lean.py --check`).
4. **Коды отказа** — 23 кода (словарь v2), серия размечена; 19 — исторический снимок `C-0280`
   (`python bin/refusal_codes.py --list`).
5. **Изоляция и целостность ядра** (аудит, этапы 1.1–1.6 и 2.1): SSRF-фильтр, запись через `openat2`,
   read-only приёмка с копии, журнал HSJ2 (`kind` внутри CRC), живая приёмка комнаты — PASS.
   Карта этапов и статусы — `docs/AUDIT-PLAN.md`.

**Дальше:**

1. **Версия бинарника** — сделано 16.11.2026: `bin/binary_version.py` сверяет маркер формата
   журнала в `hs-core` с исходником и встроен в гейт `rust` (`C-0308`, `python bin/binary_version.py`);
   остаток — гонять это в CI со сборкой (без бинарника проверка честно N/A). Робастность
   `crash-resume` к раннему крашу (`F-0027`) — открыта.
2. **Отношения между частями** — что значит «часть», «отношение», «взаимозаменяема»; тогда части
   можно менять, включая ядро (`docs/VISION-0001-harness-as-cell.md`).
3. **Замыкание как измерение** — пробы выхода для каждого инструмента.
4. **Три режима работы** — план, автономное выполнение, долгосрочная цель.

Подробно о переходе — `docs/TRANSITION-0001-policy-mediator-closure.md`; где остановились —
`docs/WHERE-I-STOPPED.md`.

## Честная оценка по чужой рубрике

Приложим к себе рубрику proof-of-usefulness (HackerNoon), потому что она взвешена по причинам
провала стартапов, а не по удобству автора:

| критерий | вес | у нас |
|---|---|---|
| реальная польза | **25 %** | частично: механизм работает, но ни один человек не изменил решение |
| свидетельство использования | **25 %** | **ноль**: ноль пользователей |
| охват и влияние | **20 %** | **ноль**: нет публикации, нет аудитории |
| новизна и устойчивость | 15 % | сильная: две реализации (Rust и Lean), пробы гейтов, формальные доказательства |
| своевременность | 10 % | спорно |
| полнота | 5 % | да |

Половина веса — польза и использование. По этой арифметике мы — пятнадцать–двадцать баллов
из ста: **суждение, не измерение**. Движок готов, свидетельства использования нет.
Это и есть настоящий разрыв.

## Потолок дизайна

Всё, что инструмент «пересчитывает», пересчитывается из того, что написал агент.
Честный потолок не «агент не соврёт», а **«документ лживого агента противоречит себе»** — и
это видно при чтении, а не доказывается автоматически.

Аудит гейтов (`bin/gate_audit.py`) находил слабые места там, где **автор сам выбирает, чем**
**подтвердить** (опора и утверждения). Эту форму дефекта `flowguard-spec` ловил десятки раз за
несколько раундов — она не исчезает от добавления гейтов, её закрывают контрактом на стыке.

## Три правила этого репозитория

1. **Число без команды — не результат.** У каждой цифры рядом команда и артефакт.
2. **Отрицательный результат остаётся.** `docs/eliminations.md`, `lab/failures/`, отклонённые
   решения в складе — не свалка.
3. **Каждый отчёт содержит раздел «что это не доказывает».**

Подробнее — `AGENTS.md`. Реестр утверждений — `CLAIMS.md`. Границы — `NOT-CLAIMED.md`.
Правила витрины и её обновления — `docs/README-POLICY.md` (чем обеспечивается и чем проверяется — там же).
````

### Артефакт 2 — `docs/README-POLICY.md`

````markdown
# README-POLICY — контракт витрины

Дата: 06.12.2026. Область: `README.md` корня и README частей `parts/*`.
Статус: правила владельца; ослабление любого порога — только ADR (правило 2 `AGENTS.md`).

README — **витрина** `CLAIMS.md` и артефактов, а не источник утверждений. Всё, что витрина
показывает, обязано иметь владельца (claim ID), способ проверки (команда) и границу
(«чего это не доказывает»). Прецеденты, из которых выведен контракт: F-0094 (собственный
README не проходил собственную мерку: 7 чисел, 0 команд), дрейф прозы 41/35 гейтов,
32/33 проб, 383/374 утверждений, 0.58/0.59 strict при зелёном гейте README.

## Правила

| # | правило | чем обеспечивается (how) | чем проверяется (check) |
|---|---|---|---|
| R0 | Новое утверждение сначала в `CLAIMS.md`, потом на витрине. Витрина не вводит claims | строка реестра: тип, команда, артефакт, ожидание | гейты `утверждения`, `утверждения-проверка` |
| R1 | Скелет обязателен: Статус, Идея, Что уже работает, Где мы сейчас, Как проверяется, Быстрый старт, Чего это не доказывает, Структура, Куда движемся, Три правила. Раздел границ ≥3 пунктов | шаблон — новый `README.md` | `readme_check.py` (S) |
| R2 | У числа один источник. Метрики, у которых есть строка в блоке `numbers`, в прозе и таблицах **не дублируются** — ссылка на блок. Остальные числа — с командой в той же строке и владельцем в `CLAIMS.md`. Исторические числа — только со снимок-маркером («снимок», «было/стало», дата ДД.ММ.ГГГГ) и артефактом | блок `<!-- numbers:begin/end -->`, колонка «проверка» в таблицах | гейт README (`readme_numbers.py`), `readme_check.py` (D) |
| R3 | Число без команды — не результат (правило репозитория №1). Числа-метрики в прозе — с командой в той же строке или ±2 строки | команда рядом с числом | `readme_check.py` (M); `verify_repo.py .` — доля ≥ **0.90** |
| R4 | Знаменатель объявлен: «всего» ≠ «оценено в auto» ≠ «активных». Число без области — дефект формулировки | подпись области у числа/в артефакте; сверка 41 (контуры) vs 35 (артефакт) — задача T4 | гейт `области приборов`, ревью |
| R5 | Границы не удаляются молча: «Чего это не доказывает» и `NOT-CLAIMED.md` растут или переезжают с кодом (NC-/F-/ADR) | перенос только через реестр | `readme_check.py` (S), гейты `документы`, `рецензии` |
| R6 | Команды витрины исполнимы в чистом клоне (`--profile auto`) или явно помечены «живая среда»; N/A печатается с причиной | колонка «проверка», fenced-команды | `readme_check.py` (C), гейты auto |
| R7 | Обновление — в том же коммите, что и факт (таблица триггеров ниже) | триггеры + гейты CI на push | CI `gates.yml` |
| R8 | Русский — основной язык. EN-блок — перевод питча без новых утверждений; About репозитория синхронен питчу | EN-блок помечен «translation; Russian authoritative» | ревью (judgment) |
| R9 | Части `parts/*`: мини-скелет (питч, статус, границы, чем проверяется, отношение к харнессу); таблица частей генерируется из `parts/MANIFEST.json` | шаблон ниже; генератор — задача T6 | сверка с MANIFEST (задача → гейт) |
| R10 | Прибор витрины имеет негативные контроли; новый гейт регистрируется в областях приборов и получает пробу гейта | `--self-test`, disposable copies | `readme_check.py --self-test`, `gate_probe.py` |

## Порог мерки (предрегистрация, объявлен ДО прогона 06.12.2026)

- Прибор: `bin/verify_repo.py` v0.2.0, строгий счёт (число + единица), команда в строке или ±2.
- Порог: доля ≥ **0.90**. Взят не 1.0 как малый допуск на законные формы (цитаты рубрики);
  ослабление — только ADR. Область мала, когда метрики перенесены в блок: это печатается
  честно («измерять нечего — не 100%»), дрейф тогда закрывают гейт README и правило D.
- Негативные контроли: `--self-test` (10 кейсов) + прогон на старом README обязан краснеть.

## Триггеры обновления

| событие | что обновить | команда | гейт |
|---|---|---|---|
| изменился claim | `CLAIMS.md`; если витринный — прозу README | `python bin/verify_claims.py --fast` | утверждения |
| новые прогоны/метрики | блок чисел | `audit.py`; `judge_metrics.py`; `gate_probe.py`; `readme_numbers.py --fix` | README |
| добавлен/переименован гейт | контуры, области, проба, блок чисел | `hs.py gates`; `instrument_domains.py`; `readme_numbers.py --fix` | области приборов |
| новый инструмент | таблица инструментов, policy/registry | `policy.py --check`; `closure_probe.py` | политика |
| релиз | Статус, About, release notes | `verify_repo.py .`; `readme_check.py` | витрина |
| находка F-xxxx | «Чего это не доказывает» / `NOT-CLAIMED.md` | `readme_check.py` | витрина |
| переименован скрипт | команды README | `readme_check.py` | витрина |

## Роли

- **coder**: правит README в одном коммите с кодом; не ослабляет пороги.
- **exper**: обновляет артефакты и блок чисел (`readme_numbers.py --fix`), не прозу.
- **main/ver**: ревью витрины перед релизом; сверяет знаменатели и границы.
- **owner**: пороги, публикация (зоны A/B/C по `docs/PUBLICATION-POLICY.md`), EN-питч.

## Мини-скелет README части (`parts/<имя>/README.md`)

1. Питч ≤3 строк: что за ячейка, какую границу объявляет.
2. Статус: исследование/продукт, коммит из `parts/MANIFEST.json`.
3. Чем проверяется: команда + артефакт (или честно «проверок нет»).
4. Чего это не доказывает: ≥2 пункта.
5. Отношение к харнессу: что мост должен доказать, чтобы связать.

## Что этот контракт НЕ закрывает

- Истинность прозы: прибор проверяет форму (команда рядом, совпадение с блоком), не смысл.
- Таблицы мерка `verify_repo` не судит; их закрывают R0/R2 и колонка «проверка».
- `parts/` — чужая published-поверхность (NC-023); сканер секретов и этот прибор её не судят.
- Дрейф ловится в известных формах (гейты/пробы/утверждения/покрытие), не в произвольной фразе.
````

### Артефакт 3 — `bin/readme_check.py` (прогнан ревизией: 10/10 контролов, старый README → 9 дефектов, новый → 0)

````python
#!/usr/bin/env python3
"""readme_check — витрина под контрактом (docs/README-POLICY.md).

Зачем: гейт README сверяет блок чисел с артефактами, но проза вокруг блока дрейфовала
(41/35 гейтов, 32/33 проб, 383/374 утверждений — ревизия витрины 06.12.2026), а собственный
README не проходил собственную мерку verify_repo (F-0094: 7 чисел, 0 команд рядом).
Прибор закрывает класс «проза витрины разошлась с источником» и применяет мерку к себе.

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
Что читает: только README.md корня. Таблицы мерка verify_repo не судит — дрейф метрик
в таблицах ловится правилом D; ссылки и указатели проверяют gate_links/pointers, не этот прибор.
Что НЕ делает: не запускает проверки-источники, не судит истинность прозы, не проверяет parts/.

    python bin/readme_check.py                  # проверить (rc=1 при дефекте)
    python bin/readme_check.py --root <dir>     # другой корень (disposable copy)
    python bin/readme_check.py --self-test      # негативные контроли прибора
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = chr(96) * 3
THRESHOLD = 0.90  # порог объявлен ДО прогона (docs/README-POLICY.md, 06.12.2026); ослабление — только ADR
BEGIN = "<!-- numbers:begin -->"
END = "<!-- numbers:end -->"
REQUIRED = ("Статус", "Идея", "Что уже работает", "Где мы сейчас", "Как проверяется",
            "Быстрый старт", "Чего это не доказывает", "Структура репозитория",
            "Куда движемся", "Три правила этого репозитория")
SNAPSHOT = re.compile(r"снимок|было|стало|историческ|\d{2}\.\d{2}\.\d{4}", re.I)
METRIC = re.compile(r"гейт|проб|утверждени|теорем|покрыти|инструмент|тест|задач", re.I)
SCRIPT = re.compile(r"^\s*(?:python|python3|pwsh|node|bash|sh)\s+([^\s#]+)")
REPO_PATH = re.compile(r"^(?:bin|core-rs|plugin|tests|proofs|lab|accept)/")


def load_module(root: Path, rel: str):
    """Исполнить source bytes прибора из root (не кэш другого checkout), без .pyc."""
    path = root / rel
    data = path.read_bytes()
    name = "_readme_check_" + rel.replace("/", "_").replace(".", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


def visible_lines(text: str):
    """(номер, строка, is_table) вне кода и вне блока чисел."""
    out, in_code, in_block = [], False, False
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith(FENCE):
            in_code = not in_code
            continue
        if BEGIN in line:
            in_block = True
        if not in_code and not in_block:
            out.append((i, line, s.startswith("|")))
        if END in line:
            in_block = False
    return out


def block_values(text: str) -> dict:
    vals = {}
    if BEGIN in text and END in text:
        body = text.split(BEGIN, 1)[1].split(END, 1)[0]
        for line in body.splitlines():
            m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", line.strip())
            if m and m.group(1) != "показатель" and not set(m.group(1)) <= {"-", " "}:
                vals[m.group(1)] = m.group(2)
    return vals


def check_skeleton(text: str) -> list[str]:
    problems = []
    for req in REQUIRED:
        if not re.search(r"^##\s+" + re.escape(req) + r"\s*$", text, re.M):
            problems.append(f"скелет: нет обязательного раздела «{req}»")
    m = re.search(r"^##\s+Чего это не доказывает\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if m:
        bullets = [l for l in m.group(1).splitlines()
                   if l.strip().startswith("- ") and len(l.strip()) > 20]
        if len(bullets) < 3:
            problems.append("скелет: раздел границ пуст или декоративен (<3 пунктов)")
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.find(BEGIN) > text.find(END):
        problems.append("скелет: блок чисел numbers:begin/end отсутствует или повреждён")
    return problems


def _num_eq(a: str, b: str) -> bool:
    try:
        return float(a) == float(b)
    except ValueError:
        return a.strip() == b.strip()


def check_drift(text: str, vals: dict) -> list[str]:
    """D: метрика в прозе/таблице расходится с блоком чисел (снимки освобождены)."""
    problems = []
    pats = [
        (re.compile(r"(\d+)\s+гейт\w*"), "гейтов", lambda m: m.group(1)),
        (re.compile(r"(\d+)\s+утверждени\w*"), "утверждений", lambda m: m.group(1)),
        (re.compile(r"(\d+)\s+из\s+(\d+)\s+оценённых"), "проб гейтов",
         lambda m: f"{m.group(1)} из {m.group(2)}"),
        (re.compile(r"строг\w*\s+покрыти\w*[^0-9\n`]{0,24}(\d+(?:\.\d+)?)"),
         "строгое покрытие", lambda m: m.group(1)),
        (re.compile(r"\bstrict[^0-9\n`]{0,24}(\d+(?:\.\d+)?)", re.I),
         "строгое покрытие", lambda m: m.group(1)),
    ]
    for i, line, _is_table in visible_lines(text):
        if SNAPSHOT.search(line):
            continue
        for pat, key, extract in pats:
            expected = vals.get(key)
            if not expected or expected == "?":
                continue
            for m in pat.finditer(line):
                found = extract(m)
                if key in ("покрытие", "строгое покрытие"):
                    try:
                        if float(found) > 1.0 and "%" not in line:
                            continue
                    except ValueError:
                        pass
                if not _num_eq(found, expected):
                    problems.append(
                        f"дрейф L{i}: «{found}» против блока «{key} = {expected}» — "
                        "перенеси в блок или помечь снимком")
        low = line.lower()
        if "покрыти" in low and "строг" not in low and "strict" not in low:
            expected = vals.get("покрытие")
            if expected and expected != "?":
                for m in re.finditer(r"покрыти\w*[^0-9\n`]{0,24}(\d+(?:\.\d+)?)", line, re.I):
                    try:
                        if float(m.group(1)) > 1.0 and "%" not in line:
                            continue
                    except ValueError:
                        pass
                    if not _num_eq(m.group(1), expected):
                        problems.append(f"дрейф L{i}: покрытие «{m.group(1)}» против блока «{expected}»")
    return problems


def check_commands(root: Path, text: str) -> list[str]:
    """C: команды в fenced-блоках ссылаются на существующие скрипты репозитория."""
    problems, in_code = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith(FENCE):
            in_code = not in_code
            continue
        if not in_code:
            continue
        m = SCRIPT.match(line)
        if m:
            target = m.group(1)
            if REPO_PATH.match(target) and not (root / target).exists():
                problems.append(f"команда L{i}: скрипт не найден: {target}")
    return problems


def check_prose(root: Path, text: str) -> list[str]:
    """M+Y: числа-метрики в прозе — с командой рядом; собственная мерка verify_repo >= порога.

    Область мерки мала, когда метрики перенесены в блок чисел: это честно печатается.
    Дрейф тогда закрывают гейт README (блок == артефакты) и правило D (проза == блок).
    """
    problems = []
    vr = load_module(root, "bin/verify_repo.py")
    lines = text.splitlines()
    for i, line, is_table in visible_lines(text):
        s = line.strip()
        if is_table or s.startswith(("[!", "#", ">")) or SNAPSHOT.search(line):
            continue
        if not METRIC.search(line) or not vr.NUMBER.search(line):
            continue
        nb = [lines[j - 1] for j in range(max(1, i - 2), min(len(lines), i + 2) + 1) if j != i]
        if not vr.has_command(line, nb):
            problems.append(f"число-метрика L{i} без команды рядом (правило 1): {s[:80]}")
    data = vr.analyse(root)
    total, share = data.get("total", 0), data.get("share")
    if total == 0:
        print("[note] мерка: чисел с единицей в прозе нет — измерять нечего (это не «100%»); "
              "дрейф закрывают блок чисел и правило D")
    elif share is None or share < THRESHOLD:
        problems.append(f"мерка F-0094: доля чисел с командой {share} < порога {THRESHOLD} (чисел {total})")
    else:
        print(f"[note] мерка: чисел {total}, с командой {data['with_command']}, "
              f"доля {share} (порог {THRESHOLD})")
    return problems


def problems(root: Path) -> list[str]:
    """API для гейта: список дефектов витрины; пусто — проверено и чисто."""
    root = Path(root)
    readme = root / "README.md"
    if not readme.exists():
        return ["нет README.md"]
    if not (root / "bin" / "verify_repo.py").exists():
        return ["нет bin/verify_repo.py — мерка недоступна (fail-closed)"]
    text = readme.read_text(encoding="utf-8")
    vals = block_values(text)
    return (check_skeleton(text) + check_drift(text, vals)
            + check_commands(root, text) + check_prose(root, text))


def _mini_text() -> str:
    rows = ["# mini", "",
            "## Статус", "- релиз есть, ноль пользователей", "",
            "## Идея", "текст идеи", "",
            "## Что уже работает", "| слой | проверка |", "|---|---|",
            "| гейты | `python bin/ok.py` |", "",
            "## Где мы сейчас", BEGIN,
            "| показатель | значение |", "|---|---|",
            "| утверждений | 374 |", "| покрытие | 1.0 |",
            "| строгое покрытие | 0.59 |", "| гейтов | 35 |",
            "| проб гейтов | 33 из 33 |", END, "",
            "## Как проверяется", "текст проверок", "",
            "## Быстрый старт", FENCE, "python bin/ok.py", FENCE, "",
            "## Чего это не доказывает",
            "- не продукт: ноль пользователей и ноль чужих прогонов",
            "- не полная изоляция: это не защита от целевого обхода",
            "- уровень C не доказан: замыкание измеряется, не доказывается", "",
            "## Структура репозитория", "bin/ ok.py", "",
            "## Куда движемся", "- 6 теорем в Lean (`python bin/ok.py`)", "",
            "## Три правила этого репозитория", "1. число без команды — не результат", ""]
    return "\n".join(rows)


def _mini_root(tmp: Path, text: str) -> Path:
    (tmp / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "bin" / "verify_repo.py", tmp / "bin" / "verify_repo.py")
    (tmp / "bin" / "ok.py").write_text("", encoding="utf-8")
    (tmp / "README.md").write_text(text, encoding="utf-8")
    return tmp


def self_test() -> int:
    """Негативные контроли: подложенный дефект обязан быть пойман; чистое — не краснеть."""
    results = []
    base = _mini_text()

    def case(name, mutate, predicate, drop_vr=False):
        with tempfile.TemporaryDirectory(prefix="readme-check-") as td:
            tmp = Path(td)
            text = mutate(base)
            root = _mini_root(tmp, text)
            if drop_vr:
                (root / "bin" / "verify_repo.py").unlink()
            probs = problems(root)
            results.append((predicate(probs), f"{name}: {len(probs)} дефектов"))

    case("чистая витрина не краснеет (положительный контроль)", lambda t: t, lambda p: p == [])
    case("нет раздела границ", lambda t: t.replace("## Чего это не доказывает", "## Границы"),
         lambda p: any("нет обязательного раздела" in x for x in p))
    case("раздел границ декоративен",
         lambda t: t.replace("- не продукт: ноль пользователей и ноль чужих прогонов\n"
                             "- не полная изоляция: это не защита от целевого обхода\n"
                             "- уровень C не доказан: замыкание измеряется, не доказывается", "- ок"),
         lambda p: any("декоративен" in x for x in p))
    case("проза расходится с блоком (41 против 35)",
         lambda t: t.replace("## Идея", "У нас 41 гейтов сейчас.\n\n## Идея"),
         lambda p: any("дрейф" in x for x in p) and any("без команды" in x for x in p))
    case("таблица расходится с блоком (32 из 32 против 33 из 33)",
         lambda t: t.replace("## Как проверяется", "| пробы | 32 из 32 оценённых |\n\n## Как проверяется"),
         lambda p: any("дрейф" in x for x in p))
    case("исторический снимок освобождён (положительный контроль)",
         lambda t: t.replace("## Идея", "снимок 01.01.2026: 41 гейтов\n\n## Идея"),
         lambda p: not any("дрейф" in x for x in p))
    case("команда ссылается на несуществующий скрипт",
         lambda t: t.replace("python bin/ok.py\n" + FENCE, "python bin/ok.py\npython bin/ghost.py\n" + FENCE),
         lambda p: any("скрипт не найден" in x for x in p))
    case("число-метрика без команды (5 тестов)",
         lambda t: t.replace("## Идея", "5 тестов без команды.\n\n## Идея"),
         lambda p: any("без команды" in x or "F-0094" in x for x in p))
    case("блок чисел повреждён", lambda t: t.replace(BEGIN, ""),
         lambda p: any("блок чисел" in x for x in p))
    case("мерка недоступна — fail-closed", lambda t: t,
         lambda p: any("мерка недоступна" in x for x in p), drop_vr=True)

    for ok, msg in results:
        print(f"[{'ok' if ok else 'FAIL'}] {msg}")
    return 0 if all(ok for ok, _ in results) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="витрина README под контрактом")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--self-test", action="store_true", help="негативные контроли прибора")
    args = ap.parse_args(argv if argv is not None else sys.argv[1:])
    if args.self_test:
        return self_test()
    probs = problems(Path(args.root))
    if probs:
        print(f"[FAIL] витрина: {len(probs)} проблем")
        for p in probs[:30]:
            print("   -", p)
        return 1
    print("[ok] витрина: скелет, числа, команды, мерка")
    return 0


if __name__ == "__main__":
    sys.exit(main())
````

### Артефакт 4 — `docs/README-ROLLOUT.md` (внедрение: T1–T6, критерии приёмки)

````markdown
# README-ROLLOUT — внедрение контракта витрины

Дата: 06.12.2026. Основание: `docs/README-POLICY.md`. Правило 0 `AGENTS.md`: перед новым
механизмом — `python bin/hs.py refs search "README дрейф проза"`; если класс уже покрыт
гейтами `живые числа`/`документы` — расширить существующий, не плодить второй прибор.

## Что уже проверено (песочница, 06.12.2026)

- `readme_check.py --self-test`: 10/10 (8 негативных пойманы, 2 позитивных не краснеют).
- На реконструкции прозы текущего README: 9 дефектов — дрейф 41/35, 32/33, 383/374, 0.58/0.59,
  числа без команд, мерка F-0094 доля 0.0 (7 чисел, 0 команд — совпало с записью F-0094).
- На прозе нового README: 0 дефектов, мерка доля 1.0.
- Ложное срабатывание прибора найдено и исправлено: ID `F-0088` захватывался как значение
  покрытия; закрыто исключением backtick из зазора + стражем «покрытие ≤ 1.0».
- Финальные прогоны — на дереве владельца (WSL); эта запись не заменяет их.

## T1 — coder: положить артефакты одним коммитом

Файлы: `README.md` (замена), `docs/README-POLICY.md`, `bin/readme_check.py`, этот файл.
Коммит один: витрина ссылается на прибор, прибор на витрину — порознь гейты краснеют.

    python bin/readme_check.py --self-test     # ожидается 10/10, rc=0
    python bin/readme_check.py                 # на новом README rc=0
    python bin/readme_numbers.py --fix         # блок чисел из артефактов этой машины
    python bin/readme_numbers.py               # сверка, rc=0

## T2 — coder: гейт «витрина» в bin/hs.py (контур B)

Добавить функцию рядом с `gate_readme_numbers`:

    def gate_readme_policy(root: Path) -> list[str]:
        """Витрина под контрактом: скелет README, проза не расходится с блоком чисел,
        числа-метрики с командой рядом (собственная мерка verify_repo, F-0094),
        команды ссылаются на существующие скрипты.
        Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
        """
        try:
            mod = load_gate_module(root, "bin/readme_check.py")
        except Exception as exc:  # noqa: BLE001
            return [f"проверка витрины недоступна: {type(exc).__name__}: {exc}"]
        return mod.problems(root)

Зарегистрировать в `gate_circuits()` сразу после `("README", gate_readme_numbers)`:

        ("витрина", gate_readme_policy),

Обязательные сопутствующие шаги (контракты репозитория):
- `research/instrument-domains.json`: объявить область нового гейта (`bin/instrument_domains.py`,
  сверить дрейф живым пересчётом — гейт `области приборов`).
- Экзамен recall (`bin/gate_recall.py`): имена контуров дословны — назначить ловца новому гейту.
- Проба гейта (`bin/gate_probe.py`): добавить пробу по образцу существующих — подложить
  «41 гейтов» в прозу при блоке 35, гейт обязан покраснеть; откат байт-в-байт.
- Число гейтов изменится → `python bin/audit.py` → `python bin/readme_numbers.py --fix`.

    python bin/hs.py gates --profile auto      # гейт «витрина» ok, N/A с причиной как раньше
    python bin/hs.py gates --circuit b

## T3 — coder: CI и selftest

В `.github/workflows/gates.yml`, job `selftest`, добавить шаг (блокирующий):

      - name: Витрина README (негативные контроли прибора)
        run: python bin/readme_check.py --self-test

Job `gates` уже гоняет `hs.py gates --profile auto` — гейт «витрина» попадёт туда сам.
Дополнительно: suite в `tests/test-manifest.json` по образцу существующих
(id `readme_check_selftest`, команда `python bin/readme_check.py --self-test`),
чтобы `hs.py selftest` и `test_manifest.py --check` видели покрытие.

## T4 — exper/main: сверить знаменатели (не угадывать)

`gate_circuits()` содержит 19+22=41 гейт; артефакт `audit-report.txt` даёт «гейтов: 35».
Гипотезы: (а) 35 = оценено в auto-профиле (41 − N/A), (б) артефакт устарел. Не выбирать
правдоподобную — исполнить:

    python bin/hs.py gates --profile auto      # строка «оценено X из Y; N/A …»
    python bin/audit.py                        # что считает audit-report
    python bin/readme_numbers.py               # блок == артефакт

Если области разные — подписать обе в артефакте/CLAIMS («всего 41; оценено 35 в auto»),
если дрейф — обновить артефакт и блок. Результат — claim типа measurement с командой.

## T5 — ver: закрыть F-0094 квитанцией

    python bin/verify_repo.py . --out research/verify
    python bin/verify_repo.py . --json         # доля >= 0.90

Запись в `lab/failures/F-0094.md`: было 7/0 (доля 0.0), стало <из квитанции>, команда сверки,
sha256 входа. Claim в `CLAIMS.md` (тип measurement). Строку в «Чего это не доказывает»
про мерку оставить: она читает только прозу — это граница прибора, не долг.

## T6 — coder (потом): части

Таблица частей в `parts/README.md` генерируется из `parts/MANIFEST.json` (коммиты/размеры
сейчас расходятся с манифестом: VecDHT 750 vs 764). Мини-скелет README части — в POLICY R9.
Сначала справочник: `python bin/hs.py refs search "генерация таблицы из манифеста"`.

## Правило 9 для AGENTS.md (патч)

    9. **Витрина под контрактом.** README — витрина CLAIMS.md и артефактов, не источник
       утверждений. Метрики из блока чисел в прозе не дублируются; у каждого числа рядом
       команда; границы не удаляются молча. Правила — `docs/README-POLICY.md`.
       how: скелет + блок numbers + колонка «проверка» в таблицах.
       check: `python bin/readme_check.py` (гейт «витрина»), `python bin/readme_numbers.py`.

## Критерии приёмки (объявлены до прогонов)

1. `readme_check.py --self-test` → 10/10, rc=0.
2. `readme_check.py` на СТАРОМ README → FAIL (негативный контроль на реальном дефекте).
3. После T1–T3: `readme_check.py` rc=0; `verify_repo.py .` доля ≥ 0.90; квитанция в git.
4. `hs.py gates --profile auto` зелёный; гейт «витрина» оценён (не N/A); области приборов
   обновлены; проба нового гейта ловит подложенный дефект.
5. CI зелёный; F-0094 закрыт записью с квитанцией; знаменатель 41/35 подписан (T4).
6. Порог 0.90 не ослаблялся; любое ослабление — ADR.
````

## Очередь и дисциплина

- Задача №45 VITRINA-R1 (волна D-расширение «честная семантика витрины»); очередь — после
  №16 ADMIT-R1, если владелец не переупорядочит.
- Prereg ДО кода (schema 2, baseline = зелёный HEAD на момент старта среза).
- Прогон T1 — только на дереве владельца (WSL/WINGPY): `readme_numbers.py --fix` пересоберёт
  блок под текущее дерево (числа досье — снимок ревизии).
- Числа, которые изменятся: гейтов (гейт «витрина» +1 в контуре B), манифест (+1 suite),
  claims (+measurement T4/T5), coverage, README-блок.
