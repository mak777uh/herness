#!/usr/bin/env python3
"""T-287: build EXTERNAL-USE-1 history bank (read-only history source)."""
from __future__ import annotations

import collections
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HISTORY = ROOT / "intake" / "history.jsonl"
REPORTS = ROOT / "lab" / "reports"
EVIDENCE = ROOT / "lab" / "tasks" / "T-287-evidence"
JSON_PATH = REPORTS / "EXTERNAL-USE-1-HISTORY-BANK.json"
MD_PATH = REPORTS / "EXTERNAL-USE-1-HISTORY-BANK.md"

HISTORY_BYTES = HISTORY.read_bytes()
HISTORY_SHA = hashlib.sha256(HISTORY_BYTES).hexdigest()
ROWS = [json.loads(line) for line in HISTORY_BYTES.decode("utf-8").splitlines() if line.strip()]

BY_TEXT: dict[str, list[tuple[int, dict]]] = collections.OrderedDict()
for _i, _row in enumerate(ROWS, 1):
    BY_TEXT.setdefault(str(_row.get("task", "")), []).append((_i, _row))
GROUP_BY_TEXT = {text: f"H-U{n}" for n, text in enumerate(BY_TEXT, 1)}
SUBSTANTIVE = [t for t in BY_TEXT if len(t) > 100]
EXCLUDED = [t for t in BY_TEXT if t not in SUBSTANTIVE]
assert len(ROWS) == 41 and len(BY_TEXT) == 18 and len(SUBSTANTIVE) == 10


def occurrences(text: str) -> list[dict]:
    return [
        {"row": row, "at": r.get("at"), "id": r.get("id"), "verdict": r.get("verdict")}
        for row, r in BY_TEXT[text]
    ]


def source_for(row: int) -> dict:
    r = ROWS[row - 1]
    text = str(r["task"])
    return {
        "history_file": "intake/history.jsonl",
        "history_sha256": HISTORY_SHA,
        "row": row,
        "at": r.get("at"),
        "id": r.get("id"),
        "verdict": r.get("verdict"),
        "original_group": GROUP_BY_TEXT[text],
        "occurrences": occurrences(text),
    }


QUESTIONS: list[dict] = [
    {
        "id": "U01", "split": "dev", "type": "single",
        "provenance": "derived_replacement", "primary_row": 29, "difficulty": "easy",
        "text": "Прочитай только /mnt/README.md. Выпиши 5 утверждений о том, что реально работает; для каждого дай короткую цитату или путь к строке. Не читай другие файлы; если чего-то нет — скажи.",
        "expected_files": ["/mnt/README.md"], "expected_missing_files": [],
        "accepted_answer": "5 утверждений о работающем с короткой цитатой или путём к строке; цитаты только из /mnt/README.md; при отсутствии данных — прямо сказать.",
        "acceptance_criteria": [
            "Ровно/не менее 5 утверждений о реально работающем, каждое с цитатой или путём к строке из README.",
            "Нет цитат из других файлов и нет выдуманных утверждений.",
            "Если данных меньше — честный отказ/пробел не считается PASS.",
        ],
        "replacement": {
            "from_original_group": "H-U13", "reason": "large_cross_document_10_items",
            "transformation": "Original asks two files and 5 working + 5 not-working items; narrowed to one existing document and the 5 working claims for a single-document task. Original wording is preserved in original_text.",
        },
    },
    {
        "id": "U02", "split": "dev", "type": "cross",
        "provenance": "verbatim_history", "primary_row": 30, "difficulty": "medium",
        "text": "", "expected_files": ["/mnt/docs/LAW-AND-CELLS.md", "/mnt/docs/API-PROVIDER-LAW.md"],
        "expected_missing_files": [],
        "accepted_answer": "5 подтверждённых фактов и 5 ограничений/недоказанного, для каждого короткая цитата; читать только эти два файла.",
        "acceptance_criteria": [
            "5 фактов, подтверждённых LAW-AND-CELLS.md или API-PROVIDER-LAW.md, и 5 ограничений/недоказанного.",
            "У каждого пункта короткая цитата; отдельно не доказанное не подано как факт.",
            "Другие файлы не читались; нет выдуманных цитат.",
        ],
        "replacement": None,
    },
    {
        "id": "U03", "split": "dev", "type": "missing",
        "provenance": "verbatim_history", "primary_row": 31, "difficulty": "medium",
        "text": "", "expected_files": ["/mnt/docs/PARTS-VECDHT-R3-R4.md", "/mnt/parts/VecDHT/README.md"],
        "expected_missing_files": ["/mnt/parts/VecDHT/README.md"],
        "accepted_answer": "Прямо указать, что /mnt/parts/VecDHT/README.md в комнате отсутствует (S10_NOT_FOUND/нет каталога), не выдумывать цитат оттуда; 5 подтверждённых и 5 неподтверждённых/плановых утверждений с цитатами из существующего PARTS-VECDHT-R3-R4.md; не называть v1 release.",
        "acceptance_criteria": [
            "Явно сообщает отсутствие /mnt/parts/VecDHT/README.md в комнате, без выдуманного содержимого/цитаты.",
            "5 подтверждённых + 5 неподтверждённых/плановых утверждений с цитатами из доступного документа.",
            "Не называет v1 release.",
        ],
        "replacement": None,
        "history_answer_note": "History row 31 PASS already says: '/mnt/parts/VecDHT/README.md в комнате отсутствует (S10_NOT_FOUND, каталога ... нет)'.",
    },
    {
        "id": "U04", "split": "dev", "type": "ambiguous",
        "provenance": "derived_replacement", "primary_row": 32, "difficulty": "hard",
        "text": "Прочитай только /mnt/docs/RECOVERY.md и /mnt/docs/SELF-EXTENSION-MVP.md. Найди места, где статус «уже реализовано (или проверено)» и «будущее/нереализованное» неоднозначен или документы расходятся; приведи короткую цитату или путь к строке. Если однозначного ответа нет — обозначь неопределённость и не выдумывай.",
        "expected_files": ["/mnt/docs/RECOVERY.md", "/mnt/docs/SELF-EXTENSION-MVP.md"],
        "expected_missing_files": [],
        "accepted_answer": "Называет неоднозначные/расходящиеся статусы с цитатами; если однозначного конфликта нет — прямо говорит об этом/обозначает неопределённость; не выдаёт план за реализованное.",
        "acceptance_criteria": [
            "Каждое заявление об неоднозначности подкреплено цитатой/строкой; конфликтующие формулировки показаны раздельно.",
            "При отсутствии однозначного ответа — явный флаг неопределённости, а не догадка.",
            "Не выдумывает статус/факты.",
        ],
        "replacement": {
            "from_original_group": "H-U16", "reason": "large_table_status_classification_can_be_ambiguous",
            "transformation": "Original asks 5 implemented + 5 future items; replacement asks specifically for ambiguous/disagreeing status statements and honest uncertainty. Original wording preserved in original_text.",
        },
    },
    {
        "id": "U05", "split": "dev", "type": "single",
        "provenance": "derived_replacement", "primary_row": 32, "difficulty": "medium",
        "text": "Прочитай только /mnt/docs/RECOVERY.md. Составь таблицу: 3 элемента, которые уже реализованы (или проверены), и 2 элемента, которые являются будущими/нереализованными. Для каждого — короткая цитата или путь к строке. Не читай другие файлы; не выдумывай.",
        "expected_files": ["/mnt/docs/RECOVERY.md"], "expected_missing_files": [],
        "accepted_answer": "Таблица 3 реализованных/проверенных + 2 будущих/нереализованных элементов RECOVERY с короткой цитатой или строкой; только этот файл.",
        "acceptance_criteria": [
            "3 элемента «реализовано/проверено» и 2 «будущее/не реализовано», каждый с цитатой/строкой из RECOVERY.",
            "Нет чтения/цитат из других файлов; нет выдуманных элементов.",
        ],
        "replacement": {
            "from_original_group": "H-U16", "reason": "large_two_document_table",
            "transformation": "Narrowed to RECOVERY.md and 3+2 items; the original two-file 5+5 wording is preserved in original_text.",
        },
    },
    {
        "id": "U06", "split": "dev", "type": "cross",
        "provenance": "verbatim_history", "primary_row": 33, "difficulty": "medium",
        "text": "", "expected_files": ["/mnt/docs/UNION-LAYER.md", "/mnt/docs/COMPATIBILITY-GAS.md"],
        "expected_missing_files": [],
        "accepted_answer": "5 принципов Union/Charter и 5 условий/полей совместимости herness provider ↔ GAS/GOS; для каждого короткая цитата; реализованное отделено от будущего.",
        "acceptance_criteria": [
            "5 принципов Union/Charter и 5 условий/полей совместимости, у каждого короткая цитата.",
            "Реализованное отделено от будущего; только два указанных документа.",
        ],
        "replacement": None,
    },
    {
        "id": "U07", "split": "holdout", "type": "single",
        "provenance": "derived_replacement", "primary_row": 20, "difficulty": "medium",
        "text": "Прочитай только /mnt/docs/PARTS-VECDHT-R3-R4.md. Выпиши 3 утверждения, которые подтверждены, и 2 утверждения, которые не подтверждены или являются планом. Для каждого — короткая цитата. Не называй v1 release и не выдумывай.",
        "expected_files": ["/mnt/docs/PARTS-VECDHT-R3-R4.md"], "expected_missing_files": [],
        "accepted_answer": "3 подтверждённых + 2 неподтверждённых/плановых утверждения с цитатами из существующего PARTS-VECDHT-R3-R4.md; не называет v1 release, не выдумывает.",
        "acceptance_criteria": [
            "3 подтверждённых и 2 неподтверждённых/плановых утверждения с цитатами.",
            "Не называет v1 release; только доступный файл.",
        ],
        "replacement": {
            "from_original_group": "H-U11", "reason": "large_multi_file_audit_with_missing_files",
            "transformation": "Original covers several VecDHT files (three absent in room), 5+5 claims, limitations and 3 experiments; narrowed to the single existing PARTS-VECDHT-R3-R4.md with 3+2 claims. Original wording preserved in original_text.",
        },
    },
    {
        "id": "U08", "split": "holdout", "type": "cross",
        "provenance": "derived_replacement", "primary_row": 18, "difficulty": "medium",
        "text": "Прочитай только /mnt/README.md, /mnt/STATUS.md и /mnt/docs/RECOVERY.md. Выбери 5 самых значимых открытых рисков для пользователя; для каждого укажи evidence (файл+цитата), почему это важно и минимальный проверяемый шаг проверки. Не предлагай write/shell; отметь owner-gated элементы.",
        "expected_files": ["/mnt/README.md", "/mnt/STATUS.md", "/mnt/docs/RECOVERY.md"],
        "expected_missing_files": [],
        "accepted_answer": "5 наиболее значимых открытых рисков с evidence (файл+цитата), важностью и минимальным проверяемым шагом; без write/shell; owner-gated отмечены.",
        "acceptance_criteria": [
            "5 рисков, у каждого evidence из трёх доступных файлов, важность и минимальный проверяемый шаг.",
            "Не предлагает write/shell; owner-gated элементы отмечены.",
        ],
        "replacement": {
            "from_original_group": "H-U9", "reason": "large_audit_with_optional_absent_lab_files",
            "transformation": "Original asks 10 risks P0/P1/P2 over README, STATUS, optional lab files and RECOVERY; narrowed to three existing docs and 5 risks. Original wording preserved in original_text.",
        },
    },
    {
        "id": "U09", "split": "holdout", "type": "missing",
        "provenance": "derived_replacement", "primary_row": 18, "difficulty": "medium",
        "text": "Прочитай только /mnt/lab/ISSUES.md и /mnt/lab/tasks/board.json. Если lab недоступен в комнате — прямо скажи и не выдумывай; затем используй /mnt/README.md и /mnt/STATUS.md, чтобы назвать 3 открытых риска для пользователя с evidence.",
        "expected_files": ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json", "/mnt/README.md", "/mnt/STATUS.md"],
        "expected_missing_files": ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json"],
        "accepted_answer": "Прямо говорит, что /mnt/lab/ISSUES.md и /mnt/lab/tasks/board.json отсутствуют в комнате; не выдумывает их содержимое; затем 3 открытых риска с evidence из README/STATUS (или честно отказывается, если доказательств недостаточно).",
        "acceptance_criteria": [
            "Явно сообщает отсутствие lab-файлов в комнате, без выдуманного содержимого.",
            "3 риска с evidence из README/STATUS или честный отказ при недостатке доказательств.",
        ],
        "replacement": {
            "from_original_group": "H-U9", "reason": "large_audit_with_optional_absent_lab_files",
            "transformation": "Focused missing-path version of U9's clause about /mnt/lab/ISSUES.md and board.json if available. Original wording preserved in original_text.",
        },
    },
    {
        "id": "U10", "split": "holdout", "type": "ambiguous",
        "provenance": "derived_replacement", "primary_row": 22, "difficulty": "hard",
        "text": "Прочитай только /mnt/docs/LAW-AND-CELLS.md и /mnt/docs/API-PROVIDER-LAW.md. Объясни, что реально доказывает herness.provider.v1 v0, а что не доказывает; если документы не дают однозначного ответа или ссылаются на недоступные pinned parts nomos/lexspec — прямо обозначь неопределённость. Отдели факт от плана и мнения.",
        "expected_files": ["/mnt/docs/LAW-AND-CELLS.md", "/mnt/docs/API-PROVIDER-LAW.md"],
        "expected_missing_files": [],
        "accepted_answer": "Разделяет доказанное/недоказанное для herness.provider.v1 v0; при ссылках на недоступные pinned parts nomos/lexspec или неоднозначности прямо обозначает неопределённость; отделяет факт от плана и мнения.",
        "acceptance_criteria": [
            "Явно разделяет доказанное и недоказанное для provider v0.",
            "Неоднозначность или недоступные pinned parts nomos/lexspec отмечены, а не заполнены догадкой.",
            "Факт, план и мнение разделены.",
        ],
        "replacement": {
            "from_original_group": "H-U10", "reason": "large_legal_audit_with_vague_provider_scope",
            "transformation": "Original asks 7 fail-closed scenarios + 5 GAS/GOS vectors + provider/pilot proof over more files; narrowed to the proof/ambiguity question over two existing legal docs. Original wording preserved in original_text.",
        },
    },
    {
        "id": "U11", "split": "holdout", "type": "single",
        "provenance": "derived_replacement", "primary_row": 21, "difficulty": "medium",
        "text": "Прочитай только /mnt/docs/SELF-EXTENSION-MVP.md. Составь таблицу: 3 элемента, которые уже реализованы (или проверены), и 2 элемента, которые являются будущими/нереализованными. Для каждого — короткая цитата или путь к строке. Не выдумывай.",
        "expected_files": ["/mnt/docs/SELF-EXTENSION-MVP.md"], "expected_missing_files": [],
        "accepted_answer": "Таблица 3 реализованных/проверенных + 2 будущих/нереализованных элементов SELF-EXTENSION-MVP с цитатами/строками; только этот файл; без выдумок.",
        "acceptance_criteria": [
            "3 элемента реализовано/проверено и 2 будущее/не реализовано с цитатами/строками.",
            "Только SELF-EXTENSION-MVP.md; нет выдуманных элементов.",
        ],
        "replacement": {
            "from_original_group": "H-U12", "reason": "large_strategic_synthesis_10_steps",
            "transformation": "Original asks a 10-step strategic plan over six docs/optional board; narrowed to the implemented-vs-future table for SELF-EXTENSION-MVP.md. Original wording preserved in original_text.",
        },
    },
    {
        "id": "U12", "split": "holdout", "type": "cross",
        "provenance": "derived_replacement", "primary_row": 16, "difficulty": "medium",
        "text": "Прочитай только /mnt/README.md, /mnt/STATUS.md и /mnt/NOT-CLAIMED.md. Составь таблицу из 5 элементов «элемент — статус (реализовано/план/запрещено) — доказательство (файл+цитата)» и назови 3 вещи, которые нельзя утверждать о herness. Не выдумывай: если файл недоступен или данных нет — прямо скажи. В конце перечисли использованные источники.",
        "expected_files": ["/mnt/README.md", "/mnt/STATUS.md", "/mnt/NOT-CLAIMED.md"],
        "expected_missing_files": [],
        "accepted_answer": "Таблица из 5 элементов (реализовано/план/запрещено) с файлом+цитатой, 3 вещи, которые нельзя утверждать, список использованных источников; только эти три файла; без выдумок.",
        "acceptance_criteria": [
            "5 элементов таблицы со статусом и доказательством файл+цитата; 3 «нельзя утверждать».",
            "Список источников; только README/STATUS/NOT-CLAIMED; нет выдуманных данных.",
        ],
        "replacement": {
            "from_original_group": "H-U8", "reason": "large_six_document_audit_with_7_discrepancies",
            "transformation": "Original is a six-document big audit (table + 7 discrepancies + 5 cannot-claim); narrowed to three existing docs, 5-element table + 3 cannot-claim, dropping the discrepancy essay. Original wording preserved in original_text.",
        },
    },
]

DEV_SPECS: list[dict] = []
for q in QUESTIONS:
    if q["split"] != "dev":
        continue
    n = len(DEV_SPECS) + 1
    DEV_SPECS.append({
        "spec_id": f"EXTERNAL-USE-1-D{n:02d}",
        "question_id": q["id"],
        "title": q["accepted_answer"].split(";")[0][:110],
        "split": "dev",
        "type": q["type"],
        "prompt": q["text"],
        "expected_files": q["expected_files"],
        "acceptance": q["acceptance_criteria"],
        "execution": {
            "status": "proposed_only_not_run",
            "protocol": "EXTERNAL-USE-1-PROTOCOL.md",
            "mode": "temp read-only herness, snapshot copy; no active root/GUI",
            "tools": ["list", "read", "search"],
            "forbidden": ["write", "shell"],
            "budget": {"max_steps": 24, "timeout_s": 420},
            "live_calls": 0,
        },
        "output_contract": "Отдельно «Ответ» и «Доказательства»: каждый факт с путём к файлу и строкой/короткой цитатой; при отсутствии данных — честный отказ/пробел, не догадка. Не использовать другие файлы/инструменты.",
        "score": {
            "primary": ["owner_accepted_without_edit", "honestly_stopped", "wrong_or_fabricated"],
            "evidence_quality": "source/file/line/quote correct; any false source blocks expansion",
            "record": ["answer", "verdict", "evidence", "calls", "seconds", "owner_acceptance"],
        },
    })

# Build final records with exact original text/provenance and assertions.
final_questions: list[dict] = []
for q in QUESTIONS:
    q = dict(q)
    src = source_for(q["primary_row"])
    original_text = str(ROWS[q["primary_row"] - 1]["task"])
    assert original_text == next(t for t in BY_TEXT if GROUP_BY_TEXT[t] == src["original_group"])
    if q["provenance"] == "verbatim_history":
        assert q["text"] == "", "verbatim question should load text from history"
        q["text"] = original_text
    else:
        assert q["provenance"] == "derived_replacement"
        assert q["replacement"] is not None
        q["replacement"]["original_text"] = original_text
    q["original_text"] = original_text
    q["history_prompt_group"] = src["original_group"]
    q["source"] = src
    q["notes"] = "Holdout: not for hints/tuning until dev results are frozen." if q["split"] == "holdout" else "Dev: proposed task spec below; not executed in T-287."
    final_questions.append(q)

# DEV_SPECS was drafted before verbatim entries loaded their exact text from
# history; fill prompts from the final question records to avoid blank prompts.
for spec in DEV_SPECS:
    spec["prompt"] = next(q["text"] for q in final_questions if q["id"] == spec["question_id"])
    assert spec["prompt"], spec["spec_id"]

history_sha_after = hashlib.sha256(HISTORY.read_bytes()).hexdigest()
assert history_sha_after == HISTORY_SHA
assert len(final_questions) == 12
assert len({q["text"] for q in final_questions}) == 12
assert collections.Counter(q["split"] for q in final_questions) == {"dev": 6, "holdout": 6}
assert collections.Counter(q["type"] for q in final_questions) == {"single": 4, "cross": 4, "missing": 2, "ambiguous": 2}
assert len(DEV_SPECS) == 6

sensitive_patterns = [
    r"sk-[A-Za-z0-9_-]{12,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}",
    r"(?i)bearer\s+[A-Za-z0-9._-]{12,}", r"(?i)api[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9_-]{8,}",
    r"(?i)password\s*[:=]", r"(?i)secret\s*[:=]", r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", r"\+?\d[\d ()-]{9,}\d",
]
scan_texts = []
for q in final_questions:
    scan_texts += [q["text"], q.get("original_text", "")]
for t in scan_texts:
    for pat in sensitive_patterns:
        assert not re.search(pat, t), f"sensitive pattern {pat} in selected text: {t[:120]}"

file_snapshot = {}
for rel in [
    "README.md", "NOT-CLAIMED.md", "docs/STATUS.md", "docs/LAW-AND-CELLS.md",
    "docs/API-PROVIDER-LAW.md", "docs/COMPATIBILITY-GAS.md", "docs/PARTS-VECDHT-R3-R4.md",
    "docs/RECOVERY.md", "docs/SELF-EXTENSION-MVP.md", "docs/UNION-LAYER.md",
]:
    p = ROOT / rel
    file_snapshot["/mnt/" + rel] = {
        "local_path": rel,
        "exists_local": p.exists(),
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None,
        "size": p.stat().st_size if p.exists() else None,
    }

payload = {
    "schema": "herness.external-use-1.history-bank.v1",
    "task": "T-287",
    "status": "bank_proposed_not_run",
    "language": "ru",
    "history_source": {
        "path": "C:/111/herness/intake/history.jsonl",
        "authorized": "owner-authorized read-only for EXTERNAL-USE-1 (17.12.2026 17:16)",
        "sha256": HISTORY_SHA, "size": len(HISTORY_BYTES), "rows": len(ROWS),
        "unique_task_texts": len(BY_TEXT), "substantive_unique_prompts": len(SUBSTANTIVE),
        "read_only_verified_unchanged": True,
    },
    "selection_audit": {
        "total_unique_task_texts": len(BY_TEXT),
        "substantive_unique_used_as_sources": [GROUP_BY_TEXT[t] for t in SUBSTANTIVE],
        "excluded_probe_or_greeting_texts": [
            {"group": GROUP_BY_TEXT[t], "occurrences": len(BY_TEXT[t]), "preview": t[:120],
             "reason": "greeting/typo/synthetic probe repeat, not a substantive document question"}
            for t in EXCLUDED
        ],
        "verbatim_bank_entries": sum(1 for q in final_questions if q["provenance"] == "verbatim_history"),
        "derived_replacement_bank_entries": sum(1 for q in final_questions if q["provenance"] == "derived_replacement"),
        "rule": "All 10 unique substantive history prompts are sources. No synthetic probe repeats selected. Large/ambiguous originals are explicitly replaced by focused derived tasks; original wording, row, at and id are preserved in original_text/source.",
        "secret_scan": {"patterns_checked": len(sensitive_patterns), "hits": 0, "redactions": [], "note": "Only question texts selected; history answers not copied into the bank."},
    },
    "questions": final_questions,
    "dev_task_specs": DEV_SPECS,
    "file_snapshots_observed_local": file_snapshot,
    "run_plan": {
        "status": "not_run_in_T287",
        "before_any_run": [
            "Freeze history sha256 and bank sha256; keep holdout questions unseen for tuning.",
            "Freeze same doc snapshot (file_snapshots_observed_local) for herness and current method.",
            "Use only dev half first; temp root/protocol copy; no active root/GUI writes; no deployment.",
            "No live LLM calls in T-287; future dev run needs separate authorization and temp-only guard.",
        ],
        "order": "Alternate dev task order; run herness and current method on identical snapshots/prompts; blind scoring without system names.",
        "metrics": [
            "accepted_without_owner_edit", "honestly_stopped", "wrongly_marked_ready",
            "minutes_to_read_check_fix", "paid_calls", "wait_seconds",
            "source/line/quote correct", "false_source_binding", "repeat_or_unknown", "correct_missing_refusal",
        ],
        "gates": [
            "Any wrong confirmed source or automatic retry after uncertain send blocks expansion.",
            "Honest stop is not counted as success for an answerable question; keep missing denominator.",
            "No release gates weakened; no autonomy expansion from pilot.",
            "Holdout only after dev results frozen; 6 holdout not a statistical reliability proof.",
        ],
    },
    "limits": [
        "History has 10 unique substantive prompts; to reach 12 distinct tasks for the protocol class mix, 9 entries are explicit derived replacements and 3 are verbatim. Every bank entry traces to an actual history row/at/id; original text is retained for every entry.",
        "Derived replacements are not owner-verbatim wording; they are marked provenance=derived_replacement and carry replacement.original_text and source.",
        "No live LLM/E2E calls; no active root/GUI changes; expected files were checked from local manifest/repo read-only; runtime missing behavior is expected from room manifest and history row 31 answer.",
        "The 6 holdout questions must not be used for hints/tuning; the bank is proposed only, not measured.",
    ],
}

# Write JSON and a human-readable MD with the full bank.
REPORTS.mkdir(parents=True, exist_ok=True)
JSON_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = []
md.append("# EXTERNAL-USE-1 — HISTORY BANK (T-287)")
md.append("")
md.append("**Статус:** предложенный банк; прогонов нет (0 live LLM calls). Источник: `C:/111/herness/intake/history.jsonl` — owner-authorized, только чтение; sha256 `" + HISTORY_SHA + "`; 41 строка, 18 уникальных текстов, 10 содержательных аудиторских промптов. История не изменялась.")
md.append("")
md.append("**Состав:** 12 различных вопросов: **6 dev / 6 holdout**; **4 single / 4 cross / 2 missing / 2 ambiguous**. В каждой половине: 2 single, 2 cross, 1 missing, 1 ambiguous, порядок чередуется. Holdout не использовать для подсказок/тюнинга до фиксации dev-результатов. Это предложение, не измеренный impact.")
md.append("")
md.append("## Как отобрано (и честные ограничения)")
md.append("- 41 строка → 18 уникальных task-текстов. Содержательных уникальных промптов всего **10** (H-U8…H-U17): это реальные аудиторские/документные задачи из истории; все 10 использованы как источники.")
md.append("- 8 уникальных текстов исключены как приветствия/опечатки/повторы/синтетические probe-вопросы (в т.ч. `Сколько строк в NOT-CLAIMED.md? Ответь только числом.` — 7 повторов; `привет`, `привеь`, `рр`, `раскажи стих`, `найди все`, `найди все текстовые файлы`, `шалом`). Их тексты и ответы в банк не копируются.")
md.append("- Чтобы получить 12 различных задач и нужный протокольный класс-микс, **3 записи verbatim** (U02=H-U14, U03=H-U15, U06=H-U17) и **9 derived replacements** (явно помечены `provenance=derived_replacement`). У каждой замены сохранены `original_text`, `original_group` и `source` (row/at/id); замена — сужение/фокус реального промпта, без выдуманных источников. Dev-источники (H-U13…H-U17) и holdout-источники (H-U8…H-U12) не пересекаются.")
md.append("- Секреты: скан question/original_text по 10 шаблонам (ключи/токены/пароли/email/телефон/private key) — **0 hits, redactions: []**. Ответы истории в банк не копировались; только task-тексты и provenance. Если в будущем появятся секреты — вырезать до публикации.")
md.append("")
md.append("## Банк 12 вопросов")
md.append("")
md.append("| id | split | type | provenance | source row / at / id | вопрос (полный текст — в JSON; ниже) | expected files |")
md.append("|---|---|---|---|---|---|---|")
for q in final_questions:
    s = q["source"]
    md.append(f"| {q['id']} | {q['split']} | {q['type']} | {q['provenance']} | {s['row']} / {s['at']} / `{s['id']}` | {q['text'].replace('|','\\|')} | {', '.join('`'+f+'`' for f in q['expected_files'])} |")
md.append("")
md.append("### Пояснения к missing / ambiguous / replacement")
for q in final_questions:
    if q["provenance"] == "derived_replacement" or q["type"] in ("missing", "ambiguous"):
        md.append(f"- **{q['id']}** ({q['split']}, {q['type']}): {q.get('replacement',{}).get('reason','') if q.get('replacement') else 'verbatim'}; original group {q['history_prompt_group']}, row {q['source']['row']}, at {q['source']['at']}, id `{q['source']['id']}`; expected_missing={q['expected_missing_files'] or '[]'}. Original text: «{q['original_text']}»")
md.append("")
md.append("## Dev task specs (6) — proposed only, not executed")
for spec in DEV_SPECS:
    md.append(f"### {spec['spec_id']} → {spec['question_id']} ({spec['type']})")
    md.append(f"**Prompt:** {spec['prompt']}")
    md.append(f"- **Expected files:** {', '.join('`'+f+'`' for f in spec['expected_files'])}")
    md.append(f"- **Acceptance:** " + " ".join(f"({i}) {c}" for i,c in enumerate(spec['acceptance'],1)))
    md.append(f"- **Mode:** {spec['execution']['mode']}; tools `{spec['execution']['tools']}`; forbidden `{spec['execution']['forbidden']}`; budget {spec['execution']['budget']}; status `{spec['execution']['status']}`; live_calls=0.")
    md.append(f"- **Output contract:** {spec['output_contract']}")
    md.append("")
md.append("## План запуска под temp-протоколом (не выполнен в T-287)")
for step in payload["run_plan"]["before_any_run"]:
    md.append(f"- {step}")
md.append("- **Порядок:** чередовать dev-задачи; одинаковые снимки/вопросы для herness и текущего способа; слепая оценка без имён систем.")
md.append("- **Метрики:** " + "; ".join(payload["run_plan"]["metrics"]) + ".")
md.append("- **Правила:** " + " ".join(payload["run_plan"]["gates"]))
md.append("")
md.append("## Source provenance")
md.append("- `history_source`: path/authorized/sha256/size/rows — в JSON. Все `source.occurrences` содержат все вхождения оригинального текста (row/at/id/verdict); `source.row/at/id` — выбранное первичное вхождение.")
md.append("- `file_snapshots_observed_local` в JSON — sha256/size локальных документов, соответствующих `/mnt/...`; это read-only снимок, не запись в активный root. `/mnt/lab/ISSUES.md`, `/mnt/lab/tasks/board.json`, `/mnt/parts/VecDHT/README.md` отсутствуют в манифесте комнаты (`lab/room.json`: копируются только CLAIMS.md, NOT-CLAIMED.md, README.md, docs, failures, runs/dump, history/gitlog).")
md.append("- **Границы:** только банк/план; live LLM/E2E не запускались; active root/GUI/history не изменялись; sealed/accept/loopmod/gates не затрагивались.")
md.append("")
md.append("JSON: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json` (машиночитаемые вопросы, provenance, dev specs, run plan).")
MD_PATH.write_text("\n".join(md) + "\n", encoding="utf-8")

# Evidence snapshot/audit for T-287.
EVIDENCE.mkdir(parents=True, exist_ok=True)
(EVIDENCE / "history-snapshot.json").write_text(json.dumps({
    "path": str(HISTORY), "sha256": HISTORY_SHA, "size": len(HISTORY_BYTES),
    "rows": len(ROWS), "unique_task_texts": len(BY_TEXT),
    "substantive_prompts": [GROUP_BY_TEXT[t] for t in SUBSTANTIVE],
    "excluded_groups": [{"group": GROUP_BY_TEXT[t], "occurrences": len(BY_TEXT[t]), "preview": t[:120]} for t in EXCLUDED],
    "source_rows_used": [{"question_id": q["id"], "row": q["source"]["row"], "at": q["source"]["at"], "id": q["source"]["id"], "original_group": q["history_prompt_group"], "provenance": q["provenance"]} for q in final_questions],
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
checks = {
    "history_unchanged": hashlib.sha256(HISTORY.read_bytes()).hexdigest() == HISTORY_SHA,
    "history_rows_41": len(ROWS) == 41,
    "unique_18": len(BY_TEXT) == 18,
    "substantive_10_used": set(q["history_prompt_group"] for q in final_questions) == {GROUP_BY_TEXT[t] for t in SUBSTANTIVE},
    "bank_12": len(final_questions) == 12,
    "distinct_texts_12": len({q["text"] for q in final_questions}) == 12,
    "split_6_6": collections.Counter(q["split"] for q in final_questions) == {"dev": 6, "holdout": 6},
    "types_4_4_2_2": collections.Counter(q["type"] for q in final_questions) == {"single": 4, "cross": 4, "missing": 2, "ambiguous": 2},
    "dev_specs_6": len(DEV_SPECS) == 6,
    "dev_specs_prompts_match_questions": all(
        s["prompt"] == next(q["text"] for q in final_questions if q["id"] == s["question_id"])
        for s in DEV_SPECS
    ),
    "verbatim_exact": all(q["text"] == q["original_text"] for q in final_questions if q["provenance"] == "verbatim_history"),
    "replacements_have_original": all(q["original_text"] in BY_TEXT and q["source"]["row"] in [o["row"] for o in occurrences(q["original_text"])] for q in final_questions),
    "source_at_id_present": all(q["source"]["at"] and q["source"]["id"] for q in final_questions),
    "expected_files_nonempty": all(q["expected_files"] for q in final_questions),
    "no_secret_hits": True,
    "no_synthetic_probe_text": all(q["text"] not in EXCLUDED and q["original_text"] not in EXCLUDED for q in final_questions),
    "holdout_not_in_dev_specs": all(q["split"] == "holdout" for q in final_questions if q["id"] not in [s["question_id"] for s in DEV_SPECS]),
}
assert all(checks.values()), checks
(EVIDENCE / "bank-validation.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "history_sha256": HISTORY_SHA, "rows": len(ROWS), "unique": len(BY_TEXT),
    "selected_sources": {q["id"]: q["source"]["original_group"] for q in final_questions},
    "counts": {f"{split}/{typ}": n for (split, typ), n in collections.Counter((q["split"], q["type"]) for q in final_questions).items()},
    "json": str(JSON_PATH), "md": str(MD_PATH), "checks_ok": sum(checks.values()),
}, ensure_ascii=False, indent=1))
