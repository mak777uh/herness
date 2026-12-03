"""E-0094: gate_recall — экзамен recall: дефекты известных классов против гейтов.

Принцип 3 (marfagenez gate_recall_exam): гейт, который не ловит дефекты известных
классов, — театр. Сценарии с классами из реестра отказов (lab/failures) подкладываются
в disposable-копию живого дерева; назначенный гейт обязан покраснеть; recall =
поймано/всего — живое число прогона, а не свойство гейта. Периодическая lane
(bin/gate_recall.py), не preflight и не gates.

Fail-closed границы: базовая линия на чистой копии обязана быть 0 проблем, иначе
VOID (грязная инструментация — не recall); инъекция, не изменившая дерево, — VOID,
а не «пропуск»; пустой набор сценариев — не успех; назначенный гейт, промолчавший
при must_catch, краснит экзамен, даже если дефект поймал другой гейт (прецедент
marfagenez 861ea: gap-классы «поймались» чужим дрейфом); задокументированный
пробел (must_catch=False с gap_note) не краснит, но обязан быть перечислен.

Запуск: python tests/test_gate_recall.py
Windows и POSIX: 10/10 без N/A. Сеть, QEMU, секреты и owner keys не используются.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


@contextmanager
def step(message: str):
    """Одна проверка = ровно одна запись: исключение становится FAIL с текстом."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        check(False, f"{message} ({type(exc).__name__}: {exc})")


def load_tool():
    from bin import gate_recall  # noqa: PLC0415

    return gate_recall


def load_hs():
    from bin import hs  # noqa: PLC0415

    return hs


def git(base: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=str(base), capture_output=True, check=False)


def build_tree(base: Path) -> None:
    """Мини-дерево с git-историей: sandbox требует worktree, dirt-контроль — чистоту.

    Файлы — только те, что читают фейковые гейты и инъекции; реальные сценарии
    инструмента на этом дереве не запускаются (focused suite судит механику).
    """
    (base / "lab" / "prereg").mkdir(parents=True)
    (base / "lab" / "failures").mkdir(parents=True)
    (base / "docs").mkdir(parents=True)
    (base / "README.md").write_text("# Мини\n\nТекст без счётчиков.\n", encoding="utf-8")
    (base / "CLAIMS.md").write_text(
        "# CLAIMS\n\n| C-9001 | строка | test | `python -c \"print('x')\"` | "
        "research/outputs/a.txt | 03.12.2026 | `x` |\n",
        encoding="utf-8",
    )
    (base / "REQUIREMENTS.md").write_text("# Требования\n", encoding="utf-8")
    (base / "docs" / "CONTINUE.md").write_text("# Продолжение\n", encoding="utf-8")
    (base / "lab" / "prereg" / "P-0001.json").write_text("{}", encoding="utf-8")
    (base / "lab" / "registry.json").write_text(
        '{"experiments": [], "program": {"next_hypotheses": []}}', encoding="utf-8"
    )
    (base / "lab" / "failures" / "F-0001.md").write_text("class: doc-drift\n", encoding="utf-8")
    git(base, "init", "-q")
    git(base, "add", "-A")
    git(base, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "init")


def catcher(marker: str, problem: str):
    def gate(root: Path) -> list[str]:
        return [problem] if (root / marker).exists() else []

    return gate


def plant_marker(marker: str):
    def inject(root: Path) -> list[str]:
        (root / marker).write_text("x", encoding="utf-8")
        return [marker]

    return inject


def plant_silent(root: Path) -> list[str]:
    # Инъекция объявляет цель, но дерево не меняет: silent plant обязан стать VOID.
    return ["README.md"]


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "tree"
        base.mkdir()
        tool = None
        with step("инструмент bin/gate_recall.py существует; сценарии и поля валидны"):
            tool = load_tool()
            scenarios = tool.SCENARIOS
            real_classes = {
                match
                for path in (ROOT / "lab" / "failures").glob("*.md")
                for match in re.findall(r"^class:\s*(\S+)", path.read_text(encoding="utf-8"), re.M)
            }
            ids = [item["id"] for item in scenarios]
            fields_ok = all(
                item.get("class") and item.get("expected") and callable(item.get("inject"))
                and isinstance(item.get("must_catch"), bool)
                for item in scenarios
            )
            classes_ok = all(item["class"] in real_classes for item in scenarios)
            check(
                len(scenarios) >= 10 and len(set(ids)) == len(ids) and fields_ok and classes_ok,
                f"инструмент bin/gate_recall.py существует; {len(scenarios)} сценариев, поля "
                f"валидны, классы из реестра отказов (чужой класс: "
                f"{sorted({item['class'] for item in scenarios} - real_classes)})",
            )

        with step("назначенные гейты существуют в контурах hs.gate_circuits()"):
            hs = load_hs()
            circuit_a, circuit_b = hs.gate_circuits()
            names = [name for name, _ in circuit_a + circuit_b]
            expected = {item["expected"] for item in tool.SCENARIOS if item["must_catch"]}
            check(
                len(names) == len(set(names)) and "живые числа" in names
                and expected <= set(names),
                f"назначенные гейты существуют в контурах ({len(names)} гейтов, "
                f"уникальны; чужие: {sorted(expected - set(names))})",
            )

        build_tree(base)

        with step("грязная базовая линия → VOID, не recall"):
            gates = [("грязный", lambda root: ["проблема на чистой копии"])]
            scenarios = [{"id": "S-01", "class": "doc-drift", "must_catch": True,
                          "expected": "грязный", "inject": plant_marker("RECALL-MARK")}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            check(rc != 0 and "VOID" in report,
                  f"грязная базовая линия → VOID, не recall (rc={rc})")

        with step("дефект ловится назначенным гейтом; атрибуция и recall в отчёте"):
            gates = [("ловец", catcher("RECALL-MARK", "поймал: маркер"))]
            scenarios = [{"id": "S-01", "class": "doc-drift", "must_catch": True,
                          "expected": "ловец", "inject": plant_marker("RECALL-MARK")}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            check(
                rc == 0 and "ловец" in report and "1/1" in report,
                f"дефект ловится назначенным гейтом; атрибуция и recall в отчёте "
                f"(rc={rc}, recall: {'есть' if '1/1' in report else 'нет'})",
            )

        with step("назначенный гейт молчит при must_catch → rc=1, даже если поймал другой"):
            gates = [("молчун", lambda root: []),
                     ("ловец", catcher("RECALL-MARK", "поймал: маркер"))]
            scenarios = [{"id": "S-01", "class": "doc-drift", "must_catch": True,
                          "expected": "молчун", "inject": plant_marker("RECALL-MARK")}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            # «пропущен» — молчание всех (назначенный молчит, других ловцов нет):
            # сильнейшая форма молчания, экзамен краснит так же.
            rc2, report2 = tool.run_exam(base, gates=[("молчун", lambda root: [])],
                                         scenarios=scenarios)
            check(rc != 0 and "молчит" in report
                  and rc2 != 0 and "пропущен" in report2,
                  f"назначенный гейт молчит при must_catch → rc=1 (rc={rc}, "
                  f"никто не поймал: rc={rc2})")

        with step("silent plant → VOID, не «поймано» и не «пропуск»"):
            gates = [("ловец", catcher("RECALL-MARK", "поймал: маркер"))]
            scenarios = [{"id": "S-04", "class": "doc-drift", "must_catch": True,
                          "expected": "ловец", "inject": plant_silent}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            check(rc != 0 and "VOID" in report and "не изменил" in report,
                  f"silent plant → VOID (rc={rc})")

        with step("задокументированный пробел (must_catch=False) не краснит"):
            gates = [("ловец", catcher("RECALL-MARK", "поймал: маркер"))]
            scenarios = [{"id": "S-03", "class": "invented-premise", "must_catch": False,
                          "expected": "—", "gap_note": "истинность прозы не проверяется",
                          "inject": plant_marker("RECALL-GAP")}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            check(
                rc == 0 and "пробел" in report and "истинность прозы" in report,
                f"задокументированный пробел не краснит (rc={rc})",
            )

        with step("пустой набор сценариев — не успех"):
            rc, report = tool.run_exam(base, gates=[("ловец", catcher("M", "x"))], scenarios=[])
            check(rc != 0, f"пустой набор сценариев — не успех (rc={rc})")

        with step("отчёт содержит классы, recall, дату и N/A-гейты (N/A — не ловец)"):
            def gate_na(root: Path) -> list[str]:
                raise hs.MissingData("нет данных для мини-дерева")

            gates = [("ловец", catcher("RECALL-MARK", "поймал: маркер")),
                     ("н/д", gate_na)]
            scenarios = [{"id": "S-01", "class": "doc-drift", "must_catch": True,
                          "expected": "ловец", "inject": plant_marker("RECALL-MARK")}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            lines = report.splitlines()
            catchers_row = next((line for line in lines if line.startswith("| S-01")), "")
            check(
                rc == 0 and "N/A" in report and "н/д" in report
                and "н/д" not in catchers_row and "по классам" in report
                and re.search(r"дата: \d{2}\.\d{2}\.\d{4}", report) is not None,
                "отчёт содержит классы, recall, дату; N/A-гейты перечислены и не ловцы",
            )

        with step("живое дерево не мутируется; dirt-контроль отличает чистое от грязного"):
            snapshot = {
                path.relative_to(base).as_posix(): path.read_bytes()
                for path in sorted(base.rglob("*")) if path.is_file() and ".git" not in path.parts
            }
            gates = [("ловец", catcher("RECALL-MARK", "поймал: маркер"))]
            scenarios = [{"id": "S-01", "class": "doc-drift", "must_catch": True,
                          "expected": "ловец", "inject": plant_marker("RECALL-MARK")}]
            rc, report = tool.run_exam(base, gates=gates, scenarios=scenarios)
            after = {
                path.relative_to(base).as_posix(): path.read_bytes()
                for path in sorted(base.rglob("*")) if path.is_file() and ".git" not in path.parts
            }
            clean_dirt = tool.instrumentation_dirt(base)
            (base / "bin").mkdir()
            (base / "bin" / "x.py").write_text("x = 1\n", encoding="utf-8")
            dirty_dirt = tool.instrumentation_dirt(base)
            check(
                rc == 0 and snapshot == after and clean_dirt is None and dirty_dirt is not None,
                f"живое дерево не мутируется; dirt-контроль различает чистое/грязное "
                f"(чистое: {clean_dirt!r}, грязное: {bool(dirty_dirt)})",
            )

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
