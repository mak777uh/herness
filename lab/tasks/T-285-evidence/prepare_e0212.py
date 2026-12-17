"""T-285/E-0212 dev prep: build opt-in slot-contract subtask prompts/bank and sources snapshot."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from core.task_scope import decompose_task  # noqa: E402

plans = []
questions = []
source_paths = {
    "B1": ["/mnt/README.md", "/mnt/NOT-CLAIMED.md"],
    "B5": ["/mnt/docs/UNION-LAYER.md", "/mnt/docs/COMPATIBILITY-GAS.md"],
}
file_for = {
    "/mnt/README.md": ROOT / "README.md",
    "/mnt/NOT-CLAIMED.md": ROOT / "NOT-CLAIMED.md",
    "/mnt/docs/UNION-LAYER.md": ROOT / "docs" / "UNION-LAYER.md",
    "/mnt/docs/COMPATIBILITY-GAS.md": ROOT / "docs" / "COMPATIBILITY-GAS.md",
}
sources = {}
source_hashes = {}
for canonical, path in file_for.items():
    text = path.read_text(encoding="utf-8")
    sources[canonical] = text.splitlines()
    source_hashes[canonical] = {"repo_path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "lines": len(sources[canonical])}

for parent in ("B1", "B5"):
    saved = json.loads((ROOT / "lab/tasks/T-172-evidence" / f"plan-{parent}.json").read_text(encoding="utf-8"))
    task = saved["parent_task"]
    plan = decompose_task(task, enabled=True, slot_contract=True)
    assert plan.get("decomposed") and len(plan.get("subtasks", [])) == 2
    plans.append({"parent": parent, "task": task, "plan": plan, "slot_ids_by_subtask": plan["slot_contract"]["slot_ids_by_subtask"]})
    for idx, st in enumerate(plan["subtasks"], 1):
        qid = f"{parent.lower()}-part-{idx}-slots"
        questions.append({
            "id": qid, "suite": "rough", "prompt": st["prompt"],
            "check": {"kind": "manual", "flags": ["no_stall", "nonempty"], "soft_max_seconds": 300},
            "note": f"T-285 E-0212 dev subtask for {parent} part {idx}; files={st.get('files')}; assigned slot_ids={st.get('slot_ids')}",
        })
bank = {"schema": "e2e-questions-v1", "questions": questions}
EV.mkdir(parents=True, exist_ok=True)
(EV / "plans.json").write_text(json.dumps(plans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "questions-b1-b5-slots.json").write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "sources-snapshot.json").write_text(json.dumps({"sources": sources, "hashes": source_hashes}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"questions": [{"id": q["id"], "len": len(q["prompt"])} for q in questions], "source_hashes": source_hashes}, ensure_ascii=False, indent=2))
