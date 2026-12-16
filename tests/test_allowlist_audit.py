"""E-0104 ALLOWLIST-AUTOMATION-R1: учёт слепой зоны gate_secrets на мутантах.

RED @ 2e56ac4 (research/outputs/ALLOWLIST-AUTOMATION-R1-RED.txt): bare-токен
gh_token-класса в tests/ даёт 0 проблем gate_secrets — слепой квадрант T-034 №1.
Здесь те же классы несоответствия на temp-корнях обязаны дать предписанный rc:
нелегализованное подавление, устаревшая/битая/внезонная строка, неизвестный
pattern_id, отсутствие манифеста — красные; легализованное подавление и чистые
файлы в зоне — зелёные.

Запуск: python tests/test_allowlist_audit.py
Windows и POSIX: без QEMU, сети, секретов. Прибор гоняется на temp-корнях с
--hs на РЕАЛЬНЫЙ bin/hs.py (паттерны/зоны живого дерева), мутанты — файлы в temp.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "allowlist_audit.py"
HS = ROOT / "bin" / "hs.py"

TOKEN = "gho_" + "A1b2C3d4E5f6G7h8J9k0L1m2N3o4P5q6R7"
RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_audit(root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(AUDIT), "--root", str(root), "--hs", str(HS)],
        capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout + proc.stderr


def make_root(files: dict[str, str], manifest: str | None) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="allowlist-audit-"))
    for rel, text in files.items():
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / rel).write_text(text, encoding="utf-8")
    if manifest is not None:
        (tmp / "lab").mkdir(exist_ok=True)
        (tmp / "lab" / "secrets-allowlist.jsonl").write_text(manifest, encoding="utf-8")
    return tmp


def entry(path: str, pattern_id: str) -> str:
    return json.dumps({"path": path, "pattern_id": pattern_id,
                       "reason": "синтетика suite E-0104", "date": "2026-12-05"},
                      ensure_ascii=False) + "\n"


def main() -> int:
    # C1: честное живое дерево — число подавлений равно числу строк манифеста
    # (не фиксируем 1: легализации добавляются вместе с синтетическими тестами).
    manifest_lines = sum(
        1 for line in (ROOT / "lab" / "secrets-allowlist.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    rc, out = run_audit(ROOT)
    check(rc == 0 and "вердикт: PASS" in out
          and f"подавленных совпадений: {manifest_lines} пар" in out
          and f"строк манифеста: {manifest_lines}" in out,
          f"C1 живое дерево: rc={rc}, ожидался PASS с {manifest_lines} парой(ами) и строками")

    # C2: нелегализованное подавление — bare-токен в зоне, манифест пуст.
    root = make_root({"tests/injected.py": f"# {TOKEN}\n"}, manifest="")
    rc, out = run_audit(root)
    check(rc == 1 and "нелегализованное подавление" in out and "gh_token" in out,
          f"C2 нелегализованное: rc={rc}, ожидался 1 с gh_token")

    # C3: легализованное подавление зелёное; негативный контроль — файл без
    # секрет-паттернов в зоне не требует строки манифеста.
    root = make_root({"tests/injected.py": f"# {TOKEN}\n", "tests/clean.py": "print('ok')\n"},
                     manifest=entry("tests/injected.py", "gh_token"))
    rc, out = run_audit(root)
    check(rc == 0 and "вердикт: PASS" in out and "строк манифеста: 1" in out,
          f"C3 легализованное: rc={rc}, ожидался 0 (чистый файл без строки)")

    # C4: устаревшая строка — манифест требует совпадения, которого нет.
    root = make_root({"tests/clean.py": "print('ok')\n"},
                     manifest=entry("tests/other.py", "gh_token"))
    rc, out = run_audit(root)
    check(rc == 1 and "устаревшая строка манифеста" in out,
          f"C4 устаревшая: rc={rc}, ожидался 1 с устаревшей строкой")

    # C5: битая строка манифеста — fail-closed парсинга.
    root = make_root({"tests/clean.py": "print('ok')\n"}, manifest="not json {{\n")
    rc, out = run_audit(root)
    check(rc == 1 and "битая строка манифеста" in out,
          f"C5 битая строка: rc={rc}, ожидался 1 с битой строкой")

    # C6: неизвестный pattern_id — fail-closed словаря классов.
    root = make_root({"tests/injected.py": f"# {TOKEN}\n"},
                     manifest=entry("tests/injected.py", "bogus_class"))
    rc, out = run_audit(root)
    check(rc == 1 and "неизвестный pattern_id" in out,
          f"C6 неизвестный pattern_id: rc={rc}, ожидался 1 с неизвестным pattern_id")

    # C7: внезонная строка — path вне allowlist-зон (совпадение там не подавляется).
    root = make_root({"tests/clean.py": "print('ok')\n"},
                     manifest=entry("docs/x.py", "gh_token"))
    rc, out = run_audit(root)
    check(rc == 1 and "внезонная строка" in out,
          f"C7 внезонная: rc={rc}, ожидался 1 с внезонной строкой")

    # C8: нет манифеста — подавления не учтены, fail-closed.
    root = make_root({"tests/injected.py": f"# {TOKEN}\n"}, manifest=None)
    rc, out = run_audit(root)
    check(rc == 1 and "нет манифеста легализаций" in out,
          f"C8 нет манифеста: rc={rc}, ожидался 1 с отсутствием манифеста")

    failed = [name for ok, name in RESULTS if not ok]
    for ok, name in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
