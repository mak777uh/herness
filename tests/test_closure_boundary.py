"""E-0092: check_artifacts требует секцию границы в closure-артефактах новых claims.

Принцип 5 (из marfagenez): закрытие обязано говорить, что оно НЕ доказывает.
Правило: claim с артефактом-закрытием (имя файла содержит CLOSURE) и датой из CLAIMS
не раньше 03.12.2026 принимается, только если в свидетельстве есть секция границы —
строка, начинающаяся с «что это не доказывает» или «граница/границы».

Запуск: python tests/test_closure_boundary.py
Windows и POSIX: 8/8 без N/A. QEMU, сеть, секреты и owner keys не используются.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import check_artifacts  # noqa: E402

RESULTS: list[tuple[bool, str]] = []

ROW_WITH = ("| C-8001 | closure с границей | test | `python bin/check_artifacts.py C-8001` | "
            "research/outputs/DEMO-R1-CLOSURE.txt | 03.12.2026 | `Вердикт: PASS` |\n")
ROW_WITHOUT = ("| C-8002 | closure без границы | test | `python bin/check_artifacts.py C-8002` | "
               "research/outputs/NOBOUND-R1-CLOSURE.txt | 03.12.2026 | `Вердикт: PASS` |\n")
ROW_OLD = ("| C-8003 | старый closure без границы | test | `python bin/check_artifacts.py C-8003` | "
           "research/outputs/OLD-R1-CLOSURE.txt | 02.12.2026 | `Вердикт: PASS` |\n")
ROW_PLAIN = ("| C-8004 | обычный claim без границы | test | `python bin/check_artifacts.py C-8004` | "
             "research/outputs/plain.txt | 03.12.2026 | `Вердикт: PASS` |\n")
ROW_LOWER = ("| C-8005 | closure с секцией Границы | test | `python bin/check_artifacts.py C-8005` | "
             "research/outputs/GRAN-R1-CLOSURE.txt | 03.12.2026 | `Вердикт: PASS` |\n")
ROW_EXPECT = ("| C-8006 | closure, ожидание не найдено | test | `python bin/check_artifacts.py C-8006` | "
              "research/outputs/DEMO-R1-CLOSURE.txt | 03.12.2026 | `НЕСУЩЕСТВУЮЩИЙ-МАРКЕР` |\n")

BODY_WITH = ("Вердикт: PASS\n\n======\nЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)\n======\n"
             "- N/A не PASS; полный CI-PASS не заявлен.\n")
BODY_WITHOUT = "Вердикт: PASS\nFocused controls: 8/8; провалов: 0.\n"
BODY_LOWER = "Вердикт: PASS\n\n## Границы\n- полный CI-PASS не заявлен.\n"


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_claim(claim_id: str, row: str, files: dict) -> tuple[int, str]:
    """Прогон настоящего check_artifacts.main на временной claim/evidence паре."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        claims = root / "CLAIMS.md"
        claims.write_text(row, encoding="utf-8")
        for name, body in files.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
        original_root = check_artifacts.ROOT
        original_claims = check_artifacts.CLAIMS
        stderr = io.StringIO()
        try:
            check_artifacts.ROOT = root
            check_artifacts.CLAIMS = claims
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                rc = check_artifacts.main([claim_id])
        finally:
            check_artifacts.ROOT = original_root
            check_artifacts.CLAIMS = original_claims
        return rc, stderr.getvalue()


def main() -> int:
    rc, _ = run_claim("C-8001", ROW_WITH,
                      {"research/outputs/DEMO-R1-CLOSURE.txt": BODY_WITH})
    check(rc == 0, "closure с секцией «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)» принимается")

    rc, err = run_claim("C-8002", ROW_WITHOUT,
                         {"research/outputs/NOBOUND-R1-CLOSURE.txt": BODY_WITHOUT})
    check(rc == 1, "closure без границы (дата >= 03.12.2026) отвергается")
    check("границ" in err, "отказ называет границу в диагностике")

    rc, _ = run_claim("C-8003", ROW_OLD,
                      {"research/outputs/OLD-R1-CLOSURE.txt": BODY_WITHOUT})
    check(rc == 0, "старый closure (02.12.2026) без границы остаётся валиден — история не переписывается")

    rc, _ = run_claim("C-8004", ROW_PLAIN, {"research/outputs/plain.txt": BODY_WITHOUT})
    check(rc == 0, "обычный claim без границы не требует секции")

    rc, _ = run_claim("C-8005", ROW_LOWER,
                      {"research/outputs/GRAN-R1-CLOSURE.txt": BODY_LOWER})
    check(rc == 0, "маркер «Границы» (markdown, нижний регистр) распознаётся")

    rc, _ = run_claim("C-8006", ROW_EXPECT,
                      {"research/outputs/DEMO-R1-CLOSURE.txt": BODY_WITH})
    check(rc == 1, "ожидание по-прежнему обязательно: без совпадения с expect — отказ")

    rc, _ = run_claim("C-8999", ROW_WITH, {})
    check(rc == 2, "неизвестный id по-прежнему даёт rc=2")

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 8 else 1


if __name__ == "__main__":
    raise SystemExit(main())
