# RECOVERY — защищённое ядро, аварийный контур и «харнесс всегда отвечает» (D-83)

**Владелец (15.12.2026):** «Интерфейс кастомизированный, но важно, чтобы было защищённое ядро, которое нельзя модифицировать или можно аккуратно; чтобы мы не уронили харнесс и не смогли его потом запустить, чтобы отремонтировать поломку. Нужна система, которая в любом случае запустит минимальный вариант агента, который сможет всё поправить. Чтобы харнесс всегда запускался и как-никак отвечал. Оболочка. А то агент что-то модифицировал, перезапустил — циклическая ошибка, всё падает, и пользователю придётся запускать другого агента в другом харнессе, чтобы всё починить. Добавь в план.»

## 1. Инварианты (что должно быть всегда)

1. **Recovery-first:** при поломке UI/расширений/конфигурации/комнаты/агента/модели харнесс всё равно запускает **минимальную оболочку**, которая отвечает и позволяет восстановить систему **без другого харнесса**.
2. **Неубиваемое ядро:** launcher/rescue/updater/health-состояние/owner-auth — **отдельный защищённый слой**, не в зоне записи агента и обычных UI-расширений. Изменения — только owner-signed/owner-approved обновлением; атомарно, с откатом.
3. **Кастомизация — в песочнице:** UI-модули, темы, расширения, промпты, агентские настройки/память — отдельный writable-слой; его поломка не мешает запуску ядра; расширения можно отключить/откатить.
4. **Никаких бесконечных циклов:** внешний watchdog считает падения/неуспешные старты; после порога — **safe mode**, без автоматического повторения того же сломанного пути; счётчик/лог вне изменяемого дерева.
5. **Последняя рабочая версия (LKG):** staging + проверка + атомарное переключение; сохраняются несколько версий ядра/конфигурации/UI/расширений; откат в один шаг; данные/история не удаляются.
6. **Минимальный агент:** в safe mode доступен **rescue-агент** с минимальным набором действий: диагностика, чтение логов/состояния, объяснение поломки, предложение/выполнение только owner-одобренных ремонтных действий (rollback, disable extension, restore snapshot, reset config). Должен работать в максимально узком контуре; если модель/ключ/сеть недоступны — остаётся **детерминированная rescue-оболочка** с командами и понятным текстом (агент не обязателен для элементарного ремонта).
7. **Owner break-glass:** локальный owner-only путь восстановления (отдельный ярлык/команда/безопасный режим при старте, owner-подпись/пароль) — недоступен агенту; позволяет откатить/выключить self-modification/вернуть LKG. Не требует внешнего DSH.
8. **Аудит и правда:** rescue-действия и причины пишутся в отдельный неизменяемый журнал; статусы честные; «починил» — только после проверки; неудачный ремонт не маскируется.
9. **Безопасность не ослабляется:** rescue не обходит S13/стены/allowlist; write/shell остаются owner-gated; rescue-агент не получает новых прав; ключи/секреты не печатаются и не копируются в rescue-слой.

## 2. Уровни запуска

| Уровень | Когда | Что запускается | Что доступно |
|---|---|---|---|
| **L0 Normal** | health OK, обновление валидно | обычный hernessd/room/UI/расширения | всё по грантам |
| **L1 Safe mode** | N неуспешных стартов/ошибка конфигурации/UI/расширения | защищённый launcher + минимальная оболочка; расширения/кастомный UI/проблемный профиль отключены; LKG-конфиг | диагностика, rescue-команды, owner-одобренный минимальный агент |
| **L2 Rescue** | не поднимается комната/модель/провайдер/UI | launcher + rescue CLI/консоль + диагностика; модель опционально | rollback, disable extension, restore snapshot, backup/repair, чтение логов |
| **L3 Offline/Reinstall** | повреждён бинарь/диск/ядро | отдельный установщик/восстановление из подписанного архива | данные/история сохраняются; последняя рабочая версия |

Переходы: L0→L1/L2 по watchdog/health-проверке; L1→L0 только после успешной проверки/ремонта; L1/L2→L3 по явной команде владельца. Автоматический возврат в L0 — только после прохождения health-check и с owner-одобрением, если менялись защищённые слои.

## 3. Что именно защищено (trust boundary)

**Не может менять агент/UI-расширение (даже при обычных правах):**
- launcher и rescue-бинарь/скрипты (подписанный манифест, контроль хешей);
- updater/rollback/LKG-указатели и здоровье-счётчики;
- owner-публичный ключ/политику допуска (owner ceremony S13 — переиспользовать);
- журнал recovery-событий (append-only/отдельный файл/каталог);
- системные пути запуска/ярлык восстановления.

**Может менять (в отдельном слое, с версией и откатом):**
- UI-темы/модули/расширения/раскладку (кастомизация — да);
- промпты/настройки модели/агента/память/пользовательские инструменты — в рамках выданных грантов;
- конфиги соединений/расписаний, если они не в защищённом ядре.

**Owner-only:** write/shell, бюджеты/финансы, лимиты ячеек, модель угроз, обновление ядра/rescue/updater, отключение защиты, break-glass.

## 4. Состав контура

1. **Stable launcher** (отдельный exe/скрипт вне обновляемого UI): проверяет подпись/хеши ядра и rescue; читает health-состояние; выбирает L0/L1/L2; никогда не запускает проблемный профиль в цикле; пишет причину.
2. **Защищённый core** (runtime/ядро/rescue-модули): обновляется только staged-пакетом с проверкой подписи/манифеста; активная версия не перезаписывается на месте; LKG хранится рядом.
3. **Watchdog/health:** дочерний процесс/сервис (Windows Task Scheduler/service или отдельный watchdog): crash-loop счётчик с окном, health-check (CLI readiness/room/ bridge), backoff, safe-mode триггер; состояние в `%LOCALAPPDATA%`/защищённом каталоге вне agent-writable зоны.
4. **LKG/backup:** снимки конфигурации/UI-расширений/настроек/памяти-метаданных; ротация; восстановление в один шаг; история/чаты не удаляются.
5. **Rescue shell/CLI:** `herness-rescue`/`herness-cli recover` (имя — решение реализации): команды `status`, `logs`, `last-error`, `safe-mode`, `rollback`, `disable-extension`, `list-lkg`, `restore-lkg`, `owner-auth`, `export-diagnostics`; понятный человеку вывод; без выхода в сеть по умолчанию.
6. **Rescue agent (minimal):** отдельный минимальный агент с фиксированным/system prompt и **только** rescue-инструментами; хост-сторона, не зависит от сломанной комнаты/UI; может читать диагностику/логи, предлагать и (после owner approval) выполнять repair-действия; не имеет write/shell, не может менять защищённое ядро/owner-auth; если модель/ключ недоступны — CLI остаётся.
7. **Owner break-glass:** ярлык/команда/удержание при старте; owner-аутентификация; доступ к LKG/отключению self-modification/сбросу; инструкция на случай, если UI не стартует; никакой зависимости от внешнего агента/DSH.

## 5. Кандидаты (научный выбор, D-76)

- **A. Deterministic rescue CLI + safe mode + LKG** (без LLM). Максимальная надёжность/офлайн/предсказуемость; агент не нужен для базового ремонта; но сложные поломки требуют человека.
- **B. A + минимальный rescue-агент** (хост-сторона, read/diagnose, owner-approved repair; модель через последний рабочий провайдер; без комнаты/UI). Владелец получает «минимального агента, который поправит»; A остаётся fallback при отказе модели/ключа/сети.
- **C. Отдельный «rescue harness»/параллельный рантайм** (своя комната/агент/UI). Максимальная автономия, но большой объём, дублирование, новые риски/ресурсы.
- **Рекомендация:** A обязательно; B — целевой минимум для «агент сам чинит с одобрения»; C — не сейчас (архив/пересмотр, если B не покрывает класс отказов). Внешние аналоги (safe mode/troubleshooting mode/восстановительные разделы ОС) — только паттерны, не копирование кода; исследование и prereg — в DISCOVERY/эксперименте.

## 6. Сценарии отказа (должны быть покрыты)

1. Агент/UI-расширение изменил конфиг → приложение падает при старте → safe mode, диагностика, откат LKG.
2. Ошибка в расширении/теме/UI-модуле → L1/L2, disable extension, нормальный запуск.
3. Комната/acc.img/ядро/initramfs повреждены/не собираются → rescue CLI/агент видят причину, предлагают пересобрать/откатить образ; при невозможности — L3/reinstall с сохранением истории.
4. Сломан ключ/провайдер/сеть/лимит → rescue остаётся работоспособным; подсказка владельцу; CLI без сети.
5. Циклический рестарт/watchdog-петля → после порога safe mode; не перезапускать тот же профиль; счётчик/причина; backoff.
6. Агент пытается изменить/удалить rescue/launcher/owner-ключ/LKG → отказ; запись в recovery-журнал; owner-уведомление.
7. Owner нажал break-glass → аутентификация → доступ к LKG/отключению/ремонту без внешнего харнесса.
8. Повреждён/удалён UI, но runtime жив → минимальный UI/CLI восстановления; можно запустить обычный UI после починки.
9. Битый/несовместимый пакет обновления → staged-проверка подписи/health не проходит, активация не происходит, остаётся LKG.
10. Диск/ОС/ключи потеряны — вне зоны гарантий; честно указать в limitations; backup/export.

## 7. Тесты/приёмка (future G6, D-83)

- **R1:** выключить/сломать расширение и кастомный UI → safe mode стартует, rescue отвечает; расширение отключается; нормальный запуск возвращается.
- **R2:** намеренно испортить конфиг/профиль/часть UI → launcher не падает, L1/L2; CLI даёт причину; откат LKG.
- **R3:** имитировать crash-loop (N падений) → watchdog → safe mode; нет бесконечного перезапуска; причина/счётчик в журнале.
- **R4:** сломать комнату (нет/битый acc.img/не стартует QEMU) → rescue-агент/CLI диагностируют; owner-approved repair/rollback/reinstall-с-историей.
- **R5:** отключить сеть/ключ → rescue CLI полностью работоспособен; rescue-агент честно сообщает, что модель недоступна; не выдумывает ремонт.
- **R6:** агент пытается записать в защищённое ядро/rescue/owner-ключ → отказ/аудит; S13/стены не ослаблены.
- **R7:** owner break-glass: без внешнего DSH/другого харнесса; аутентификация; ремонт; повторный L0 после health.
- **R8:** обновление сломанное → staging → отказ активации → LKG; без потери истории.
- **R9:** rescue-агент не получает новых прав/write/shell; rescue-действия owner-gated/аудит.
- **R10:** внешний шум/пользовательский сбой: полезный человеческий ответ без raw/циклов; `readme/STATUS/релизы` не ломаются.
- **Приёмка:** RED/GREEN (подложенные дефекты должны ловиться), запись `results/E-NNN-recovery/`, owner-приёмка; до неё статус **planned/in_progress**, не «работает».

## 8. Что уже есть и как встраивается

- `install.ps1`, `make_bundle.ps1`, release gate — staged-сборка/ассеты; нужен подписанный манифест/хеши и LKG.
- S13/owner ceremony/anchor/seed — owner-ключ/подпись/ownership уже есть; переиспользовать для защиты ядра/owner-auth; ключи вне git/агента.
- `herness-ui` и runtime разделены; UI — кастомизируемый слой; rescue не должен зависеть от UI.
- `herness-cli`/`room_ui`/`warm_room`/`build_room` — health-check и диагностика; rescue CLI может быть отдельным бинарём/режимом; watchdog — отдельный процесс/сервис.
- Текущие ограничения: write/shell выключены, self-extension ещё нет; это окно, чтобы построить защиту **до** того, как агент начнёт менять себя и до переезда владельца внутрь.
- Lab-контур (G0–G5, ISSUES/ROADMAP/benchmark/fault-injection) — расширяем **G6 recovery** и M16.

## 9. План внедрения (в ROADMAP/очередь)

- **task-58 (сейчас, design):** этот документ, инварианты, trust boundary, сценарии/приёмка; исследование prior art; prereg/fault-injection; выбор A/B/C; критерии.
- **task-59 (после task-58 и текущего P0, до self-extension/переезда внутрь):** launcher/rescue CLI + safe mode + LKG + watchdog + owner break-glass (A), затем минимальный rescue-агент (B), тесты R1–R10, запись, owner-приёмка.
- **M28** в GOAL; **G6** в TEST-GATES; **M16** в TEST-MATRIX/coverage (UNTESTED до кода).
- Порядок: не откладывать в «потом»; **до** self-extension/переезда владельца внутрь. Сейчас P0 — BUG-015/G2/rough; параллельно design; реализация — первым P1.

**Границы:** защита от поломки агентом/UI-слоем и типовых циклов; не от вредоносного ОС/админа/физического доступа; не заменяет backup; write/shell/S13/owner-gated не ослабляются; ключи не печатать; никаких новых постоянных агентов/ячеек.

---

## 10. T-235 — recovery core remainder (host-level, temp evidence)

**Статус:** реализованы host-level owner break-glass, watchdog и детерминированный
rescue-agent/CLI; R1–R10 покрыты на temp-стенде (`tests/recovery_cases.py`, 32 проверки
через `tests/test_contracts.py`). Это **не** заявление production/G1: активные
launcher/UI/комната/QEMU не перезапускались и не деплоились; watchdog не установлен
как Windows Task Scheduler/service; `rescue-agent` — не LLM, а локальный
детерминированный помощник; generic `rescue rollback`/`restore-lkg` по-прежнему
отказывают (канонические операции — `break-glass restore-ui-state` / `restore-image` /
`disable-extension` / `disable-all-extensions`).

### 10.1 Что добавлено

| файл/CLI | назначение |
|---|---|
| `bin/break_glass.py` / `core/break_glass.py` | owner break-glass без UI/комнаты/модели/сети: `status`, `safe-mode-on/off`, `restore-ui-state`, `restore-image` (явный `--root`, active-guard), `disable-extension`, `disable-all-extensions`, `reset-watchdog`. Все действия, кроме read-only `status`, требуют owner-auth; отказ/неверный auth ничего не меняют и пишутся в `rescue-audit.jsonl`. `restore-image` сохраняет backup, снимает readiness-штамп; `disable-all` не удаляет манифесты/историю, enabled-список получает `.lkg`. |
| `bin/watchdog.py` / `core/watchdog.py` | внешний/хост watchdog: `status`, `record ok|fail`, `check --health-cmd` (команду задаёт владелец/супервизор, не агент), `reset` (owner-auth). N неуспехов в окне → safe-mode; счётчик/причина в ui-home/data/watchdog.json (или `--state-file` в защищённом каталоге); нет автоматического перезапуска и автоматического снятия safe-mode; успех сбрасывает счётчик, но не trigger/safe-mode; reset требует owner-auth. |
| `bin/rescue_agent.py` / `core/rescue_agent.py` | минимальный rescue-agent/CLI: `diagnose`/`plan`/`report` — read-only диагностика (root/acc.img/LKG, pending intake, safe-mode, watchdog, owner-auth, state/LKG, enabled-модули) и детерминированные подсказки команд. `model_used=false`, `network_used=false`; нет shell/write/subprocess; ремонт — только owner-gated break-glass/rescue. |
| `tests/recovery_cases.py` + кейс T-235 в `test_contracts.py` | R1–R10 host-level E2E и негативные контроли; temp только. |

### 10.2 R1–R10: что именно проверено (host-level)

| сценарий | проверка T-235 / граница |
|---|---|
| **R1** | temp UI: включённые модули + манифесты; wrong auth не включает safe-mode; owner включает safe-mode; `disable-all-extensions` опустошает enabled (LKG, манифесты целы); owner снимает safe-mode. Реальный UI-старт/launcher с safe-mode не запускался (T-117 UI-тесты/активный GUI не трогались). |
| **R2** | битый `state.json` + валидный `.lkg`: wrong auth отказ (state не изменён); owner `restore-ui-state` восстанавливает LKG, создаёт `pre-restore` backup, аудит, посторонние файлы целы. |
| **R3** | watchdog: 2 fail — нет safe-mode; 3-й — safe-mode+trigger; успех сбрасывает счётчик, но не safe-mode/trigger; повторные fail не перезапускают/не дублируют; reset без auth отказ; owner reset сбрасывает счётчик/trigger, но safe-mode остаётся; owner снимает safe-mode. CLI `watchdog record/status/reset` проверен. |
| **R4** | отсутствует `acc.img`, есть `acc.img.lkg`: rescue-agent диагностирует и предлагает `restore-image`; owner `break-glass restore-image` восстанавливает образ и снимает readiness-штамп; после — подсказка исчезает. QEMU не запускался. |
| **R5** | rescue-agent запущен с очищенным env (без HERNESS_*/провайдерских ключей): rc=0, `model_used=false`, `network_used=false`, детерминированный отчёт; подсказывает owner-auth setup при отсутствии. Реального сетевого/LLM-отказа не эмулировали — кода сети/модели в rescue-agent нет. |
| **R6** | temp-root с `.git` + свежий pending intake: active-guard блокирует `break-glass restore-image` (образ не изменён, audit refused); wrong auth не пишет safe-mode/не меняет root; rescue-agent не меняет файлы root. S13/walls не ослаблялись. |
| **R7** | break-glass CLI без UI/комнаты/модели/сети: status, wrong auth rc=2, safe-mode-on, disable-all, restore-image, safe-mode-off; после repair enabled пуст, образ из LKG, safe-mode снят; пароль не в stdout/audit. Внешний DSH не использовался. |
| **R8** | сломанное обновление: `acc.img` (broken) → `restore-image` → LKG-образ, backup сломанного, история/intake целы, LKG виден `rescue list-lkg`; при отсутствии LKG — отказ, образ не тронут. Стадия staging/активации launcher не проверялась (launcher вне среза); build_room/active root не пересобирались. |
| **R9** | rescue-agent: root/ui хеши до/после diagnose равны, нет изменений; исходник без subprocess/socket/write; wrong auth не выполняет ремонт; права не расширяются. Owner-действия идут только через break-glass/rescue. |
| **R10** | rescue-agent даёт человеческий отчёт (≤40 строк) без raw `run/end`/циклов; docs не меняются; пароль/секрет не попадает в отчёт/audit. Реальный пользовательский шум/UI-ошибки не эмулировались; README/STATUS/релизы не заявляются изменёнными. |

### 10.3 Что остаётся / owner decisions (T-235)

1. **Реальный launcher/safe-mode/UI-старт** (L1/L2, автоматический выбор профиля, watchdog как
   Windows Task Scheduler/service) — не реализовано/не деплоилось в этом срезе; T-235
   закрывает host-level CLI/логику и temp E2E. Нужно отдельное решение владельца о
   установке/деплое и проверке на активном UI (сейчас active root/QEMU/GUI не трогались).
2. **`rescue rollback`/`restore-lkg`** остаются явными отказами (generic-операция без
   уточнения цели опасна); канонические восстановления — `restore-ui-state`/`restore-image`/
   `disable-extension`/`disable-all-extensions`/`watchdog reset`. Если нужен единый
   `rollback`, зафиксировать цель/owner-решение отдельно.
3. **Owner break-glass и owner-auth:** R1 требует owner-auth для всех break-glass действий
   (включая safe-mode-on); обычный `rescue safe-mode --on` по-прежнему доступен без
   пароля. Если владелец потерял owner-auth/не может ввести пароль, остаётся ручной
   файловый доступ хоста (вне агента); это ограничение PBKDF2-примитива, не HSM/биометрия.
4. **Watchdog:** счётчик по умолчанию в ui-home/data/watchdog.json; для продакшена
   вынести `--state-file` в защищённый каталог вне agent-writable зоны. Watchdog не
   перезапускает UI/комнату и не снимает safe-mode; это осознанно. Коррумпированный
   `watchdog.json` не блокирует работу, но счётчик начинается заново с audit
   `watchdog.state_corrupt` (риск обхода счётчика при доступе к файлу — ограничение).
5. **T-241/T-242** остаются legacy blocked/не подтверждёнными verified walls; они не
   заявляются. R1 из T-240 (declarative UI) остаётся temp/staging до отдельного
   owner-решения/active acceptance; T-235 не даёт разрешения на активный apply.
6. **G1/production:** evidence T-235 — только host-level/temp; active/G1/owner acceptance
   не пройдены; никаких обещаний «всё работает»/production.

## 11. T-286 — recovery launcher foundation (first bounded slice; temp-only, not deployed)

**Статус:** добавлен host-level launcher foundation core/recovery_launcher.py + bin/recovery_launcher.py: детерминированный pre-launch выбор **L0 normal / L1 safe-mode / L2 rescue** по root/acc.img, существующим safe-mode/watchdog, UI state/LKG и enabled declarative module manifests/digest. `plan` — read-only; `apply` только включает защитный safe-mode флаг при L1 и пишет ui_home/data/launch-decision.json; процесс/UI/room/QEMU не запускает, safe-mode не снимает, watchdog/LKG не сбрасывает, owner-gated restore не обходит, повторов/циклов нет. Битый state/extension/enabled-файл/повреждённый watchdog → L1; отсутствие root/acc.img/ui-home → L2. Выход: 0/10/20. Восстановление state/image, снятие safe-mode, reset watchdog и disable-extension остаются owner-gated через break-glass/rescue.

**Проверено (temp):** tests/t286_recovery_launcher_cases.py 18/18; `tests/recovery_cases.py` 32/32; `tests/t273_recovery_check_cases.py` 14/14; `tests/test_contracts.py` 90/90. Активный root/GUI не трогались, deployment не выполнялся, T-286 — только foundation.

**Остаётся (не закрыто):** реальный внешний launcher exe/интеграция с UI/room-процессом и restart/reload; Windows Task Scheduler/service + защищённый state path + live health loop; signed staged update/multi-version LKG; immutable protected audit/trust boundary; live QEMU/room fault injections; active/G1/owner acceptance. R1/R2 покрыты только host-level launcher decision (safe-mode/LKG/extension fixtures), не production/G1.

