# herness-ui — установка (Windows)

**Скачать:** [Releases](https://github.com/mak777uh/herness-ui/releases) → `herness-ui-<version>-windows-x64.zip`
или отдельный `herness-ui.exe`.

Релиз UI содержит **клиент** (`herness-ui.exe`, `herness-cli.exe`, иконку, лицензии, этот файл).
Он работает с **runtime herness** — отдельным каталогом-корнем (его можно получить из
[herness releases](https://github.com/mak777uh/herness/releases) или клонировать репозиторий
`herness` нужного тега и собрать runtime).

**Полный бандл (runtime + UI + установщик):** [herness v0.2.1](https://github.com/mak777uh/herness/releases/tag/v0.2.1) ·
[herness daily](https://github.com/mak777uh/herness/releases/tag/daily) ·
[install.ps1](https://github.com/mak777uh/herness/releases/download/v0.2.1/install.ps1)
(в daily — `install.ps1` из daily-релиза). Установщик раскладывает runtime и клиент, проверяет
зависимости; ключи в архив не входят и кладутся отдельно (см. ниже).

## Что нужно

- Windows 10/11 x64.
- Runtime herness (корень) с:
  - `core-rs/accept-run.ps1`,
  - `core-rs/boot/vmlinuz-own-hardened2` и `initramfs.cpio.gz`,
  - `acc.img` в `core-rs/` (образ комнаты; собирается `python bin/build_room.py --build`),
  - `hs-core` в `core-rs/` (собранный Rust-цикл),
  - `lab/room.json`, `bin/bridge.py`, `bin/room_ui.py`, `bin/build_room.py`,
  - документацией комнаты (`README.md`, `CLAIMS.md`, `NOT-CLAIMED.md`, `herness-ui/docs/`, `runs/dump/`,
    `history/gitlog.txt` — то, что перечислено в `lab/room.json`).
- **WSL2 + Ubuntu** (в ней loop-mount/образ комнаты), **QEMU** (`qemu-system-x86_64.exe`),
  **PowerShell 7** (`pwsh`), **Python 3.13**.
- Ключи — **не входят в релиз**. Каталог env/секретов ищется так (task-33):
  1. переменная `HERNESS_ENV_DIR` (например `%LOCALAPPDATA%\herness-env`);
  2. поле `env_dir` в `data\providers.json` (создаётся при первом запуске; `api_key_ref` и
     `token_ref` — относительно `env_dir`);
  3. наследие локальной сборки `C:\111\env`.
  Внутри: ключ Alibaba `secrets\bailian_key.txt`, токен моста `bridge-token.txt`.
  Никому не пересылать ключи и не класть их в архив/репозиторий.

## Установка (portable)

1. Распакуйте `herness-ui-<version>-windows-x64.zip` в **`%LOCALAPPDATA%\herness-ui`** (или
   `C:\Users\<вы>\herness-ui`). Данные клиента (`data\`), логи (`logs\`) и runtime-шим
   (`runtime\`) по умолчанию — в **`%LOCALAPPDATA%\herness-ui`** (переопределяется
   `HERNESS_UI_HOME`); если `%LOCALAPPDATA%` недоступна — в `<папка exe>\herness-ui-home`.
   **Не запускайте из `C:\111\...`**: в этом проекте этот каталог помечен Low integrity —
   WSL/QEMU/временные файлы из-под него работают неверно.
2. Положите runtime herness в отдельную папку, например `%LOCALAPPDATA%\herness`:
   - из [herness releases](https://github.com/mak777uh/herness/releases) или из клона
     `git clone https://github.com/mak777uh/herness.git`;
   - соберите/проверьте образ: `python bin\build_room.py --build` (нужен WSL root) и
     `python bin\build_room.py --check` → зелёный.
3. Запустите (root — через `--root` или `HERNESS_ROOT`; ключи — через `HERNESS_ENV_DIR`):
   ```powershell
   $env:HERNESS_ENV_DIR = "$env:LOCALAPPDATA\herness-env"   # secrets\bailian_key.txt + bridge-token.txt
   $env:HERNESS_ROOT = "$env:LOCALAPPDATA\herness"
   & "$env:LOCALAPPDATA\herness-ui\herness-ui.exe" --root "$env:LOCALAPPDATA\herness"
   ```
   Проверка без GUI:
   ```powershell
   & "$env:LOCALAPPDATA\herness-ui\herness-cli.exe" --root "$env:LOCALAPPDATA\herness" --check
   ```
   В окне статус «мост/комната» — в шапке; при ошибке — внятный текст (root, ядро, образ, QEMU,
   pwsh, python, hs-core, build_room).
4. Ярлык: создайте вручную ярлык на `herness-ui.exe` с аргументом `--root "<путь к herness>"`,
   или (для локальной сборки) `pwsh deploy.ps1` создаст ярлыки в Desktop/Пуск.
5. Данные клиента (`data\`: сессии, ячейки, доска, настройки, `providers.json`, `models.json`,
   `metrics.jsonl`) и логи (`logs\`) — в `HERNESS_UI_HOME` (по умолчанию
   `%LOCALAPPDATA%\herness-ui`); в архив они не входят. При первом запуске новой сборки на
   машине разработчика данные один раз переносятся из старого `C:\111\herness-ui-rs`
   (маркер `.migrated-from-legacy`; старое не удаляется). Ключи и runtime — отдельно.

## Обновление / откат / удаление

- **Обновление:** закройте окно, замените `herness-ui.exe`/`herness-cli.exe` (и при необходимости
  runtime) из нового релиза; `data/` и runtime сохраняются.
- **Откат:** возьмите предыдущий тег/релиз; данные совместимы (см. примечания релиза).
- **Удаление:** удалите папку клиента; runtime и данные удаляются отдельно.

## Ограничения текущего UI-релиза

- В архив **не входят** WSL/QEMU/Python/runtime и ключи — их нужно поставить/положить отдельно.
- Комната read-only (read/list/search; write/shell выключены политикой/гейтами).
- S13-активация read/list/search выполняется в herness; на момент публикации UI-релиза
  возможен статус «комната не готова» — смотрите примечания к релизу.
- Переносимость (task-33): `HERNESS_UI_HOME` (data/logs/runtime), `HERNESS_ENV_DIR` или
  `env_dir` в `data\providers.json` (ключи/токен), `HERNESS_ROOT`/`--root` (runtime herness).
  Наследие `C:\111\env` и `C:\111\herness` используется только как fallback, если переменные
  не заданы; `C:\111\herness-ui-rs` больше не является домашним каталогом по умолчанию
  (только источник одноразовой миграции данных). **Релиз v0.1.0** собран до task-33: в нём
  ключи читаются из `C:\111\env`, а данные по умолчанию — из `C:\111\herness-ui-rs`; в
  следующем теге это исправлено, либо задайте `HERNESS_UI_HOME`/`HERNESS_ENV_DIR` (v0.1.0 уже
  понимает `HERNESS_UI_HOME` и `HERNESS_ROOT`).
- Шкалы расхода: vision-проба и комнатное elapsed — сразу; токены/кэш комнаты — после task-25;
  точные TTFT/gen — после стрима (task-7). «—» = нет данных (не 0).

## Сборка из исходников

```powershell
git clone https://github.com/mak777uh/herness-ui.git
cd herness-ui
cargo build --release --bins
# exe: target\release\herness-ui.exe, target\release\herness-cli.exe
```

Тесты: `cargo test` (35 тестов на 15.12.2026). Релиз собирается GitHub Actions на windows-latest
по тегу `ui-v*` (`.github/workflows/ui-release.yml`).
