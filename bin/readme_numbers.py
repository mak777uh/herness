"""readme_numbers — числа в README обязаны совпадать с тем, что уже посчитано.

Важно: этот скрипт НЕ запускает проверки. Он читает готовые артефакты, которые пишут сами
проверки:
    research/outputs/acceptance-metrics.txt   ← bin/judge_metrics.py
    research/outputs/audit-report.txt         ← bin/audit.py
    research/outputs/gate-probes.txt          ← bin/gate_probe.py
    runs/index.json                           ← bin/runs_index.py

Почему так: первая версия запускала judge_metrics, hs.py gates и gate_probe внутри себя. Полный
прогон проб — это 30 инъекций и минуты работы, и сверка README превращалась в зависание (F-0069).

Срез №19 VITRINA-R2 (E-0170, F-0096): сверка блока чисел с артефактами подключена к гейту
«README» контура B — problems(root) вызывается из gate_readme_numbers (bin/hs.py) fail-closed:
расхождение блока, отсутствие блока или отсутствие артефактов сверки — проблема, не молчание.
Прибор существовал и раньше, но не был подключён ни к одному гейту (F-0096: блок 423/0.52/87
при артефактах 457/0.48/88 и зелёном CI, внешний аудит 11.12.2026).

    python bin/readme_numbers.py            # сверить
    python bin/readme_numbers.py --fix      # переписать блок чисел
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
BEGIN = "<!-- numbers:begin -->"
END = "<!-- numbers:end -->"

# Артефакты сверки: всё, что читает facts(). Отсутствие любого из них — отказ сверки
# (fail-closed), а не пустая сверка: «прибор не нашёл данных» не означает «числа верны».
ARTIFACTS = (
    "research/outputs/acceptance-metrics.txt",
    "research/outputs/audit-report.txt",
    "research/outputs/gate-probes.txt",
    "research/outputs/runs-index-count.txt",
    "research/outputs/series50.txt",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def series50(root: Path) -> str:
    """Серия из 50 задач: сколько прошло из скольких."""
    text = read(root / "research" / "outputs" / "series50.txt")
    total = re.search(r"задач: (\d+)", text)
    passed = re.search(r"PASS: (\d+)", text)
    if not total or not passed:
        return "?"
    return f"{passed.group(1)} из {total.group(1)}"


def tool_active(root: Path) -> str:
    """«N из M»: активные инструменты по registry.state.json против множества
    «tool» в rules policy.json (знаменатель — не хардкод: сколько инструментов
    объявлено в политике, столько и в знаменателе). Активный инструмент обязан
    показать себя («1 из 8»), чтобы ноль был фактом, а не молчанием (И-2).
    Отсутствующий или битый источник — «?», не ноль."""
    state_p = root / "lab" / "tools" / "registry.state.json"
    policy_p = root / "lab" / "tools" / "policy.json"
    if not state_p.exists() or not policy_p.exists():
        return "?"
    try:
        state = json.loads(state_p.read_text(encoding="utf-8"))
        policy = json.loads(policy_p.read_text(encoding="utf-8"))
        denom = {r["tool"] for r in policy["rules"] if r.get("tool")}
        num = len(state.get("active") or [])
    except (json.JSONDecodeError, KeyError, TypeError):
        return "?"
    if not denom:
        return "?"
    return f"{num} из {len(denom)}"


def gates_controlled(root: Path) -> str:
    """«K из G»: гейтов с негативным контролем из audit-report.txt — знаменатель
    всех гейтов, а не только оценённых проб (И-5-1: «35 из 35» проб ≠ 44 гейта).
    Отсутствующая строка в отчёте — «?»."""
    audit = read(root / "research" / "outputs" / "audit-report.txt")
    ctrl = re.search(r"гейтов с контролем: (\d+)", audit)
    total = re.search(r"гейтов: (\d+)", audit)
    if not ctrl or not total:
        return "?"
    return f"{ctrl.group(1)} из {total.group(1)}"


def metrics_date(root: Path) -> str:
    """Дата поведенческих данных: статичный файл, созданный из git-даты
    acceptance-metrics.txt (07.11.2026, commit d27737a) и сверяемый с git-логом
    suite'ом среза. Возраст данных — часть витрины: свежий блок на старых данных
    вводит в заблуждение (И-2). Отсутствующий файл — «?», не пустая строка."""
    p = root / "research" / "outputs" / "acceptance-metrics-date.txt"
    if not p.exists():
        return "?"
    return p.read_text(encoding="utf-8").strip() or "?"


def facts(root: Path) -> dict[str, str]:
    audit = read(root / "research" / "outputs" / "audit-report.txt")
    metrics = read(root / "research" / "outputs" / "acceptance-metrics.txt")
    probes = read(root / "research" / "outputs" / "gate-probes.txt")
    index = read(root / "runs" / "index.json")
    adoptions = read(root / "lab" / "adoptions.json")

    def grab(pattern: str, text: str) -> str:
        found = re.search(pattern, text)
        return found.group(1) if found else "?"

    # Число журналов — из артефакта в git, а не из runs/index.json: индекс
    # гитигнорится, и значение, зависящее от машины, расходило README с самим собой.
    runs = (read(root / "research" / "outputs" / "runs-index-count.txt") or "вне git").strip()
    decisions = "?"
    if adoptions:
        try:
            decisions = str(len(json.loads(adoptions)))
        except json.JSONDecodeError:
            decisions = "?"
    gates = grab(r"гейтов: (\d+)", audit)
    strict_raw = grab(r"строгое: ([\d.]+)", audit)
    # В README строгое покрытие — с 2 знаками (как stdout coverage.py): 0.58, не 0.579. Иначе
    # число 579 не имеет владельца в CLAIMS.md (gate_readme_numbers: число в README обязано
    # встречаться в реестре). Точное значение живёт в claims-coverage.json и audit-report.txt.
    strict = f"{float(strict_raw):.2f}" if strict_raw != "?" else "?"
    return {
        "утверждений": grab(r"утверждений: (\d+)", audit),
        "ядро": grab(r"ядро: (\d+)", audit),
        "покрытие": grab(r"покрытие: ([\d.]+)", audit),
        "строгое покрытие": strict,
        "гейтов": gates,
        "проб гейтов": grab(r"поймали: (\d+ из \d+)", probes),
        "журналов в индексе": runs,
        "отказов": str(len(list((root / "lab" / "failures").glob("F-*.md")))),
        "решений": decisions,
        "pass@1": grab(r"pass@1 \(по всем прогонам\): ([\d.]+)", metrics),
        "pass^2": grab(r"pass\^2[^\n]*?: ([\d.]+)", metrics),
        "ложных «готово»": grab(r"false_completion_rate: ([\d.]+)", metrics),
        "цена принятого": grab(r"цена принятого: ([\d.]+)", metrics),
        "серия 50 задач": series50(root),
        "активно инструментов": tool_active(root),
        "гейтов с контролем": gates_controlled(root),
        "поведенческие данные от": metrics_date(root),
    }


def block(values: dict[str, str]) -> str:
    lines = [BEGIN, "| показатель | значение |", "|---|---|"]
    for name, value in values.items():
        lines.append(f"| {name} | {value} |")
    lines.append(END)
    return "\n".join(lines)


def problems(root: Path) -> list[str]:
    """Расхождения блока чисел README с артефактами; пустой список — сходится.

    Вызывается гейтом «README» (gate_readme_numbers в bin/hs.py) на переданном root:
    disposable-копии проб и W18 видят те же правила, что и живое дерево. Fail-closed:
    нет README, нет блока чисел, нет артефактов сверки, расхождение значений — проблема
    с описанием, не молчание и не N/A-пропуск.
    """
    readme = root / "README.md"
    if not readme.exists():
        return ["README.md не найден — витрина не сверена (fail-closed)"]
    text = readme.read_text(encoding="utf-8")
    if BEGIN not in text or END not in text:
        return ["README.md: нет блока чисел numbers:begin/end — витрина не сверена (fail-closed)"]
    missing = [rel for rel in ARTIFACTS if not (root / rel).exists()]
    if missing:
        return ["нет артефактов сверки: " + ", ".join(missing) + " — сверка невозможна (fail-closed)"]
    start = text.index(BEGIN)
    end = text.index(END) + len(END)
    current = text[start:end]
    fresh = block(facts(root))
    if current != fresh:
        return ["README.md: блок чисел расходится с артефактами — сверка: python bin/readme_numbers.py, пересборка: --fix"]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="числа README из готовых артефактов")
    parser.add_argument("--fix", action="store_true")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    fresh = block(facts(ROOT))
    text = README.read_text(encoding="utf-8")
    if BEGIN in text and END in text:
        start = text.index(BEGIN)
        end = text.index(END) + len(END)
        current = text[start:end]
    else:
        start = end = -1
        current = ""
    if args.fix:
        text = (text[:start] + fresh + text[end:]) if current else text.rstrip("\n") + "\n\n" + fresh + "\n"
        README.write_text(text, encoding="utf-8")
        print("README обновлён")
        print(fresh)
        return 0
    if current != fresh:
        print("РАСХОЖДЕНИЕ: числа в README не совпадают с артефактами")
        print("--- в README:\n" + (current or "(блока нет)"))
        print("--- по артефактам:\n" + fresh)
        return 1
    print("[ok] числа README совпадают с артефактами")
    return 0


if __name__ == "__main__":
    sys.exit(main())
