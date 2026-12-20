"""T-557 CODE-QUALITY — pure result.json verifier (stdlib only, no runtime wiring).

Checks a task result dict (the shape of ``lab/tasks/T-*-result.json``) for the recurring
archive/result problems: missing integer rc for test/command/ci evidence, non-integer
rc, missing/empty evidence refs or sha256, empty reason/limitations, verdict outside
{PASS, PARTIAL} (an explicit ``FAIL`` is also accepted as an honest outcome; UNKNOWN is
not a result verdict here), ``agent_note`` that claims "no interface impact" while using
agent-surface/changed words, ``agent_impact=yes`` without a nonempty ``agent_evidence``
list of path strings, or a visual-impact flag without visual evidence text.

This module never reads or writes files and is NOT wired into ``task_protocol`` /
``subagent_executor``: callers import ``verify_result`` themselves.  ``task`` is an
optional dict describing the task declaration (e.g. the board entry): its
``ui_impact`` / ``agent_impact`` / ``visual_impact`` fields are used when present; the
result's own ``agent_impact`` and ``ui_impact``/``ui_note`` are used otherwise.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

VERDICTS = ("PASS", "PARTIAL", "FAIL")
EVIDENCE_KINDS_RC_REQUIRED = ("test", "command", "ci")
KNOWN_EVIDENCE_KINDS = ("command", "test", "ci", "file", "report", "prereg", "question", "log")
# words that describe a CHANGE to the agent surface; a "no impact" note must not contain them
SUSPECT_WORDS = ("agent-surface", "agent surface", "api changed", "schema", "cli", "exit code",
                 "exit-code", "context pack", "protocol", "contracts", "contract", "changed api")
# English plain "no change" phrases (fallback when Russian is not present)
EN_NO_CHANGE = ("no change", "no changes", "no behaviour change", "no behavior change", "no impact",
                "no runtime change", "no runtime changes", "unchanged")
# Russian "no impact" phrases (stems, case-insensitive)
RU_NO_IMPACT = ("без изменений", "без изменени", "не меняет", "не изменяет", "не влияет", "не затрагивает",
                "поведение не меняется", "контракт не меняется")
# visual evidence keys/words
VISUAL_KEYS = ("visual_evidence", "visual_evidence_text", "screenshot", "screenshots", "visual")


@dataclass(frozen=True)
class Problem:
    code: str
    field: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "field": self.field, "message": self.message}

    def __str__(self) -> str:
        return f"{self.code} [{self.field}]: {self.message}"


@dataclass
class VerifyReport:
    ok: bool
    problems: list[Problem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "problems": [p.to_dict() for p in self.problems]}


def _nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_int(v: Any) -> bool:
    return type(v) is int  # bool is not an accepted rc


def _contains_any(text: str, phrases: Iterable[str]) -> bool:
    t = text.lower()
    return any(p.lower() in t for p in phrases)


def _has_plain_no_impact_phrase(note: str) -> bool:
    low = note.lower()
    if _contains_any(low, RU_NO_IMPACT):
        return True
    # English phrases need word-ish boundaries to avoid "unchanged" matching inside nonsense
    return any(re.search(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", low) for p in EN_NO_CHANGE)


def _suspect_words_in(note: str) -> list[str]:
    low = " " + note.lower() + " "
    found = []
    for w in SUSPECT_WORDS:
        if w == "cli":
            # "cli" only as a standalone word; "client" does not count
            if re.search(r"(?<![a-z])cli(?![a-z])", low):
                found.append(w)
        elif w in low:
            found.append(w)
    return found


def _validate_evidence(evidence: Any, problems: list[Problem]) -> None:
    if not isinstance(evidence, list) or not evidence:
        problems.append(Problem("EVIDENCE_MISSING", "evidence", "evidence must be a non-empty list of dicts"))
        return
    for i, e in enumerate(evidence):
        pth = f"evidence[{i}]"
        if not isinstance(e, dict):
            problems.append(Problem("EVIDENCE_NOT_OBJECT", pth, "evidence item must be a dict"))
            continue
        ref = e.get("ref")
        if not _nonempty_str(ref):
            problems.append(Problem("EVIDENCE_REF_EMPTY", pth + ".ref", "ref must be a non-empty string"))
        if not _nonempty_str(e.get("kind")):
            problems.append(Problem("EVIDENCE_KIND_EMPTY", pth + ".kind", "kind must be a non-empty string"))
        kind = str(e.get("kind", "")).lower()
        if kind in EVIDENCE_KINDS_RC_REQUIRED:
            rc = e.get("rc")
            if "rc" not in e or rc is None:
                problems.append(Problem("EVIDENCE_RC_MISSING", pth + ".rc", f"kind {kind!r} requires an integer rc"))
            elif not _is_int(rc):
                problems.append(Problem("EVIDENCE_RC_NOT_INT", pth + ".rc", f"rc must be an int, got {type(rc).__name__}: {rc!r}"))
            elif rc < 0:
                problems.append(Problem("EVIDENCE_RC_NEGATIVE", pth + ".rc", f"rc {rc} is negative; pass rc only for non-negative exit codes"))
        sha = e.get("sha256")
        if sha is not None:
            if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
                problems.append(Problem("EVIDENCE_SHA_BAD", pth + ".sha256", "sha256 must be 64 hex characters when present"))
        elif kind in ("test", "command", "ci", "file", "report"):
            # weak-sha warning is an error only when the entry is supposed to be content-addressed evidence
            problems.append(Problem("EVIDENCE_SHA_MISSING", pth + ".sha256", f"kind {kind!r} should carry a sha256 of the referenced artifact"))


def verify_result(result: Any, task: dict[str, Any] | None = None) -> VerifyReport:
    """Validate a result dict; returns VerifyReport(ok, problems[]).  Deterministic, no I/O.

    ``task`` (optional): the task declaration dict; recognised keys: ``ui_impact``
    ("no"|"yes"|"unknown"), ``agent_impact`` ("no"|"yes"|"unknown"), ``visual_impact``
    (bool or truthy) / ``ui_visual``.  When absent, the result's own fields are used.
    """
    problems: list[Problem] = []
    if not isinstance(result, dict):
        return VerifyReport(False, [Problem("RESULT_NOT_OBJECT", "result", "result must be a JSON object")])
    task = task if isinstance(task, dict) else {}

    # verdict / reason / limitations
    verdict = result.get("verdict")
    if verdict not in VERDICTS:
        problems.append(Problem("VERDICT_INVALID", "verdict", f"verdict must be one of {', '.join(VERDICTS)}, got {verdict!r}"))
    if not _nonempty_str(result.get("reason")):
        problems.append(Problem("REASON_EMPTY", "reason", "reason must be a non-empty string"))
    if not _nonempty_str(result.get("limitations")):
        problems.append(Problem("LIMITATIONS_EMPTY", "limitations", "limitations must be a non-empty string"))

    # evidence
    _validate_evidence(result.get("evidence"), problems)

    # agent impact
    agent_impact = result.get("agent_impact", task.get("agent_impact"))
    note = result.get("agent_note")
    if agent_impact == "yes":
        ae = result.get("agent_evidence")
        if not isinstance(ae, list) or not ae:
            problems.append(Problem("AGENT_EVIDENCE_MISSING", "agent_evidence", "agent_impact=yes requires a non-empty agent_evidence list"))
        else:
            for i, item in enumerate(ae):
                if not _nonempty_str(item):
                    problems.append(Problem("AGENT_EVIDENCE_BAD_ITEM", f"agent_evidence[{i}]", "agent_evidence items must be non-empty path strings"))
            if not _nonempty_str(note):
                problems.append(Problem("AGENT_NOTE_MISSING", "agent_note", "agent_impact=yes requires agent_note describing what agents should know"))
    elif agent_impact == "no":
        if not _nonempty_str(note):
            problems.append(Problem("AGENT_NOTE_MISSING", "agent_note", "agent_impact=no requires agent_note stating no impact in plain language"))
        else:
            if not _has_plain_no_impact_phrase(note):
                problems.append(Problem("AGENT_NOTE_NO_PLAIN_PHRASE", "agent_note",
                                        "agent_impact=no note must contain a plain Russian 'без изменений/не меняет…' or English 'no change/no impact…' phrase"))
            suspects = _suspect_words_in(note)
            if suspects:
                problems.append(Problem("AGENT_NOTE_SUSPECT_WORDS", "agent_note",
                                        "agent_impact=no note must not mention agent-surface changes: " + ", ".join(sorted(set(suspects)))))
    elif agent_impact is not None and agent_impact not in ("yes", "no", "unknown"):
        problems.append(Problem("AGENT_IMPACT_INVALID", "agent_impact", f"agent_impact must be yes|no|unknown, got {agent_impact!r}"))
    # if agent_impact unknown/absent nothing is required for the note, but suspect words with "no impact" are still flagged
    elif _nonempty_str(note) and _contains_any(note, ("no change", "no impact", "без изменений", "не меняет")):
        suspects = _suspect_words_in(note)
        if suspects:
            problems.append(Problem("AGENT_NOTE_SUSPECT_WORDS", "agent_note", "note claims no impact but mentions: " + ", ".join(sorted(set(suspects)))))

    # visual impact flag -> nonempty visual evidence text
    visual_flag = bool(task.get("visual_impact") or task.get("ui_visual") or result.get("visual_impact") or result.get("ui_visual"))
    if visual_flag:
        visual_text = None
        for k in VISUAL_KEYS:
            v = result.get(k)
            if _nonempty_str(v):
                visual_text = v
                break
        if visual_text is None:
            problems.append(Problem("VISUAL_EVIDENCE_MISSING", "visual_evidence", "visual impact is flagged but no non-empty visual evidence string is present"))

    return VerifyReport(ok=not problems, problems=problems)


def error_codes(result: Any, task: dict[str, Any] | None = None) -> list[str]:
    """Convenience: list of typed problem codes (empty when valid)."""
    return [p.code for p in verify_result(result, task).problems]


if __name__ == "__main__":  # pragma: no cover - manual helper
    import json
    import sys
    if len(sys.argv) >= 2:
        data = json.loads(open(sys.argv[1], encoding="utf-8").read())
        rep = verify_result(data)
        print(json.dumps(rep.to_dict(), ensure_ascii=False, indent=1))
        raise SystemExit(0 if rep.ok else 1)
    print("usage: python -m core.task_result_verifier result.json")
    raise SystemExit(2)
