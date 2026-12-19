"""E-0154 KERNEL-PROFILE-R1 (№80, S, P0, блок М, волна 0): объявленный
профиль ядра как машина — lab/kernel_profile.json (алфавит syscall'ов с
источниками file:line, флаги openat2, namespaces, сокет-фильтр seccomp-BPF,
стены kernel_audit.py WALLS 29, MODULES=n; извлекается из существующих
артефактов, БЕЗ загрузки VM), прибор bin/kernel_profile_probe.py fail-closed
(обе стороны: syscall в коде вне профиля RED — негатив P-K4 подложенный
лишний syscall 1/1; источник без кода RED; стены <-> WALLS; эталонный
конфиг; матрица без вердикта RED), генерируемый docs/KERNEL-SWAP.md
(сверка байт-в-байт, «X из Y стен непереносимы нативно»).

RED на baseline cfc3602 (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора/профиля/docs нет,
suite в манифесте отсутствует (133).

GREEN 6/6: self-test 10/10 (P-K4 в кейсах), живой --check rc=0
(syscall 20, источников 38, стен 29, конфигов 5, непереносимых
нативно 13, docs сверка ок), песочница (3 порчи → RED, восстановление
→ зелёный), docs-дрейф/N/A-контроль, статика (области J-01, 0 сетевых
импортов, сид профиля), манифест 134.

Структура: def main() + __Main__-гейт — контракт custom-main манифеста.

Запуск: python3 tests/test_kernel_profile.py (чистый Python,
cargo/lake не нужны; VM НЕ загружается).
"""
from __future__ import annotations

import json
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "kernel_profile_probe.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
PROFILE = ROOT / "lab" / "kernel_profile.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(args, timeout=300):
    return subprocess.run([sys.executable, str(INSTRUMENT), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def load_module():
    """Прибор как модуль: песочница self-test берётся из него самого."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import bin.kernel_profile_probe as mod  # noqa: PLC0415
    return mod


def _parse_summary(out: str) -> dict:
    """«syscall: 20; источников: 38; стен: 29; …; docs: сверка ок»."""
    data: dict[str, str] = {}
    for part in out.replace("\n", " ").split(";"):
        if ":" in part:
            key, _, value = part.partition(":")
            data[key.strip()] = value.strip()
    return data


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed, P-K4 в кейсах)
    if INSTRUMENT.is_file():
        proc = invoke(["--self-test"], timeout=600)
        ok = (proc.returncode == 0 and "мутантов: 10; провалов: 0" in proc.stdout
              and "kexec_load" in proc.stdout)
        check(ok, f"прибор kernel_profile_probe.py: self-test 10/10 rc=0, "
                  f"негатив P-K4 kexec_load в кейсах (rc={proc.returncode})")
    else:
        check(False, "прибор bin/kernel_profile_probe.py существует (fail-closed)")

    # 2. живой --check rc=0: syscall 20, источников 38, стен 29, конфигов 5,
    #    непереносимых нативно 13, docs сверка ок
    proc = invoke(["--check"])
    data = _parse_summary(proc.stdout or "")
    ok = (proc.returncode == 0 and data.get("syscall") == "20"
          and data.get("источников") == "38" and data.get("стен") == "29"
          and data.get("конфигов") == "5"
          and "непереносимых нативно 13" in (proc.stdout or "")
          and "сверка ок" in (proc.stdout or ""))
    check(ok, f"живой --check rc=0: syscall {data.get('syscall', '?')}; "
              f"источников {data.get('источников', '?')}; стен {data.get('стен', '?')}; "
              f"конфигов {data.get('конфигов', '?')}; матрица "
              f"«{data.get('матрица', '?')}»; docs сверка ок (rc={proc.returncode})")

    # 3. песочница: три порчи → RED; восстановление → зелёный (фикстуры прибора)
    try:
        mod = load_module()
        with tempfile.TemporaryDirectory(prefix="kp-suite-") as base0:
            base = Path(base0)
            reds = []
            for corrupt in ("stranger-syscall", "source-lie", "config-wall"):
                rc = invoke(["--check", "--root",
                             str(mod._sandbox(base, corrupt))]).returncode
                reds.append(rc == 1)
            green = invoke(["--check", "--root", str(mod._sandbox(base))]).returncode == 0
            check(all(reds) and green,
                  f"песочница: подложенный syscall → RED ({reds[0]}); источник-враньё → "
                  f"RED ({reds[1]}); конфиг-стена → RED ({reds[2]}); "
                  f"восстановление → зелёный ({green})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"песочница: фикстуры прибора доступны ({type(exc).__name__}: {exc})")

    # 4. docs-дрейф → RED; --docs регенерирует; нет исходников → rc=2 N/A, не зелёный
    try:
        mod = load_module()
        with tempfile.TemporaryDirectory(prefix="kp-suite-") as base0:
            base = Path(base0)
            rc_drift = invoke(["--check", "--root",
                               str(mod._sandbox(base, "docs-drift"))]).returncode
            root_restore = mod._sandbox(base, "docs-drift")
            rc_docs = invoke(["--docs", "--root", str(root_restore)]).returncode
            rc_after = invoke(["--check", "--root", str(root_restore)]).returncode
            rc_nocode = invoke(["--check", "--root",
                                str(mod._sandbox(base, "no-code"))])
            ok_na = (rc_nocode.returncode == 2 and "N/A, не зелёный" in rc_nocode.stdout)
            check(rc_drift == 1 and rc_docs == 0 and rc_after == 0 and ok_na,
                  f"docs-дрейф → RED ({rc_drift == 1}); --docs регенерирует и --check "
                  f"зелёный ({rc_docs == 0 and rc_after == 0}); нет исходников → "
                  f"rc=2 честный N/A ({ok_na})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"docs/N/A-контроль: фикстуры прибора доступны ({type(exc).__name__}: {exc})")

    # 5. статика: области J-01 в docstring, 0 сетевых импортов, сид профиля
    src = INSTRUMENT.read_text(encoding="utf-8") if INSTRUMENT.is_file() else ""
    ok_domain = ("domain: code+profile+docs" in src and "quantifier: ∀" in src
                 and "empty: FAIL" in src)
    net_hits = len(re.findall(r"import socket|urllib|requests|http", src))
    seed_ok = False
    flags_ok = False
    try:
        data = json.loads(PROFILE.read_text(encoding="utf-8"))
        names = [row["name"] for row in data["syscalls"]]
        seed_ok = (len(names) == 20 and names == sorted(names)
                   and len(set(names)) == 20)
        flags = [row["name"] for row in data["openat2_flags"]]
        flags_ok = (flags == ["RESOLVE_BENEATH", "RESOLVE_NO_MAGICLINKS",
                              "RESOLVE_NO_SYMLINKS", "RESOLVE_NO_XDEV"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    check(ok_domain and net_hits == 0 and seed_ok and flags_ok,
          f"статика: области J-01 объявлены ({ok_domain}); сетевых импортов "
          f"{net_hits} (0; имя «socket» в приборе — данные алфавита, не импорт); "
          f"сид: 20 syscall-имён сортированы ({seed_ok}); флаги 4 по порядку ({flags_ok})")

    # 6. манифест 134 + свой entry custom-main minimum_checks 6
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_kernel_profile.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 151)
    check(ok_manifest,
          f"манифест: test_kernel_profile.py custom-main minimum_checks 6, "
          f"Python {count}/151")

    # 7. T-401 / F-01: Landlock wording without restrict_self is caught red.
    try:
        spec = importlib.util.spec_from_file_location(
            "kernel_audit_t401", ROOT / "bin" / "kernel_audit.py")
        ka = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ka)
        claim_red = bool(ka.landlock_claim_problems(
            "Landlock ограничивает файлы процесса.", application_present=False))
        honest_green = not ka.landlock_claim_problems(
            "Landlock только проверяется, не применяется: ABI-проба; "
            "openat2 + seccomp-BPF.", application_present=False)
        app_ok = not ka.landlock_claim_problems(
            "Landlock ограничивает файлы процесса.", application_present=True)
        arch_ok = not ka.architecture_landlock_problems(ROOT)
        check(claim_red and honest_green and app_ok and arch_ok,
              f"T-401 Landlock claim: «Landlock ограничивает» без restrict_self → "
              f"RED ({claim_red}); честная формулировка → GREEN ({honest_green}); "
              f"с application token не ложно-красный ({app_ok}); ARCHITECTURE → GREEN ({arch_ok})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"T-401 Landlock claim negative control: {type(exc).__name__}: {exc}")

    # 8. T-401 / F-05: boundary claim without verified-on → red; valid registry → green.
    try:
        positive = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "claim_boundaries.py"), "--check"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        boundary = json.loads((ROOT / "lab" / "boundary-claims.json").read_text(encoding="utf-8"))
        broken = json.loads(json.dumps(boundary))
        broken["claims"][0].pop("verified-on", None)
        with tempfile.TemporaryDirectory(prefix="bc-suite-") as base0:
            bad = Path(base0) / "boundary-bad.json"
            bad.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
            negative = subprocess.run(
                [sys.executable, str(ROOT / "bin" / "claim_boundaries.py"),
                 "--check", "--file", str(bad)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        missing_red = negative.returncode == 1 and "verified-on" in negative.stdout
        check(positive.returncode == 0 and missing_red,
              f"T-401 verified-on gate: реестр GREEN ({(positive.stdout or '').strip()[:90]}); "
              f"без verified-on → RED ({missing_red})")
    except (json.JSONDecodeError, KeyError, OSError, IndexError) as exc:
        check(False, f"T-401 verified-on gate: {type(exc).__name__}: {exc}")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
