#!/usr/bin/env python3
"""E-012: подсчёт покрытия DESIGN.md по harnesses.json (36) и problems.json (12).

Используется как контроль измерения:
  --drop-harnesses N — «подложенный дефект»: убрать N имён харнессов из текста (для fires);
  --drop-problems N  — убрать N упоминаний P-id (для specific).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HARNESSES = Path(r"C:\111\harness\harnesses.json")
PROBLEMS = Path(r"C:\111\harness\problems.json")
DESIGN = Path(r"C:\111\herness-ui-rs\DESIGN.md")

ALIASES = {
    "AutoGen / AG2": ["autogen"],
    "Codex CLI": ["codex"],
    "Claude Code": ["claude code"],
    "CodeWhale": ["codewhale"],
    "DeepSeek Harness": ["deepseek harness"],
    "Gemini CLI": ["gemini cli"],
    "SWE-agent": ["swe-agent"],
    "OpenHands": ["openhands"],
    "Reasonix": ["reasonix"],
}


def cover(text: str, drop_harnesses: int = 0, drop_problems: int = 0) -> dict:
    harnesses = json.loads(HARNESSES.read_text(encoding="utf-8"))["items"]
    problems = json.loads(PROBLEMS.read_text(encoding="utf-8"))["problems"]
    low = text.lower()
    names = [h["name"] for h in harnesses]
    missing = []
    found = []
    for name in names:
        keys = {name.lower().replace("–", "-")} | set(ALIASES.get(name, []))
        hit = any(k in low for k in keys)
        if hit:
            found.append(name)
        else:
            missing.append(name)
    found = found[:-drop_harnesses] if drop_harnesses else found
    total_h = len(names)
    probs = [p["id"] for p in problems]
    covered_probs = []
    for pid in probs:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(pid) + r"(?![0-9])", text):
            covered_probs.append(pid)
    if drop_problems:
        covered_probs = covered_probs[:-drop_problems]
    return {
        "harnesses_total": total_h,
        "harnesses_named": len(found),
        "harnesses_missing": missing,
        "problems_total": len(probs),
        "problems_covered": len(covered_probs),
        "problems_missing": [p for p in probs if p not in covered_probs],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--design", default=str(DESIGN))
    parser.add_argument("--drop-harnesses", type=int, default=0)
    parser.add_argument("--drop-problems", type=int, default=0)
    args = parser.parse_args()
    text = Path(args.design).read_text(encoding="utf-8")
    result = cover(text, args.drop_harnesses, args.drop_problems)
    print(json.dumps(result, ensure_ascii=False))
    ok = result["harnesses_named"] >= 24 and result["problems_covered"] == result["problems_total"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
