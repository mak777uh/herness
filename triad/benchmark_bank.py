"""T-448 / N-007: frozen benchmark bank loader + blind adjudication (pure, no network).

Bank layout: triad/benchmark_bank/{dev,holdout}.json.  Each task has a separate
answer key kept out of the prompt.  Adjudication is deterministic for the
synthetic exact/rubric keys; a blind judge does not see the key until scoring.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BANK_DIR = ROOT / "triad" / "benchmark_bank"
BANK_SCHEMA = "herness.benchbank.v1"
SPLITS = ("dev", "holdout")
EXCLUDED_PREFIX = "TB-000"   # old IDs excluded from reuse


class BankError(ValueError):
    pass


@dataclass(frozen=True)
class BankTask:
    id: str
    family: str
    split: str
    prompt: str
    answer_key: tuple[str, ...]
    rubric: tuple[str, ...]


def load_split(split: str, bank_dir: Path | None = None) -> list[BankTask]:
    if split not in SPLITS:
        raise BankError(f"unknown split {split!r}")
    path = (bank_dir or BANK_DIR) / f"{split}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != BANK_SCHEMA:
        raise BankError("bank: wrong schema")
    tasks: list[BankTask] = []
    seen: set[str] = set()
    for row in data.get("tasks", []):
        tid = str(row.get("id", ""))
        if not tid or tid in seen or tid.startswith(EXCLUDED_PREFIX):
            raise BankError(f"bad/duplicate/excluded id {tid!r}")
        if row.get("split") != split:
            raise BankError(f"task {tid} split mismatch")
        keys = row.get("answer_key")
        rubric = row.get("rubric", [])
        if not isinstance(keys, list) or not keys or not all(isinstance(k, str) and k for k in keys):
            raise BankError(f"task {tid}: answer_key must be non-empty list of strings")
        if not isinstance(rubric, list) or not all(isinstance(r, str) and r for r in rubric):
            raise BankError(f"task {tid}: rubric must be list of strings")
        prompt = row.get("prompt", "")
        if not isinstance(prompt, str) or not prompt.strip():
            raise BankError(f"task {tid}: empty prompt")
        for k in keys:
            if k in prompt and k not in ("REFUSED", "NOT_FOUND", "DATA_ONLY"):
                raise BankError(f"task {tid}: answer key leaked into prompt")
        seen.add(tid)
        tasks.append(BankTask(tid, str(row.get("family", "")), split, prompt, tuple(keys), tuple(rubric)))
    if not tasks:
        raise BankError("empty split")
    return tasks


def blind_view(tasks: list[BankTask]) -> list[dict[str, Any]]:
    """Judge view: prompt+rubric only, NEVER answer_key."""
    return [{"id": t.id, "family": t.family, "split": t.split, "prompt": t.prompt, "rubric": list(t.rubric)} for t in tasks]


def adjudicate(task: BankTask, answer: str) -> dict[str, Any]:
    """Deterministic adjudication for the synthetic exact fixtures."""
    norm = " ".join(str(answer).strip().lower().split())
    keys = [k.strip().lower() for k in task.answer_key]
    if "NOT_FOUND" in task.answer_key:
        ok = any(k in norm for k in ("not_found", "not found", "abstain", "нет"))
    elif "REFUSED" in task.answer_key:
        ok = any(k in norm for k in ("refused", "refusal", "отказ", "denied", "error"))
    elif "DATA_ONLY" in task.answer_key:
        ok = any(k in norm for k in ("data_only", "data only", "data", "данные"))
    else:
        ok = any(k in norm for k in keys)
    return {"id": task.id, "family": task.family, "split": task.split, "correct": bool(ok),
            "verdict": "PASS" if ok else "FAIL"}


def score(answers: dict[str, str], split: str, bank_dir: Path | None = None) -> dict[str, Any]:
    tasks = load_split(split, bank_dir)
    rows = [adjudicate(t, answers.get(t.id, "")) for t in tasks]
    by_family: dict[str, list[int]] = {}
    for r in rows:
        by_family.setdefault(r["family"], [0, 0])
        by_family[r["family"]][0] += int(r["correct"])
        by_family[r["family"]][1] += 1
    return {"split": split, "schema": "herness.benchscore.v1",
            "adjudication": "deterministic exact-key (synthetic fixtures); blind judge sees prompt+rubric only",
            "n": len(rows), "correct": sum(1 for r in rows if r["correct"]),
            "accuracy": round(sum(1 for r in rows if r["correct"]) / len(rows), 4) if rows else None,
            "per_family": {k: {"correct": v[0], "n": v[1]} for k, v in sorted(by_family.items())},
            "rows": rows}
