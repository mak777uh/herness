"""policy_diff — сверка политики в Rust и Lean.

Два режима:

1. Литеральный (без аргументов, исторический): обе реализации — чистые функции над
списком правил, сравнение на запросах, которые различает ТОЧНАЯ модель
(policyAllows): только литеральные правила, без `*`, `**`, `!`. Артефакт
research/outputs/policy-diff.txt; этот режим и его артефакт НЕ меняются и НЕ
переписываются (append-only, C-0277).

2. `--templates [ROOT]` (E-0151, №48-хвост): после E-0150 glob-матчер живёт в
Lean-ядре (proofs/Proofs/Match.lean, namespace Match), поэтому шаблонные правила
(`**`, `*`, `!` и implied) сверяются с живым Lean-оракулом `Match.policyAllowsG`
на ПОЛНОЙ политике (все правила из policy.json, включая implied): фиксированная
матрица пар (tool, action) × ресурсов, артефакт
research/outputs/policy-diff-templates.txt. rc=0 — совпадение, rc=1 — расхождение
(опубликовано в артефакте), rc=2 — lean недоступен или неверное число значений
(«N/A, не зелёный», fail-closed, НЕ тихий зелёный).

`--self-test`: 5 кейсов на песочнице со stub-lean. Значения stub вычислены
ВРУЧНУЮ по семантике admit.rs, НЕ зеркалом — иначе сверка сравнивала бы два
мнения прибора.

3. `--vectors [ROOT]`: общий корпус сырых векторов политики (T-325,
   tests/vectors/policy_evaluate_vectors.json) для Python-зеркала admit.rs и
   Lean Match.policyAllowsG; `--vectors --self-test` — stub-оракул, посаженное
   расхождение класса skip_by_two обязано дать FOUND-ERROR. Живой Lean
   отсутствует → rc=2, честный N/A с причиной; корпус не подменяется.

Модель сравнения берётся буквально из Rust (`policy_allows` + `resource_matches`
из core-rs/src/admit.rs; политика переехала туда из loopmod.rs в ADMIT-R1/E-0129 —
устаревшая ссылка исправлена), а не переписывается «как кажется правильным».
Соответствие Rust-кода Lean-модели НЕ доказывается: конечная матрица — mechanical
check, не proof (граница C-0303/C-0277; Verus и дифф-fuzz — пути (а)/(в) из №48,
вне среза).

    python bin/policy_diff.py
    python bin/policy_diff.py --templates [ROOT]
    python bin/policy_diff.py --self-test
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "lab" / "tools" / "policy.json"
OUT = ROOT / "research" / "outputs" / "policy-diff.txt"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin.lean_paths import proofs_dir, lean_bin  # noqa: E402
PROOFS = proofs_dir()
BIN = lean_bin()

SCHEMES = ("file:", "dir:", "net:")


def split_scheme(text: str) -> tuple[str, str]:
    for scheme in SCHEMES:
        if text.startswith(scheme):
            return scheme, text[len(scheme):]
    return "", text


def resource_matches(pattern: str, resource: str) -> bool:
    """Дословный перенос `resource_matches` из core-rs/src/admit.rs (ADMIT-R1, E-0129)."""
    p_scheme, p_path = split_scheme(pattern)
    r_scheme, r_path = split_scheme(resource)
    if p_scheme != r_scheme:
        return False
    if any(segment in (".", "..") for segment in r_path.split("/")):
        return False
    negated = p_path.startswith("!")
    if negated:
        p_path = p_path[1:]
    matched = glob(p_path.split("/"), r_path.split("/"))
    return not matched if negated else matched


def glob(pattern: list[str], resource: list[str]) -> bool:
    if not pattern:
        return not resource
    head, rest = pattern[0], pattern[1:]
    if head == "**":
        return glob(rest, resource) or (bool(resource) and glob(pattern, resource[1:]))
    if head == "*":
        return bool(resource) and resource[0] != "" and glob(rest, resource[1:])
    return bool(resource) and resource[0] == head and glob(rest, resource[1:])


def policy_allows(rules: list[dict], tool: str, action: str, resource: str) -> bool:
    """Дословный перенос `policy_allows` из core-rs/src/admit.rs (ADMIT-R1, E-0129)."""
    allowed = False
    for rule in rules:
        if rule["tool"] != tool or rule["action"] != action:
            continue
        if not resource_matches(rule["resource"], resource):
            continue
        if rule["effect"] == "deny":
            return False
        allowed = True
    return allowed


def exact_rules(rules: list[dict]) -> list[dict]:
    """Только правила, которые ТОЧНАЯ модель умеет сравнивать: точные строки."""
    out = []
    for rule in rules:
        if rule.get("implied"):
            continue
        path = split_scheme(rule["resource"])[1]
        if "*" in path or path.startswith("!"):
            continue
        out.append(rule)
    return out


def queries(rules: list[dict]) -> list[tuple[str, str, str]]:
    """Запросы к точным правилам плюс граничные, где обе модели обязаны отказать."""
    seen: list[tuple[str, str, str]] = []
    for rule in exact_rules(rules):
        key = (rule["tool"], rule["action"], rule["resource"])
        if key not in seen:
            seen.append(key)
    seen += [
        ("read", "read", "file:/etc/passwd"),
        ("net", "net", "net:10.0.2.2:8790"),
        ("net", "net", "net:1.1.1.1:53"),
        ("write", "write", "file:/mnt/work/x.md"),
        ("read", "read", "file:/mnt/work/x.md"),
        ("list", "list", "dir:/mnt/work"),
    ]
    return seen


def lean_rules(rules: list[dict]) -> str:
    """Политика из policy.json в форме Lean: только точные правила."""
    items = []
    for rule in exact_rules(rules):
        effect = "Effect.allow" if rule["effect"] == "allow" else "Effect.deny"
        items.append(
            f'  ⟨"{rule["tool"]}", "{rule["action"]}", "{rule["resource"]}", {effect}⟩'
        )
    return "def filePolicy : Policy :=\n  [\n" + ",\n".join(items) + "\n  ]\n"


def lean_values(rules: list[dict], queries_: list[tuple[str, str, str]]) -> list[bool]:
    """Спрашиваем Lean на тех же запросах и на той же политике через #eval."""
    lines = ["import Proofs.Policy", "", "open Proofs.Policy", "", lean_rules(rules)]
    for tool, action, resource in queries_:
        lines.append(f'#eval policyAllows filePolicy "{tool}" "{action}" "{resource}"')
    probe = PROOFS / "Probe.lean"
    probe.write_text("\n".join(lines) + "\n", encoding="utf-8")
    env = {
        "PATH": f"{BIN};C:/Program Files/Git/cmd;C:/Windows/System32;C:/Windows",
        "SYSTEMROOT": "C:/Windows",
        "TEMP": str(Path.home() / "AppData" / "Local" / "Temp"),
        "USERPROFILE": str(Path.home()),
        "LEAN_PATH": str(PROOFS / ".lake" / "build" / "lib" / "lean"),
    }
    try:
        result = subprocess.run([str(BIN / "lean.exe"), "Probe.lean"], cwd=str(PROOFS),
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace", env=env)
    finally:
        probe.unlink(missing_ok=True)
    out = (result.stdout or "") + (result.stderr or "")
    return [line.strip() == "true" for line in out.splitlines() if line.strip() in ("true", "false")]


# ---- режим --templates (E-0151, №48-хвост): полная политика под матчером ----

# 12 ресурсов матрицы match_gate (E-0150) + 4 производных от рабочей политики.
TEMPLATE_RESOURCES = [
    "file:/mnt/a.md",       # R1
    "file:/mnt/b.md",       # R2
    "file:/mnt/x/y.md",     # R3: двойная глубина
    "file:/mnt",            # R4: сам каталог
    "file:/etc/passwd",     # R5: другой путь
    "net:10.0.2.2:8790",    # R6: единственный разрешённый адрес моста
    "net:1.1.1.1:53",       # R7: другой net
    "file:/mnt/../a.md",    # R8: .. — отказ до матчера
    "file:./x",             # R9: . — отказ до матчера
    "file:/x/a.md",         # R10
    "dir:/work",            # R11
    "dir:/work/deep",       # R12: глубже R11
    "file:/mnt/fixtures/a.md",   # производное: head-allow file:/mnt/fixtures/**
    "file:/mnt/work/x.md",       # производное: write-allow file:/mnt/work/**
    "dir:/mnt/work",             # производное: list-allow dir:/mnt/**
    "file:/mnt/work/deep/x.md",  # производное: глубокий хвост под ** рабочей политики
]


def template_pairs(rules: list[dict]) -> list[tuple[str, str]]:
    """Различные пары (tool, action) из policy.json, порядок детерминирован."""
    seen: list[tuple[str, str]] = []
    for rule in rules:
        key = (rule["tool"], rule["action"])
        if key not in seen:
            seen.append(key)
    return seen


def lean_full_policy(rules: list[dict]) -> str:
    """Полная политика (ВСЕ правила, включая implied) в форме Lean под Match."""
    items = []
    for rule in rules:
        effect = "Policy.Effect.allow" if rule["effect"] == "allow" else "Policy.Effect.deny"
        items.append(
            f'  ⟨"{rule["tool"]}", "{rule["action"]}", "{rule["resource"]}", {effect}⟩'
        )
    return ("def fullPolicy : List Policy.Rule :=\n  [\n"
            + ",\n".join(items) + "\n  ]\n")


def resolve_lean() -> Path | None:
    """Lean-бинарник из lean_paths (HERNES_LEAN_BIN override) — lean/lean.exe."""
    bindir = lean_bin()
    for name in ("lean", "lean.exe"):
        candidate = bindir / name
        if candidate.exists():
            return candidate
    return None


def lean_eval_templates(root: Path, rules: list[dict],
                        qs: list[tuple[str, str, str]]) -> list[bool]:
    """Живой Lean-оракул: #eval Match.policyAllowsG на полной политике.

    Зонд пишется в ProbeTemplates.lean (НЕ в tracked proofs/Probe.lean —
    тот принадлежит литеральной истории и не трогается) и удаляется после.
    """
    lines = ["import Proofs.Match", "", lean_full_policy(rules), ""]
    for tool, action, resource in qs:
        lines.append(
            f'#eval Match.policyAllowsG fullPolicy "{tool}" "{action}" "{resource}"')
    probe = root / "proofs" / "ProbeTemplates.lean"
    probe.write_text("\n".join(lines) + "\n", encoding="utf-8")
    env = dict(os.environ)
    env["LEAN_PATH"] = str(root / "proofs" / ".lake" / "build" / "lib" / "lean")
    try:
        result = subprocess.run([str(resolve_lean()), "ProbeTemplates.lean"],
                                cwd=str(root / "proofs"),
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace", env=env, timeout=600)
    finally:
        probe.unlink(missing_ok=True)
    out = (result.stdout or "") + (result.stderr or "")
    return [line.strip() == "true" for line in out.splitlines()
            if line.strip() in ("true", "false")]


def _write_artifact(out_path: Path, lines: list[str]) -> str:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    out_path.write_text(text, encoding="utf-8")
    print(text)
    return text


def run_templates(root: Path) -> int:
    """Сверка шаблонных правил: Python-зеркало (admit.rs) против живого Lean."""
    policy_path = root / "lab" / "tools" / "policy.json"
    out_path = root / "research" / "outputs" / "policy-diff-templates.txt"
    lines = ["# Сверка политики на шаблонах: Python-зеркало (admit.rs) и живой Lean (Match.policyAllowsG)", ""]
    if not policy_path.is_file():
        lines.append(f"policy.json не найден: {policy_path} — сверка не сделана (это N/A, не зелёный)")
        _write_artifact(out_path, lines)
        return 2
    data = json.loads(policy_path.read_text(encoding="utf-8"))
    rules = data["rules"]
    for rule in rules:
        if rule.get("effect") not in ("allow", "deny"):
            lines.append(f"правило с неизвестным effect: {rule.get('id', rule)} — сверка не сделана (это N/A, не зелёный)")
            _write_artifact(out_path, lines)
            return 2
    # Матрица ресурсов: у живой политики — константа прибора; синтетические
    # фикстуры self-test несут свою матрицу в ключе diff_resources (фикстура
    # меньше, ручные значения посчитаны для неё; живой policy.json ключа не
    # имеет и не меняется).
    resources = data.get("diff_resources") or TEMPLATE_RESOURCES
    if not isinstance(resources, list) or not resources or not all(
            isinstance(r, str) for r in resources):
        lines.append("diff_resources обязателен как непустой список строк — сверка не сделана (это N/A, не зелёный)")
        _write_artifact(out_path, lines)
        return 2
    exact = len(exact_rules(rules))
    pairs = template_pairs(rules)
    qs = [(tool, action, resource) for (tool, action) in pairs
          for resource in resources]
    lines.append(f"правил: {len(rules)} (точных {exact}, шаблонных/дополнений {len(rules) - exact})")
    lines.append(f"пар (tool, action): {len(pairs)}; ресурсов: {len(resources)}; запросов: {len(qs)}")
    lines.append("")

    if resolve_lean() is None:
        lines.append(f"Lean недоступен: {lean_bin()} — сверка не сделана (это N/A, не зелёный)")
        _write_artifact(out_path, lines)
        return 2

    values = lean_eval_templates(root, rules, qs)
    if len(values) != len(qs):
        lines.append(f"Lean вернул {len(values)} значений вместо {len(qs)} — сверка не сделана (это N/A, не зелёный)")
        _write_artifact(out_path, lines)
        return 2

    lines.append("| инструмент | действие | ресурс | Python | Lean | совпало |")
    lines.append("|---|---|---|---|---|---|")
    same = 0
    for (tool, action, resource), lean_value in zip(qs, values):
        py_value = policy_allows(rules, tool, action, resource)
        match = py_value == lean_value
        same += 1 if match else 0
        lines.append(f"| {tool} | {action} | {resource} | {py_value} | {lean_value} | {'да' if match else 'НЕТ'} |")

    lines += [
        "",
        f"совпало: {same} из {len(qs)}",
        "",
        "# Что это доказывает: на фиксированной матрице пар (tool, action) x ресурсов",
        "# Python-зеркало (дословный перенос policy_allows/resource_matches из",
        "# core-rs/src/admit.rs) и живой Lean-оракул Match.policyAllowsG (полная",
        "# политика, шаблоны **/*/! и implied) дают одинаковый вердикт.",
        "",
        "# Что это НЕ доказывает: это конечная матрица (mechanical check), не",
        "# доказательство равенства функций; соответствие Rust-кода Lean-модели",
        "# остаётся за этой матрицей, Rust-тестами и check_policy_parity.py",
        "# (граница C-0303/C-0277); расхождение означало бы разрыв сверки, его",
        "# отсутствие на матрице — не свойство всех запросов.",
    ]
    _write_artifact(out_path, lines)
    return 0 if same == len(qs) else 1


# ---- --self-test: песочница со stub-lean, значения вычислены ВРУЧНУЮ ----

FIXTURE_RULES = [
    {"tool": "read", "action": "read", "resource": "file:/mnt/**", "effect": "allow"},
    {"tool": "read", "action": "write", "resource": "file:/mnt/**", "effect": "deny"},
    {"tool": "read", "action": "read", "resource": "file:!/mnt/fixtures/**", "effect": "deny"},
    {"tool": "net", "action": "net", "resource": "net:10.0.2.2:8790", "effect": "allow"},
]
FIXTURE_RESOURCES = [
    "file:/mnt/a.md",
    "file:/mnt/fixtures/a.md",
    "file:/mnt/x/y.md",
    "net:10.0.2.2:8790",
    "net:1.1.1.1:53",
    "file:/etc/passwd",
]
# Ручной расчёт по семантике admit.rs (3 пары x 6 ресурсов = 18).
# ВАЖНО: deny-правило фикстуры — file:!/mnt/fixtures/** (дополнение ВНЕ
# fixtures), поэтому read/read разрешён ТОЛЬКО внутри /mnt/fixtures:
# /mnt/a.md и /mnt/x/y.md подпадают под запрет (deny бьёт allow), внутри
# fixtures — разрешён, net-ресурсы и /etc/passwd не названы — отказ.
# read/write: deny file:/mnt/** на всех file-ресурсах; net не назван — отказ.
# net/net: разрешён только адрес моста.
HAND_EXPECTED = [
    False, True, False, False, False, False,  # read/read
    False, False, False, False, False, False,  # read/write
    False, False, False, True, False, False,   # net/net
]


def _fixture_sandbox(base: Path) -> Path:
    root = base / "tree"
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools" / "policy.json").write_text(
        json.dumps({"rules": FIXTURE_RULES,
                    "diff_resources": FIXTURE_RESOURCES}, ensure_ascii=False),
        encoding="utf-8")
    (root / "proofs").mkdir(exist_ok=True)
    (root / "research" / "outputs").mkdir(parents=True, exist_ok=True)
    return root


def _stub_lean(bindir: Path, values: list[bool]) -> None:
    """Stub-оракул: печатает заданные значения построчно, аргументы игнорирует."""
    bindir.mkdir(parents=True, exist_ok=True)
    body = "#!/bin/sh\n" + "".join(
        ("echo true\n" if v else "echo false\n") for v in values)
    stub = bindir / "lean"
    stub.write_text(body, encoding="utf-8")
    os.chmod(stub, 0o755)


def _run_stub_case(base: Path, stub_values: list[bool] | None,
                  no_lean: bool = False) -> tuple[int, str]:
    root = _fixture_sandbox(base)
    env = dict(os.environ)
    if no_lean:
        empty = base / "nolean-bin"
        empty.mkdir(exist_ok=True)
        env["HERNESS_LEAN_BIN"] = str(empty)
    else:
        stubdir = base / "stub-bin"
        _stub_lean(stubdir, stub_values if stub_values is not None else HAND_EXPECTED)
        env["HERNESS_LEAN_BIN"] = str(stubdir)
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--templates", str(root)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=180)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def self_test() -> int:
    checks: list[tuple[bool, str]] = []
    with tempfile.TemporaryDirectory(prefix="policy-diff-templates-") as base0:
        base = Path(base0)
        rc, out = _run_stub_case(base / "c1", HAND_EXPECTED)
        checks.append((rc == 0 and "совпало: 18 из 18" in out,
                       f"зелёный контракт: rc=0, совпало 18/18 (rc={rc})"))
        _, out2 = _run_stub_case(base / "c2", HAND_EXPECTED)
        checks.append((out == out2, "детерминизм: повтор байт-в-байт"))
        rcf, outf = _run_stub_case(base / "c3", [not HAND_EXPECTED[0]] + HAND_EXPECTED[1:])
        checks.append((rcf == 1 and "НЕТ" in outf,
                       f"переворот значения → rc=1, расхождение опубликовано (rc={rcf})"))
        rcc, outc = _run_stub_case(base / "c4", HAND_EXPECTED[:-1])
        checks.append((rcc == 2,
                       f"неверное число значений (17 вместо 18) → rc=2 (rc={rcc})"))
        rcn, outn = _run_stub_case(base / "c5", None, no_lean=True)
        checks.append((rcn == 2 and "N/A, не зелёный" in outn,
                       f"lean отсутствует → rc=2, честный N/A (rc={rcn})"))
    failed = sum(0 if ok else 1 for ok, _ in checks)
    for ok, message in checks:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"проверок: {len(checks)}; провалов: {failed}")
    return 1 if failed else 0


VECTOR_CORPUS_REL = "tests/vectors/policy_evaluate_vectors.json"
VECTOR_OUT_REL = "research/outputs/policy-diff-vectors.txt"


def _vector_corpus_hash(data: dict) -> str:
    body = {k: v for k, v in data.items() if k != "corpus_sha256"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_vector_corpus(root: Path):
    """Load and integrity-check the shared policy vector corpus.

    Returns ((data, rulesets), None) or (None, error). Corpus/staleness errors are
    failures (rc=1), not N/A; only a missing Lean oracle may be rc=2.
    """
    path = root / VECTOR_CORPUS_REL
    if not path.is_file():
        return None, f"corpus не найден: {path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"corpus не читается: {type(exc).__name__}: {exc}"
    if not isinstance(data, dict) or data.get("schema") != "herness.policy-evaluate-vectors.v1":
        return None, "corpus: неверная schema"
    for key in ("version", "policy_sha256", "corpus_sha256", "rulesets", "cases", "coverage"):
        if key not in data:
            return None, f"corpus: нет поля {key}"
    if data.get("corpus_sha256") != _vector_corpus_hash(data):
        return None, "corpus: sha256 не сходится — корпус изменён/устарел"
    policy_path = root / "lab" / "tools" / "policy.json"
    if not policy_path.is_file():
        return None, f"policy.json не найден: {policy_path}"
    policy_sha = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    if data.get("policy_sha256") != policy_sha:
        return None, "corpus: policy_sha256 не совпадает с текущей policy.json — перегенерировать корпус"
    try:
        live_rules = json.loads(policy_path.read_text(encoding="utf-8"))["rules"]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        return None, f"policy.json не читается: {type(exc).__name__}: {exc}"
    rulesets = {"live": live_rules}
    raw_rulesets = data.get("rulesets")
    if not isinstance(raw_rulesets, dict):
        return None, "corpus: rulesets должен быть объектом"
    for name, value in raw_rulesets.items():
        if name == "live":
            continue
        if not isinstance(value, list) or not all(isinstance(r, dict) for r in value):
            return None, f"corpus: ruleset {name!r} должен быть списком правил"
        rulesets[name] = value
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        return None, "corpus: cases должен быть непустым списком"
    seen = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            return None, f"corpus: case[{index}] не объект"
        for key in ("id", "ruleset", "tool", "action", "resource", "expected", "class"):
            if key not in case:
                return None, f"corpus: case[{index}] нет поля {key}"
        if case["ruleset"] not in rulesets:
            return None, f"corpus: case {case['id']} неизвестный ruleset {case['ruleset']!r}"
        if not isinstance(case["expected"], bool):
            return None, f"corpus: case {case['id']} expected не bool"
        if not all(isinstance(case[k], str) for k in ("id", "ruleset", "tool", "action", "resource", "class")):
            return None, f"corpus: case {case['id']} raw/kind поля должны быть строками"
        if case["id"] in seen:
            return None, f"corpus: дублирующийся case id {case['id']!r}"
        seen.add(case["id"])
    return (data, rulesets), None


def _lean_quote(value: str) -> str:
    return (value.replace("\\", "\\\\").replace('"', '\\"')
            .replace("\n", "\\n").replace("\r", "\\r"))


def lean_eval_vectors(root: Path, rulesets: dict[str, list[dict]],
                      cases: list[dict]) -> list[bool]:
    """Run Lean Match.policyAllowsG on the exact raw corpus strings."""
    lines = ["import Proofs.Match", "", "open Proofs.Policy", ""]
    for name, rules in rulesets.items():
        lines.append(lean_full_policy(rules).replace("def fullPolicy", f"def {name}", 1))
        lines.append("")
    for case in cases:
        lines.append(
            f'#eval Match.policyAllowsG {case["ruleset"]} '
            f'"{_lean_quote(case["tool"])}" "{_lean_quote(case["action"])}" '
            f'"{_lean_quote(case["resource"])}"')
    probe = root / "proofs" / "ProbeVectors.lean"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text("\n".join(lines) + "\n", encoding="utf-8")
    env = dict(os.environ)
    env["LEAN_PATH"] = str(root / "proofs" / ".lake" / "build" / "lib" / "lean")
    try:
        result = subprocess.run([str(resolve_lean()), "ProbeVectors.lean"],
                                cwd=str(root / "proofs"), capture_output=True, text=True,
                                encoding="utf-8", errors="replace", env=env, timeout=600)
    finally:
        probe.unlink(missing_ok=True)
    out = (result.stdout or "") + (result.stderr or "")
    return [line.strip() == "true" for line in out.splitlines()
            if line.strip() in ("true", "false")]


def run_vectors(root: Path, lean_eval=None) -> int:
    """Differential corpus: Python literal admit.rs mirror vs Lean policyAllowsG."""
    out_path = root / VECTOR_OUT_REL
    loaded, error = load_vector_corpus(root)
    lines = ["# Сверка политики на общих векторах (T-325): Python-зеркало admit.rs ↔ Lean Match.policyAllowsG", ""]
    if error:
        lines += [f"CORPUS-ERROR: {error}", "", "корпус не принят; это не N/A и не зелёный"]
        _write_artifact(out_path, lines)
        return 1
    data, rulesets = loaded
    cases = data["cases"]
    lines += [
        f"version: {data['version']}",
        f"corpus_sha256: {data['corpus_sha256']}",
        f"policy_sha256: {data['policy_sha256']}",
        f"cases: {len(cases)}",
        "",
    ]
    py_values = [policy_allows(rulesets[c["ruleset"]], c["tool"], c["action"], c["resource"])
                 for c in cases]
    expected = [c["expected"] for c in cases]
    if lean_eval is None:
        if resolve_lean() is None:
            lines += [f"Lean недоступен: {lean_bin()} — сверка не сделана (это N/A, не зелёный)", ""]
            _write_artifact(out_path, lines)
            return 2
        lean_values = lean_eval_vectors(root, rulesets, cases)
    else:
        lean_values = list(lean_eval(root, rulesets, cases))
    if len(lean_values) != len(cases):
        lines += [f"Lean вернул {len(lean_values)} значений вместо {len(cases)} — сверка не сделана (это N/A, не зелёный)"]
        _write_artifact(out_path, lines)
        return 2
    lines.append("| case | class | tool | action | resource | expected | python | lean | ok |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    mismatches = []
    for case, explicit, py_value, lean_value in zip(cases, expected, py_values, lean_values):
        ok = (py_value == explicit and lean_value == explicit and py_value == lean_value)
        if not ok:
            mismatches.append((case, explicit, py_value, lean_value))
        lines.append(f"| {case['id']} | {case['class']} | {case['tool']} | {case['action']} | {case['resource']} | {explicit} | {py_value} | {lean_value} | {'да' if ok else 'НЕТ'} |")
    if mismatches:
        lines.append("")
        for case, explicit, py_value, lean_value in mismatches:
            lines.append(
                f"FOUND-ERROR class={case['class']} case={case['id']} expected={explicit} "
                f"python={py_value} lean={lean_value} input=({case['tool']!r},{case['action']!r},{case['resource']!r})")
        lines.append("")
        lines.append(f"mismatches: {len(mismatches)} of {len(cases)} — НЕ PASS")
        _write_artifact(out_path, lines)
        return 1
    lines += [
        "",
        f"совпало: {len(cases)} из {len(cases)} (expected == python == lean)",
        "",
        "# Что это доказывает: на объявленном конечном корпусе сырых входов Python-зеркало",
        "# admit.rs и Lean Match.policyAllowsG дают один и тот же вердикт, совпадающий с",
        "# закреплённым expected. Это differential corpus, не доказательство равенства функций.",
        "# Посаженное расхождение обязано дать FOUND-ERROR с классом/входом; чистый корпус — rc=0.",
        "",
        "# coverage: " + json.dumps(data.get("coverage", {}), ensure_ascii=False, sort_keys=True),
        "# not claimed: универсальность/полный охват/равенство функций; Rust-код проверяется",
        "# литеральным переносом и отдельными tests/check_policy_parity.py.",
    ]
    _write_artifact(out_path, lines)
    return 0


def vectors_self_test() -> int:
    """Stub-oracle checks for the vector runner (no real Lean/toolchain required)."""
    checks: list[tuple[bool, str]] = []
    with tempfile.TemporaryDirectory(prefix="policy-vectors-") as base0:
        base = Path(base0)
        root = base / "tree"
        (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "vectors").mkdir(parents=True, exist_ok=True)
        (root / "proofs").mkdir(exist_ok=True)
        (root / "research" / "outputs").mkdir(parents=True, exist_ok=True)
        (root / "lab" / "tools" / "policy.json").write_bytes((ROOT / "lab" / "tools" / "policy.json").read_bytes())
        (root / VECTOR_CORPUS_REL).write_bytes((ROOT / VECTOR_CORPUS_REL).read_bytes())
        loaded, _ = load_vector_corpus(root)
        cases = loaded[0]["cases"]
        expected = [c["expected"] for c in cases]
        clean_values = list(expected)

        rc = run_vectors(root, lean_eval=lambda *_: list(clean_values))
        clean_text = (root / VECTOR_OUT_REL).read_text(encoding="utf-8")
        checks.append((rc == 0 and "совпало:" in clean_text and "FOUND-ERROR class=" not in clean_text,
                       f"чистый корпус проходит: rc={rc}, {len(cases)} векторов"))

        mut = list(clean_values)
        target_index = next(i for i, c in enumerate(cases) if c["id"] == "V-SKIP-BY-TWO")
        mut[target_index] = not mut[target_index]
        rcm = run_vectors(root, lean_eval=lambda *_: mut)
        bad_text = (root / VECTOR_OUT_REL).read_text(encoding="utf-8")
        checks.append((rcm == 1 and "FOUND-ERROR" in bad_text
                       and "class=skip_by_two" in bad_text and "V-SKIP-BY-TWO" in bad_text,
                       f"посаженное расхождение поймано и названо: rc={rcm}, class=skip_by_two, case=V-SKIP-BY-TWO"))

        old_env = os.environ.get("HERNESS_LEAN_BIN")
        os.environ["HERNESS_LEAN_BIN"] = str(base / "nolean-bin")
        (base / "nolean-bin").mkdir(exist_ok=True)
        try:
            rcn = run_vectors(root)
            nolean_text = (root / VECTOR_OUT_REL).read_text(encoding="utf-8")
        finally:
            if old_env is None:
                os.environ.pop("HERNESS_LEAN_BIN", None)
            else:
                os.environ["HERNESS_LEAN_BIN"] = old_env
        checks.append((rcn == 2 and "N/A, не зелёный" in nolean_text,
                       f"Lean недоступен → rc=2, честный N/A (rc={rcn})"))

        original = (root / VECTOR_CORPUS_REL).read_bytes()
        try:
            bad = json.loads(original.decode("utf-8"))
            bad["cases"][0]["tool"] = "tampered-without-hash"
            (root / VECTOR_CORPUS_REL).write_text(
                json.dumps(bad, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            rch = run_vectors(root, lean_eval=lambda *_: list(clean_values))
            hash_text = (root / VECTOR_OUT_REL).read_text(encoding="utf-8")
        finally:
            (root / VECTOR_CORPUS_REL).write_bytes(original)
        checks.append((rch == 1 and "CORPUS-ERROR" in hash_text,
                       f"подмена корпуса без hash → rc=1, CORPUS-ERROR (rc={rch})"))

    failed = sum(0 if ok else 1 for ok, _ in checks)
    for ok, message in checks:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"проверок: {len(checks)}; провалов: {failed}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--vectors":
        if "--self-test" in argv[1:]:
            return vectors_self_test()
        root = Path(argv[1]).resolve() if len(argv) > 1 and argv[1] and not argv[1].startswith("--") else ROOT
        return run_vectors(root)
    if argv and argv[0] == "--self-test":
        return self_test()
    if argv and argv[0] == "--templates":
        root = Path(argv[1]).resolve() if len(argv) > 1 and argv[1] else ROOT
        return run_templates(root)

    data = json.loads(POLICY.read_text(encoding="utf-8"))
    rules = data["rules"]
    qs = queries(rules)
    lines = ["# Сверка политики: Rust и Lean (только точные правила)", ""]
    lines.append(f"точных правил: {len(exact_rules(rules))} из {len(rules)}")
    lines.append(f"запросов: {len(qs)}")
    lines.append("")

    if not (BIN / "lean.exe").exists():
        lines.append(f"Lean недоступен: {BIN / 'lean.exe'} — сверка не сделана (это N/A, не зелёный)")
        OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines))
        return 2

    values = lean_values(rules, qs)
    if len(values) != len(qs):
        lines.append(f"Lean вернул {len(values)} значений вместо {len(qs)} — сверка не сделана")
        OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines))
        return 2

    lines.append("| инструмент | действие | ресурс | Rust | Lean | совпало |")
    lines.append("|---|---|---|---|---|---|")
    same = 0
    for (tool, action, resource), lean_value in zip(qs, values):
        rust_value = policy_allows(rules, tool, action, resource)
        match = rust_value == lean_value
        same += 1 if match else 0
        lines.append(f"| {tool} | {action} | {resource} | {rust_value} | {lean_value} | {'да' if match else 'НЕТ'} |")

    lines += [
        "",
        f"совпало: {same} из {len(qs)}",
        "",
        "# Что это доказывает: на точных (литеральных) правилах обе реализации дают одно",
        "# и то же на конечном множестве запросов.",
        "",
        "# Шаблонные правила (`**`, `*`, `!`) и implied-правила сверяются отдельным",
        "# режимом `--templates` (E-0151) живым Lean-оракулом Match.policyAllowsG",
        "# (E-0150) на полной политике; свойства логики (запрет сильнее разрешения,",
        "# нет неявных разрешений) доказаны теоремами MT1–MT4 в proofs/Proofs/Match.lean.",
    ]
    text = "\n".join(lines) + "\n"
    OUT.write_text(text, encoding="utf-8")
    print(text)
    return 0 if same == len(qs) else 1


if __name__ == "__main__":
    sys.exit(main())
