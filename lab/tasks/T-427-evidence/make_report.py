#!/usr/bin/env python3
"""T-427: build lab/reports/T-427-CODE-WORKBENCH-R0.md and lab/tasks/T-427-result.json
from the collected evidence (run after collect_evidence.py)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
EV = ROOT / "lab" / "tasks" / "T-427-evidence"
summ = json.loads((EV / "unittest.json").read_text(encoding="utf-8"))

L = []
A = L.append
A("# T-427 — CODE WORKBENCH R0: отчёт")
A("")
A("**Вердикт: PASS (R0 vertical slice).** Владелец: qwen-codework. Дата: 19.12.2026. ui_impact=no.")
A("")
A("## Что сделано")
A("")
A("- `core/workbench.py` — API: snapshot / read / dry_run / apply_patch / rollback / run_tests / verify / close_workspace; типизированные отказы.")
A("- `core/workbench_child.py` — изолированный child runner (Python audit hook: no network, no shell, write только в ws; readonly-режим для verify).")
A("- `bin/workbench.py` — CLI (JSON в stdout, rc=0 только при ok).")
A("- `tests/test_workbench.py` — 17 тестов, включая негативные контроли.")
A("- `docs/CODE-WORKBENCH-R0.md` — контракт и границы.")
A("")
A("## Evidence (`lab/tasks/T-427-evidence`)")
A("")
A(f"- unittest: total={summ['tests_total']}, passed={summ['passed']}, skipped={summ['skipped']}, failed={summ['failed']}, rc={summ['unittest_rc']}, Python {summ['python']}.")
A(f"- CLI smoke: ok={summ['cli_smoke_ok']}, steps={summ['cli_steps']} (snapshot, read, dry-run, apply, test TESTS_OK, verify, rollback, wrong base_hash, path escape, close).")
A("- Файлы: `unittest.log`, `unittest.json`, `cli-smoke.json`, `summary.json`, `collect_evidence.py`, `fixtures/ws/*`.")
A("")
A("### Покрытые негативные контроли")
A("")
A("- wrong `base_hash` (dry-run и apply не пишут файл); malformed hash;")
A("- conflict: якорь не найден и неоднозначен; no-op/invalid patch;")
A("- path escape: 7 векторов пути + symlink-ветка (skipped: WinError 1314 в этой сессии — создание симлинков недоступно без привилегии);")
A("- dangerous command: 12 векторов argv (cmd, powershell, sh, `-c`, shell-метасимволы, не-.py, отсутствующий файл и т.д.) → `DANGEROUS_COMMAND`; 2 вектора пути теста → `PATH_ESCAPE`;")
A("- timeout: тест со sleep 30 убит при 0.6 s → `TIMEOUT`; невалидные таймауты → `INVALID_TIMEOUT`;")
A("- sandbox: subprocess, `os.system`, `os.execv`, `os.spawnl`, `_winapi.CreateProcess`, ctypes, socket, DNS, запись/чтение вне ws, запись в readonly-режиме verify → rc=3, stderr `WORKBENCH_REFUSAL:<код>`, внешний файл не создан;")
A("- verify: tampered hash → `VERIFY_MISMATCH`, путь escape в expected → path_escape; rollback-токен с `..` → `PATH_ESCAPE`;")
A("- лимиты snapshot: `FILE_TOO_LARGE`, `SNAPSHOT_TOO_LARGE`, отсутствие каталога → `SOURCE_NOT_DIR`.")
A("")
A("## SHA-256 артефактов")
A("")
A("```")
for f, h in summ["file_sha256"].items():
    A(f"{h}  {f}")
A("```")
A("")
A("## Limitations")
A("")
A("- Изоляция — in-process Python audit hook (слой доверия «Python runtime + наш runner», как в `core/cell_sandbox.py`), не ОС-песочница. Нативный код, ctypes/DLL-обход не входит в R0 и не заявляется защищённым.")
A("- Symlink-вектор (`test_23`) skipped в этой сессии: ОС запретила создание симлинка (WinError 1314). В коде проверка симлинк-компонента есть и сработает при наличии привилегии, но здесь не доказана исполнением.")
A("- Полный репо-набор `tests/` и гейты (`bin/hs.py gates`) не запускались в рамках T-427; это задача ревью/деплоя lead через active-guard.")
A("- R0 не даёт сети и host shell агенту; интерпретатор для тестов — только `sys.executable` из allowlist-команд, тест-файл обязан быть `.py` внутри snapshot-копии.")
A("- Секреты, active root/GUI/история, sealed loopmod/accept/gates не затрагивались; новых постоянных агентов нет.")
report = ROOT / "lab" / "reports" / "T-427-CODE-WORKBENCH-R0.md"
report.write_text("\n".join(L) + "\n", encoding="utf-8")


def ev_item(rel: str) -> dict:
    p = ROOT / rel
    return {"kind": "file", "ref": rel, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


items = [ev_item(r) for r in [
    "core/workbench.py", "core/workbench_child.py", "bin/workbench.py", "tests/test_workbench.py",
    "docs/CODE-WORKBENCH-R0.md", "lab/reports/T-427-CODE-WORKBENCH-R0.md",
    "lab/tasks/T-427-evidence/unittest.json", "lab/tasks/T-427-evidence/unittest.log",
    "lab/tasks/T-427-evidence/cli-smoke.json", "lab/tasks/T-427-evidence/collect_evidence.py",
]]
res = {
    "verdict": "PASS",
    "limitations": (
        "R0 vertical slice; isolation is an in-process Python audit hook (trusted test files), "
        "not an OS sandbox: native code/ctypes bypass is out of scope. Symlink vector skipped "
        "(WinError 1314 in this session). Full repo tests and hs gates were not run here (lead review/deploy "
        "via active-guard). No network, no host shell, no new agents."
    ),
    "evidence": items,
    "reason": (
        "Minimal coding loop works end-to-end: snapshot->read->dry-run diff->anchored single-hunk patch with "
        "base_hash->sandboxed test runner->verify->rollback; 17 tests (16 passed, 1 skipped symlink-only, "
        "0 failed) and 10-step CLI smoke on fixture; negative controls WRONG_BASE_HASH, CONFLICT, PATH_ESCAPE, "
        "DANGEROUS_COMMAND, TIMEOUT, sandbox refusals (network/shell/outside-write/readonly), verify tamper."
    ),
}
(ROOT / "lab" / "tasks" / "T-427-result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
(EV / "summary.json").write_text(json.dumps({"task": "T-427", "verdict": "PASS", "tests": summ,
                                              "cli_smoke_ok": summ["cli_smoke_ok"]}, ensure_ascii=False, indent=2), encoding="utf-8")
print("report + result written")
