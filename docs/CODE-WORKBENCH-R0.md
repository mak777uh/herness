# CODE-WORKBENCH-R0 — минимальный цикл кодинга для агента (T-427)

> Статус: R0, вертикальный срез. Владелец задачи — qwen-codework, 19.12.2026.
> Сеть не используется, host shell агенту не выдан. ui_impact = no.
> Доверительный слой: Python runtime + наш runner (как в `core/cell_sandbox.py`),
> НЕ OS-изоляция. Нативный код / ctypes-обход вне границы R0 и не заявляется.

## Что это

Минимальная петля «агент правит код в изолированной копии рабочей области»:

1. **`snapshot(source)`** — приватный temp-каталог (`dsh-wb-*`) с копией
   текстовых файлов рабочей области; возвращает карту `relpath -> sha256`
   (LF-нормализованные байты). Бинарные/слишком большие файлы/симлинки —
   типизированный отказ (`BINARY_FILE`, `FILE_TOO_LARGE`, `SNAPSHOT_TOO_LARGE`,
   `PATH_ESCAPE`), лимиты: 400 файлов, 512 КБ/файл, 16 МБ суммарно.
2. **`read(ws, rel)`** — чтение файла из копии с `sha256`; путь валидируется.
3. **`dry_run(ws, patch)`** — проверяет `base_hash`, находит **один** хунк по
   точному многострочному якорю (`context_before + old + context_after`) и
   возвращает unified diff. Файлы не меняются.
4. **`apply_patch(ws, patch)`** — та же проверка, затем атомарная замена
   (`mkstemp` в том же каталоге + `os.replace`). Возвращает `new_hash` и
   **rollback-токен** (`{path, content, root}`). При любом отказе файл не
   трогается.
5. **`run_tests(ws, command, timeout_s=10)`** — разрешён только кортеж argv:
   `["python" | "python3" | "py", "<rel .py внутри ws>", *args]`. Интерпретатор
   берётся из `sys.executable` хоста (не из PATH), `shell=False`, пустой
   allowlist-ENV (только `SYSTEMROOT/WINDIR/COMSPEC`), cwd — приватный temp,
   вместо самого скрипта в этот temp копируется runner. Внутри runner-а до
   импорта теста ставится `sys.addaudithook`:
   - сеть/DNS/urllib/ctypes → `network_forbidden`;
   - subprocess, `os.system`, `os.exec*`, `os.spawn*`, `_winapi.CreateProcess`,
     `os.fork`, winreg → `shell_forbidden`;
   - запись только внутрь `ws` (в `readonly=True` — никаких записей);
   - чтение вне `ws`/stdlib → `read_outside_workspace`.
   По таймауту процесс убивается (`TIMEOUT`), вывод ограничен 64 КБ.
6. **`rollback(applied)`** — восстановление байтов из токена (путь снова
   валидируется относительно `root` из токена).
7. **`verify(ws, expected_hashes, test_command=...)`** — сверка всех файлов копии
   с ожидаемыми хэшами (`VERIFY_MISMATCH` с перечнем), затем read-only прогон
   тестов (`write_forbidden` при попытке записи).
8. **`close_workspace(ws)`** — удаление temp-копии.

## CLI (`bin/workbench.py`)

Каждая подкоманда печатает ровно один JSON-объект в stdout; код возврата 0 —
только при `"ok": true`.

```
workbench.py snapshot <dir>
workbench.py read     <ws_root> <relpath>
workbench.py dry-run  <ws_root> <patch.json>
workbench.py apply    <ws_root> <patch.json>
workbench.py rollback <ws_root> <applied.json>
workbench.py test     <ws_root> <test_rel> [--timeout SEC]
workbench.py verify   <ws_root> <expected.json> [--test <test_rel>]
workbench.py close    <ws_root>
```

`patch.json`: `{path, base_hash, old, new, context_before?, context_after?}`.
`expected.json`: `{relpath: sha256}`.

## Типы отказов (стабильные коды)

| код | когда |
|---|---|
| `WRONG_BASE_HASH` | `base_hash` не совпал с текущим sha256 файла (или формат не sha256 hex) |
| `CONFLICT` | якорь не найден или неоднозначен (несколько вхождений) |
| `INVALID_PATCH` | пустой `old`, no-op (`old == new`), NUL, не строка |
| `PATH_ESCAPE` | `..`, абсолютный путь, `~`, диск, симлинк-компонент, выход из root |
| `DANGEROUS_COMMAND` | интерпретатор не из allowlist, `-c`, метасимволы shell, не `.py`, файла нет в ws, не argv-список |
| `TIMEOUT` | тест превысил `timeout_s` (процесс убит) |
| `INVALID_TIMEOUT` | таймаут вне [0.05, 300] с или не число |
| `TEST_FAILED` | тест вернул ненулевой код / упал в sandbox (`returncode==3`, в stderr `WORKBENCH_REFUSAL:<код>`) |
| `FILE_TOO_LARGE` / `SNAPSHOT_TOO_LARGE` | превышены лимиты размера/числа файлов |
| `BINARY_FILE` | не UTF-8 или бинарное расширение |
| `SOURCE_NOT_DIR` / `SNAPSHOT_IO` / `WRITE_FAILED` | ошибки ввода-вывода |
| `VERIFY_MISMATCH` / `VERIFY_TESTS_FAILED` | `verify` нашёл расхождение/падение теста |
| `INVALID_ROLLBACK` | токен неполный или без root |

## Что доказано (evidence)

См. `lab/tasks/T-427-evidence/` (команда: `python lab/tasks/T-427-evidence/collect_evidence.py`):

- `unittest.log` / `unittest.json` — 17 тестов: 16 passed, 1 skipped
  (symlink-вектор: Windows-сессия без привилегии создания симлинков, WinError 1314;
  сам симлинк-отказ в коде есть, но здесь не исполнен), 0 failed;
- `cli-smoke.json` — сквозной CLI-прогон на фикстуре `fixtures/ws`:
  snapshot → read → dry-run → apply → test (`TESTS_OK`) → verify → rollback →
  negative apply (`WRONG_BASE_HASH`) → negative apply (`PATH_ESCAPE`) → close;
- позитив: тест `app.py` падает до патча (`returncode 1`) и проходит после;
- негативы: wrong base_hash, conflict (нет якоря / несколько вхождений), no-op,
  path escape (7 векторов + symlink), опасные команды (12 векторов),
  timeout (0.6 с при sleep 30 — убит), sandbox (`subprocess`, `os.system`,
  `os.execv`, `os.spawnl`, `_winapi.CreateProcess`, ctypes, socket, DNS,
  запись/чтение вне ws, запись в readonly), verify tamper, лимиты snapshot.

## Границы R0 (что НЕ утверждается)

- Нет сетевого поиска/веб-доступа (это T-429) и нет доступа к host shell.
- Изоляция — in-process audit hook Python-рантайма; нативный код/ctypes/
  вызовы DLL, получение прав администратора и обход самого Python не закрыты.
  Поэтому R0 годится для доверенных тестовых файлов, которые пишет агент в
  snapshot-копии, а не для исполнения произвольного чужого кода.
- `os.system` в Python на Windows поднимает audit-событие `os.system` ДО
  порождения процесса; guard его режет (`shell_forbidden`) — проверено в
  `test_27_sandbox_...`.
- Симлинк-вектор в этом окружении не исполнен (WinError 1314) — skipped.
- Один хунк за патч; multi-hunk, создание/удаление файлов, репозиторные
  спец-операции — вне среза.
- Полный `tests/`-набор репозитория здесь не запускался (огромный, относится к
  гейтам) — weak place, отметка в limitations.

## API (Python)

```python
from core import workbench as wb
ws = wb.snapshot("path/to/ws")
p = wb.PatchProposal(path="app.py", base_hash=ws.files["app.py"],
                     old="    return a - b\n", new="    return a + b\n",
                     context_before="def add(a, b):\n",
                     context_after="\n\ndef mul(a, b):\n")
assert wb.dry_run(ws, p)["ok"]           # diff, nothing written
applied = wb.apply_patch(ws, p)          # rollback token inside
assert wb.run_tests(ws, ["python", "tests/test_app.py"], timeout_s=10)["ok"]
assert wb.verify(ws, {"app.py": applied["new_hash"]})["ok"]
wb.rollback(applied)                     # restore previous bytes
wb.close_workspace(ws)
```
