#!/usr/bin/env python3
"""callgraph_gate — обёртка гейта «граф» контура A (E-0132 CALLGRAPH-R1, ADR-0067).

Живой прогон прибора tools/callgraph над деревом: cargo run offline-first
(при сетевой ошибке ретрай без --offline — CI), вердикт PASS, корней 7,
нарушений 0, и рэтчет детерминизма: свежий отчёт байт-в-байт равен
закоммиченному research/outputs/callgraph-report.json. Недоступность cargo,
отсутствие крейта или расхождение отчёта — провал (fail-closed), а не N/A:
свойство заявлено о дереве, «проверить нечем» не имеет права звучать зелёным.

Область прибора объявлена в гейте «граф» bin/hs.py (domain: fs; ∀; FAIL).
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRATE_REL = "tools/callgraph"
REPORT_REL = "research/outputs/callgraph-report.json"
TMP_REL = "research/outputs/.callgraph-report.tmp.json"
EXPECTED_ROOTS = 7
RUN_ARGS = ("run --offline -- --src ../../core-rs/src --clippy ../../core-rs/clippy.toml "
            "--out ../../research/outputs/.callgraph-report.tmp.json")


def _wsl_path(path: Path) -> str:
    """Windows-путь → путь WSL (/mnt/<drive>/...); тот же контракт, что rust_tests."""
    text = path.resolve().as_posix()
    if re.match(r"^[A-Za-z]:/", text):
        return "/mnt/" + text[0].lower() + text[2:]
    return text


def _shell(script: str, timeout: int = 900) -> tuple[int, str]:
    if sys.platform == "win32":
        command = ["wsl", "-d", "Ubuntu", "--exec", "bash", "-lc", script]
    else:
        command = ["bash", "-lc", script]
    try:
        proc = subprocess.run(command, capture_output=True, timeout=timeout)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"CARGO-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


def _offline_blocked(out: str) -> bool:
    low = out.lower()
    return "offline" in low and ("failed" in low or "error" in low)


def run_instrument(root: Path) -> tuple[int, str]:
    crate_wsl = _wsl_path(root / CRATE_REL)
    guard = f"test -d '{crate_wsl}' || {{ echo 'крейт отсутствует' >&2; exit 3; }}; "

    def build(offline: bool) -> str:
        args = RUN_ARGS if offline else RUN_ARGS.replace("run --offline", "run")
        env = "CARGO_NET_OFFLINE=true " if offline else ""
        # touch: на DrvFs cargo может не заметить правок и судить старый бинарь
        return f"cd '{crate_wsl}' && touch src/main.rs && {env}rustup run stable cargo {args}"

    rc, out = _shell(guard + build(True))
    if rc != 0 and rc != 3 and _offline_blocked(out):
        rc, out = _shell(guard + build(False))
    return rc, out


def problems(root: Path = ROOT) -> list[str]:
    """Расхождения свойства замыкания. Пусто — PASS; любые сбои — FAIL, не N/A."""
    if not (root / CRATE_REL / "src" / "main.rs").exists():
        return [f"{CRATE_REL}/src/main.rs: крейт отсутствует — достижимость нечем проверять (fail-closed)"]
    # зачистка мусора от прошлых прогонов: tmp не должен жить в research/outputs
    (root / TMP_REL).unlink(missing_ok=True)
    rc, out = run_instrument(root)
    if rc == 127 or "CARGO-ABSENT" in out:
        return ["cargo/rustup недоступен: гейт «граф» не смог проверить дерево (fail-closed FAIL, не N/A)"]
    if rc == 3 or "крейт отсутствует" in out:
        return [f"{CRATE_REL}: крейт отсутствует (fail-closed FAIL)"]
    if rc != 0:
        tail = " | ".join(out.strip().splitlines()[-3:])
        return [f"прибор callgraph упал (rc={rc}): {tail}"]
    found: list[str] = []
    if "Вердикт: PASS" not in out:
        found.append("прибор callgraph: вердикт не PASS — от инструментального входа достижим sink")
    m = re.search(r"корней (\d+), нарушений (\d+)", out)
    if not m:
        found.append("сводка «корней/нарушений» не найдена в выводе прибора")
    elif int(m.group(1)) != EXPECTED_ROOTS or int(m.group(2)) != 0:
        found.append(f"корней {m.group(1)}, нарушений {m.group(2)} (ожидалось {EXPECTED_ROOTS} и 0)")
    tmp = root / TMP_REL
    committed = root / REPORT_REL
    if not committed.exists():
        found.append(f"{REPORT_REL}: закоммиченный отчёт отсутствует — рэтчет детерминизма не с чем сверять")
    elif not tmp.exists():
        found.append(f"{TMP_REL}: прибор не записал отчёт — сравнение невозможно")
    else:
        fresh = hashlib.sha256(tmp.read_bytes()).hexdigest()
        good = hashlib.sha256(committed.read_bytes()).hexdigest()
        if fresh != good:
            found.append(f"{REPORT_REL}: свежий отчёт отличается от закоммиченного — дерево сменилось, рэтчет красный")
    (root / TMP_REL).unlink(missing_ok=True)
    return found


if __name__ == "__main__":
    issues = problems(ROOT)
    for line in issues:
        print(f"[FAIL] {line}")
    print(f"[{'ok' if not issues else 'FAIL'}] граф: {len(issues)} проблем")
    sys.exit(0 if not issues else 1)
