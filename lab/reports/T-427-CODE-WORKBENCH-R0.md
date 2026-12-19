# T-427 — CODE WORKBENCH R0: отчёт

**Вердикт: PASS (R0 vertical slice).** Владелец: qwen-codework. Дата: 19.12.2026. ui_impact=no.

## Что сделано

- `core/workbench.py` — API: snapshot / read / dry_run / apply_patch / rollback / run_tests / verify / close_workspace; типизированные отказы.
- `core/workbench_child.py` — изолированный child runner (Python audit hook: no network, no shell, write только в ws; readonly-режим для verify).
- `bin/workbench.py` — CLI (JSON в stdout, rc=0 только при ok).
- `tests/test_workbench.py` — 17 тестов, включая негативные контроли.
- `docs/CODE-WORKBENCH-R0.md` — контракт и границы.

## Evidence (`lab/tasks/T-427-evidence`)

- unittest: total=17, passed=16, skipped=1, failed=0, rc=0, Python 3.13.15.
- CLI smoke: ok=True, steps=10 (snapshot, read, dry-run, apply, test TESTS_OK, verify, rollback, wrong base_hash, path escape, close).
- Файлы: `unittest.log`, `unittest.json`, `cli-smoke.json`, `summary.json`, `collect_evidence.py`, `fixtures/ws/*`.

### Покрытые негативные контроли

- wrong `base_hash` (dry-run и apply не пишут файл); malformed hash;
- conflict: якорь не найден и неоднозначен; no-op/invalid patch;
- path escape: 7 векторов пути + symlink-ветка (skipped: WinError 1314 в этой сессии — создание симлинков недоступно без привилегии);
- dangerous command: 12 векторов argv (cmd, powershell, sh, `-c`, shell-метасимволы, не-.py, отсутствующий файл и т.д.) → `DANGEROUS_COMMAND`; 2 вектора пути теста → `PATH_ESCAPE`;
- timeout: тест со sleep 30 убит при 0.6 s → `TIMEOUT`; невалидные таймауты → `INVALID_TIMEOUT`;
- sandbox: subprocess, `os.system`, `os.execv`, `os.spawnl`, `_winapi.CreateProcess`, ctypes, socket, DNS, запись/чтение вне ws, запись в readonly-режиме verify → rc=3, stderr `WORKBENCH_REFUSAL:<код>`, внешний файл не создан;
- verify: tampered hash → `VERIFY_MISMATCH`, путь escape в expected → path_escape; rollback-токен с `..` → `PATH_ESCAPE`;
- лимиты snapshot: `FILE_TOO_LARGE`, `SNAPSHOT_TOO_LARGE`, отсутствие каталога → `SOURCE_NOT_DIR`.

## SHA-256 артефактов

```
b639cb1ca3faad8fe746a1dc0d91cbff6a66b8dfbfbc9c09b6764a9c0103282b  core/workbench.py
5d0ec0d8c07b20d6e14d784cfe3d6822b3068db6cc3b6c0f862745fbcfcd5caf  core/workbench_child.py
d058b9d2c6d14251a5cae8cc72f51458a07e40cddcf19bd1fb5632ff3b2579dc  bin/workbench.py
c117bccd097a5763c5ef41ee6f16e79fd1c5f96e3f657d281e1e0bfb8ad5cb68  tests/test_workbench.py
```

## Limitations

- Изоляция — in-process Python audit hook (слой доверия «Python runtime + наш runner», как в `core/cell_sandbox.py`), не ОС-песочница. Нативный код, ctypes/DLL-обход не входит в R0 и не заявляется защищённым.
- Symlink-вектор (`test_23`) skipped в этой сессии: ОС запретила создание симлинка (WinError 1314). В коде проверка симлинк-компонента есть и сработает при наличии привилегии, но здесь не доказана исполнением.
- Полный репо-набор `tests/` и гейты (`bin/hs.py gates`) не запускались в рамках T-427; это задача ревью/деплоя lead через active-guard.
- R0 не даёт сети и host shell агенту; интерпретатор для тестов — только `sys.executable` из allowlist-команд, тест-файл обязан быть `.py` внутри snapshot-копии.
- Секреты, active root/GUI/история, sealed loopmod/accept/gates не затрагивались; новых постоянных агентов нет.
