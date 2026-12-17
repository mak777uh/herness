"""T-266 / E-0208: host B1 5+5 slot validator independent expectations E1..E10.

No LLM/network/loopmod/accept/gates/active changes. Run: python3 tests/t266_b1_slots_cases.py
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_scope import decompose_task, synthesize, synthesize_b1_slots  # noqa: E402
from core.b1_slots import validate_b1_slots  # noqa: E402

B1 = ("Прочитай только /mnt/README.md и /mnt/NOT-CLAIMED.md. Сделай 10 пунктов: "
      "5 — что реально работает, 5 — что не работает или не заявлено. Для каждого пункта "
      "дай короткую цитату или путь к строке. Не читай другие файлы; если чего-то нет — скажи.")
SOURCES = {
    "/mnt/README.md": [
        "# README",
        "working alpha: README proves alpha",
        "working beta: README proves beta",
        "working gamma: README proves gamma",
        "working delta: README proves delta",
        "working epsilon: README proves epsilon",
        "unused extra line",
    ],
    "/mnt/NOT-CLAIMED.md": [
        "# NOT-CLAIMED",
        "undeclared zeta: README omits zeta",
        "undeclared eta: README omits eta",
        "undeclared theta: README omits theta",
        "undeclared iota: README omits iota",
        "undeclared kappa: README omits kappa",
    ],
}
CASES = []


def check(name, cond):
    CASES.append((name, bool(cond)))


def base_slots():
    return [
        {"slot_id": "working-1", "group": "working", "statement": "alpha works", "source": "/mnt/README.md", "line": 2, "quote": "README proves alpha"},
        {"slot_id": "working-2", "group": "working", "statement": "beta works", "source": "/mnt/README.md", "line": 3, "quote": "README proves beta"},
        {"slot_id": "working-3", "group": "working", "statement": "gamma works", "source": "/mnt/README.md", "line": 4, "quote": "README proves gamma"},
        {"slot_id": "working-4", "group": "working", "statement": "delta works", "source": "/mnt/README.md", "line": 5, "quote": "README proves delta"},
        {"slot_id": "working-5", "group": "working", "statement": "epsilon works", "source": "/mnt/README.md", "line": 6, "quote": "README proves epsilon"},
        {"slot_id": "undeclared-1", "group": "undeclared", "statement": "zeta omitted", "source": "/mnt/NOT-CLAIMED.md", "line": 2, "quote": "README omits zeta"},
        {"slot_id": "undeclared-2", "group": "undeclared", "statement": "eta omitted", "source": "/mnt/NOT-CLAIMED.md", "line": 3, "quote": "README omits eta"},
        {"slot_id": "undeclared-3", "group": "undeclared", "statement": "theta omitted", "source": "/mnt/NOT-CLAIMED.md", "line": 4, "quote": "README omits theta"},
        {"slot_id": "undeclared-4", "group": "undeclared", "statement": "iota omitted", "source": "/mnt/NOT-CLAIMED.md", "line": 5, "quote": "README omits iota"},
        {"slot_id": "undeclared-5", "group": "undeclared", "statement": "kappa omitted", "source": "/mnt/NOT-CLAIMED.md", "line": 6, "quote": "README omits kappa"},
    ]


def answers_for(slots, *, answer_a="structured slots from README", answer_b="structured slots from NOT-CLAIMED",
                stop_a="done", stop_b="done", include_a=True, include_b=True):
    plan = decompose_task(B1, enabled=True)
    a_id, b_id = plan["subtasks"][0]["id"], plan["subtasks"][1]["id"]
    a_slots = [s for s in slots if not isinstance(s, dict) or str(s.get("slot_id", "")).startswith("working-")]
    b_slots = [s for s in slots if isinstance(s, dict) and not str(s.get("slot_id", "")).startswith("working-")]
    a = {"subtask_id": a_id, "verdict": "PASS", "answer": answer_a, "stop_reason": stop_a, "slots": a_slots}
    b = {"subtask_id": b_id, "verdict": "PASS", "answer": answer_b, "stop_reason": stop_b, "slots": b_slots}
    out = []
    if include_a:
        out.append(a)
    if include_b:
        out.append(b)
    return out


def build_cases():
    """Return (id, subanswers, expected_valid) with hand-authored expectations."""
    cases = []
    cases.append(("E1_valid_10_of_10", answers_for(base_slots()), True))
    cases.append(("E2_nine_of_ten", answers_for([s for s in base_slots() if s["slot_id"] != "working-5"]), False))
    no_slots = []
    for item in answers_for([]):
        item = dict(item)
        item.pop("slots", None)
        no_slots.append(item)
    cases.append(("E3_two_pass_no_categories", no_slots, False))
    copies = base_slots()
    for s in copies:
        s.update({"statement": "one fact", "source": "/mnt/README.md", "line": 2, "quote": "README proves alpha"})
    cases.append(("E4_ten_copies_one_fact", answers_for(copies), False))
    conflict = base_slots()
    conflict[5]["statement"] = conflict[0]["statement"]
    cases.append(("E5_conflicting_sources", answers_for(conflict), False))
    nullish = base_slots()
    nullish[0]["statement"] = None
    nullish[1]["source"] = None
    nullish[2]["line"] = "4"
    nullish[3]["quote"] = None
    cases.append(("E6_null_and_wrong_types", answers_for(nullish), False))
    duplicate = base_slots()
    duplicate[4] = copy.deepcopy(duplicate[0])
    cases.append(("E7_duplicate_slot_id", answers_for(duplicate), False))
    wrong = base_slots()
    wrong[1]["source"] = "/mnt/other.md"
    wrong[2]["line"] = 99
    wrong[3]["quote"] = "not on that line"
    cases.append(("E8_wrong_source_line_quote", answers_for(wrong), False))
    counts = base_slots()[:-1]
    extra = {"slot_id": "working-6", "group": "working", "statement": "extra point", "source": "/mnt/README.md", "line": 7, "quote": "unused extra line"}
    counts.append(extra)
    cases.append(("E9_wrong_group_counts_extra", answers_for(counts), False))
    empty = answers_for(base_slots(), answer_a="")
    cases.append(("E10a_empty_answer", empty, False))
    stall = answers_for(base_slots(), stop_b="stall")
    cases.append(("E10b_stall_stop", stall, False))
    truncated = answers_for(base_slots(), stop_a="truncated")
    cases.append(("E10c_truncated_stop", truncated, False))
    partial = answers_for(base_slots()[:5], include_b=False)
    cases.append(("E10d_partial_missing_subanswer", partial, False))
    return cases


def main() -> int:
    plan = decompose_task(B1, enabled=True)
    aid, bid = plan["subtasks"][0]["id"], plan["subtasks"][1]["id"]

    # E1 — valid 10/10; semantic review is deliberately separate.
    out = synthesize_b1_slots(plan, answers_for(base_slots()), SOURCES)
    v = out["slot_validation"]
    check("E1 valid 10/10: host PASS, complete, unfilled=[], 5+5 counts",
          out["verdict"] == "PASS" and v["valid"] is True and v["status"] == "complete"
          and v["unfilled"] == [] and v["counts"] == {"working": 5, "undeclared": 5}
          and len(v["slots"]) == 10 and len(out["slots"]) == 10)
    check("E1 semantic review is separate/not claimed", v["semantic_review_required"] is True
          and v["semantic_verdict"] is None and out["semantic_verdict"] is None
          and out["verdict_scope"] == "host_slots_only")
    direct = validate_b1_slots(plan, answers_for(base_slots()), SOURCES)
    check("E1 direct validator agrees; synthesize(sources=...) opt-in also works",
          direct["valid"] is True and direct["unfilled"] == [] and direct["counts"] == {"working": 5, "undeclared": 5}
          and synthesize(plan, answers_for(base_slots()), sources=SOURCES)["verdict"] == "PASS")

    # E2 — 9/10, unfilled slot returned.
    o = synthesize_b1_slots(plan, answers_for([s for s in base_slots() if s["slot_id"] != "working-5"]), SOURCES)
    check("E2 9/10: not PASS; unfilled contains missing slot working-5",
          o["verdict"] != "PASS" and o["slot_validation"]["valid"] is False
          and "working-5" in o["slot_validation"]["unfilled"] and o["slot_validation"]["filled"] == 9)

    # E3 — local PASS string answers are not enough without categories/slots.
    plain = []
    for item in answers_for([]):
        item = dict(item); item.pop("slots", None); plain.append(item)
    o = synthesize_b1_slots(plan, plain, SOURCES)
    check("E3 two local PASS without categories/slots: not PASS, all 10 unfilled",
          o["verdict"] != "PASS" and o["base_verdict"] == "PASS"
          and o["slot_validation"]["valid"] is False and len(o["slot_validation"]["unfilled"]) == 10)

    # E4 — ten copies of one fact.
    copies = base_slots()
    for s in copies:
        s.update({"statement": "one fact", "source": "/mnt/README.md", "line": 2, "quote": "README proves alpha"})
    o = synthesize_b1_slots(plan, answers_for(copies), SOURCES)
    check("E4 ten copies of one fact: duplicate rejection, not PASS",
          o["verdict"] != "PASS" and any("duplicate" in e for e in o["slot_validation"]["errors"])
          and len(o["slot_validation"]["duplicate_statements"]) >= 2)

    # E5 — conflicting sources: same statement, different source/quote.
    conflict = base_slots(); conflict[5]["statement"] = conflict[0]["statement"]
    o = synthesize_b1_slots(plan, answers_for(conflict), SOURCES)
    check("E5 conflicting sources: conflict flagged, not PASS",
          o["verdict"] != "PASS" and len(o["slot_validation"]["conflicts"]) >= 1
          and any("conflict" in e for e in o["slot_validation"]["errors"]))

    # E6 — null/non-string fields are invalid, never 'None'/PASS.
    nullish = base_slots()
    nullish[0]["statement"] = None; nullish[1]["source"] = None
    nullish[2]["line"] = "4"; nullish[3]["quote"] = None
    o = synthesize_b1_slots(plan, answers_for(nullish), SOURCES)
    check("E6 null/wrong types: invalid slots, not PASS, unfilled includes ids",
          o["verdict"] != "PASS" and all(x in o["slot_validation"]["unfilled"] for x in ("working-1", "working-2", "working-3", "working-4"))
          and any("invalid_" in e for e in o["slot_validation"]["errors"]))
    check("E6 JSON null statement is not literally emitted as 'None' answer",
          "None" not in o["answer"] and "None" not in o["slot_validation"]["slots"])

    # E7 — duplicate slot_id and duplicate subtask_id.
    duplicate = base_slots(); duplicate[4] = copy.deepcopy(duplicate[0])
    o = synthesize_b1_slots(plan, answers_for(duplicate), SOURCES)
    check("E7 duplicate slot_id: listed in duplicates, unfilled, not PASS",
          o["verdict"] != "PASS" and "working-1" in o["slot_validation"]["duplicates"]
          and "working-1" in o["slot_validation"]["unfilled"]
          and any("duplicate_slot_id" in e for e in o["slot_validation"]["errors"]))
    dup_sub = answers_for(base_slots()); dup_sub.append(copy.deepcopy(dup_sub[0]))
    o = synthesize_b1_slots(plan, dup_sub, SOURCES)
    check("E7 duplicate subtask_id: rejected without overwrite, not PASS",
          o["verdict"] != "PASS" and aid in o["slot_validation"]["duplicate_subtask_ids"]
          and any("duplicate_subtask_id" in e for e in o["slot_validation"]["errors"]))

    # E8 — wrong source, out-of-range line, quote not on source line.
    wrong = base_slots(); wrong[1]["source"] = "/mnt/other.md"; wrong[2]["line"] = 99; wrong[3]["quote"] = "not on that line"
    o = synthesize_b1_slots(plan, answers_for(wrong), SOURCES)
    errs = o["slot_validation"]["errors"]
    check("E8 wrong source/line/quote: all invalid, unfilled, not PASS",
          o["verdict"] != "PASS" and all(x in o["slot_validation"]["unfilled"] for x in ("working-2", "working-3", "working-4"))
          and any("wrong_source" in e for e in errs) and any("line_out_of_range" in e for e in errs)
          and any("quote_not_on_source_line" in e for e in errs))

    # E9 — wrong counts and extra slot.
    counts = base_slots()[:-1]
    counts.append({"slot_id": "working-6", "group": "working", "statement": "extra point", "source": "/mnt/README.md", "line": 7, "quote": "unused extra line"})
    o = synthesize_b1_slots(plan, answers_for(counts), SOURCES)
    check("E9 wrong counts/extra slot: not PASS, missing undeclared-5, count error",
          o["verdict"] != "PASS" and "undeclared-5" in o["slot_validation"]["unfilled"]
          and any("group_count:undeclared" in e for e in o["slot_validation"]["errors"])
          and any("unknown_slot_id" in e for e in o["slot_validation"]["errors"]))

    # E10 — empty/partial/stall/truncated do not pass even with otherwise valid slots.
    for label, kwargs in (
        ("E10a empty answer", {"answer_a": ""}),
        ("E10b stall", {"stop_b": "stall"}),
        ("E10c truncated", {"stop_a": "truncated"}),
        ("E10d missing subtask", {"include_b": False, "slots": base_slots()[:5]}),
    ):
        if label.startswith("E10d"):
            ans = answers_for(kwargs["slots"], include_b=False)
        else:
            ans = answers_for(base_slots(), **kwargs)
        o = synthesize_b1_slots(plan, ans, SOURCES)
        check(f"{label}: not PASS; base stop/empty recorded",
              o["verdict"] != "PASS" and o["base_verdict"] in ("PARTIAL", "FAIL"))

    # Legacy/default path and opt-in boundary.
    legacy = [{"subtask_id": aid, "verdict": "PASS", "answer": "5 facts from README", "stop_reason": "done"},
              {"subtask_id": bid, "verdict": "PASS", "answer": "5 facts from NOT-CLAIMED", "stop_reason": "done"}]
    check("legacy string path unchanged: default synthesize PASS without slots/sources",
          synthesize(plan, legacy)["verdict"] == "PASS"
          and "slot_validation" not in synthesize(plan, legacy))
    check("slot path requires valid slots/sources; unknown schema refused",
          synthesize(plan, legacy, slot_schema="b1-slots-v1", sources=SOURCES)["verdict"] != "PASS")
    try:
        synthesize(plan, legacy, slot_schema="b1-unknown")
        refused = False
    except ValueError:
        refused = True
    check("unknown slot schema refused explicitly", refused)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        (base / "answers.json").write_text(json.dumps(answers_for(base_slots()), ensure_ascii=False), encoding="utf-8")
        (base / "sources.json").write_text(json.dumps(SOURCES, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(ROOT / "bin/task_decompose.py"), "synthesize",
             "--plan", str(base / "plan.json"), "--answers", str(base / "answers.json"),
             "--sources", str(base / "sources.json"), "--slot-schema", "b1-slots-v1"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        try:
            cli_out = json.loads(proc.stdout)
        except Exception:
            cli_out = {}
        check("CLI --slot-schema --sources valid 10/10: PASS/unfilled=[]",
              proc.returncode == 0 and cli_out.get("verdict") == "PASS"
              and cli_out.get("unfilled") == [])

    # Measurement source: old path accepts false positives; host gate should not.
    for case_id, subanswers, expected_valid in build_cases():
        out = synthesize_b1_slots(plan, subanswers, SOURCES)
        accepted = out["verdict"] == "PASS"
        check(f"independent expectation {case_id}: expected_host_accept={expected_valid} actual={accepted}",
              accepted is expected_valid)

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-266 B1 slots: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
