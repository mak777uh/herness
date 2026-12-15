# herness-ui — установка (Windows)

**Скачать:** [Releases](https://github.com/mak777uh/herness-ui/releases) → `herness-ui-<version>-windows-x64.zip`
или отдельный `herness-ui.exe`.

Релиз UI содержит **клиент** (`herness-ui.exe`, `herness-cli.exe`, иконку, лицензии, этот файл).
Он работает с **runtime herness** — отдельным каталогом-корнем (его можно получить из
[herness releases](https://github.com/mak777uh/herness/releases) или клонировать репозиторий
`herness` нужного тега и собрать runtime; полный бандл «клиент + runtime» готовится отдельно).

## Что нужно

- Windows 10/11 x64.
- Runtime herness (корень) с:
  - `core-rs/accept-run.ps1`,
  - `core-rs/boot/vmlinuz-own-hardened2` и `initramfs.cpio.gz`,
  - `core-rs/acc.img` (образ комнаты; собирается `python bin/build_room.py --build`),
  - `core-rs/hs-core` (собранный Rust-цикл),
  - `lab/room.json`, `bin/bridge.py`, `bin/room_ui.py`, `bin/build_room.py`,
  - документацией комнаты (`README.md`, `CLAIMS.md`, `NOT-CLAIMED.md`, `docs/`, `runs/dump/`,
    `history/gitlog.txt` — то, что перечислено в `lab/room.json`).
- **WSL2 + Ubuntu** (в ней loop-mount/образ комнаты), **QEMU** (`qemu-system-x86_64.exe`),
  **PowerShell 7** (`pwsh`), **Python 3.13**.
- Ключи — **не входят в релиз**:
  - ключ Alibaba: `C:\111\env\secrets\bailian_key.txt` (текущая сборка клиента ждёт этот путь;
    для переносимой установки готовится настройка `HERNESS_ENV_DIR`/`providers.json`);
  - токен моста: `C:\111\env\bridge-token.txt`.
  Никому не пересылать ключи и не класть их в архив/репозиторий.

## Установка (portable)

1. Распакуйте `herness-ui-<version>-windows-x64.zip` в **`%LOCALAPPDATA%\herness-ui`** (или
   `C:\Users\<вы>\herness-ui`).
   **Не запускайте из `C:\111\...`**: в этом проекте этот каталог помечен Low integrity —
   WSL/QEMU/временные файлы из-под него работают неверно.
2. Положите runtime herness в отдельную папку, например `%LOCALAPPDATA%\herness`:
   - из [herness releases](https://github.com/mak777uh/herness/releases) или из клона
     `git clone https://github.com/mak777uh/herness.git`;
   - соберите/проверьте образ: `python bin\build_room.py --build` (нужен WSL root) и
     `python bin\build_room.py --check` → зелёный.
3. Запустите:
   ```powershell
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
5. Данные клиента (`data/` — сессии, ячейки, доска, настройки) и логи (`logs/`) создаются рядом
   с exe/в `HERENESS_UI_HOME`; в архив они не входят. Ключи и runtime — отдельно.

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
- `C:\111\...`-пути по умолчанию — наследие локальной сборки; переносимость (`--root`,
  `HERNESS_ROOT`, env/секреты) улучшается в следующих релизах.

## Сборка из исходников

```powershell
git clone https://github.com/mak777uh/herness-ui.git
cd herness-ui
cargo build --release --bins
# exe: target\release\herness-ui.exe, target\release\herness-cli.exe
```

Тесты: `cargo test` (26 тестов на 15.12.2026). Релиз собирается GitHub Actions на windows-latest
по тегу `v*` (`.github/workflows/release.yml`).
