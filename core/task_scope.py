"""T-172 / OPT-021 path B Phase 0: host-side task decomposition/scope guard.

Host-only, opt-in, deterministic and reversible: no loopmod/main/room image/sealed
changes, no network/LLM. Explicit /mnt file mentions are split into <=3 bounded
subtasks (one file or file group each); otherwise the original task is returned
unchanged. Synthesis only concatenates verified subanswers with provenance.

Enable explicitly: decompose_task(task, enabled=True) or env HERNESS_TASK_DECOMPOSE=1.
"""
from __future__ import annotations

import hashlib
import os
import re
from typing import Any

from core.b1_slots import B1_SLOT_SCHEMA, validate_b1_slots
from core.b1_slot_contract import apply_slot_contract

VERSION = "opt021-host-decompose-v1"
ENV_FLAG = "HERNESS_TASK_DECOMPOSE"
MAX_SUBTASKS = 3
_MNT_RE = re.compile(r"(?<![\w/])/mnt/(?:[A-Za-z0-9_.\-]+/)*[A-Za-z0-9_.\-]+")
_READ_RE = re.compile(r"(?:прочит|прочти|прочтите|изучи|посмотри|read|review|inspect)", re.I)
_TRAIL = ".,;:!?)]}»”\"'"


def _flag(enabled: bool | None) -> bool:
    if enabled is not None:
        return bool(enabled)
    return os.environ.get(ENV_FLAG, "").strip() == "1"


def _files(task: str) -> list[str]:
    out: list[str] = []
    for match in _MNT_RE.finditer(task or ""):
        path = match.group(0).rstrip(_TRAIL)
        if path and path not in out:
            out.append(path)
    return out


def _parent_sha(task: str) -> str:
    return hashlib.sha256(task.encode("utf-8")).hexdigest()[:16]


def _scope_prompt(part: int, total: int, parent: str, files: list[str], parent_task: str) -> str:
    listed = " и ".join(files)
    return (
        f"[OPT-021-DECOMPOSED part {part}/{total}; parent={parent}; host-only scope]\n"
        f"Исходный запрос (контекст, но рамка ниже имеет приоритет):\n{parent_task}\n\n"
        f"ТВОЯ РАМКА: прочитай ТОЛЬКО {listed}. Другие файлы НЕ читай. "
        "Не повторяй уже прочитанный файл/диапазон и не начинай read с 1 после первой страницы. "
        "Выпиши из этих файлов всё, что относится к требованиям исходного запроса: "
        "короткие пункты/факты/условия с короткой цитатой или путём к строке. "
        "Если чего-то в этих файлах нет — так и скажи; не выдумывай. "
        "Это часть одной из нескольких подзадач; остальные файлы обрабатывают другие части. "
        "После нужных цитат сразу пиши DONE <итог>; не пытайся читать файлы вне своей рамки."
    )


def decompose_task(task: str, *, enabled: bool | None = None,
                   slot_contract: bool = False,
                   slot_ids_by_subtask: Any = None) -> dict[str, Any]:
    """Return a plan; if not enabled/unsplittable, parent_task is untouched and subtasks=[].

    ``slot_contract=True`` is the opt-in T-279 prompt variant: it appends the
    b1-slots-prompt-v1 instruction to generated subtask prompts without changing
    default prompts, task text, budgets or retries.  The default (False) path is
    byte-for-byte the old task_scope plan.
    """
    if not isinstance(task, str):
        raise TypeError("task must be a string")
    base: dict[str, Any] = {
        "schema": VERSION, "version": VERSION, "parent_sha256": _parent_sha(task),
        "parent_task": task, "decomposed": False, "subtasks": [], "subtask_count": 0,
        "opt_in": _flag(enabled), "files": _files(task), "reason": "",
    }
    if not base["opt_in"]:
        base["reason"] = "opt_in_disabled"
        return base
    files = base["files"]
    if len(files) < 2:
        base["reason"] = "fewer_than_two_explicit_mnt_files"
        return base
    if not _READ_RE.search(task):
        base["reason"] = "no_read_request_verb"
        return base
    # <=3 groups; for 2-3 files each group is one file. For >3 files, balance
    # across 3 groups so the <=3 subtask limit and full coverage both hold.
    if len(files) <= MAX_SUBTASKS:
        groups = [[f] for f in files]
    else:
        groups = [files[i::MAX_SUBTASKS] for i in range(MAX_SUBTASKS)]
    parent = base["parent_sha256"]
    subtasks: list[dict[str, Any]] = []
    for idx, group in enumerate(groups, 1):
        scope = (f"читать ТОЛЬКО {', '.join(group)}; другие файлы не читать; "
                 "не повторять read; после цитат DONE")
        subtasks.append({
            "id": f"{parent}:part-{idx}", "parent_sha256": parent, "index": idx,
            "files": group, "scope": scope,
            "prompt": _scope_prompt(idx, len(groups), parent, group, task),
        })
    base.update({"decomposed": True, "subtasks": subtasks, "subtask_count": len(subtasks),
                 "reason": "decomposed_explicit_files"})
    if slot_contract:
        base = apply_slot_contract(base, slot_ids_by_subtask=slot_ids_by_subtask)
    return base


def synthesize(plan: dict[str, Any], subanswers: list[dict[str, Any]], *,
               slot_schema: str | None = None, sources: Any = None) -> dict[str, Any]:
    """Deterministic host synthesis from subanswers; never a fresh LLM/read call.

    A PASS requires every planned subtask answer present, non-empty, verdict PASS
    and no anti-stagnation/limit stop reason; otherwise PARTIAL/FAIL (never false PASS).
    Opt-in B1 slot schema: pass ``slot_schema="b1-slots-v1"`` and a ``sources``
    mapping (or simply ``sources=...``) to require and host-validate the 5+5
    structured slots. The default string path is unchanged.
    """
    if not isinstance(plan, dict) or not plan.get("decomposed"):
        raise ValueError("plan is not a decomposed task")
    subtasks = plan.get("subtasks") or []
    by_id = {}
    duplicate_ids: set[str] = set()
    for item in subanswers or []:
        if isinstance(item, dict):
            sid = item.get("subtask_id") or item.get("id")
            if sid:
                if sid in by_id:
                    duplicate_ids.add(sid)
                else:
                    by_id[sid] = item
    parts = []
    ok = True
    seen = []
    for st in subtasks:
        sid = st.get("id")
        duplicated = sid in duplicate_ids
        item = None if duplicated else by_id.get(sid)
        raw_answer = item.get("answer") if isinstance(item, dict) else None
        answer_type_ok = isinstance(raw_answer, str)
        answer = raw_answer.strip() if answer_type_ok else ""
        verdict = str((item or {}).get("verdict", "")).upper()
        stop = str((item or {}).get("stop_reason", "")).lower()
        good = bool(item) and not duplicated and answer_type_ok and bool(answer) \
            and verdict == "PASS" and stop not in {
                "stall", "steps_exhausted", "truncated", "provider-empty", "model-error"
            }
        ok = ok and good
        seen.append({"subtask_id": sid, "present": bool(item), "verdict": verdict or None,
                     "stop_reason": stop or None, "files": st.get("files", []),
                     "duplicate": duplicated, "answer_type_ok": answer_type_ok})
        parts.append(f"## Часть {st.get('index')}/{len(subtasks)} — {', '.join(st.get('files', []))}\n{answer or '(нет ответа)'}")
    present = sum(1 for x in seen if x["present"] and x["verdict"] == "PASS")
    verdict = "PASS" if subtasks and ok and len(seen) == len(subtasks) else (
        "PARTIAL" if present else "FAIL")
    body = (f"# Синтез декомпозиции (host-only; parent={plan.get('parent_sha256')})\n"
            f"Исходная задача: {plan.get('parent_task', '')}\n\n" + "\n\n".join(parts))
    result: dict[str, Any] = {
        "schema": "opt021-host-synthesis-v1", "verdict": verdict,
        "parent_sha256": plan.get("parent_sha256"),
        "parent_task": plan.get("parent_task", ""), "answer": body, "parts": parts,
        "subanswers": seen, "provenance": {"parent": plan.get("parent_sha256"),
        "subtasks": [{"id": st.get("id"), "files": st.get("files", [])} for st in subtasks]},
        "duplicates": sorted(duplicate_ids),
    }
    if slot_schema is None and sources is not None:
        slot_schema = B1_SLOT_SCHEMA
    if slot_schema is not None:
        if slot_schema != B1_SLOT_SCHEMA:
            raise ValueError(f"unknown slot schema: {slot_schema}")
        validation = validate_b1_slots(plan, subanswers, sources)
        base_verdict = result["verdict"]
        result["base_verdict"] = base_verdict
        result["slot_schema"] = B1_SLOT_SCHEMA
        result["slot_validation"] = validation
        result["slots"] = validation["slots"]
        result["unfilled"] = validation["unfilled"]
        result["slot_errors"] = validation["errors"]
        result["duplicates"] = sorted(set(result["duplicates"]) | set(validation["duplicates"]))
        result["duplicate_statements"] = validation["duplicate_statements"]
        result["duplicate_supports"] = validation["duplicate_supports"]
        result["duplicate_subtask_ids"] = validation["duplicate_subtask_ids"]
        result["conflicts"] = validation["conflicts"]
        result["verdict"] = ("PASS" if base_verdict == "PASS" and validation["valid"] else
                             "FAIL" if base_verdict == "FAIL" else "PARTIAL")
        result["semantic_review_required"] = True
        result["semantic_verdict"] = None
        result["verdict_scope"] = "host_slots_only"
    return result


def synthesize_b1_slots(plan: dict[str, Any], subanswers: list[dict[str, Any]],
                        sources: Any) -> dict[str, Any]:
    """Explicit opt-in helper: synthesize with E-0208 B1 5+5 host validation."""
    return synthesize(plan, subanswers, slot_schema=B1_SLOT_SCHEMA, sources=sources)


def dumps(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False, indent=2)
