# herness-ui — разработка и релиз

Этот документ — для разработчика. Пользовательская установка описана в [INSTALL.md](INSTALL.md), витрина — в [README.md](README.md).

## Сборка

Нужны Windows 10/11 x64, Rust 1.95+ и настроенный линкер (MSVC или MinGW). Из корня основного репозитория herness (каталог `herness-ui/` — часть monorepo; отдельного репозитория UI нет):

```powershell
cargo build --release --bins        # target\release\herness-ui.exe + herness-cli.exe
cargo test --release                # все тесты (87 на 15.12.2026)
pwsh test.ps1                       # быстрые тесты debug-сборки
pwsh deploy.ps1                     # сборка, копия exe и ярлыки Desktop/Пуск
```

`deploy.ps1` в текущем виде настроен на локальную машину (`C:\Users\Admin\herness-ui`). Для другой машины поправьте `$deploy` в скрипте или скопируйте `herness-ui.exe`/`herness-cli.exe` вручную. Перед деплоем скрипт проверяет активный прогон (`accept-run.ps1` или `stream.jsonl` без `done` свежее 30 минут) и отказывается перезапускать клиент, чтобы не оборвать ответ агента; обход — только осознанный `-Force`.

Release-бинарники следует запускать из обычного каталога (не из путей с Low integrity): иначе временные файлы и WSL/QEMU дают ложные ошибки.

## Данные и логи

Каталог клиента задаётся `HERNESS_UI_HOME` (по умолчанию `%LOCALAPPDATA%\herness-ui`):

- `data\state.json` — настройки, ячейки, сессии, Continuous, расписание; `data\providers.json`, `data\models.json` — провайдеры и окна контекста (без секретов);
- `data\metrics.jsonl` — расход по вызовам (usage, кэш, ctx, tok/s; `speed_estimated` — оценка по wall);
- `data\tasks.json`, `tasks-log.jsonl`, `tasks-archive.jsonl` — общая доска задач;
- `logs\client.log` — лог клиента; `runtime\` — runtime-шим;
- `chats\` — сессии сабагентов (основная сессия хранится в истории root).

Корень herness — `--root <путь>` или `HERNESS_ROOT`. Ключи провайдера/моста лежат в `HERNESS_ENV_DIR\secrets\bailian_key.txt` и `bridge-token.txt`; в репозиторий, логи и релизы они не попадают.

## Переменные для скриншотов и проверок

Только для разработки/снимков; в обычном запуске не нужны:

- `HERNESS_UI_DEMO_PENDING=1`, `HERNESS_UI_DEMO_LIVE=1`, `HERNESS_UI_DEMO_ERROR=1` — карточки/ошибка без комнаты;
- `HERNESS_UI_DEMO_INPUT=long` — длинный ввод в композере; `HERNESS_UI_SHOW_ARCHIVE=1` — раскрыть архив;
- `HERNESS_UI_OPEN_MENU=1`, `HERNESS_UI_MENU_FOCUS_MODEL=1` — открыть плюс-меню/прокрутить к «Модель и усилие»;
- `HERNESS_UI_OPEN_PANEL=settings|usage|schedule`, `HERNESS_UI_SIDEBAR=history`, `HERNESS_UI_OPEN_USAGE=1`;
- `HERNESS_UI_REDUCE_MOTION=1`, `HERNESS_UI_NO_AUTOMIN=1` — статичная анимация / выключить авто-сворачивание;
- `HERNESS_UI_AUTO_ASK` — один автоматический прогон через UI (smoke/E2E);
- `HERNESS_UI_SHOT` / `--screenshot <png> --size WxH --screenshot-delay-ms N` — in-app скриншот без окна поверх рабочего стола.

## Контракты с runtime

- `runs\accept\stream.jsonl` (override `HERNESS_STREAM_FILE`): `run_start{id}`, `phase{phase}`, `llm_start{call,model}`, `ttft{call,ttft_ms}`, `delta{text}`, `tool_call{name,args≤120}`, `tool_result{name,ok}`, `usage{…}`, `done{verdict,seconds,first_feedback_ms}`. Парсер терпим к `type`/`event`/`kind` и лишним полям; reasoning/секреты не копируются.
- История/`done` могут содержать `actions`: `[{kind:"Model"|"Tool", title, args?, status:"Running"|"Done"|"Failed", call?}]`. UI показывает live-строки «Действия» и свёрнутый итог в пузыре; битые элементы пропускаются, ряд не теряется.
- Директива агента: ровно `[[herness-set: continuous.max_rounds=N]]` (целое; кламп 1..=1000). UI вырезает её из пузыря, живого текста и «Деталей», применяет к `Continuous.max_rounds` и пишет аудит/уведомление; при выключенном переключателе «Агент может менять лимит раундов» игнорирует + пишет в лог. On/off, время и ошибки агенту недоступны; prompt-инструкция — в репозитории herness.
- Команда `/continuous rounds N` (алиасы `limit`, `max`); `/continuous on|off`; невалидные значения — понятная ошибка в композере.
- Человеческие ответы/ошибки — `herness-ui/src/human.rs`: `user_message` и маппинг raw (`ждёт человека`, застой, пустой ответ, FAIL/UNKNOWN) в понятный текст; raw/диагностика — только в «Деталях».

## Релиз

- `ci.yml` — `cargo test --release`, сборка и self-test проверки архива на push в `master`/PR.
- `release.yml` — на тег `v*` или вручную (`workflow_dispatch`, вход `tag` — существующий тег): `cargo test --release` → сборка → zip + `SHA256SUMS.txt` → **обязательная проверка архива** `herness-ui/scripts/verify_release_archive.ps1` (состав, хеши, распаковка, `herness-cli --help`, запрещённые файлы/секреты) → публикация → скачивание опубликованных ассетов и повторная проверка. При провале проверки релиз не публикуется.
- `daily.yml` — 03:00 UTC или вручную: тесты, сборка, обновление блока `DAILY_INSTALL` в README (`scripts/update_readme.py --date … --commit …`), упаковка, та же проверка архива до обновления rolling-релиза `daily`, затем проверка загруженных ассетов. Маркеры `<!-- DAILY_INSTALL:START -->` / `<!-- DAILY_INSTALL:END -->` и их единственность обязательны; блок генерируется скриптом, руками его не правят.
- `herness-ui/scripts/verify_release_archive.ps1` можно запускать локально до коммита тега:

```powershell
pwsh -NoProfile -File scripts/verify_release_archive.ps1 -Zip herness-ui-vX.Y.Z-windows-x64.zip -Sums SHA256SUMS.txt -ExeDir dist
```

  Скрипт возвращает 0 только при всех проверках; негативные контроли (запрещённый файл в zip, неверная сумма) дают exit 1.
- После публикации — внешний гейт `verify_release.ps1 -Repo herness-ui -Tag <tag>`: скачивает ассеты, сверяет SHA, состав zip, запускает `herness-cli --help`; результат `PASS/FAIL` пишется в `reports/installer-verify-herness-ui-<tag>.json`. Пока гейт не PASS, релиз не считается выпущенным. Для v0.2.6 — PASS.
- **Примечания к релизу** пишутся для человека по формату `docs/RELEASE-FORMAT.md` из репозитория herness: «Главное», «Исправлено», «Изменено», «Установка или обновление», «Проверка», «Ограничения», «Что дальше»; SHA/CI/commit — в блоке «Сборка/Проверка». Автосгенерированные GitHub notes — черновик; после публикации правятся только примечания, тег и ассеты не переписываются.
- Стабильные теги неизменяемы; `daily` — rolling-сборка, не stable. Авто-тег стабильной версии не включён: версия/тег ставятся явно после зелёного CI.

## Ограничения разработки

- Не запускать `/ask` на активном root без согласования; активные root, GUI, история и ключи владельца не трогаются; для проверок — temp-home/temp-root.
- Не печатать ключи и секреты; в релиз не входят runtime, WSL/QEMU, ключи и пользовательские данные.
- Модель комнаты зашита в runtime (`deepseek-v4.1-flash`, Alibaba) и общая для всех ячеек; vision-модель и `effort` — отдельные настройки, `effort` в комнату пока не передаётся.
- Реальный live-поток/TTFT и live-события инструментов зависят от runtime; текущая live-карточка использует те же события stream.jsonl, что появятся после доработки runtime. `tok/s` по wall помечается `≈`.
- G3/UI-smoke и интерактивные клики — по согласованию; часть состояний проверена скриншотами/фикстурами и unit-тестами, а не полным прогоном.
