#!/usr/bin/env python3
"""T-377: UI acceptance levels policy -> gate (stdlib only).
Проверяет, что ui_evidence PASS/PARTIAL явно называет уровни Visual / Interaction / Usability
с evidence; скриншот/unit-тест не считаются заменой live CUA; full live PASS без live CUA запрещён.
"""
from __future__ import annotations
import re, sys

LEVELS = ("visual", "interaction", "usability")
_LIVE_CUA = re.compile(r"\blive[ _-]?cua\b", re.I)
_PASS_SCOPE = re.compile(r"\b(full|полн\w*)\s+(live\s+)?(pass|приёмк\w*|acceptance)\b", re.I)
_COVERED = {
    "visual": re.compile(r"\bvisual\b[^\n]{0,90}\b(passed|covered|verified|screenshot\w*|headless|skipped|not run|unavailable|огранич\w*)\b", re.I),
    "interaction": re.compile(r"\binteraction\b[^\n]{0,90}\b(passed|covered|verified|click\w*|pointer|headless|cua|skipped|not run|unavailable|огранич\w*)\b", re.I),
    "usability": re.compile(r"\busability\b[^\n]{0,90}\b(passed|covered|verified|scenario\w*|headless|skipped|not run|unavailable|огранич\w*)\b", re.I),
}

def classify_ui_evidence(ui_evidence: str, verdict: str) -> dict:
    text = ui_evidence or ""
    low = text.lower()
    present = [lv for lv in LEVELS if _COVERED[lv].search(low)]
    mentioned = [lv for lv in LEVELS if re.search(r"\b" + lv + r"\b", low)]
    live_claimed = bool(_LIVE_CUA.search(low))
    issues = []
    v = (verdict or "").upper()
    if v == "PASS":
        for lv in LEVELS:
            if lv not in present:
                issues.append(f"level {lv} не указан с evidence")
        if not live_claimed:
            issues.append("PASS без live CUA (скриншот/unit-тест не заменяют live CUA)")
    if re.search(r"unit[- ]test", low) and "visual" not in present:
        issues.append("unit-тест не закрывает Visual")
    if v == "PASS" and _PASS_SCOPE.search(low) and not live_claimed:
        issues.append("заявлен full live PASS без live CUA")
    return {
        "levels_mentioned": mentioned,
        "levels_present": present,
        "missing_levels": [lv for lv in LEVELS if lv not in present],
        "live_cua_claimed": live_claimed,
        "live_cua_required_for_pass": True,
        "pass_allowed": v != "PASS" or not issues,
        "issues": issues,
    }

def gate_ok(ui_evidence: str, verdict: str) -> bool:
    return classify_ui_evidence(ui_evidence, verdict)["pass_allowed"]

if __name__ == "__main__":
    import json
    if len(sys.argv) != 3:
        print("usage: ui_acceptance_gate.py <verdict> <ui_evidence file>"); sys.exit(2)
    verdict = sys.argv[1]
    ev = open(sys.argv[2], encoding="utf-8").read()
    res = classify_ui_evidence(ev, verdict)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["pass_allowed"] else 1)
