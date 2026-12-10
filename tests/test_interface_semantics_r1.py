"""E-0165 INTERFACE-SEMANTICS-R1: семантики совместимости интерфейсов
(interface automata, de Alfaro и Henzinger 2001; Benveniste et al.,
Contracts for System Design; обе ссылки подтверждены B19) над
СУЩЕСТВУЮЩИМИ PartBridge/Refuse (НЕ с нуля: REFUSE-R1 закрыт E-0149,
PartBridge.Bridge/no_bridge_of_incompatible в дереве, негативы
инвертируются в CI). Задача №77 TASKS.md (блок М планов 08.12, T1
планов как уточнение, волна 2, последний срез волны):
пессимистическая семантика (совместимость в ЛЮБОЙ среде) объявлена
ВЫБРАННОЙ (IS1, IS5 — конструктивность: значение Bridge легально до
знания среды); оптимистическая (СУЩЕСТВУЕТ полезная среда) — отдельная
теорема IS2; в статической модели пулов они совпадают — причина
конфликта обязанность/запрет абсолютна (IS6): полезная среда не
может скрыть конфликт, не создав собственный конфликт с носителем
обязанности. Портовые контракты (A,G): A части = обязанности,
G = запреты, совместимость = уважение гарантий к предположениям
другой (IS3); consistency и compatibility различны обе стороны
(IS4, decide на закрытых литералах: самонепротиворечивые части
несовместимы; самопротиворечивая часть совместима с пустой).
Прибор bin/interface_semantics.py зеркалит семантику вычислительно
(двойная реализация — суть среза), обязан отказывать fail-closed:
битые правила, самопротиворечивые части, конфликты с направлением
A/G и абсолютностью причины; детектор строже теорем (отказ
нецелостной части целиком) — документируется честно.

RED TOOL-ABSENT @ fb73b9f (research/outputs/INTERFACE-SEMANTICS-R1-RED.txt):
на baseline нет ни прибора, ни InterfaceSemantics.lean, ни entry
манифеста — прогноз 0/6 rc=1 честно по прецеденту №73/№74/№81/№25
(RED ровно 0/6): MOD_OK-гвард красит T5 отсутствием модуля без
traceback; T1-T4 красят отсутствием прибора (subprocess по
несуществующему файлу — гвард exists, не исключение); T6 — манифест
baseline насчитывает меньше Python-тестов, entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна, примеров
6); T2 мини-дерево без InterfaceSemantics.lean → красный «нет
proofs/Proofs/InterfaceSemantics.lean» (fail-closed); T3 агрегат без
import Proofs.InterfaceSemantics → красный «не импортирует» (сирота
check_lean_imports); T4 пример с конфликтом при ожидании ok →
красный «не воспроизводит» (детектор не воспроизводит); T5 детектор
напрямую: конфликт duty/deny → отказ «несовместимы», среда скрывает
цель → «носителем обязанности», самопротиворечивость → отказ
«самопротиворечива», битое правило → отказ «битое правило»,
совместимая пара → ok; T6 манифест + entry test_interface_semantics_r1.py
(minimum_checks 6, runner custom-main, после test_noninterference_r1.py)
+ статика файла прибора: нет socket/urllib/requests/http.client, нет
хардкода путей lake (HOME=/root объявлен дисциплиной блока М, lake из
PATH).

Запуск: python tests/test_interface_semantics_r1.py
Windows и POSIX: без сети, без сборки (lake — батарея среза и
CI-джоба lean); мутации — temp-корни мини-деревьев; прибор вызывается
subprocess и importlib.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "bin" / "interface_semantics.py"
ISL = ROOT / "proofs" / "Proofs" / "InterfaceSemantics.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 143
ENTRY_ID = "test_interface_semantics_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_ISL = """import Proofs.Refuse
namespace InterfaceSemantics
public def sepHumanPool : PartBridge.Pool :=
  ⟨"sep-human", [⟨"cell", "transfer", "data:personal",
    PartBridge.Effect.deny⟩]⟩
public def sepGreedyPool : PartBridge.Pool :=
  ⟨"sep-greedy", [⟨"cell", "transfer", "data:personal",
    PartBridge.Effect.duty⟩]⟩
public def sepSelfClashPool : PartBridge.Pool :=
  ⟨"sep-self", [⟨"cell", "transfer", "data:shared",
    PartBridge.Effect.deny⟩,
    ⟨"cell", "transfer", "data:shared", PartBridge.Effect.duty⟩]⟩
public theorem is1_pessim_compat_char : True := trivial
public theorem is2_optimistic_useful_char : True := trivial
public theorem is3_ag_compat_char : True := trivial
public theorem is4_consistency_separation : True := trivial
public theorem is5_bridge_any_env : True := trivial
public theorem is6_reason_absoluteness : True := trivial
end InterfaceSemantics
"""

SEP_HUMAN = [{"subject": "cell", "action": "transfer",
              "resource": "data:personal", "effect": "deny"}]
SEP_GREEDY = [{"subject": "cell", "action": "transfer",
               "resource": "data:personal", "effect": "duty"}]
SEP_SELFCLASH = [{"subject": "cell", "action": "transfer",
                  "resource": "data:shared", "effect": "deny"},
                 {"subject": "cell", "action": "transfer",
                  "resource": "data:shared", "effect": "duty"}]
OK_DUTY = [{"subject": "cell", "action": "transfer",
            "resource": "data:report", "effect": "duty"}]
OK_ALLOW = [{"subject": "cell", "action": "transfer",
             "resource": "data:report", "effect": "allow"}]
ENV_PERSONAL = [{"subject": "cell", "action": "transfer",
                 "resource": "data:personal", "effect": "deny"}]
BROKEN_RULE = [{"subject": "", "action": "transfer",
                "resource": "data:report", "effect": "duty"}]

FIXTURE_EXAMPLES = {
    "schema": "interface-semantics-examples/1",
    "examples": [
        {"name": "ok-duty-allowed",
         "pa": OK_DUTY, "pb": OK_ALLOW, "env": [],
         "expect": {"verdict": "ok"}},
        {"name": "refuse-clash-duty-deny",
         "pa": SEP_GREEDY, "pb": SEP_HUMAN, "env": [],
         "expect": {"verdict": "refuse",
                    "reason_contains": "несовместимы"}},
        {"name": "refuse-self-inconsistent",
         "pa": SEP_SELFCLASH, "pb": [], "env": [],
         "expect": {"verdict": "refuse",
                    "reason_contains": "самопротиворечива"}},
    ],
}

PLANTED_EXAMPLES = {
    "schema": "interface-semantics-examples/1",
    "examples": [
        {"name": "clash-ok-expected",
         "pa": SEP_GREEDY, "pb": SEP_HUMAN, "env": [],
         "expect": {"verdict": "ok"}},
    ],
}


def make_root(tmp: Path, isl: str | None = FIXTURE_ISL,
              agg_import: bool = True, examples: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    if isl is not None:
        (root / "proofs" / "Proofs" / "InterfaceSemantics.lean").write_text(
            isl, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.InterfaceSemantics\n" if agg_import else ""))
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\n'
        'name = "Proofs"\n', encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "lab" / "tools" / "interface-semantics-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/interface_semantics.py "
                     "нет (baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_isl() -> None:
    if not TOOL.is_file():
        check(False, "T2 InterfaceSemantics.lean отсутствует → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="isr-t2-") as td:
        root = make_root(Path(td), isl=None)
        p = run_tool(root)
        check(p.returncode != 0 and
              "нет proofs/Proofs/InterfaceSemantics.lean" in p.stdout,
              f"T2 InterfaceSemantics.lean отсутствует → красный "
              f"fail-closed (rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет "
                     "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="isr-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and
              "не импортирует Proofs.InterfaceSemantics" in p.stdout,
              f"T3 агрегат без import Proofs.InterfaceSemantics → красный "
              f"(rc={p.returncode})")


def t4_planted_expectation() -> None:
    if not TOOL.is_file():
        check(False, "T4 конфликт при ожидании ok → красный: прибора нет "
                     "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="isr-t4-") as td:
        root = make_root(Path(td), examples=PLANTED_EXAMPLES)
        p = run_tool(root)
        check(p.returncode != 0 and "не воспроизводит" in p.stdout,
              f"T4 пример с конфликтом при ожидании ok → красный "
              f"(rc={p.returncode})")


def t5_detector() -> None:
    try:
        spec = importlib.util.spec_from_file_location("interface_semantics",
                                                     TOOL)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        check(False, "T5 детектор напрямую: модуль прибора не загружается "
                     "(baseline — прибора нет)")
        return
    v_c, d_c = mod.detect_semantics(SEP_GREEDY, SEP_HUMAN, [])
    ok_clash = v_c == "refuse" and "несовместимы" in d_c
    v_e, d_e = mod.detect_semantics(SEP_GREEDY, SEP_HUMAN, ENV_PERSONAL)
    ok_env = v_e == "refuse" and "носителем обязанности" in d_e
    v_s, d_s = mod.detect_semantics(SEP_SELFCLASH, [], [])
    ok_self = v_s == "refuse" and "самопротиворечива" in d_s
    v_b, d_b = mod.detect_semantics(BROKEN_RULE, [], [])
    ok_broken = v_b == "refuse" and "битое правило" in d_b
    v_ok, d_ok = mod.detect_semantics(OK_DUTY, OK_ALLOW, [])
    ok_pair = v_ok == "ok"
    check(ok_clash and ok_env and ok_self and ok_broken and ok_pair,
          f"T5 детектор: конфликт duty/deny → отказ «несовместимы» "
          f"({ok_clash}), среда скрывает цель → «носителем обязанности» "
          f"({ok_env}), самопротиворечивость → отказ «самопротиворечива» "
          f"({ok_self}), битое → отказ «битое правило» ({ok_broken}), "
          f"совместимая пара → ok ({ok_pair})")


def t6_manifest_static() -> None:
    problems: list[str] = []
    if not MANIFEST.is_file():
        check(False, "T6 манифест: нет tests/test-manifest.json (baseline?)")
        return
    data = MANIFEST.read_text(encoding="utf-8", errors="replace")
    data = json.loads(data)
    py = data.get("python", [])
    if len(py) != EXPECTED_MANIFEST_PYTHON:
        problems.append(f"python-entries {len(py)} "
                        f"≠ {EXPECTED_MANIFEST_PYTHON}")
    entry = next((e for e in py if e.get("id") == ENTRY_ID), None)
    if entry is None:
        problems.append(f"нет entry {ENTRY_ID}")
    else:
        if entry.get("minimum_checks") != 6:
            problems.append(f"minimum_checks {entry.get('minimum_checks')}"
                            " ≠ 6")
        if entry.get("runner") != "custom-main":
            problems.append(f"runner {entry.get('runner')} ≠ custom-main")
        if entry.get("path") != f"tests/{ENTRY_ID}":
            problems.append(f"path {entry.get('path')} неверен")
    idx_prev = next((i for i, e in enumerate(py)
                     if e.get("id") == "test_noninterference_r1.py"), None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append("entry не сразу после test_noninterference_r1.py")
    if TOOL.is_file():
        src = TOOL.read_text(encoding="utf-8", errors="replace")
        for bad in ("socket", "urllib", "requests", "http.client"):
            if bad in src:
                problems.append(f"статика: прибор несёт {bad}")
        if re.search(r"/root/\.elan|\.elan/toolchains", src):
            problems.append("статика: хардкод путей lake/elan в приборе "
                            "(lake из PATH)")
    else:
        problems.append("прибора нет (baseline)")
    check(not problems, "T6 манифест + entry + статика прибора"
          + ("" if not problems else ": " + "; ".join(problems)))


def main() -> int:
    t1_live_check()
    t2_no_isl()
    t3_aggregate_no_import()
    t4_planted_expectation()
    t5_detector()
    t6_manifest_static()
    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, name in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
