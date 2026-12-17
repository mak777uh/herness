"""T-279 / E-0212: opt-in B1 slot prompt contract and host answer adapter.

Default task_scope/T-172 path is unchanged.  The contract only adds a prompt
instruction to an explicitly requested decomposition variant, and the adapter
parses structured slots from each raw subanswer before host validation.  No
LLM/network calls, no repair/coercion of model answers, no live integration.
"""
from __future__ import annotations

import copy
import json
import re
from typing import Any

from .b1_slots import B1_SLOT_SCHEMA, EXPECTED_IDS

B1_SLOT_PROMPT_VERSION = "b1-slots-prompt-v1"
B1_SLOT_PROMPT_FLAG = "--slot-contract"
B1_SLOT_ADAPTER_FLAG = "--parse-slot-answers"
_DECODER = json.JSONDecoder()


def _assign_slot_ids(subtask_ids: list[str], slot_ids_by_subtask: Any = None) -> dict[str, list[str]]:
    expected = list(EXPECTED_IDS)
    if slot_ids_by_subtask is not None:
        if not isinstance(slot_ids_by_subtask, dict):
            raise ValueError("slot_ids_by_subtask must be a mapping of subtask_id -> list[slot_id]")
        if set(slot_ids_by_subtask) != set(subtask_ids):
            raise ValueError("slot_ids_by_subtask must cover exactly the planned subtask ids")
        result: dict[str, list[str]] = {}
        used: list[str] = []
        for sid in subtask_ids:
            ids = slot_ids_by_subtask[sid]
            if not isinstance(ids, list) or not ids or not all(isinstance(x, str) for x in ids):
                raise ValueError(f"slot_ids_by_subtask[{sid}] must be a non-empty list of strings")
            if len(set(ids)) != len(ids):
                raise ValueError(f"duplicate slot_id in assignment for {sid}")
            if any(x not in expected for x in ids):
                raise ValueError(f"unknown slot_id in assignment for {sid}")
            result[sid] = list(ids)
            used.extend(ids)
        if sorted(used) != sorted(expected):
            raise ValueError("slot_id assignments must cover exactly the expected 5+5 slot ids")
        return result

    n = len(subtask_ids)
    if n <= 0:
        raise ValueError("plan has no subtasks")
    base, extra = divmod(len(expected), n)
    result = {}
    pos = 0
    for index, sid in enumerate(subtask_ids):
        size = base + (1 if index < extra else 0)
        result[sid] = expected[pos:pos + size]
        pos += size
    return result


def slot_contract_instruction(slot_ids: list[str]) -> str:
    """Return the opt-in prompt suffix for one subtask's assigned slot ids."""
    if not slot_ids or any(slot_id not in EXPECTED_IDS for slot_id in slot_ids):
        raise ValueError("invalid slot_ids for slot contract instruction")
    assigned = ", ".join(slot_ids)
    return (
        "\n\nB1 SLOT-КОНТРАКТ (опциональный variant b1-slots-prompt-v1; host validator b1-slots-v1).\n"
        f"Назначенные slot_id для этой подзадачи: {assigned}.\n"
        "Не заменяй исходный вопрос, не меняй бюджет, инструменты и число попыток; "
        "не читай файлы вне своей рамки. В конце ответа верни РОВНО ОДИН JSON-объект "
        "(других JSON-объектов с ключом slots быть не должно):\n"
        '{"schema":"b1-slots-v1","slots":[{"slot_id":"working-1","group":"working",'
        '"statement":"...","source":"/mnt/...","line":1,"quote":"..."}],"unfilled":["..."]}\n'
        "Требования к слотам: ровно 5 working (working-1..working-5) и 5 undeclared "
        "(undeclared-1..undeclared-5) на всю исходную задачу; заполняй только назначенные "
        "тебе slot_id и не дублируй slot_id/statement/один и тот же support. Для каждого слота "
        "обязательны непустые statement, source (канонический /mnt-путь из твоей рамки), "
        "line (целое >=1), quote (точная подстрока указанной строки источника). Ничего не "
        "выдумывай и не чини: если подходящего факта нет в твоём файле — не заполняй слот, "
        "перечисли его slot_id в unfilled. Лишние поля/слоты не добавляй. Смысл проверяется "
        "отдельно владельцем/независимым ревьюером, а не этим контрактом.\n"
    )


def apply_slot_contract(plan: dict, slot_ids_by_subtask: Any = None) -> dict:
    """Return a deep-copied plan with opt-in prompt instructions appended.

    The original plan object and all base prompts remain untouched.  A plan
    that is not decomposed is returned as a copy with no slot instructions.
    """
    out = copy.deepcopy(plan)
    if not isinstance(out, dict) or not out.get("decomposed"):
        return out
    subtasks = out.get("subtasks") or []
    ids = [str(st.get("id")) for st in subtasks if isinstance(st, dict)]
    if len(ids) != len(subtasks) or not ids:
        raise ValueError("invalid or empty subtasks for slot contract")
    mapping = _assign_slot_ids(ids, slot_ids_by_subtask)
    for st in subtasks:
        sid = str(st.get("id"))
        base_prompt = str(st.get("prompt") or "")
        st["slot_ids"] = list(mapping[sid])
        st["prompt"] = base_prompt + slot_contract_instruction(mapping[sid])
    out["slot_contract"] = {
        "schema": B1_SLOT_PROMPT_VERSION,
        "validator_schema": B1_SLOT_SCHEMA,
        "flag": B1_SLOT_PROMPT_FLAG,
        "slot_ids_by_subtask": {sid: list(mapping[sid]) for sid in ids},
    }
    return out


def _slot_objects(text: str) -> list[tuple[int, int, dict]]:
    found: list[tuple[int, int, dict]] = []
    seen: set[tuple[int, int]] = set()
    for match in re.finditer(r"\{", text):
        start = match.start()
        try:
            value, end = _DECODER.raw_decode(text, start)
        except (ValueError, json.JSONDecodeError):
            continue
        if (isinstance(value, dict)
                and ("slots" in value or value.get("schema") == B1_SLOT_SCHEMA)
                and (start, end) not in seen):
            seen.add((start, end))
            found.append((start, end, value))
    return found


def parse_slot_answer(answer: Any) -> dict:
    """Parse one explicit B1 slot JSON object from a raw subanswer string.

    Never repairs, synthesises, or merges slots.  A malformed/missing/ambiguous
    JSON object yields an error and no slots; a partial but well-formed slots
    list is preserved for the host validator to report unfilled/errors.
    """
    result: dict[str, Any] = {
        "ok": False,
        "slots": [],
        "errors": [],
        "prompt_version": B1_SLOT_PROMPT_VERSION,
        "validator_schema": B1_SLOT_SCHEMA,
    }
    if not isinstance(answer, str):
        result["errors"].append("answer_not_string")
        return result
    objects = _slot_objects(answer)
    if not objects:
        result["errors"].append("no_slot_json")
        return result
    if len(objects) > 1:
        result["errors"].append("multiple_slot_objects")
        return result
    obj = objects[0][2]
    if "schema" in obj and obj.get("schema") != B1_SLOT_SCHEMA:
        result["errors"].append("schema_mismatch")
        return result
    if "slots" not in obj:
        result["errors"].append("missing_slots")
        return result
    slots = obj.get("slots")
    if not isinstance(slots, list):
        result["errors"].append("slots_not_list")
        return result
    result["ok"] = True
    result["slots"] = copy.deepcopy(slots)
    return result


def adapt_subanswer(subanswer: dict) -> dict:
    """Return a copy with slots parsed solely from this raw answer.

    Any pre-existing ``slots`` key is overwritten, so a reused subanswer can
    never leak stale slots from a previous answer/run.  Raw answer/verdict/
    stop_reason/calls/etc. are preserved; parse metadata is added separately.
    """
    if not isinstance(subanswer, dict):
        raise TypeError("subanswer must be a dict")
    parsed = parse_slot_answer(subanswer.get("answer"))
    out = dict(subanswer)
    out["slots"] = list(parsed["slots"]) if parsed["ok"] else []
    out["slot_parse"] = {
        "ok": bool(parsed["ok"]),
        "errors": list(parsed["errors"]),
        "prompt_version": B1_SLOT_PROMPT_VERSION,
        "validator_schema": B1_SLOT_SCHEMA,
        "slots_seen": len(out["slots"]),
    }
    return out


def adapt_subanswers(subanswers: list) -> list:
    if not isinstance(subanswers, list):
        raise TypeError("subanswers must be a list")
    return [adapt_subanswer(item) if isinstance(item, dict) else item for item in subanswers]


def synthesize_from_answers(plan: dict, subanswers: list, sources: Any, *,
                            slot_schema: str = B1_SLOT_SCHEMA) -> dict:
    """Host adapter: parse raw answers into slots, then run slot validator.

    This is the opt-in bridge from raw model answers to
    synthesize(..., slot_schema="b1-slots-v1", sources=...).  It does not
    modify the default synthesize path and never invents slots.
    """
    from .task_scope import synthesize

    adapted = adapt_subanswers(subanswers)
    result = synthesize(plan, adapted, slot_schema=slot_schema, sources=sources)
    result["slot_parse"] = [
        (item.get("slot_parse") if isinstance(item, dict) else None) for item in adapted
    ]
    return result
