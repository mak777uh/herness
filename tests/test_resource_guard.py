"""E-0152 RESOURCE-GUARD-R1 + DEFERRED-REGISTRY-R1 (№72, блок М, волна 0):
дисциплина ресурсов (guard: MemAvailable + ФИЗИЧЕСКИЙ диск /mnt/c DrVfs —
урок VHDX PROBE=44, отказ порога rc=3 с причиной, N/A rc=2 не зелёный)
и реестр отложенного (lab/deferred.jsonl, 4 обязательных поля, empty: FAIL).

RED на baseline 1c73834 (прогноз prereg — 0/8): все восемь красные
отсутствием инструментации среза — приборов нет, реестра нет, suite в
манифесте отсутствует (131).

GREEN 8/8: self-test 10/10 + 10/10 (мутанты порогов и полей ловятся),
песочница guard (green rc=0, mem/disk ниже → rc=3, нет тома → rc=2
«N/A, не зелёный», битый meminfo → rc=2), deferred --check живого дерева
(>= 20 лейнов, поля непустые, дублей 0), статика (области J-01 объявлены,
пороги 2048/2, /mnt/c DrVfs, сетевых вызовов 0), 22 обязательных lane-id,
живой guard-контракт (rc=0 на хосте ИЛИ rc=2 N/A в CI, никогда тихий),
манифест 132.

Структура: def main() + __Main__-гейт — контракт custom-main манифеста.

Запуск: python3 tests/test_resource_guard.py (чистый Python; /mnt/c и
живой lean НЕ требуются — песочница и статика самодостаточны).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "bin" / "resource_guard.py"
LANES = ROOT / "bin" / "deferred_lanes.py"
DEFERRED = ROOT / "lab" / "deferred.jsonl"
MANIFEST = ROOT / "tests" / "test-manifest.json"

REQUIRED_LANES = [
    "cslib-probe", "mathlib-theorems", "lean-social-choice-port", "verus-z3",
    "kani-cbmc", "aeneas-charon", "hax", "tla-tlc", "alloy-6", "spin-nusmv",
    "qemu-kernel", "gates-full-mutation", "catala", "coq-vst-certikos",
    "dafny-z3", "sel4-study", "compcert-study", "muen-study", "bao-study",
    "sel4-vmm", "firecracker-cloudhypervisor", "real-hardware",
]

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(instrument: Path, args, timeout=120):
    """Устойчив к отсутствию прибора (RED на baseline): 127 вместо исключения."""
    try:
        return subprocess.run([sys.executable, str(instrument), *args],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except OSError:
        import types
        return types.SimpleNamespace(returncode=127, stdout="", stderr="нет прибора")


def load_guard_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rg_guard", GUARD)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("rg_guard", module)
    spec.loader.exec_module(module)
    return module


def load_lanes_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("dl_lanes", LANES)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("dl_lanes", module)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    # 1. resource_guard --self-test 10/10
    rg = invoke(GUARD, ["--self-test"])
    ok1 = (rg.returncode == 0 and "проверок: 10; провалов: 0" in rg.stdout)
    check(ok1, f"resource_guard --self-test: rc={rg.returncode}, {rg.stdout.strip().splitlines()[-1] if rg.stdout.strip() else 'нет вывода'}")

    # 2. deferred_lanes --self-test 10/10
    dl = invoke(LANES, ["--self-test"])
    ok2 = (dl.returncode == 0 and "проверок: 10; провалов: 0" in dl.stdout)
    check(ok2, f"deferred_lanes --self-test: rc={dl.returncode}, {dl.stdout.strip().splitlines()[-1] if dl.stdout.strip() else 'нет вывода'}")

    # 3. песочница guard: зелёный, оба отказа порога, N/A fail-closed, битый вход
    try:
        guard = load_guard_module()
        sandbox_ok = True
        detail = []
        with tempfile.TemporaryDirectory(prefix="rg-suite-") as tmp:
            mem = Path(tmp) / "meminfo"
            mem.write_text("MemAvailable: 8388608 kB\n", encoding="utf-8")
            out: list[str] = []
            rc_green = guard.check(2048, 2, str(mem), tmp, print_out=out.append)
            sandbox_ok &= rc_green == 0 and "PASS" in "\n".join(out)
            detail.append(f"green rc={rc_green}")
            out = []
            rc_mem = guard.check(999999, 2, str(mem), tmp, print_out=out.append)
            sandbox_ok &= rc_mem == 3 and "память" in "\n".join(out)
            detail.append(f"mem-below rc={rc_mem}")
            out = []
            rc_disk = guard.check(2048, 999999, str(mem), tmp, print_out=out.append)
            sandbox_ok &= rc_disk == 3 and "диск" in "\n".join(out)
            detail.append(f"disk-below rc={rc_disk}")
            out = []
            rc_mount = guard.check(2048, 2, str(mem), "/nonexistent-suite-mount", print_out=out.append)
            sandbox_ok &= rc_mount == 2 and "N/A, не зелёный" in "\n".join(out)
            detail.append(f"no-mount rc={rc_mount}")
            bad = Path(tmp) / "bad"
            bad.write_text("MemFree: 1 kB\n", encoding="utf-8")
            out = []
            rc_bad = guard.check(2048, 2, str(bad), tmp, print_out=out.append)
            sandbox_ok &= rc_bad == 2 and "N/A, не зелёный" in "\n".join(out)
            detail.append(f"malformed rc={rc_bad}")
        check(sandbox_ok, f"песочница guard: {', '.join(detail)} (rc 0/3/3/2/2, N/A не зелёный)")
    except Exception as exc:  # noqa: BLE001 — RED на baseline: прибор отсутствует, FAIL а не крэш
        check(False, f"песочница guard: модуль недоступен ({type(exc).__name__}: {exc})")

    # 4. deferred_lanes --check живого дерева: rc=0, лейнов >= 20, поля, дубли
    live = invoke(LANES, ["--check"])
    lanes_live = 0
    unique = True
    fields_ok = True
    try:
        rows = [json.loads(line) for line in DEFERRED.read_text(encoding="utf-8").splitlines() if line.strip()]
        lanes_live = len(rows)
        names = [row.get("lane") for row in rows]
        unique = len(set(names)) == len(names) and all(names)
        fields_ok = all(
            isinstance(row.get(field), str) and row.get(field, "").strip()
            for row in rows
            for field in ("lane", "pin", "unblock_trigger", "cost_estimate")
        )
    except (OSError, json.JSONDecodeError):
        fields_ok = False
    ok4 = (live.returncode == 0 and lanes_live >= 20 and unique and fields_ok
           and "дублей: 0" in live.stdout)
    check(ok4, f"deferred --check живое дерево: rc={live.returncode}, лейнов {lanes_live} (>=20), поля {fields_ok}, дубли 0")

    # 5. статика: области J-01 объявлены, пороги/DrVfs упомянуты, сетевых вызовов 0
    rg_src = GUARD.read_text(encoding="utf-8") if GUARD.is_file() else ""
    dl_src = LANES.read_text(encoding="utf-8") if LANES.is_file() else ""
    ok_area = ("domain: fs" in rg_src and "empty: N/A" in rg_src
               and "domain: registry" in dl_src and "empty: FAIL" in dl_src)
    ok_spec = ("2048" in rg_src and "DEFAULT_DISK_GB = 2" in rg_src
               and "/mnt/c" in rg_src and "DrVfs" in rg_src)
    net_marks = [m for m in ("import socket", "import urllib", "import requests",
                             "import http.client", "urllib.request") if m in rg_src or m in dl_src]
    check(ok_area and ok_spec and not net_marks,
          f"статика: области J-01 ({ok_area}), пороги 2048/2 + /mnt/c DrVfs ({ok_spec}), сетевых вызовов 0 ({not net_marks})")

    # 6. обязательные 22 lane-id присутствуют в живом реестре
    try:
        rows = [json.loads(line) for line in DEFERRED.read_text(encoding="utf-8").splitlines() if line.strip()]
        present = {row.get("lane") for row in rows}
        missing = [lane for lane in REQUIRED_LANES if lane not in present]
    except (OSError, json.JSONDecodeError):
        missing = REQUIRED_LANES
    check(not missing,
          f"обязательные лейны: {len(REQUIRED_LANES) - len(missing)}/{len(REQUIRED_LANES)} присутствуют"
          + (f", нет: {', '.join(missing[:5])}" if missing else ""))

    # 7. живой guard-контракт: rc=0 (хост) ИЛИ rc=2 N/A-контракт (CI); deferred повтор байт-в-байт
    live_guard = invoke(GUARD, ["--check"])
    guard_contract = ((live_guard.returncode == 0 and "PASS" in live_guard.stdout)
                      or (live_guard.returncode == 2 and "N/A, не зелёный" in live_guard.stdout
                          and "PASS" not in live_guard.stdout))
    live1 = invoke(LANES, ["--check"])
    live2 = invoke(LANES, ["--check"])
    det = live1.stdout == live2.stdout
    check(guard_contract and det,
          f"живой guard-контракт: rc={live_guard.returncode} (0 хост / 2 N/A CI, не тихий: {guard_contract}); "
          f"deferred --check повтор байт-в-байт ({det})")

    # 8. манифест 132 + свой entry (пин среза)
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_resource_guard.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 8 and count == 137)
    check(ok_manifest,
          f"манифест: test_resource_guard.py custom-main minimum_checks 8, "
          f"Python {count}/137")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
