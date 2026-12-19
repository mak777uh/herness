# Разработка и проверки

Здесь — полный набор команд и подробности проверок. В [README](../README.md) оставлен только путь пользователя и минимальный вход.

## Требования

- Python 3.12+ и `pip install jsonschema`; CI гоняет 3.13. На более старом Python прибор отказывает поимённо кодом `PYTHON_TOO_OLD` (host-only, fail-closed), а не падает синтаксисом.
- Для живой комнаты: Windows x64, WSL2 с Ubuntu, QEMU в `C:\Program Files\qemu`, PowerShell 7, Python.
- Ключи провайдера лежат **вне репозитория**; скрипты читают их в рантайме, значение не попадает в контекст и git.

## Быстрый вход

```bash
pip install jsonschema
python bin/hs.py gates --profile auto
python bin/audit.py
python bin/readme_check.py
python bin/readme_numbers.py
```

`auto` (по умолчанию) — для чистого клона и CI: гейты, которым нужны `runs/` или `core-rs/target/` (этих каталогов нет в git), печатаются как **N/A с причиной** и считаются отдельно, а не молча пропускаются. `full` считает отсутствие данных провалом — он для машины, где есть журналы прогонов и собранное ядро:

```bash
python bin/hs.py gates --profile full
```

## Основные команды

```bash
python bin/hs.py gates --profile auto      # все гейты, два контура
python bin/audit.py                        # повторяемый аудит: числа, долги, инварианты
python bin/policy.py --check               # политика: четыре проверки
python bin/policy_sync.py                  # политика в коде против файла
python bin/closure_probe.py                # код против объявленного замыкания
python bin/kernel_audit.py                 # аудит стен ядра
python bin/gate_probe.py --profile full    # полный набор проб гейтов
python bin/judge_metrics.py                # pass@1, pass^2, ложное «готово»
python bin/readme_numbers.py --fix         # пересобрать блок чисел README из артефактов
python bin/readme_check.py                 # витрина: скелет, числа, команды, мерка
python bin/lean_check.py                   # формальная проверка политики в Lean
python bin/bridge_lean.py --check          # формальная проверка моста
python bin/policy_diff.py                  # сверка Rust и Lean
python bin/refusal_codes.py --list         # коды отказа
```

Обычный `gates` не запускает mutation probes и не перезаписывает probe-report. Отрицательные контроли запускаются явно через `python bin/gate_probe.py`; флаг `--no-probes` сохранён только для совместимости старых команд. W11/E-0087 закрыт: root передаётся явно, validators исполняют только source bytes, FAST claims и probes идут в disposable copies, tracked-ignored исключаются fail-closed; lock/unknown/all-N/A и cleanup сохраняют первичную ошибку. Реальный snapshot сверяется побайтово (bytes/mtime/status); cleanup после SIGKILL/power loss не заявляется.

## Что проверяет каждый прибор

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

## CI

CI гоняет семь job'ов: гейты (`auto`), `verify_claims --fast`, selftest, admission/test-only репетицию, Rust-тесты ядра, плагин кадров HSJ2 и Lean (`python bin/lean_ci_negative.py --run`). Граница Lean-джобы: агрегат `Proofs` обязан собрать, четыре негатива (`Proofs.Negative`, `Proofs.BridgeNegative`, `Proofs.PartBridgeNegative`, `Proofs.CompositionNegative`) — обязаны упасть с инверсией exit-кода; аксиомы теорем — host-only (`lean_wsl`), вне CI.

Чего CI не проверяет: живые прогоны (нужны VPN, ключи и Chrome), QEMU-комнату и production activation; Rust проверяется тестами крейта и отдельными smoke targets, но не всем живым контуром комнаты.

## Живая среда

```powershell
python bin/bridge.py                    # хост-мост к модели
python bin/build_room.py --build        # собрать образ комнаты по манифесту
pwsh core-rs/run.ps1
pwsh core-rs/accept-run.ps1 -Mode loop-bridge -Kernel vmlinuz-own-hardened2 -Net -Criteria accept/room-smoke.json
pwsh core-rs/crash-resume.ps1 -KillAfterSec 30
```

Токен моста скрипты читают в рантайме из файла вне репозитория; значение не попадает в контекст и git. `guestfwd`/`restrict=on` на Windows канал не поднимает (`F-0084`) — **Windows-uid не является сетевой границей**; SSRF-фильтр и проверка адреса — defense-in-depth, а не замена границе (NC-017/NC-018). Сетевые S4-ворота остаются закрытыми; см. [ARCHITECTURE.md](ARCHITECTURE.md#два-субстрата-и-verified-on-для-граничных-утверждений).

## herness verify (первый внешний инструмент)

Отвечает на один вопрос о **чужом** репозитории: какие числа в README можно воспроизвести.

```bash
python bin/verify_repo.py https://github.com/microsoft/markitdown --out research/verify
```

Выход: `<имя>.md` (отчёт), `<имя>.json` (машинный), `<имя>.receipt.json` (квитанция: sha256 входа, версия инструмента, команда сверки). Читается только проза README: таблицы, бейджи, код и `docs/` не разбираются, и это написано в каждом отчёте. Отчёты по пяти репозиториям — `research/verify/INDEX.md`. К себе мерка применяется тем же прибором: `python bin/verify_repo.py .`; порог объявлен в `docs/README-POLICY.md`.

## Что дало сдвиг

Каждое — с замером, а не с верой; снимки «было/стало» исторические, текущие значения — в блоке чисел README.

| что | было | стало |
|---|---|---|
| петля по информации (тот же вызов + тот же результат) | 84 % прогонов без исхода | застой останавливает прогон с причиной |
| правило «сколько разных — бери из N» | задача не решалась, 19 шагов | решена за 3 шага |
| правило «собери ответ из нескольких результатов» | цепочка не решалась | решена за 6 шагов из 20 |
| поиск | регистрозависимый, окно 160 символов | регистронезависимый, окно сдвигается к совпадению |
| пробы гейтов | 2 из 28 | полный набор оценённых — в блоке чисел |

## Связанные документы

- [README-POLICY.md](README-POLICY.md) — контракт витрины и правила обновления.
- [README-FORMAT.md](README-FORMAT.md) — формат, порядок и ритм README.
- [RELEASE-FORMAT.md](RELEASE-FORMAT.md) — формат релизных примечаний.
- [ARCHITECTURE.md](ARCHITECTURE.md) — техническая карта.
- [ASSESSMENT.md](ASSESSMENT.md) — честная внешняя оценка и потолок дизайна.
- `CLAIMS.md`, `NOT-CLAIMED.md`, `AGENTS.md` — реестры и правила.
