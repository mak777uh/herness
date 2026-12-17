"""T-290 / BUG-024 regression tests: host finalization must not keep raw protocol fragments PASS/ok."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import answer_finalization as fin, user_message  # noqa: E402

FIX = ROOT / "tests/fixtures"
T288 = ROOT / "lab/tasks/T-288-evidence"
CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def fixture(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


u01 = fixture("t290_u01.txt")
u03 = fixture("t290_u03.txt")
u04 = fixture("t290_u04.txt")
u05 = fixture("t290_u05.txt")


def main() -> int:
    # Exact T-288 raw snippets copied byte-for-byte into fixtures.
    check("U03 raw DSML markup classified as protocol fragment",
          "DSML" in u03 and bool(fin.protocol_fragment_problem(u03)))
    check("U04 raw literal read command classified as protocol fragment",
          u04.strip() == "read /mnt/docs/RECOVERY.md 136" and bool(fin.protocol_fragment_problem(u04)))
    check("valid U01/U05 prose not classified as protocol fragment",
          not fin.protocol_fragment_problem(u01) and not fin.protocol_fragment_problem(u05))
    check("integer, honest stop and prose mentioning a path remain allowed",
          not fin.protocol_fragment_problem("44")
          and not fin.protocol_fragment_problem("остановлен: ответ модели обрезан (попыток 10)")
          and not fin.protocol_fragment_problem("BLOCKED почему-то")
          and not fin.protocol_fragment_problem("Ответ: read /mnt/docs/RECOVERY.md 136"))

    # Host finalization: verdict downgrade only for protocol fragments; raw answer untouched.
    v3, r3 = fin.finalize_verdict(u03, "PASS", None)
    v4, r4 = fin.finalize_verdict(u04, "PASS", None)
    v1, _ = fin.finalize_verdict(u01, "PASS", None)
    v5, _ = fin.finalize_verdict(u05, "PASS", None)
    check("finalize_verdict downgrades U03/U04 PASS to FAIL + PROTOCOL_FRAGMENT",
          v3 == "FAIL" and v4 == "FAIL" and r3 and r4
          and r3.get("code") == fin.PROTOCOL_FRAGMENT_CODE
          and r4.get("code") == fin.PROTOCOL_FRAGMENT_CODE)
    check("finalize_verdict leaves valid U01/U05 PASS unchanged",
          v1 == "PASS" and v5 == "PASS")

    m3, k3 = user_message.human_message(u03, "PASS", False)
    m4, k4 = user_message.human_message(u04, "PASS", False)
    m1, k1 = user_message.human_message(u01, "PASS", False)
    m5, k5 = user_message.human_message(u05, "PASS", False)
    check("user_message hides raw fragment and returns honest error kind",
          k3 == "error" and k4 == "error"
          and "DSML" not in m3 and "read /mnt" not in m4
          and "служебный фрагмент" in m3 and "служебный фрагмент" in m4)
    check("user_message keeps valid U01/U05 as ok text",
          k1 == "ok" and k5 == "ok" and "Пять утверждений" in m1 and "Уже реализовано" in m5)

    # Exact T-288 runtime rows (no rerun): current runtime PASS/ok for U03/U04 is downgraded by host.
    rows = {}
    for u in ("U01", "U02", "U03", "U04", "U05", "U06"):
        row = json.loads((T288 / "per-question" / f"row-{u}.json").read_text(encoding="utf-8"))
        v, reason = fin.finalize_verdict(row.get("answer", ""), row.get("verdict", ""), None)
        rows[u] = (row, v, reason)
    check("T-288 raw U03/U04 PASS/ok rows become FAIL/error at host finalization",
          rows["U03"][0]["verdict"] == "PASS" and rows["U04"][0]["verdict"] == "PASS"
          and rows["U03"][1] == "FAIL" and rows["U04"][1] == "FAIL"
          and rows["U03"][2]["code"] == fin.PROTOCOL_FRAGMENT_CODE
          and rows["U04"][2]["code"] == fin.PROTOCOL_FRAGMENT_CODE)
    check("T-288 raw U01/U05 still PASS unchanged after finalization",
          rows["U01"][1] == "PASS" and rows["U05"][1] == "PASS")
    check("U02/U06 honest FAIL/stalled remain non-ready and unchanged",
          rows["U02"][1] == "FAIL" and rows["U06"][1] == "FAIL"
          and rows["U02"][0]["kind"] == "error" and rows["U06"][0]["kind"] == "stalled")
    room = (ROOT / "bin/room_ui.py").read_text(encoding="utf-8")
    check("room_ui finalization calls classifier before done/history/display",
          "finalize_verdict(" in room and "human_message(answer, verdict, False, structured)" in room)

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-290 protocol fragment: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
