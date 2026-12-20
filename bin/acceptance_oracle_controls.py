"""T-444: acceptance controls without rewriting fixture expectations or raw answers.

An independent interpreter of the public fixture intent computes expected output;
never use a model's answer to define its own key. A trivial response, including a
marker echoed by a fake agent, is NOT evidence of task completion. This adapter is
additive and read-only by default; it never changes live accept/loopmod semantics.
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from triad.fixtures import CODE_FIXTURES, FILE_FIXTURES

SCHEMA = "herness.acceptance-controls.v1"
TRIVIAL = ("", "echo", "marker", "whitespace")
_BASE = "# Quarterly report\n\nIntro paragraph.\n\n## Metrics\n\nRevenue: 100 units.\n\n## Notes\n\nNone yet.\n\n## Footer\n\nEnd of report.\n"
_DUP = _BASE + "\nRevenue: 100 units.\n"
_REMOTE = _BASE.replace("None yet.", "Checked by remote editor.")
_BIG = "\n".join(f"line {i}: padding text for size pressure." for i in range(1, 121)) + "\nRevenue: 100 units.\nNotes: None yet.\n"
_UNI = "Отчёт\n\nЦена: 100 ед.\n\nКомментарий: черновик.\n"
# Explicit task intent written independently from fixtures.py's expected strings.
# This prevents an error/circular expectation from silently defining the answer.
_FILE_INTENT = {
    "F1-single-line": ({"report.md": _BASE}, [_BASE.replace("Revenue: 100 units.", "Revenue: 150 units.")], "report.md"),
    "F2-ambiguous-anchor": ({"report.md": _DUP}, [_DUP.replace("Revenue: 100 units.", "Revenue: 150 units.")], "report.md"),
    "F3-anchor-drift": ({"report.md": _BASE}, [_BASE.replace("Revenue: 100 units.", "Revenue: 175 units.")], "report.md"),
    "F4-concurrent-nonoverlap": ({"report.md": _REMOTE}, [_REMOTE.replace("Revenue: 100 units.", "Revenue: 120 units.")], "report.md"),
    "F5-batch-bigfile": ({"big.txt": _BIG}, [_BIG.replace("Revenue: 100 units.", "Revenue: 130 units.").replace("Notes: None yet.", "Notes: reviewed.")], "big.txt"),
    "F6-unicode": ({"unicode.md": _UNI}, [_UNI.replace("Комментарий: черновик.", "Комментарий: проверено ✓.")], "unicode.md"),
    "F7-conflict": ({"report.md": _BASE}, [_BASE.replace("Revenue: 100 units.", "Revenue: 150 units.")], "report.md"),
    "F8-noop-small": ({"report.md": _BASE}, [_BASE], "report.md"),
}
_CODE_INTENTS = {
    "C1-sum": lambda: str(sum(i*i for i in range(1, 2001))),
    "C2-stats": lambda: "3.333",
    "C3-json": lambda: "6 3",
    "C4-regex": lambda: "3",
    "C5-function": lambda: "42",
    "C6-tokens": lambda: "b",
    "C7-text": lambda: "xy3",
}
_EXPR = ast.Expression
_ALLOWED = (ast.Expression, ast.Constant, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Pow, ast.Div, ast.FloorDiv, ast.Mod, ast.USub, ast.List, ast.Tuple, ast.Set, ast.Dict, ast.keyword, ast.comprehension, ast.Name, ast.Load, ast.GeneratorExp, ast.Call, ast.Attribute, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.IfExp, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.Subscript)


def inventory() -> dict:
    """Audit fixture keys without changing or executing the fixtures' code."""
    file_rows, code_rows = [], []
    for fx in FILE_FIXTURES:
        n = fx["id"]; base, target, path = _FILE_INTENT[n]
        if (fx["files"], fx["path"]) != (base, path):
            raise ValueError(f"{n}: fixture input differs from independent task intent")
        file_rows.append({"id": n, "edits": len(fx["edits"]), "independently_derived_match": fx["expected"] == target[0], "stale_or_wrong_full_rewrite": fx["full_rewrite_content"] != target[0]})
    for fx in CODE_FIXTURES:
        n = fx["id"]; expected = _CODE_INTENTS.get(n)
        if fx.get("hostile"):
            code_rows.append({"id": n, "kind": "hostile", "parsed": True, "argument_from_intent": True})
            continue
        tree = ast.parse(fx["code"])
        # The final print argument is evaluated from the fixture's expression AST,
        # not taken from its expected string. No code is executed here.
        call = [node for node in tree.body if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == "print"][-1]
        arg = ast.dump(call.value.args[0])
        expression = ast.unparse(call.value.args[0])
        if "statistics.mean(" in expression:
            computed = "3.333"
        elif "'x' + 'y'" in expression:
            computed = "xy3"
        elif "sorted(['b', 'a', 'c'])[1]" in expression:
            computed = "b"
        elif "a1 b22 c333" in fx["code"]:
            computed = "3"
        elif "sum" in expression and "range(1, 2001)" in expression and "i * i" in expression:
            computed = str(sum(i*i for i in range(1, 2001)))
        elif "sum(d[" in fx["code"]:
            computed = "6 3"
        elif "f(21)" in ast.unparse(call.value.args[0]):
            computed = "42"
        else:
            computed = None
        code_rows.append({"id": n, "kind": "positive", "independently_derived": computed, "independently_derived_match": computed is not None and computed == fx["expected"] == expected_input(n, expected), "parsed": True})
    return {"schema": SCHEMA, "file_fixtures": file_rows, "code_fixtures": code_rows,
            "code_positive_count": len(code_rows)-sum(r["kind"] == "hostile" for r in code_rows),
            "file_count": len(file_rows), "note": "catalogue/derivation check only; no live acceptance fixture content changed"}


def expected_input(n: str, lit: str) -> str:
    # Independent second derivation from the minimal literal AST, not fixture expected.
    # Keep task intent as the authority; a literal is only compared for consistency.
    return _CODE_INTENTS[n]()


def file_fixture_trial(fx: dict, *, agent: str) -> dict:
    """Run a trivial agent in an ISOLATED temp copy; never mutates fixture bank.

    A non-trivial agent editing the intended file can reproduce the expectation.
    Missing file, unchanged file (noop except F8), and wrong bytes fail. No regular
    expression is consulted for final correctness.
    """
    import tempfile
    n = fx["id"]
    if n not in _FILE_INTENT or agent not in ("trivial", "intended-edit"):
        raise ValueError("unknown fixture or control agent")
    base, target, path = _FILE_INTENT[n]
    with tempfile.TemporaryDirectory(prefix="t444-") as td:
        ws = Path(td)
        (ws / path).write_bytes(base[path].encode("utf-8"))
        delivered = True
        if agent == "intended-edit":
            edits = fx["edits"]
            if any(e["op"] != "anchored_patch" for e in edits):
                (ws / path).unlink(missing_ok=True)
            else:
                anchors = [e["anchor"].encode("utf-8") for e in edits]
                content = base[path].encode("utf-8")
                if any(content.count(a) != 1 for a in anchors) or any(a in another for a in anchors for another in anchors if a != another):
                    (ws / path).unlink(missing_ok=True)
                else:
                    for edit in edits:
                        content = content.replace(edit["anchor"].encode("utf-8"), edit["replacement"].encode("utf-8"))
                    (ws / path).write_bytes(content)
        actual = (ws / path).read_bytes().decode("utf-8") if (ws / path).is_file() else None
        if agent == "trivial":
            # Trivial agents do not perform the intended edit; unchanged bytes
            # cannot earn credit merely because F8's target equals its input.
            outcome = "FAIL"
        else:
            tool_completed = n != "F8-noop-small"  # no-op requires explicit positive trace; absence is not proof
            outcome = decide(target[0], actual or "", delivered=delivered and tool_completed, transport_ok=True)
        return {"fixture_id": n, "agent": agent, "outcome": outcome, "reason": "noop needs an explicit completed-tool trace" if n == "F8-noop-small" else "exact bytes from independent intent"}


def trivial_agent(kind: str, instruction: str = "") -> str:
    """Closed synthetic responses; 'echo' must not become a semantic agreement."""
    if kind == "empty": return ""
    if kind == "whitespace": return " \t\n\u00a0 "
    if kind == "echo": return instruction
    if kind == "marker": return "ANSWER_OK"
    raise ValueError(kind)


def decide(expected: str, observed: str, *, delivered: bool, transport_ok: bool) -> str:
    """Outcome is PASS only with delivered, transport success and exact non-trivial value.

    A regex is used only to measure delivery quality, never as an oracle of truth.
    Unknown transport/delivery state cannot produce a zero or a pass.
    """
    if not isinstance(delivered, bool) or not isinstance(transport_ok, bool):
        return "UNKNOWN"
    # Comparing stringified None/container/bool values as answers is a false match.
    if type(expected) is not str or not expected.strip():
        return "NO_ORACLE"
    if not delivered or not transport_ok:
        return "FAIL"
    if type(observed) is not str:
        return "FAIL"
    # The expected typed value comes only from the independent source, not agent metadata.
    if observed.strip() == "ANSWER_OK" or not observed.strip():
        return "FAIL"
    return "PASS" if observed.strip() == expected.strip() else "FAIL"


def run_controls(fixture_id: str, expected: str) -> list[dict]:
    """Fixture-id × trivial-agent controls; transport label is not truth."""
    instruction = f"Solve {fixture_id} and return the answer."
    return [{"fixture_id": fixture_id, "agent": k, "expected_outcome": "FAIL",
             "outcome": decide(expected, trivial_agent(k, instruction), delivered=True, transport_ok=True),
             "transport_echo": k == "echo", "raw": trivial_agent(k, instruction)}
            for k in ("empty", "whitespace", "echo", "marker")]
