"""T-279 / E-0212: opt-in B1 slot prompt variant + host raw-answer adapter.

Offline temp-only tests; zero network/LLM calls; default path unchanged.
Run: python tests/t279_b1_slot_contract_cases.py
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

from core.b1_slot_contract import (  # noqa: E402
    B1_SLOT_ADAPTER_FLAG,
    B1_SLOT_PROMPT_FLAG,
    B1_SLOT_PROMPT_VERSION,
    adapt_subanswer,
    adapt_subanswers,
    apply_slot_contract,
    parse_slot_answer,
    slot_contract_instruction,
    synthesize_from_answers,
)
from core.task_scope import decompose_task, synthesize  # noqa: E402

B1_PLAN_SAVED = json.loads((ROOT / "lab/tasks/T-172-evidence/plan-B1.json").read_text(encoding="utf-8"))
B5_PLAN_SAVED = json.loads((ROOT / "lab/tasks/T-172-evidence/plan-B5.json").read_text(encoding="utf-8"))
B1 = B1_PLAN_SAVED["parent_task"]
B5 = B5_PLAN_SAVED["parent_task"]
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
    "/mnt/docs/UNION-LAYER.md": [
        "# UNION",
        "union alpha: UNION proves alpha",
        "union beta: UNION proves beta",
        "union gamma: UNION proves gamma",
        "union delta: UNION proves delta",
        "union epsilon: UNION proves epsilon",
    ],
    "/mnt/docs/COMPATIBILITY-GAS.md": [
        "# COMPAT",
        "compat zeta: COMPAT omits zeta",
        "compat eta: COMPAT omits eta",
        "compat theta: COMPAT omits theta",
        "compat iota: COMPAT omits iota",
        "compat kappa: COMPAT omits kappa",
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


def raw_answers_for(plan, slots, *, include_part2=True, answer_suffix="\nDONE structured slots"):
    ids = [st["id"] for st in plan["subtasks"]]
    part1 = [s for s in slots if str(s.get("slot_id", "")).startswith("working-")]
    part2 = [s for s in slots if not str(s.get("slot_id", "")).startswith("working-")]
    a = {"subtask_id": ids[0], "verdict": "PASS", "stop_reason": "done",
         "answer": json.dumps({"schema": "b1-slots-v1", "slots": part1}, ensure_ascii=False) + answer_suffix,
         "calls": 1, "seconds": 1.0}
    b = {"subtask_id": ids[1], "verdict": "PASS", "stop_reason": "done",
         "answer": json.dumps({"schema": "b1-slots-v1", "slots": part2}, ensure_ascii=False) + answer_suffix,
         "calls": 1, "seconds": 1.0}
    return [a, b] if include_part2 else [a]


def main() -> int:
    # 1. Default path exactly unchanged (compare against saved T-172 plans and bank).
    default_b1 = decompose_task(B1, enabled=True)
    default_b5 = decompose_task(B5, enabled=True)
    check("default decompose B1 equals saved T-172 plan (no slot_contract key/prompt change)",
          default_b1 == B1_PLAN_SAVED and "slot_contract" not in default_b1)
    check("default decompose B5 equals saved T-172 plan (no slot_contract key/prompt change)",
          default_b5 == B5_PLAN_SAVED and "slot_contract" not in default_b5)
    check("explicit slot_contract=False and default path identical",
          decompose_task(B1, enabled=True, slot_contract=False) == default_b1
          and decompose_task(B5, enabled=True, slot_contract=False) == default_b5)
    check("opt-in flag constants are explicit",
          B1_SLOT_PROMPT_FLAG == "--slot-contract"
          and B1_SLOT_ADAPTER_FLAG == "--parse-slot-answers"
          and B1_SLOT_PROMPT_VERSION == "b1-slots-prompt-v1")

    # 2. Prompt contract variant preserves base prompts/question/assignments.
    p1 = decompose_task(B1, enabled=True, slot_contract=True)
    p5 = decompose_task(B5, enabled=True, slot_contract=True)
    for label, default, opt in (("B1", default_b1, p1), ("B5", default_b5, p5)):
        ids = [st["id"] for st in default["subtasks"]]
        check(f"{label} opt-in keeps parent task/subtask ids/count/files unchanged",
              opt["parent_task"] == default["parent_task"]
              and [st["id"] for st in opt["subtasks"]] == ids
              and [st["files"] for st in opt["subtasks"]] == [st["files"] for st in default["subtasks"]]
              and [st["scope"] for st in opt["subtasks"]] == [st["scope"] for st in default["subtasks"]])
        check(f"{label} each opt-in prompt starts with unchanged original prompt and contains original question",
              all(st["prompt"].startswith(base["prompt"]) and default["parent_task"] in st["prompt"]
                  for st, base in zip(opt["subtasks"], default["subtasks"])))
        check(f"{label} prompt contains full b1-slots-prompt-v1 field/JSON contract",
              all("b1-slots-prompt-v1" in st["prompt"] and '"slots"' in st["prompt"]
                  and all(field in st["prompt"] for field in
                          ("slot_id", "group", "statement", "source", "line", "quote", "working-1", "undeclared-5"))
                  for st in opt["subtasks"]))
        check(f"{label} slot ids are explicit, non-overlapping, exactly 5+5",
              opt["slot_contract"]["validator_schema"] == "b1-slots-v1"
              and opt["subtasks"][0]["slot_ids"] == [f"working-{i}" for i in range(1, 6)]
              and opt["subtasks"][1]["slot_ids"] == [f"undeclared-{i}" for i in range(1, 6)])
    check("default plans were not mutated by slot_contract variant",
          decompose_task(B1, enabled=True) == B1_PLAN_SAVED
          and decompose_task(B5, enabled=True) == B5_PLAN_SAVED)
    check("apply_slot_contract deep-copies (input plan untouched)",
          apply_slot_contract(default_b1) != default_b1
          and "slot_contract" not in default_b1
          and default_b1["subtasks"][0]["prompt"] == B1_PLAN_SAVED["subtasks"][0]["prompt"])
    ids_b1 = [st["id"] for st in default_b1["subtasks"]]
    explicit = {ids_b1[0]: ["working-1", "working-2", "working-3", "working-4", "working-5"],
                ids_b1[1]: ["undeclared-1", "undeclared-2", "undeclared-3", "undeclared-4", "undeclared-5"]}
    check("explicit slot assignment supported",
          decompose_task(B1, enabled=True, slot_contract=True, slot_ids_by_subtask=explicit)["slot_contract"]["slot_ids_by_subtask"] == explicit)
    bad_assignments = [
        {ids_b1[0]: ["working-1"], ids_b1[1]: ["undeclared-1"]},
        {ids_b1[0]: ["working-1", "working-2", "working-3", "working-4", "working-5"], ids_b1[1]: []},
        {ids_b1[0]: ["working-1", "working-2", "working-3", "working-4", "working-5"], ids_b1[1]: ["undeclared-1", "undeclared-2", "undeclared-3", "undeclared-4", "working-1"]},
    ]
    bad_ok = True
    for mapping in bad_assignments:
        try:
            decompose_task(B1, enabled=True, slot_contract=True, slot_ids_by_subtask=mapping)
            bad_ok = False
        except ValueError:
            pass
    check("invalid slot assignments rejected (not silently repaired)", bad_ok)
    non_decomp = decompose_task("Прочитай /mnt/README.md. Ответь кратко.", enabled=True, slot_contract=True)
    check("non-decomposed task gets no slot contract", not non_decomp.get("decomposed") and "slot_contract" not in non_decomp)

    # 3. Parser: valid/partial/malformed shapes; no repair/invention.
    valid_text = json.dumps({"schema": "b1-slots-v1", "slots": base_slots()}, ensure_ascii=False) + "\nDONE"
    parsed = parse_slot_answer(valid_text)
    check("valid JSON slots parsed (prose/DONE around one object allowed)", parsed["ok"] and len(parsed["slots"]) == 10 and parsed["errors"] == [])
    partial = parse_slot_answer(json.dumps({"schema": "b1-slots-v1", "slots": base_slots()[:3]}))
    check("well-formed partial slots preserved for validator (not padded/repaired)", partial["ok"] and len(partial["slots"]) == 3)
    for name, text, expected_error in [
        ("malformed JSON", '{bad json "slots": [', "no_slot_json"),
        ("missing slots", '{"schema":"b1-slots-v1"}', "missing_slots"),
        ("slots not list", '{"schema":"b1-slots-v1","slots":{}}', "slots_not_list"),
        ("wrong schema", '{"schema":"other","slots":[]}', "schema_mismatch"),
        ("multiple slot objects", valid_text + "\n" + json.dumps({"schema": "b1-slots-v1", "slots": []}), "multiple_slot_objects"),
        ("non-string answer", 123, "answer_not_string"),
    ]:
        result = parse_slot_answer(text)
        check(f"parser rejects {name}: {expected_error}, no slots invented",
              result["ok"] is False and result["slots"] == [] and expected_error in result["errors"])
    invalid_items = parse_slot_answer(json.dumps({"schema": "b1-slots-v1", "slots": [{"slot_id": None}]}))
    check("parser passes structurally invalid slot item through to validator (no repair)",
          invalid_items["ok"] is True and invalid_items["slots"] == [{"slot_id": None}])

    # 4. Host adapter: raw answers -> parsed slots -> synthesize(slot_schema, sources).
    raw = raw_answers_for(default_b1, base_slots())
    adapted = adapt_subanswers(raw)
    check("adapter returns copies; raw answers/fields unchanged; parsed slots added",
          raw[0]["answer"].startswith('{"schema":') and "slots" not in raw[0]
          and adapted[0]["slots"] == base_slots()[:5]
          and adapted[1]["slots"] == base_slots()[5:]
          and adapted[0]["answer"] == raw[0]["answer"]
          and adapted[0]["calls"] == 1 and adapted[0]["seconds"] == 1.0)
    direct = synthesize_from_answers(default_b1, raw, SOURCES)
    check("host adapter feeds parsed slots into synthesize(slot_schema=b1-slots-v1, sources)",
          direct["slot_schema"] == "b1-slots-v1"
          and direct["slot_validation"]["valid"] is True
          and len(direct["slots"]) == 10 and direct["unfilled"] == []
          and direct["verdict"] == "PASS")
    check("host validation stays separate from semantic truth",
          direct["semantic_review_required"] is True
          and direct["semantic_verdict"] is None
          and direct["verdict_scope"] == "host_slots_only"
          and all(x["ok"] for x in direct["slot_parse"]))
    check("CLI contract flag/adapter names exposed in module are documented values",
          B1_SLOT_PROMPT_FLAG == "--slot-contract" and B1_SLOT_ADAPTER_FLAG == "--parse-slot-answers")

    # 5. Malformed, partial, invalid slot content, no stale slots.
    stale_slots = [{"slot_id": "working-1", "group": "working", "statement": "STALE", "source": "/mnt/README.md", "line": 2, "quote": "README proves alpha"}]
    stale_raw = raw_answers_for(default_b1, base_slots())
    stale_raw[0]["slots"] = stale_slots  # stale old slots on raw answer, answer has valid new JSON
    out_stale = adapt_subanswer(stale_raw[0])
    check("adapter ignores pre-existing stale slots and replaces from current raw answer",
          out_stale["slots"] == base_slots()[:5] and out_stale["slots"] != stale_slots
          and out_stale is not stale_raw[0] and stale_raw[0]["slots"] == stale_slots)
    stale_raw[0]["answer"] = "plain prose without slot JSON"
    out_no_json = adapt_subanswer(stale_raw[0])
    check("answer without slot JSON clears stale slots (no stale slots leak)",
          out_no_json["slots"] == [] and out_no_json["slot_parse"]["ok"] is False
          and "no_slot_json" in out_no_json["slot_parse"]["errors"]
          and stale_raw[0]["slots"] == stale_slots)
    malformed_raw = raw_answers_for(default_b1, base_slots())
    malformed_raw[0]["slots"] = stale_slots[:5]
    malformed_raw[0]["answer"] = "{broken json"
    malformed = synthesize_from_answers(default_b1, malformed_raw, SOURCES)
    check("malformed answer cannot pass and does not retain stale slots",
          malformed["verdict"] != "PASS" and malformed["slot_validation"]["valid"] is False
          and malformed["slot_validation"]["filled"] == 5
          and "working-1" in malformed["slot_validation"]["unfilled"]
          and malformed["slot_parse"][0]["ok"] is False)
    partial_raw = raw_answers_for(default_b1, base_slots()[:4] + base_slots()[5:])  # 4 working + 5 undeclared = 9
    partial_out = synthesize_from_answers(default_b1, partial_raw, SOURCES)
    check("partial slots: host validator reports unfilled, not PASS/repair",
          partial_out["slot_validation"]["valid"] is False
          and partial_out["slot_validation"]["filled"] == 9
          and "working-5" in partial_out["slot_validation"]["unfilled"]
          and partial_out["verdict"] != "PASS")
    invalid_slots = base_slots()
    invalid_slots[0]["quote"] = "q"
    invalid_raw = raw_answers_for(default_b1, invalid_slots)
    invalid_out = synthesize_from_answers(default_b1, invalid_raw, SOURCES)
    check("invalid quote/content fails in host validator; adapter does not repair",
          invalid_out["slot_validation"]["valid"] is False
          and any("quote_not_on_source_line" in e for e in invalid_out["slot_validation"]["errors"])
          and invalid_out["verdict"] != "PASS")
    # Repeated adapt on same input object after answer changes gets fresh slots, no old carry.
    raw_one = {"subtask_id": default_b1["subtasks"][0]["id"], "verdict": "PASS", "stop_reason": "done",
               "answer": json.dumps({"schema": "b1-slots-v1", "slots": base_slots()[:5]})}
    first = adapt_subanswer(raw_one)
    raw_one["answer"] = json.dumps({"schema": "b1-slots-v1", "slots": base_slots()[:1]})
    second = adapt_subanswer(raw_one)
    check("repeated adapter call gets fresh partial slots and does not mutate caller",
          len(first["slots"]) == 5 and len(second["slots"]) == 1
          and raw_one["answer"].startswith('{"schema":') and "slots" not in raw_one)

    # 6. CLI opt-in plan/synthesize works; default CLI path unchanged.
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        (t / "task.txt").write_text(B1, encoding="utf-8")
        env = dict(**__import__("os").environ)
        env["PYTHONPATH"] = str(ROOT)
        plan_path = t / "plan.json"
        p = subprocess.run([sys.executable, str(ROOT / "bin/task_decompose.py"), "plan",
                            "--task-file", str(t / "task.txt"), "--enable-decomposition",
                            "--slot-contract", "--out", str(plan_path)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        plan_cli = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.exists() else {}
        check("CLI plan --slot-contract emits contract and preserves original prompt prefix",
              p.returncode == 0 and plan_cli.get("slot_contract", {}).get("schema") == "b1-slots-prompt-v1"
              and all(st["prompt"].startswith(base["prompt"])
                      for st, base in zip(plan_cli.get("subtasks", []), default_b1["subtasks"])))
        raw_path = t / "answers.json"
        sources_path = t / "sources.json"
        raw_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        sources_path.write_text(json.dumps(SOURCES, ensure_ascii=False), encoding="utf-8")
        out_path = t / "synth.json"
        q = subprocess.run([sys.executable, str(ROOT / "bin/task_decompose.py"), "synthesize",
                            "--plan", str(plan_path), "--answers", str(raw_path),
                            "--parse-slot-answers", "--sources", str(sources_path), "--out", str(out_path)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        synth_cli = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
        check("CLI synthesize --parse-slot-answers reaches host validator and preserves semantic caveat",
              q.returncode == 0 and synth_cli.get("slot_validation", {}).get("valid") is True
              and synth_cli.get("verdict") == "PASS" and synth_cli.get("semantic_verdict") is None
              and synth_cli.get("semantic_review_required") is True)

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-279 B1 slot contract: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
