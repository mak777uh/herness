"""T-126/D-92 slice 2: sandbox-исполнение одобренной read-only ячейки.

Helper (не отдельный suite, чтобы не менять manifest-пины 151): запускается из
tests/test_contracts.py. Проверяет read/list/search, запреты write/shell/network,
timeout, max_calls, audit без содержимого, отказ неодобренной/отозванной ячейки,
очистку temp и CLI.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.cell_forge import (  # noqa: E402
    CellForgeError, approve_cell, propose_cell, revoke_cell, run_cell,
)
from core.owner_auth import OwnerAuthError, setup_owner_auth  # noqa: E402

CASES = []
PASSWORD = "correct horse battery staple"


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _spec(cell_id: str, tools: list[str], max_calls: int = 4) -> dict:
    return {
        "schema": "herness.cell-spec.v1",
        "id": cell_id,
        "name": "Read-only probe",
        "version": "1.0.0",
        "description": "D-92 slice 2 sandbox",
        "prompt": "Прочитай вход и дай краткую сводку.",
        "capabilities": {"tools": tools, "write": False, "shell": False, "network": False},
        "budget": {"max_calls": max_calls},
    }


def _approve(ui_home: Path, spec: dict) -> None:
    propose_cell(ui_home, spec)
    try:
        setup_owner_auth(ui_home, PASSWORD)
    except OwnerAuthError:
        pass
    approve_cell(ui_home, spec["id"], PASSWORD)


def _audit(ui_home: Path) -> str:
    return (ui_home / "data" / "cell-forge" / "audit.jsonl").read_text(encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ui_home = root / "ui-home"
        sandboxes = root / "sandboxes"
        sandboxes.mkdir()
        work = root / "work"
        work.mkdir()

        # 1. read/list: копия входа, два файла, бюджет 4 (list + read + read)
        inp = work / "input1"
        inp.mkdir()
        (inp / "a.txt").write_text("alpha\n", encoding="utf-8")
        (inp / "b.txt").write_text("beta\n", encoding="utf-8")
        _approve(ui_home, _spec("cell-read", ["list", "read"], max_calls=4))
        res = run_cell(ui_home, "cell-read", inp, temp_parent=sandboxes)
        payload = json.dumps(res, ensure_ascii=False)
        check("read/list: status ok и вызовы посчитаны",
              res["status"] == "ok" and res["calls"] == 3 and res["sandbox_cleaned"] is True, res.get("status"))
        check("read/list: вход скопирован, содержимое прочитано",
              "alpha" in payload and "beta" in payload and res["input"]["files"] == 2)
        check("read/list: list видит оба файла",
              isinstance(res["result"].get("list"), list) and len(res["result"]["list"]) >= 2)
        check("read/list: temp-каталог очищен", list(sandboxes.iterdir()) == [])
        audit = _audit(ui_home)
        check("read/list: audit run без содержимого/промпта",
              '"action": "run"' in audit and '"result": "ok"' in audit
              and "alpha" not in audit and "Прочитай" not in audit)

        # 2. search: поиск по копии входа
        _approve(ui_home, _spec("cell-search", ["search"], max_calls=1))
        res_search = run_cell(ui_home, "cell-search", inp, query="beta", temp_parent=sandboxes)
        matches = (res_search.get("result") or {}).get("search", {}).get("matches", [])
        check("search: находит beta и считает 1 вызов",
              res_search["status"] == "ok" and res_search["calls"] == 1
              and any(m.get("path") == "b.txt" for m in matches), matches)
        check("search: temp очищен", list(sandboxes.iterdir()) == [])

        # 3. max_calls: read двух файлов при бюджете 1 → budget_exhausted, не больше 1
        _approve(ui_home, _spec("cell-budget", ["read"], max_calls=1))
        res_budget = run_cell(ui_home, "cell-budget", inp, temp_parent=sandboxes)
        files = (res_budget.get("result") or {}).get("files", [])
        check("budget: status budget_exhausted, calls=1, прочитан один файл",
              res_budget["status"] == "budget_exhausted" and res_budget["calls"] == 1
              and len(files) == 1, res_budget)
        check("budget: audit фиксирует budget_exhausted",
              '"result": "budget_exhausted"' in _audit(ui_home))
        check("budget: temp очищен", list(sandboxes.iterdir()) == [])

        # 4. timeout: медленный worker при timeout 0.2 → timeout, процесс убит, cleanup
        slow = work / "slow_worker.py"
        slow.write_text("import time\ntime.sleep(5)\nprint('{}')\n", encoding="utf-8")
        _approve(ui_home, _spec("cell-timeout", ["read"], max_calls=2))
        res_timeout = run_cell(ui_home, "cell-timeout", inp, timeout=0.2,
                               worker=slow, temp_parent=sandboxes)
        check("timeout: status timeout и calls=0",
              res_timeout["status"] == "timeout" and res_timeout["calls"] == 0, res_timeout.get("status"))
        check("timeout: audit timeout", '"result": "timeout"' in _audit(ui_home))
        check("timeout: temp очищен", list(sandboxes.iterdir()) == [])
        check("timeout: sandbox_cleaned=true", res_timeout["sandbox_cleaned"] is True)

        # 5. неодобренная/отозванная/подделанный манифест — отказ без исполнения
        propose_cell(ui_home, _spec("cell-pending", ["read"], max_calls=2))
        try:
            run_cell(ui_home, "cell-pending", inp, temp_parent=sandboxes)
            refused_pending = False
        except CellForgeError:
            refused_pending = True
        check("refuse: pending-ячейка не исполняется", refused_pending and list(sandboxes.iterdir()) == [])
        _approve(ui_home, _spec("cell-revoked", ["read"], max_calls=2))
        revoke_cell(ui_home, "cell-revoked", PASSWORD)
        try:
            run_cell(ui_home, "cell-revoked", inp, temp_parent=sandboxes)
            refused_revoked = False
        except CellForgeError:
            refused_revoked = True
        check("refuse: revoked-ячейка не исполняется", refused_revoked and list(sandboxes.iterdir()) == [])
        forged = _spec("cell-forged", ["read"], max_calls=2)
        forged["capabilities"]["write"] = True
        target = ui_home / "data" / "cell-forge" / "approved" / "cell-forged.json"
        target.write_text(json.dumps(forged, ensure_ascii=False), encoding="utf-8")
        try:
            run_cell(ui_home, "cell-forged", inp, temp_parent=sandboxes)
            refused_forged = False
        except CellForgeError:
            refused_forged = True
        check("refuse: подделанный write=true манифест отвергнут", refused_forged
              and list(sandboxes.iterdir()) == [])
        check("refuse: audit содержит refused", '"result": "refused"' in _audit(ui_home))

        # 6. worker напрямую с запрещённым инструментом
        wdir = work / "worker-forbidden"
        (wdir / "input").mkdir(parents=True)
        (wdir / "input" / "a.txt").write_text("alpha\n", encoding="utf-8")
        wproc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "bin" / "cell_worker.py"),
             "--sandbox", str(wdir), "--input", "input", "--tools", "read,write",
             "--max-calls", "2"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        wdata = None
        try:
            wdata = json.loads((wproc.stdout or "").strip().splitlines()[-1])
        except (ValueError, IndexError):
            pass
        check("worker: write в --tools отвергается, файл не изменён",
              wproc.returncode != 0 and isinstance(wdata, dict) and wdata.get("status") == "denied"
              and (wdir / "input" / "a.txt").read_text(encoding="utf-8") == "alpha\n")

        # 7. runtime guard: write/network/shell/read-outside запрещены, read внутри разрешён
        probe = work / "probe.py"
        probe.write_text(
            "import json, socket, subprocess, sys\n"
            "from pathlib import Path\n"
            "sys.path.insert(0, r'" + str(ROOT) + "')\n"
            "from core.cell_sandbox import SandboxViolation, install_guard\n"
            "sandbox = Path(sys.argv[1]); secret = Path(sys.argv[2])\n"
            "install_guard(sandbox, ('read', 'list', 'search'))\n"
            "out = {}\n"
            "try:\n"
            "    out['read'] = (sandbox / 'input' / 'a.txt').read_text()\n"
            "except Exception as e:\n"
            "    out['read'] = type(e).__name__\n"
            "for name, fn in (\n"
            "    ('write', lambda: open(sandbox / 'new.txt', 'w')),\n"
            "    ('network', lambda: socket.socket()),\n"
            "    ('shell', lambda: subprocess.run([sys.executable, '-c', 'pass'])),\n"
            "    ('outside', lambda: secret.read_text()),\n"
            "):\n"
            "    try:\n"
            "        fn(); out[name] = 'allowed'\n"
            "    except SandboxViolation as e:\n"
            "        out[name] = e.code\n"
            "    except Exception as e:\n"
            "        out[name] = type(e).__name__\n"
            "print(json.dumps(out))\n",
            encoding="utf-8")
        secret = work / "secret.txt"
        secret.write_text("SECRET-OUTSIDE\n", encoding="utf-8")
        pproc = subprocess.run(
            [sys.executable, "-B", str(probe), str(wdir), str(secret)],
            cwd=str(wdir), capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30)
        try:
            pdata = json.loads((pproc.stdout or "").strip().splitlines()[-1])
        except (ValueError, IndexError):
            pdata = {}
        check("guard: read внутри разрешён", pdata.get("read") == "alpha\n", pdata)
        check("guard: write/network/shell/read-outside запрещены",
              pdata.get("write") == "write_forbidden" and pdata.get("network") == "network_forbidden"
              and pdata.get("shell") == "shell_forbidden"
              and pdata.get("outside") == "read_outside_sandbox", pdata)
        check("guard: secret снаружи не попал в результат", "SECRET-OUTSIDE" not in json.dumps(pdata))

        # 8. CLI run: JSON, rc=0, аудит, temp очистка
        _approve(ui_home, _spec("cell-cli", ["list", "read", "search"], max_calls=4))
        cproc = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "cell_forge.py"), "run",
             "--id", "cell-cli", "--input", str(inp), "--ui-home", str(ui_home),
             "--query", "beta", "--timeout", "10"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        cdata = None
        try:
            cdata = json.loads(cproc.stdout or "{}")
        except ValueError:
            pass
        check("CLI run: rc=0 и JSON status ok",
              cproc.returncode == 0 and isinstance(cdata, dict) and cdata.get("status") == "ok", cproc.stderr)
        check("CLI run: audit/очистка/вызовы в пределах max_calls",
              isinstance(cdata, dict) and cdata.get("sandbox_cleaned") is True
              and cdata.get("calls", 99) <= cdata.get("max_calls", 0)
              and '"action": "run"' in _audit(ui_home))
        check("CLI run: секрет снаружи не виден", "SECRET-OUTSIDE" not in (cproc.stdout or ""))

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-126: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
