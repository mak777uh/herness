#!/usr/bin/env python3
"""readme_check — витрина под контрактом (docs/README-POLICY.md).

Зачем: гейт README сверяет блок чисел с артефактами, но проза вокруг блока дрейфовала
(41/35 гейтов, 32/33 проб, 383/374 утверждений — ревизия витрины 06.12.2026), а собственный
README не проходил собственную мерку verify_repo (F-0094: 7 чисел, 0 команд рядом).
Прибор закрывает класс «проза витрины разошлась с источником» и применяет мерку к себе.

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
Что читает: только README.md корня. Таблицы мерка verify_repo не судит — дрейф метрик
в таблицах ловится правилом D; ссылки и указатели проверяют gate_links/pointers, не этот прибор.
Что НЕ делает: не запускает проверки-источники, не судит истинность прозы, не проверяет parts/.

    python bin/readme_check.py                  # проверить (rc=1 при дефекте)
    python bin/readme_check.py --root <dir>     # другой корень (disposable copy)
    python bin/readme_check.py --self-test      # негативные контроли прибора
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = chr(96) * 3
THRESHOLD = 0.90  # порог объявлен ДО прогона (docs/README-POLICY.md, 06.12.2026); ослабление — только ADR
BEGIN = "<!-- numbers:begin -->"
END = "<!-- numbers:end -->"
REQUIRED = ("Статус", "Идея", "Что уже работает", "Где мы сейчас", "Как проверяется",
            "Быстрый старт", "Чего это не доказывает", "Структура репозитория",
            "Куда движемся", "Три правила этого репозитория")
SNAPSHOT = re.compile(r"снимок|было|стало|историческ|\d{2}\.\d{2}\.\d{4}", re.I)
METRIC = re.compile(r"гейт|проб|утверждени|теорем|покрыти|инструмент|тест|задач", re.I)
SCRIPT = re.compile(r"^\s*(?:python|python3|pwsh|node|bash|sh)\s+([^\s#]+)")
REPO_PATH = re.compile(r"^(?:bin|core-rs|plugin|tests|proofs|lab|accept)/")
TOOL_STATES = {"active": "активен", "candidate": "кандидат",
               "quarantined": "карантин", "rejected": "отклонён"}


def load_module(root: Path, rel: str):
    """Исполнить source bytes прибора из root (не кэш другого checkout), без .pyc."""
    path = root / rel
    data = path.read_bytes()
    name = "_readme_check_" + rel.replace("/", "_").replace(".", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


def visible_lines(text: str):
    """(номер, строка, is_table) вне кода и вне блока чисел."""
    out, in_code, in_block = [], False, False
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith(FENCE):
            in_code = not in_code
            continue
        if BEGIN in line:
            in_block = True
        if not in_code and not in_block:
            out.append((i, line, s.startswith("|")))
        if END in line:
            in_block = False
    return out


def block_values(text: str) -> dict:
    vals = {}
    if BEGIN in text and END in text:
        body = text.split(BEGIN, 1)[1].split(END, 1)[0]
        for line in body.splitlines():
            m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", line.strip())
            if m and m.group(1) != "показатель" and not set(m.group(1)) <= {"-", " "}:
                vals[m.group(1)] = m.group(2)
    return vals


def check_skeleton(text: str) -> list[str]:
    problems = []
    for req in REQUIRED:
        if not re.search(r"^##\s+" + re.escape(req) + r"\s*$", text, re.M):
            problems.append(f"скелет: нет обязательного раздела «{req}»")
    m = re.search(r"^##\s+Чего это не доказывает\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if m:
        bullets = [l for l in m.group(1).splitlines()
                   if l.strip().startswith("- ") and len(l.strip()) > 20]
        if len(bullets) < 3:
            problems.append("скелет: раздел границ пуст или декоративен (<3 пунктов)")
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.find(BEGIN) > text.find(END):
        problems.append("скелет: блок чисел numbers:begin/end отсутствует или повреждён")
    return problems


def _num_eq(a: str, b: str) -> bool:
    try:
        return float(a) == float(b)
    except ValueError:
        return a.strip() == b.strip()


def check_drift(text: str, vals: dict) -> list[str]:
    """D: метрика в прозе/таблице расходится с блоком чисел (снимки освобождены)."""
    problems = []
    pats = [
        (re.compile(r"(\d+)\s+гейт\w*"), "гейтов", lambda m: m.group(1)),
        (re.compile(r"(\d+)\s+утверждени\w*"), "утверждений", lambda m: m.group(1)),
        (re.compile(r"(\d+)\s+из\s+(\d+)\s+оценённых"), "проб гейтов",
         lambda m: f"{m.group(1)} из {m.group(2)}"),
        (re.compile(r"строг\w*\s+покрыти\w*[^0-9\n`]{0,24}(\d+(?:\.\d+)?)"),
         "строгое покрытие", lambda m: m.group(1)),
        (re.compile(r"\bstrict[^0-9\n`]{0,24}(\d+(?:\.\d+)?)", re.I),
         "строгое покрытие", lambda m: m.group(1)),
    ]
    for i, line, _is_table in visible_lines(text):
        if SNAPSHOT.search(line):
            continue
        for pat, key, extract in pats:
            expected = vals.get(key)
            if not expected or expected == "?":
                continue
            for m in pat.finditer(line):
                found = extract(m)
                if key in ("покрытие", "строгое покрытие"):
                    try:
                        if float(found) > 1.0 and "%" not in line:
                            continue
                    except ValueError:
                        pass
                if not _num_eq(found, expected):
                    problems.append(
                        f"дрейф L{i}: «{found}» против блока «{key} = {expected}» — "
                        "перенеси в блок или помечь снимком")
        low = line.lower()
        if "покрыти" in low and "строг" not in low and "strict" not in low:
            expected = vals.get("покрытие")
            if expected and expected != "?":
                for m in re.finditer(r"покрыти\w*[^0-9\n`]{0,24}(\d+(?:\.\d+)?)", line, re.I):
                    try:
                        if float(m.group(1)) > 1.0 and "%" not in line:
                            continue
                    except ValueError:
                        pass
                    if not _num_eq(m.group(1), expected):
                        problems.append(f"дрейф L{i}: покрытие «{m.group(1)}» против блока «{expected}»")
    return problems


def check_commands(root: Path, text: str) -> list[str]:
    """C: команды в fenced-блоках ссылаются на существующие скрипты репозитория."""
    problems, in_code = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith(FENCE):
            in_code = not in_code
            continue
        if not in_code:
            continue
        m = SCRIPT.match(line)
        if m:
            target = m.group(1)
            if REPO_PATH.match(target) and not (root / target).exists():
                problems.append(f"команда L{i}: скрипт не найден: {target}")
    return problems


def check_prose(root: Path, text: str) -> list[str]:
    """M+Y: числа-метрики в прозе — с командой рядом; собственная мерка verify_repo >= порога.

    Область мерки мала, когда метрики перенесены в блок чисел: это честно печатается.
    Дрейф тогда закрывают гейт README (блок == артефакты) и правило D (проза == блок).
    """
    problems = []
    vr = load_module(root, "bin/verify_repo.py")
    lines = text.splitlines()
    for i, line, is_table in visible_lines(text):
        s = line.strip()
        if is_table or s.startswith(("[!", "#", ">")) or SNAPSHOT.search(line):
            continue
        if not METRIC.search(line) or not vr.NUMBER.search(line):
            continue
        nb = [lines[j - 1] for j in range(max(1, i - 2), min(len(lines), i + 2) + 1) if j != i]
        if not vr.has_command(line, nb):
            problems.append(f"число-метрика L{i} без команды рядом (правило 1): {s[:80]}")
    data = vr.analyse(root)
    total, share = data.get("total", 0), data.get("share")
    if total == 0:
        print("[note] мерка: чисел с единицей в прозе нет — измерять нечего (это не «100%»); "
              "дрейф закрывают блок чисел и правило D")
    elif share is None or share < THRESHOLD:
        problems.append(f"мерка F-0094: доля чисел с командой {share} < порога {THRESHOLD} (чисел {total})")
    else:
        print(f"[note] мерка: чисел {total}, с командой {data['with_command']}, "
              f"доля {share} (порог {THRESHOLD})")
    return problems


def check_tool_states(root: Path, text: str) -> list[str]:
    """Срез №23 (E-0173, И-2 P0): таблица инструментов обязана показывать состояние.

    Таблицы «Инструменты и их замыкания» нет (мини-деревья негативных проверок) —
    skip: правило судит только витрину с таблицей. Таблица есть → колонка
    «состояние» обязательна, каждая строка сверяется с lab/tools/registry.state.json
    (словарь active/candidate/quarantined/rejected; инструмента нет в state — «нет записи»,
    честное отсутствие ≠ карантин), полнота — против lab/tools/policy.json (каждый
    объявленный инструмент в таблице). Подмена состояния, отсутствие колонки,
    отсутствие state/policy-файла — проблемы, не молчание (fail-closed).
    """
    problems = []
    lines = text.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith("| инструмент | что делает | замыкание"):
            header_idx = i
            break
    if header_idx is None:
        return []  # таблицы нет — не область этого правила (мини-деревья, self-test)
    header = lines[header_idx].strip()
    if "| состояние |" not in header:
        return ["таблица инструментов без колонки состояния — витрина молчит о состоянии (fail-closed)"]
    state_p = root / "lab" / "tools" / "registry.state.json"
    policy_p = root / "lab" / "tools" / "policy.json"
    if not state_p.exists():
        return ["таблица инструментов есть, а lab/tools/registry.state.json нет — состояние не сверено (fail-closed)"]
    if not policy_p.exists():
        return ["таблица инструментов есть, а lab/tools/policy.json нет — полнота не сверена (fail-closed)"]
    try:
        state = json.loads(state_p.read_text(encoding="utf-8"))
        policy = json.loads(policy_p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ["lab/tools/registry.state.json или policy.json не парсится — состояние не сверено (fail-closed)"]
    tools_state = state.get("tools") if isinstance(state, dict) else None
    rules = policy.get("rules") if isinstance(policy, dict) else None
    if not isinstance(tools_state, dict) or not isinstance(rules, list):
        return ["registry.state.json/policy.json не той формы — состояние не сверено (fail-closed)"]
    table_names = []
    for i, line in enumerate(lines[header_idx + 1:], header_idx + 2):
        s = line.strip()
        if not s.startswith("|"):
            break
        if set(s) <= {"-", "|", " ", ":"}:
            continue  # разделитель колонок
        m = re.match(r"^\|\s*`([a-z0-9_]+)`", s)
        if not m:
            break
        name = m.group(1)
        table_names.append(name)
        cells = [c.strip() for c in s.strip("|").split("|")]
        shown = cells[-1] if cells else ""
        entry = tools_state.get(name)
        if isinstance(entry, dict) and entry.get("state") in TOOL_STATES:
            expected = TOOL_STATES[entry["state"]]
        else:
            expected = "нет записи"
        if shown != expected:
            problems.append(
                f"состояние L{i}: инструмент {name} — в таблице «{shown}», "
                f"по lab/tools/registry.state.json «{expected}»")
    declared = {r.get("tool") for r in rules if isinstance(r, dict) and r.get("tool")}
    absent = sorted(declared - set(table_names))
    if absent:
        problems.append(
            "в таблице инструментов нет: " + ", ".join(absent)
            + " — полнота против lab/tools/policy.json (fail-closed)")
    return problems


def problems(root: Path) -> list[str]:
    """API для гейта: список дефектов витрины; пусто — проверено и чисто."""
    root = Path(root)
    readme = root / "README.md"
    if not readme.exists():
        return ["нет README.md"]
    if not (root / "bin" / "verify_repo.py").exists():
        return ["нет bin/verify_repo.py — мерка недоступна (fail-closed)"]
    text = readme.read_text(encoding="utf-8")
    vals = block_values(text)
    return (check_skeleton(text) + check_drift(text, vals)
            + check_commands(root, text) + check_prose(root, text)
            + check_tool_states(root, text))


def _mini_text() -> str:
    rows = ["# mini", "",
            "## Статус", "- релиз есть, ноль пользователей", "",
            "## Идея", "текст идеи", "",
            "## Что уже работает", "| слой | проверка |", "|---|---|",
            "| гейты | `python bin/ok.py` |", "",
            "## Где мы сейчас", BEGIN,
            "| показатель | значение |", "|---|---|",
            "| утверждений | 374 |", "| покрытие | 1.0 |",
            "| строгое покрытие | 0.59 |", "| гейтов | 35 |",
            "| проб гейтов | 33 из 33 |", END, "",
            "## Как проверяется", "текст проверок", "",
            "## Быстрый старт", FENCE, "python bin/ok.py", FENCE, "",
            "## Чего это не доказывает",
            "- не продукт: ноль пользователей и ноль чужих прогонов",
            "- не полная изоляция: это не защита от целевого обхода",
            "- уровень C не доказан: замыкание измеряется, не доказывается", "",
            "## Структура репозитория", "bin/ ok.py", "",
            "## Куда движемся", "- 6 теорем в Lean (`python bin/ok.py`)", "",
            "## Три правила этого репозитория", "1. число без команды — не результат", ""]
    return "\n".join(rows)


def _mini_root(tmp: Path, text: str) -> Path:
    (tmp / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "bin" / "verify_repo.py", tmp / "bin" / "verify_repo.py")
    (tmp / "bin" / "ok.py").write_text("", encoding="utf-8")
    (tmp / "README.md").write_text(text, encoding="utf-8")
    return tmp


def self_test() -> int:
    """Негативные контроли: подложенный дефект обязан быть пойман; чистое — не краснеть."""
    results = []
    base = _mini_text()

    def case(name, mutate, predicate, drop_vr=False):
        with tempfile.TemporaryDirectory(prefix="readme-check-") as td:
            tmp = Path(td)
            text = mutate(base)
            root = _mini_root(tmp, text)
            if drop_vr:
                (root / "bin" / "verify_repo.py").unlink()
            probs = problems(root)
            results.append((predicate(probs), f"{name}: {len(probs)} дефектов"))

    case("чистая витрина не краснеет (положительный контроль)", lambda t: t, lambda p: p == [])
    case("нет раздела границ", lambda t: t.replace("## Чего это не доказывает", "## Границы"),
         lambda p: any("нет обязательного раздела" in x for x in p))
    case("раздел границ декоративен",
         lambda t: t.replace("- не продукт: ноль пользователей и ноль чужих прогонов\n"
                             "- не полная изоляция: это не защита от целевого обхода\n"
                             "- уровень C не доказан: замыкание измеряется, не доказывается", "- ок"),
         lambda p: any("декоративен" in x for x in p))
    case("проза расходится с блоком (41 против 35)",
         lambda t: t.replace("## Идея", "У нас 41 гейтов сейчас.\n\n## Идея"),
         lambda p: any("дрейф" in x for x in p) and any("без команды" in x for x in p))
    case("таблица расходится с блоком (32 из 32 против 33 из 33)",
         lambda t: t.replace("## Как проверяется", "| пробы | 32 из 32 оценённых |\n\n## Как проверяется"),
         lambda p: any("дрейф" in x for x in p))
    case("исторический снимок освобождён (положительный контроль)",
         lambda t: t.replace("## Идея", "снимок 01.01.2026: 41 гейтов\n\n## Идея"),
         lambda p: not any("дрейф" in x for x in p))
    case("команда ссылается на несуществующий скрипт",
         lambda t: t.replace("python bin/ok.py\n" + FENCE, "python bin/ok.py\npython bin/ghost.py\n" + FENCE),
         lambda p: any("скрипт не найден" in x for x in p))
    case("число-метрика без команды (5 тестов)",
         lambda t: t.replace("## Идея", "5 тестов без команды.\n\n## Идея"),
         lambda p: any("без команды" in x or "F-0094" in x for x in p))
    case("блок чисел повреждён", lambda t: t.replace(BEGIN, ""),
         lambda p: any("блок чисел" in x for x in p))
    case("мерка недоступна — fail-closed", lambda t: t,
         lambda p: any("мерка недоступна" in x for x in p), drop_vr=True)

    for ok, msg in results:
        print(f"[{'ok' if ok else 'FAIL'}] {msg}")
    return 0 if all(ok for ok, _ in results) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="витрина README под контрактом")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--self-test", action="store_true", help="негативные контроли прибора")
    args = ap.parse_args(argv if argv is not None else sys.argv[1:])
    if args.self_test:
        return self_test()
    probs = problems(Path(args.root))
    if probs:
        print(f"[FAIL] витрина: {len(probs)} проблем")
        for p in probs[:30]:
            print("   -", p)
        return 1
    print("[ok] витрина: скелет, числа, команды, мерка")
    return 0


if __name__ == "__main__":
    sys.exit(main())
