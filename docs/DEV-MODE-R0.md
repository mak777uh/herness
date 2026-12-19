# DEV-MODE-R0 (T-252) — capability-gated dev tools

Владелец 19.12.2026: агенту нужны не только read/list/search — кодинг, запись файлов, web search.
`devmode/registry.py` — **новый additive-пакет**, не ломающий `core/tools.py` и `core/live.py`:

- `dev_mode_from_env()`: только `HERNESS_DEV_MODE=1` включает dev tools; иначе `DEV_MODE_OFF` rc=2.
- `dispatch_dev(root, name, args, caller="main", dev_mode=False)` → `ToolOutput` JSON:
  - `workspace_write` — обёртка T-428 (`core/workspace_write.py`): create (base_hash absent)/write/patch (anchored base_hash), snapshot, rollback, read/hash; typed `OUTSIDE_ROOT`, `PATH_TRAVERSAL`, `CONFLICT`, `WRONG_BASE_HASH`, `SECRET_PATH_DENIED`.
  - `code_workbench` — обёртка T-427 (`core/workbench.py`): snapshot/source, dry_run, apply_patch (old/new/base_hash), rollback(rollback_id), run_tests (argv allowlist `python|python3|py` + in-workspace .py script, shell=False, audit-hook sandbox), verify, close, list.
  - `web_search` — обёртка T-429 `herness_search/wsr0.py`: search(query, engine) / open(url), live|stub, run/cell namespace; ответ всегда `partial: true` (R0 поиск — PARTIAL), отказ → `WEB_SEARCH_REFUSED` с typed `refusal.code`.
- State lives under host-owned `root/.herness-dev/{ww,ww-anchor,wb,web}`; agent args never choose root.
- `devmode/live.py` — `dev_tool_specs(dev_mode)` и `dev_system_prompt` для LiveProvider (additive); `bin/devmode.py` CLI `tools|call <tool> <json>|demo`.

Ограничения R0: in-process audit-hook sandbox не ОС-изоляция; web_search PARTIAL (23/34 unittest на 19.12), не production; secret scanning только по очевидным именам путей; native code/ctypes обход не заявляется.

Проверки: `tests/test_devmode_r0.py` — 18 tests, 18 pass (после исправления теста реального failing script rc=3 → `TEST_FAILED`); `HERNESS_DEV_MODE=1 bin/devmode.py demo` → rc=0; без флага `DEV_MODE_OFF`.
