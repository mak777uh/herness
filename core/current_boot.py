"""T-398 (H-022..H-025) current boot packet generator — derived view, not a second truth.

Generates one short CURRENT/BOOT text from board.json (source_revision + generated_at):
head (counts), queue (open/claimed), blockers (blocked top), canonical specs pointers, and a
CLAIMS index by ID/domain/status/verdict/updated (short statements, range retrieval hint).
History documents untouched; board remains the single source of truth.
"""
from __future__ import annotations
import argparse, json, sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BOOT_SCHEMA = "herness.current-boot.r0"

def _s(v: Any) -> str:
    return "" if v is None else str(v)

def build_current(board: dict, *, max_blocked: int = 12, max_claims: int = 40, generated_at: str | None = None) -> str:
    tasks = board.get("tasks") or []
    generated_at = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source_revision = _s(board.get("updated_at")) or f"{len(tasks)} tasks"
    counts: dict[str, int] = {}
    for t in tasks:
        st = _s(t.get("status")) or "unknown"
        counts[st] = counts.get(st, 0) + 1
    open_tasks = [t for t in tasks if t.get("status") == "open"]
    claimed = [t for t in tasks if t.get("status") == "claimed"]
    blocked = [t for t in tasks if t.get("status") == "blocked"]
    lines: list[str] = []
    lines.append("# CURRENT / BOOT (generated — derived view, board.json is the single source of truth)")
    lines.append(f"schema: {BOOT_SCHEMA}")
    lines.append(f"source_revision: {source_revision}")
    lines.append(f"generated_at: {generated_at}")
    lines.append("## head")
    lines.append("counts: " + ", ".join(f"{k}={counts[k]}" for k in sorted(counts)))
    lines.append(f"open={len(open_tasks)} claimed={len(claimed)} blocked={len(blocked)} total={len(tasks)}")
    lines.append("## queue (open / claimed)")
    for t in (open_tasks + claimed)[:max_claims]:
        lines.append(f"- {t.get('id')} [{t.get('status')}] {_s(t.get('title'))[:110]} (owner={_s(t.get('owner')) or '-'}, impact={t.get('impact','-')})")
    if not (open_tasks + claimed):
        lines.append("- (queue empty)")
    lines.append("## blockers (blocked tasks, first pages)")
    if blocked:
        for t in blocked[:max_blocked]:
            reason = _s(t.get("block_reason") or t.get("reason") or t.get("goal"))[:120]
            lines.append(f"- {t.get('id')}: {reason}")
        if len(blocked) > max_blocked:
            lines.append(f"- … ещё {len(blocked) - max_blocked} blocked; full list — lab/tasks/WORKLIST.md / AGENT_STATE.md / board.json")
    else:
        lines.append("- (none)")
    lines.append("## canonical specs (normative pointers)")
    for p in ("docs/AGENT-ENV-SYSTEM-AUDIT-TRIAGE-20261219.md", "docs/AGENT-ENV-WIDE-AUDIT-TRIAGE-20261219.md", "docs/UI-IMPACT-POLICY.md", "lab/tasks/WORKLIST.md", "lab/tasks/AGENT_STATE.md"):
        lines.append(f"- {p}")
    lines.append("## claims index (by ID / domain / status / verdict / updated; short statements)")
    lines.append("| id | domain | status | verdict | updated | statement |")
    lines.append("|---|---|---|---|---|---|")
    done = [t for t in tasks if t.get("status") in ("done", "accepted", "verified")]
    for t in done[:max_claims]:
        stmt = _s(t.get("title")).replace("|", "\\|")[:90]
        lines.append(f"| {t.get('id')} | {_s(t.get('family',[None])[0] if isinstance(t.get('family'),list) and t.get('family') else t.get('family','-'))} | {_s(t.get('status'))} | {_s(t.get('verdict')) or '-'} | {_s(t.get('finished_at'))[:10] or '-'} | {stmt} |")
    if len(done) > max_claims:
        lines.append(f"| … | | | | | ещё {len(done)-max_claims}; range retrieval: CLAIMS.md by ID or board.json; generated index is not evidence |")
    lines.append("## not_claimed / honesty")
    lines.append(f"- not_claimed count: {sum(1 for t in tasks if t.get('status') == 'blocked')} blocked tasks require explicit next step; do not claim them")
    lines.append("- Этот файл производный: не хранить вручную, не считать evidence; evidence — board.json + reports. History docs (WHERE-I-STOPPED/STATUS/CLAIMS) не удалены и не переписаны.")
    lines.append("## document taxonomy (normative/decision/status/evidence/proposal)")
    lines.append("- normative: docs/*-POLICY.md, AGENTS.md rules; decision: docs/ADR-*.md; status: CURRENT/BOOT, WORKLIST.md, AGENT_STATE.md (generated); evidence: lab/reports/*, lab/tasks/*-result.json; proposal: docs/*-TRIAGE-*.md")
    return "\n".join(lines) + "\n"

def write_current(board_path: str | Path, out_path: str | Path, **kw) -> str:
    board = json.loads(Path(board_path).read_text(encoding="utf-8"))
    text = build_current(board, **kw)
    Path(out_path).write_text(text, encoding="utf-8", newline="\n")
    return text

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-398 generated CURRENT/BOOT packet")
    ap.add_argument("--board", default="lab/tasks/board.json")
    ap.add_argument("--out", default="lab/tasks/CURRENT.md")
    a = ap.parse_args(argv)
    write_current(a.board, a.out)
    print(f"written {a.out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
