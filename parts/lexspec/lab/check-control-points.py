"""A guard for the control-point table: every row must be used, every used class must have a row, and no row may lie.

The table is the mapping the road depends on. Three things can go wrong and none of them is visible by reading:

  * a class used by an example has no row  -> the compiler refuses, but only when someone tries to compile it;
  * a row that no example uses             -> a stale mapping that looks authoritative;
  * a row whose relation contradicts the atom it names -> the table and the statement disagree.

This guard checks all three across every example, offline, and it is wired into CI.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLE = ROOT / "lab" / "control-points.json"
EXAMPLES = ROOT / "examples"


def main() -> int:
    if not TABLE.is_file():
        print("check-control-points: lab/control-points.json is missing")
        return 1
    rows = {row["class"]: row for row in json.loads(TABLE.read_text(encoding="utf-8")).get("rows", [])}

    used: dict[str, list[str]] = {}
    problems: list[str] = []

    for path in sorted(EXAMPLES.glob("*.lex.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        for atom in document.get("atoms", []):
            action_class = (atom.get("action") or {}).get("class")
            if not isinstance(action_class, str):
                continue
            used.setdefault(action_class, []).append(f"{path.name}#{atom.get('id')}")
            row = rows.get(action_class)
            if row is None:
                problems.append(f"{path.name}#{atom.get('id')}: class {action_class!r} has no row in the table")
                continue
            if row.get("relation") not in (None, atom.get("relation")):
                problems.append(
                    f"{path.name}#{atom.get('id')}: class {action_class!r} is mapped for {row.get('relation')!r} "
                    f"but the atom is {atom.get('relation')!r}"
                )
            if row.get("control_point") is None and atom.get("relation") == "duty":
                problems.append(
                    f"{path.name}#{atom.get('id')}: class {action_class!r} is a duty with no control point"
                )

    for action_class, row in rows.items():
        if action_class not in used:
            problems.append(f"row {action_class!r} is used by no example: a mapping nothing compiles is a claim")
        if not row.get("basis"):
            problems.append(f"row {action_class!r} carries no basis")

    for problem in problems:
        print(f"PROBLEM {problem}")
    print(
        f"\ncheck-control-points: {len(rows)} row(s), {len(used)} class(es) used by examples, "
        f"{len(problems)} problem(s)"
    )
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
