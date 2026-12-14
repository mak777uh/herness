"""Проверка гейта документов: ловит ли он возврат неверного числа.

Отрицательный контроль: подкладываем в CONTINUE.md число, которого нет в
файле, и гейт обязан покраснеть. Затем восстанавливаем.

Срез №23 (VITRINA-STATE-R1): запись NC-029 сделала счёт строк NOT-CLAIMED.md
по маске гейта ровно 29, и подложенное ранее фиксированное «29» стало верным
числом — контроль ослеп (мост 3454: verify_claims 431/1, C-0294). Теперь
подкладывается фактическое + 1 — число, которого в файле нет гарантированно.

    python bin/check_docs_gate.py
"""

from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "CONTINUE.md"


def run_gate() -> tuple[int, str]:
    result = subprocess.run([sys.executable, str(ROOT / "bin" / "gate_docs.py")],
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def main() -> int:
    checks: list[tuple[str, bool]] = []

    code_before, _ = run_gate()
    checks.append(("до подмены гейт зелёный", code_before == 0))

    original = DOC.read_bytes()
    try:
        text = original.decode("utf-8")
        # Подкладываем число, которого в файле нет ГАРАНТИРОВАННО:
        # фактический счёт строк NC- по маске гейта + 1. Фиксированное «29»
        # (введённое при 14 записях) совпало с фактом после NC-029 — ослепло.
        nc = ROOT / "NOT-CLAIMED.md"
        nc_rows = len(re.findall(r"^\| `NC-\d+`",
                                 nc.read_text(encoding="utf-8", errors="replace"), re.M))
        planted = nc_rows + 1
        print(f"фактически строк NC-: {nc_rows}; подкладываю {planted}")
        injected = text.replace(
            "`NOT-CLAIMED.md` — чего не утверждаем (число — в самом файле)",
            f"`NOT-CLAIMED.md` — {planted} записей")
        if injected == text:
            print("не удалось подложить число: шаблон не найден — это UNKNOWN")
            return 2
        DOC.write_text(injected, encoding="utf-8")
        code_after, out_after = run_gate()
        caught = code_after != 0 and str(planted) in out_after
        checks.append(("подложенное число поймано", caught))
        if not caught:
            print("вывод гейта после подмены:")
            print(out_after[-400:])
    finally:
        DOC.write_bytes(original)

    code_restored, _ = run_gate()
    checks.append(("после восстановления снова зелёный", code_restored == 0))

    bad = 0
    for title, ok in checks:
        if not ok:
            bad += 1
        print(f"{'ok  ' if ok else 'FAIL'} {title}")
    print()
    if bad:
        print(f"[FAIL] провалено: {bad} из {len(checks)}")
        return 1
    print(f"[ok] пройдено: {len(checks)} из {len(checks)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
