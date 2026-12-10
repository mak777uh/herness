"""bridge_contract — NORMS-PIPELINE-R1 (№76, L, E-0168): шаг 6 конвейера право→софт.

Задача №76 TASKS.md (блок М планов 08.12, источник: план 08.12 §2 таблица
«№76 NORMS-PIPELINE-R1» + Catala default logic [П]): lab/tools/contracts.json
(порт = (A,G); мост требует A_peer ⊆ G_self — связка №74/№47 assume-guarantee,
словарь №77 IS3). Порты инструментов: для каждого договора порт = (A, G):
A (assumptions) — duty-атомы с bearer=agent (что инструмент предполагает
об агенте), G (guarantees) — duty-атомы с bearer=harness (что инструмент
гарантирует), R (rights) — right-атомы (допуски). КОНТРАКТЫ НЕ
МОДИФИЦИРУЮТСЯ: порт выводится из живых атомов, файл байт-в-байт
(правка контрактов — только дисциплина bin/contract.py --amend).

Мост право→софт: требует A_peer ⊆ G_self — каждое требование нормы
(атом контракта-пира) покрыто гарантией софта (policy.json allow/deny,
замыкание closure) ИЛИ явно делегировано посреднику (ступень 2 лестницы,
E-0159) ИЛИ честно отказано с кодом. Непокрытое требование без отказа —
RED UNCOVERED-ATOM (fail-closed, не молчание). Положительная обязанность
агента (obligation/liveness) НЕПЕРЕВОДИМА в allow/deny (№75 EN1: монитор
allow/block её не обеспечивает; №79 N-004: verdict-on-act её не кодирует;
P-B: перевод обязанности в запрет запрещён) — единственный честный исход:
отказ с кодом NOT-TRANSLATABLE-LIVENESS + живой F-случай lab/failures/
(прецедент rule_genesis: файл <finding>.md со строкой «id: <finding>»).

Словарь перевода (запечатан prereg E-0168 ДО кода; маркеры сверены):
- VERB_ACTION: read→read, search→read, list→list, write→write,
  overwrite→write, seal→seal, probe→net (cite/download — вне allow/deny).
- OBJECT_KIND: file/files→file, directory→dir, address→net.
- Покрытие атома (по порядку):
  (1) (tool, atom) ∈ RUNTIME_DELEGATED → делегировано посреднику (ступень 2);
  (2) right → allow-правило того же tool, action=VERB_ACTION[verb],
      ресурс (без kind-префикса) == scope атома;
  (3) duty harness verb=limit object=output → closure.output_bytes == quantity;
  (4) duty harness verb=refuse → deny-правило того же tool с '!'-ресурсом
      (замыкание объявлено — за его пределами отказ);
  (5) duty agent negated → deny-правило того же tool,
      action=VERB_ACTION[verb];
  (6) duty agent положительная → обязан быть в REFUSED_LIVENESS
      (код + причина + живой F-случай), иначе UNCOVERED-ATOM;
  (7) прочее (в т.ч. duty harness вне словарей) → UNCOVERED-ATOM.
- Дисциплина словарей: REFUSED_LIVENESS/RUNTIME_DELEGATED ссылаются на
  СУЩЕСТВУЮЩИЕ атомы (аменд контракта без обновления словаря — RED
  STALE-DECL); новый атом без классификации — RED (конвейер не молчит).

Контракт (fail-closed):
- --check [ROOT] [--root PATH]: contracts.json/policy.json валидны (атомы
  с id/relation/bearer/counterparty/action.verb, повторы id — RED);
  порты (A,G,R) всех инструментов выводятся и печатаются; покрытие
  каждого атома через словарь; отказы/делегирования сверяются с фактами
  и живыми F-случаями. Exit 0/1.
- --self-test: 10 кейсов на песочнице (мутации попадают в проверяемое
  дерево — урок E-0153: --root, НЕ позиционно), БЕЗ сети. Exit 0/1.

Границы: соответствие Rust-кода Lean-модели не заявляется (№74);
юридическая сила, авторитетная интерпретация и полнота охвата закона
не заявляются (NOT-CLAIMED); поведенческие гарантии посредника
(limit entries 100, order, report) — ступень 2 (measured), НЕ шаг 6;
полный CI-PASS не заявляется (residual C-0358 netns non-blocking).
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
CONTRACTS_REL = "lab/tools/contracts.json"
POLICY_REL = "lab/tools/policy.json"
FAILURES_REL = "lab/failures"

# --- словарь перевода (запечатан prereg E-0168) ---
VERB_ACTION = {
    "read": "read",
    "search": "read",
    "list": "list",
    "write": "write",
    "overwrite": "write",
    "seal": "seal",
    "probe": "net",
}
OBJECT_KIND = {
    "file": "file",
    "files": "file",
    "directory": "dir",
    "address": "net",
}

# Положительные обязанности агента: НЕ переводятся в allow/deny — честный
# отказ с кодом + живой F-случай. Ключ = (tool, atom_id).
REFUSED_LIVENESS = {
    ("read", "a2"): {
        "code": "NOT-TRANSLATABLE-LIVENESS",
        "reason": "обязанность цитировать источник — obligation/liveness, "
                  "allow/deny её не выражает (№75 EN1, №79 N-004, P-B)",
        "finding": "F-0095",
    },
}

# Атомы, делегированные посреднику/замыканию (ступень 2 лестницы), — НЕ
# policy-правила: поведенческие гарантии инструментов. Ключ = (tool, atom_id).
RUNTIME_DELEGATED = {
    ("search", "a2"): "count distinct values — поведенческая гарантия посредника",
    ("search", "a3"): "show context around match — поведенческая гарантия посредника",
    ("list", "a2"): "limit entries 100 — W12, поведенческая гарантия посредника",
    ("list", "a4"): "order entries (dirs-first) — W12, поведенческая гарантия посредника",
    ("list", "a5"): "report remainder — поведенческая гарантия посредника",
    ("list", "a6"): "no recurse — поведенческая гарантия посредника",
    ("seal", "a2"): "return digest — поведенческая гарантия посредника",
    ("seal", "a3"): "no seal of content after marker — поведенческая гарантия посредника",
    ("netprobe", "a3"): "no download (reachability only) — escape a4, поведенческая гарантия посредника",
}

# Названия классов покрытия (для итога)
COVER_ALLOW = "policy-allow"
COVER_DENY = "policy-deny"
COVER_CLOSURE = "closure"
COVER_RUNTIME = "runtime-delegated"
COVER_REFUSED = "refused-liveness"


def _load_json(path: Path) -> tuple[object | None, str]:
    if not path.is_file():
        return None, f"нет {path.as_posix()}"
    try:
        return json.loads(path.read_text(encoding="utf-8")), ""
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, f"битый JSON {path.as_posix()}: {exc}"


def _atom_key(atom: dict) -> str:
    return str(atom.get("id") or "")


def contract_problems(contracts: dict) -> list[str]:
    """Минимальная валидация контрактов (поля как bin/contract.py problems)."""
    out: list[str] = []
    if not isinstance(contracts, dict) or not contracts:
        return ["contracts.json: нет ни одного договора"]
    for tool, contract in contracts.items():
        if not isinstance(contract, dict):
            out.append(f"{tool}: договор не объект")
            continue
        atoms = contract.get("atoms") or []
        if not atoms:
            out.append(f"{tool}: нет ни одного атома")
        seen: set[str] = set()
        for atom in atoms:
            ident = _atom_key(atom)
            if not ident:
                out.append(f"{tool}: атом без id")
                continue
            if ident in seen:
                out.append(f"{tool}: повтор атома {ident}")
            seen.add(ident)
            if atom.get("relation") not in ("right", "duty"):
                out.append(f"{tool}.{ident}: позиция {atom.get('relation')!r} вне словаря шага 6 (right/duty)")
            action = atom.get("action") or {}
            if not action.get("verb"):
                out.append(f"{tool}.{ident}: у действия нет глагола")
    return out


def port_of(contract: dict) -> dict:
    """Порт = (A, G): A — duty bearer=agent, G — duty bearer=harness, R — rights."""
    port = {"A": [], "G": [], "R": []}
    for atom in contract.get("atoms") or []:
        rel = atom.get("relation")
        ident = _atom_key(atom)
        if rel == "duty":
            if atom.get("bearer") == "agent":
                port["A"].append(ident)
            elif atom.get("bearer") == "harness":
                port["G"].append(ident)
        elif rel == "right":
            port["R"].append(ident)
    return port


def _parse_quantity(text: str) -> int | None:
    digits = "".join(ch for ch in str(text) if ch.isdigit())
    return int(digits) if digits else None


def _deny_rules(policy: dict, tool: str) -> list[dict]:
    return [r for r in policy.get("rules", [])
            if r.get("tool") == tool and r.get("effect") == "deny"]


def _allow_rules(policy: dict, tool: str) -> list[dict]:
    return [r for r in policy.get("rules", [])
            if r.get("tool") == tool and r.get("effect") == "allow"]


def _resource_base(resource: str) -> str:
    """'file:/mnt/**' -> '/mnt/**'; 'net:!h:p' -> '!h:p'."""
    text = str(resource or "")
    return text.split(":", 1)[1] if ":" in text else text


def _verb_action(verb: str) -> str | None:
    return VERB_ACTION.get(str(verb or ""))


def coverage_of_atom(tool: str, atom: dict, contract: dict, policy: dict,
                     refused: dict, delegated: dict) -> tuple[str, str]:
    """Класс покрытия одного атома: (класс, деталь); класс 'UNCOVERED-ATOM'
    с деталью-кодом — красный. Словарь перевода — запечатан prereg."""
    ident = _atom_key(atom)
    key = (tool, ident)
    rel = atom.get("relation")
    action = atom.get("action") or {}
    verb = str(action.get("verb") or "")
    obj = str(action.get("object") or "")
    scope = str(action.get("scope") or "")
    negated = bool(atom.get("negated"))

    # (1) явное делегирование посреднику (ступень 2)
    if key in delegated:
        return COVER_RUNTIME, delegated[key]
    if key in refused:
        return COVER_REFUSED, refused[key]["code"]

    if rel == "right":
        act = _verb_action(verb)
        if act is None:
            return "UNCOVERED-ATOM", f"{tool}.{ident}: глагол {verb!r} вне словаря VERB_ACTION"
        want_kind = OBJECT_KIND.get(obj)
        for rule in _allow_rules(policy, tool):
            if rule.get("action") != act:
                continue
            resource = str(rule.get("resource") or "")
            kind = resource.split(":", 1)[0] if ":" in resource else ""
            if want_kind is not None and kind != want_kind:
                continue
            if _resource_base(resource) == scope:
                return COVER_ALLOW, rule.get("id", "?")
        return "UNCOVERED-ATOM", f"{tool}.{ident}: право {verb}/{obj} без allow-правила"

    if rel == "duty":
        bearer = atom.get("bearer")
        if bearer == "harness":
            if verb == "limit" and obj == "output":
                closure = contract.get("closure") or {}
                want = _parse_quantity(action.get("quantity"))
                have = closure.get("output_bytes")
                if want is not None and have == want:
                    return COVER_CLOSURE, f"closure.output_bytes={have}"
                return "UNCOVERED-ATOM", (f"{tool}.{ident}: limit output {action.get('quantity')!r} "
                                          f"не сходится с closure.output_bytes={have}")
            if verb == "refuse":
                for rule in _deny_rules(policy, tool):
                    if "!" in str(rule.get("resource") or ""):
                        return COVER_DENY, rule.get("id", "?")
                return "UNCOVERED-ATOM", f"{tool}.{ident}: refuse без '!'-deny-правила"
            return "UNCOVERED-ATOM", (f"{tool}.{ident}: гарантия harness {verb}/{obj} "
                                      f"не классифицирована (политика/замыкание/делегирование/отказ)")
        if bearer == "agent":
            if negated:
                act = _verb_action(verb)
                if act is None:
                    return "UNCOVERED-ATOM", f"{tool}.{ident}: глагол {verb!r} вне словаря VERB_ACTION"
                for rule in _deny_rules(policy, tool):
                    if rule.get("action") == act:
                        return COVER_DENY, rule.get("id", "?")
                return "UNCOVERED-ATOM", f"{tool}.{ident}: запрет {verb} без deny-правила"
            return "UNCOVERED-ATOM", (f"{tool}.{ident}: положительная обязанность {verb} "
                                      f"без записи в REFUSED_LIVENESS (не молчание, RED)")
    return "UNCOVERED-ATOM", f"{tool}.{ident}: позиция {rel!r} вне словаря шага 6"


def dictionary_problems(contracts: dict, refused: dict, delegated: dict) -> list[str]:
    """Словари обязаны ссылаться на СУЩЕСТВУЮЩИЕ атомы (аменд без обновления — RED)."""
    out: list[str] = []
    live: set[tuple[str, str]] = set()
    for tool, contract in contracts.items():
        for atom in contract.get("atoms") or []:
            live.add((tool, _atom_key(atom)))
    for key in refused:
        if key not in live:
            out.append(f"STALE-DECL: REFUSED_LIVENESS ссылается на несуществующий атом {key[0]}.{key[1]}")
    for key in delegated:
        if key not in live:
            out.append(f"STALE-DECL: RUNTIME_DELEGATED ссылается на несуществующий атом {key[0]}.{key[1]}")
    return out


def finding_problems(root: Path, refused: dict) -> list[str]:
    """Отказ liveness обязан ссылаться на ЖИВОЙ F-случай (id: F-XXXX в файле)."""
    out: list[str] = []
    for (tool, ident), spec in refused.items():
        finding = str(spec.get("finding") or "")
        if not finding:
            out.append(f"EMPTY-FINDING: отказ {tool}.{ident} без ссылки на F-случай")
            continue
        path = root / FAILURES_REL / f"{finding}.md"
        if not path.is_file():
            out.append(f"MISSING-FINDING: отказ {tool}.{ident} ссылается на отсутствующий {path.as_posix()}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if f"id: {finding}" not in text:
            out.append(f"MISSING-FINDING: {path.as_posix()} без строки «id: {finding}»")
        if not spec.get("reason"):
            out.append(f"EMPTY-REASON: отказ {tool}.{ident} без причины")
        if spec.get("code") != "NOT-TRANSLATABLE-LIVENESS":
            out.append(f"UNKNOWN-REFUSAL-CODE: {spec.get('code')!r} не из словаря кодов отказа шага 6")
    return out


def check(root: Path, refused: dict | None = None,
          delegated: dict | None = None) -> tuple[int, list[str], dict]:
    """--check: порты (A,G,R) всех инструментов + мост право→софт."""
    refused = REFUSED_LIVENESS if refused is None else refused
    delegated = RUNTIME_DELEGATED if delegated is None else delegated
    problems: list[str] = []
    info: dict = {"tools": [], "coverage": {}, "ports": {}}

    contracts, err = _load_json(root / CONTRACTS_REL)
    if err:
        return 1, [err], info
    policy, err = _load_json(root / POLICY_REL)
    if err:
        return 1, [err], info
    assert isinstance(contracts, dict) and isinstance(policy, dict)

    problems += contract_problems(contracts)
    problems += dictionary_problems(contracts, refused, delegated)
    problems += finding_problems(root, refused)

    counters = {COVER_ALLOW: 0, COVER_DENY: 0, COVER_CLOSURE: 0,
                COVER_RUNTIME: 0, COVER_REFUSED: 0}
    atoms_total = 0
    info["refused"] = dict(refused)
    for tool in sorted(contracts):
        contract = contracts[tool]
        port = port_of(contract)
        info["ports"][tool] = port
        info["tools"].append(tool)
        for atom in contract.get("atoms") or []:
            atoms_total += 1
            cls, detail = coverage_of_atom(tool, atom, contract, policy,
                                           refused, delegated)
            if cls == "UNCOVERED-ATOM":
                problems.append(f"UNCOVERED-ATOM: {detail}")
            else:
                counters[cls] = counters.get(cls, 0) + 1
            info["coverage"][f"{tool}.{_atom_key(atom)}"] = (cls, detail)
    info["counters"] = counters
    info["atoms_total"] = atoms_total
    return (0 if not problems else 1), problems, info


def _print_check(root: Path) -> int:
    rc, problems, info = check(root)
    for tool in info.get("tools", []):
        port = info["ports"][tool]
        print(f"порт {tool}: A={len(port['A'])} G={len(port['G'])} R={len(port['R'])}")
    counters = info.get("counters", {})
    atoms = info.get("atoms_total", 0)
    covered = sum(counters.values())
    print(f"покрытие: allow={counters.get(COVER_ALLOW, 0)} "
          f"deny={counters.get(COVER_DENY, 0)} closure={counters.get(COVER_CLOSURE, 0)} "
          f"runtime={counters.get(COVER_RUNTIME, 0)} refused={counters.get(COVER_REFUSED, 0)} "
          f"(атомов {atoms}, покрыто/отказано {covered})")
    for (tool, ident), spec in sorted(info.get("refused", {}).items()):
        print(f"отказ ({tool}.{ident}): {spec['code']} — обязанность не переводится "
              f"в правило ({spec.get('finding')} живой, liveness/obligation, №75 EN1)")
    print(f"порты инструментов: {len(info.get('tools', []))}")
    for problem in problems:
        print(f"[RED] {problem}")
    if rc == 0:
        print("итог: --check OK (порты (A,G), мост A_peer ⊆ G_self, "
              "покрытия/делегирования/отказы честны)")
    else:
        print(f"итог: --check RED ({len(problems)} проблем, fail-closed)")
    return rc


# ---------------------------------------------------------- self-test
def _mini_root(tmp: str) -> Path:
    """Мини-дерево: 2 инструмента, 4+3 атома, 3 правила policy — основа мутаций."""
    root = Path(tmp)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "failures").mkdir(parents=True, exist_ok=True)
    contracts = {
        "t1": {
            "version": 1,
            "atoms": [
                {"id": "a1", "relation": "right", "bearer": "agent", "counterparty": "harness",
                 "action": {"verb": "read", "object": "file", "scope": "/mnt/**"}, "why": "t"},
                {"id": "a2", "relation": "duty", "bearer": "agent", "counterparty": "harness",
                 "action": {"verb": "cite", "object": "path:line"}, "negated": False, "why": "t"},
                {"id": "a3", "relation": "duty", "bearer": "agent", "counterparty": "harness",
                 "action": {"verb": "write", "object": "file"}, "negated": True, "why": "t"},
                {"id": "a4", "relation": "duty", "bearer": "harness", "counterparty": "agent",
                 "action": {"verb": "refuse", "object": "outside_room"}, "why": "t"},
            ],
            "closure": {"output_bytes": 8192},
        },
        "t2": {
            "version": 1,
            "atoms": [
                {"id": "a1", "relation": "right", "bearer": "agent", "counterparty": "harness",
                 "action": {"verb": "list", "object": "directory", "scope": "/mnt/**"}, "why": "t"},
            ],
            "closure": {},
        },
    }
    (root / CONTRACTS_REL).write_text(json.dumps(contracts, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
    policy = {"version": 1, "rules": [
        {"id": "t1-allow", "tool": "t1", "action": "read",
         "resource": "file:/mnt/**", "effect": "allow"},
        {"id": "t1-deny-write", "tool": "t1", "action": "write",
         "resource": "file:/mnt/**", "effect": "deny"},
        {"id": "t1-deny-outside", "tool": "t1", "action": "read",
         "resource": "file:!/mnt/**", "effect": "deny"},
        {"id": "t2-allow", "tool": "t2", "action": "list",
         "resource": "dir:/mnt/**", "effect": "allow"},
    ]}
    (root / POLICY_REL).write_text(json.dumps(policy, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    (root / FAILURES_REL / "F-9001.md").write_text(
        "id: F-9001\ndate: 2026-12-10\nwhat: тест\nclass: x\nprinciple: y\n"
        "detect: z\ntest: t\ncaught_by: test\ncost: 0\n", encoding="utf-8")
    return root


def _mutate(root: Path, tool: str, atom_id: str, field: str, value) -> None:
    path = root / CONTRACTS_REL
    data = json.loads(path.read_text(encoding="utf-8"))
    for atom in data[tool]["atoms"]:
        if atom["id"] == atom_id:
            if field == "relation" or field == "negated":
                atom[field] = value
            else:
                atom["action"][field] = value
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _self_test() -> int:
    refused_mini = {("t1", "a2"): {"code": "NOT-TRANSLATABLE-LIVENESS",
                                   "reason": "obligation/liveness", "finding": "F-9001"}}
    delegated_mini: dict = {}
    # кейс проходит, если его сверки держатся (№79-стиль rec(ok, desc):
    # красные кейсы ВСЁ РАВНО обязаны завершиться — их сверки утверждают,
    # что детектор поймал RED; инверсии should_be_ok нет)
    cases: list[tuple[str, callable]] = []

    def case(name: str):
        def wrap(fn):
            cases.append((name, fn))
            return fn
        return wrap

    @case("живое мини-дерево зелёное (порты+мост)")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 0, problems

    @case("нет contracts.json — красный fail-closed")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            (root / CONTRACTS_REL).unlink()
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 1 and any("contracts.json" in p for p in problems), problems

    @case("право без allow-правила — UNCOVERED-ATOM")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            _mutate(root, "t2", "a1", "scope", "/elsewhere/**")
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 1 and any("UNCOVERED-ATOM" in p and "t2.a1" in p for p in problems), problems

    @case("положительная обязанность без словаря — UNCOVERED-ATOM (не молчание)")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            rc, problems, _ = check(root, {}, delegated_mini)
            assert rc == 1 and any("REFUSED_LIVENESS" in p for p in problems), problems

    @case("отказ liveness без живого F-случая — MISSING-FINDING")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            (root / FAILURES_REL / "F-9001.md").unlink()
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 1 and any("MISSING-FINDING" in p for p in problems), problems

    @case("F-файл без строки id: — MISSING-FINDING")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            (root / FAILURES_REL / "F-9001.md").write_text("no id line", encoding="utf-8")
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 1 and any("MISSING-FINDING" in p for p in problems), problems

    @case("запрет без deny-правила — UNCOVERED-ATOM")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            _mutate(root, "t1", "a3", "verb", "erase")
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 1 and any("UNCOVERED-ATOM" in p and "t1.a3" in p for p in problems), problems

    @case("refuse без '!'-deny — UNCOVERED-ATOM")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            path = root / POLICY_REL
            policy = json.loads(path.read_text(encoding="utf-8"))
            for rule in policy["rules"]:
                if rule["id"] == "t1-deny-outside":
                    rule["resource"] = "file:/mnt/**"
            path.write_text(json.dumps(policy, ensure_ascii=False, indent=1), encoding="utf-8")
            rc, problems, _ = check(root, refused_mini, delegated_mini)
            assert rc == 1 and any("UNCOVERED-ATOM" in p and "t1.a4" in p for p in problems), problems

    @case("STALE-DECL: словарь ссылается на несуществующий атом — RED")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            stale = dict(refused_mini)
            stale[("t1", "a9")] = {"code": "NOT-TRANSLATABLE-LIVENESS",
                                   "reason": "x", "finding": "F-9001"}
            rc, problems, _ = check(root, stale, delegated_mini)
            assert rc == 1 and any("STALE-DECL" in p for p in problems), problems

    @case("детерминизм: два прогона идентичны (порты/покрытие/проблемы)")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = _mini_root(tmp)
            rc1, p1, i1 = check(root, refused_mini, delegated_mini)
            rc2, p2, i2 = check(root, refused_mini, delegated_mini)
            assert (rc1, p1, i1["ports"], i1["counters"]) == (rc2, p2, i2["ports"], i2["counters"])

    failed = 0
    for name, fn in cases:
        try:
            fn()
            passed = True
        except AssertionError as exc:
            passed = False
            print(f"  detail: {exc}")
        failed += 0 if passed else 1
        print(f"[{'ok' if passed else 'FAIL'}] {name}")
    print(f"\nself-test: {len(cases) - failed}/{len(cases)}")
    return 0 if failed == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="bridge_contract — шаг 6 конвейера право→софт (№76, E-0168)")
    parser.add_argument("root_pos", nargs="?", default=None,
                        help="корень дерева (по умолчанию — родитель bin/)")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--root", default=None)
    args = parser.parse_args(argv)
    if args.self_test:
        return _self_test()
    if args.check:
        root = Path(args.root_pos if args.root_pos is not None
                    else (args.root if args.root else str(ROOT_DEFAULT)))
        return _print_check(root)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
