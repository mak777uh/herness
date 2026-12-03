"""E-0093: live_numbers — счётчики «N <юнит>» в доках обязаны совпадать с деревом.

Принцип 17 (marfagenez doc_numbers): документ, цитирующий вчерашнее число, устарел,
а устаревшее число выглядит как результат. Базовые находки среза на неизменённом
дереве 4b641a3: README «19 правил» при 23 в policy.json, «Все 356 утверждений»
при 358 строках CLAIMS, «125 слабых из 357» при живом пересчёте 128 из 358,
REQUIREMENTS «30 из 30 гейтов» при 33. Договор: юнит-число в живом доке либо
совпадает с деревом, либо помечено историей («на тот момент» в том же предложении).

Границы дизайна (fail-closed): docs/WHERE-I-STOPPED.md целиком exempt — каждая
запись датирована «Обновление DD.MM.YYYY», это журнал, а не текущее состояние;
строки-утверждения CLAIMS.md — sealed history, проверяется только проза до первой
строки; «инструментов» — НЕ юнит (6 инструментов комнаты против 8 субъектов
политики: два определения, инструмент не гадает); числа больше 5000 — данные.

Запуск: python tests/test_live_numbers.py
Windows и POSIX: 10/10 без N/A. Сеть, QEMU, секреты и owner keys не используются.
"""

from __future__ import annotations

import json
import re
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
    from bin import live_numbers  # noqa: PLC0415

    return live_numbers


def build_tree(base: Path) -> None:
    """Мини-дерево: каждый источник счётчиков под контролем теста.

    Ожидаемые счётты: policy 23, claims 2, experiments 2, hypotheses 1,
    prereg 3, seals 2, failures 2, gates 4, probes 4, manifest 2 Python + 1 Rust,
    claims_audit: 2 строки, слабых 1.
    """
    (base / "lab" / "tools").mkdir(parents=True)
    (base / "lab" / "prereg").mkdir(parents=True)
    (base / "lab" / "failures").mkdir(parents=True)
    (base / "bin").mkdir(parents=True)
    (base / "tests").mkdir(parents=True)
    (base / "docs").mkdir(parents=True)

    policy = {"rules": [{"id": f"r{i}"} for i in range(23)]}
    (base / "lab" / "tools" / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
    registry = {
        "experiments": [{"id": f"E-{i:04d}"} for i in range(2)],
        "program": {"next_hypotheses": [{"id": i} for i in range(1)]},
    }
    (base / "lab" / "registry.json").write_text(json.dumps(registry), encoding="utf-8")
    for i in range(3):
        (base / "lab" / "prereg" / f"P-{i}.json").write_text("{}", encoding="utf-8")
    for i in range(2):
        (base / "lab" / "failures" / f"F-{i:04d}.md").write_text("провал", encoding="utf-8")
    for i in range(2):
        target = base / f"sealed-{i}.txt"
        target.write_text("x", encoding="utf-8")
        (base / f"sealed-{i}.txt.sha256").write_text("0" * 64, encoding="utf-8")

    (base / "bin" / "hs.py").write_text(
        "circuit = [(\"секреты\", gate_secrets), (\"ссылки\", gate_links), "
        "(\"README\", gate_readme_numbers), (\"печати\", gate_seals)]\n",
        encoding="utf-8",
    )
    (base / "bin" / "gate_probe.py").write_text(
        "PROBES = {\"секреты\": (hs.gate_secrets, probe_secrets), "
        "\"ссылки\": (hs.gate_links, probe_links), "
        "\"README\": (hs.gate_readme_numbers, probe_readme_numbers), "
        "\"печати\": (hs.gate_seals, probe_seals)}\n",
        encoding="utf-8",
    )
    manifest = {"python": [{"id": "a"}, {"id": "b"}], "rust": [{"id": "r"}]}
    (base / "tests" / "test-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    # CLAIMS: проза до таблицы живая; строки-утверждения — sealed history
    # (в строке C-9001 сидит «999 правил» — инструмент обязан его НЕ трогать).
    claims = (
        "# CLAIMS\n\nПроза до таблицы.\n\n"
        "| C-9001 | старый эксперимент: тогда было 999 правил | test | "
        "`python bin/check_artifacts.py C-9001` | research/outputs/old.txt | 01.11.2026 | `ok` |\n"
        "| C-9002 | ещё строка | test | `python bin/x.py` | research/outputs/y.txt | "
        "02.11.2026 | `итог 5` |\n"
    )
    (base / "CLAIMS.md").write_text(claims, encoding="utf-8")
    (base / "AGENTS.md").write_text("# AGENTS\n\nТекст без счётчиков.\n", encoding="utf-8")
    (base / "NOT-CLAIMED.md").write_text("# NOT-CLAIMED\n\nТекст без счётчиков.\n", encoding="utf-8")
    (base / "REQUIREMENTS.md").write_text("# REQUIREMENTS\n\nТекст без счётчиков.\n", encoding="utf-8")
    (base / "docs" / "WHERE-I-STOPPED.md").write_text(
        "> **Обновление 01.11.2026.** Тогда в дереве было 777 правил.\n", encoding="utf-8"
    )


README_HEALTHY = (
    "# README\n\n"
    "Живые числа: 23 правила, 2 утверждения, 2 эксперимента, 1 гипотеза,\n"
    "3 пре-регистрации, 2 печати, 2 отказов, 4 гейта, 4 пробы, 2 suite,\n"
    "манифест: 2 Python + 1 Rust, слабые ожидания: 1 слабых из 2.\n"
)


def write_readme(base: Path, text: str) -> None:
    (base / "README.md").write_text(text, encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "tree"
        base.mkdir()
        tool = None
        with step("инструмент bin/live_numbers.py существует и импортируется"):
            tool = load_tool()
            check(True, "инструмент bin/live_numbers.py существует и импортируется")

        with step("здоровое дерево даёт 0 проблем"):
            build_tree(base)
            write_readme(base, README_HEALTHY)
            problems = tool.collect_problems(base)
            check(problems == [], f"здоровое дерево даёт 0 проблем (получено: {problems[:3]})")

        with step("подложенный дрейф ловится по каждому юниту"):
            write_readme(
                base,
                "# README\n\n"
                "Дрейф: 19 правил, 5 утверждений, 9 отказов, 5 гейтов, 7 проб,\n"
                "40 пре-регистраций и 5 печатей.\n",
            )
            problems = tool.collect_problems(base)
            text = " | ".join(problems)
            check(
                len(problems) >= 7 and all(word in text for word in
                      ("правил", "утверждени", "отказов", "гейт", "проб",
                       "пре-регистраци", "печат")),
                f"подложенный дрейф ловится по всем юнитам ({len(problems)} проблем: {text[:160]})",
            )

        with step("маркер «на тот момент» в том же предложении освобождает"):
            write_readme(base, "# README\n\nРаньше, на тот момент в дереве было 19 правил.\n")
            problems = tool.collect_problems(base)
            check(problems == [],
                  f"маркер «на тот момент» в том же предложении освобождает ({problems[:2]})")

        with step("маркер в другом предложении не освобождает (специфичность)"):
            write_readme(base, "# README\n\nНа тот момент всё было иначе. Сейчас здесь 19 правил.\n")
            problems = tool.collect_problems(base)
            check(len(problems) == 1 and "правил" in problems[0],
                  f"маркер в другом предложении не освобождает ({problems[:2]})")

        with step("проза CLAIMS проверяется, строки-утверждения и WHERE — нет"):
            write_readme(base, README_HEALTHY)
            claims = (base / "CLAIMS.md").read_text(encoding="utf-8")
            (base / "CLAIMS.md").write_text(
                claims.replace("Проза до таблицы.", "Проза до таблицы: 888 утверждений."),
                encoding="utf-8",
            )
            problems = tool.collect_problems(base)
            check(len(problems) == 1 and "888" in problems[0] and "CLAIMS" in problems[0],
                  f"проза CLAIMS до таблицы проверяется, строки-утверждения и WHERE — нет "
                  f"({problems[:2]})")
            (base / "CLAIMS.md").write_text(claims, encoding="utf-8")

        with step("--fix заменяет только число, «инструментов» не юнит"):
            write_readme(base,
                         "# README\n\n19 правил для шести инструментов и 999 инструментов в комнате.\n")
            tool.fix_numbers(base)
            after = (base / "README.md").read_text(encoding="utf-8")
            check(
                "23 правил для шести инструментов" in after and "999 инструментов" in after,
                "--fix заменяет только число, «инструментов» не юнит",
            )

        with step("спец-паттерны «N Python + M Rust» и «M слабых из N» проверяются"):
            write_readme(base, "# README\n\nМанифест: 5 Python + 1 Rust, слабые: 0 слабых из 2.\n")
            problems = tool.collect_problems(base)
            text = " | ".join(problems)
            check(
                len(problems) == 2 and "Python" in text and "слабых" in text,
                f"спец-паттерны «N Python + M Rust» и «M слабых из N» проверяются ({text[:160]})",
            )

        with step("gate_live_numbers ловит дрейф на переданном корне"):
            write_readme(base, "# README\n\nДрейф: 19 правил.\n")
            from bin import hs  # noqa: PLC0415

            gate_problems = hs.gate_live_numbers(base)
            check(bool(gate_problems) and "правил" in " | ".join(gate_problems),
                  f"gate_live_numbers ловит дрейф на переданном корне ({gate_problems[:2]})")

        with step("tree_counts на реальном дереве согласован с audit"):
            counts = tool.tree_counts(ROOT)
            claims_rows = len(re.findall(r"\| (C-\d{4}) \|",
                                         (ROOT / "CLAIMS.md").read_text(encoding="utf-8")))
            check(
                counts.get("claims") == claims_rows and counts.get("policy_rules") == 23,
                f"tree_counts на реальном дереве согласован с audit (claims {counts.get('claims')}, "
                f"policy_rules {counts.get('policy_rules')})",
            )

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
