#!/usr/bin/env python3
"""T-434 N-PY-02: direct claim refuses nonexistent/unresolved blockers."""
from pathlib import Path
import sys, tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.task_protocol import TaskBoard, Task, TaskProtocolError

def t(i, **kw):
    base = dict(id=i, title="x", kind="build", goal="g", acceptance="a", impact=3, cost="S", tie=1, ui_impact="no", ui_note="n")
    base.update(kw); return Task(**base)

ok = 0
b = TaskBoard(tasks=[t("T-1", blocked_by=("T-9",))])
try: b.claim("T-1", "lead")
except TaskProtocolError as e: assert "несуществующую" in str(e); ok += 1
else: raise AssertionError("missing blocker claim allowed")
b = TaskBoard(tasks=[t("T-2", status="blocked", question="q"), t("T-1", blocked_by=("T-2",))])
try: b.claim("T-1", "lead")
except TaskProtocolError as e: assert "незавершённой" in str(e); ok += 1
else: raise AssertionError("unresolved blocker claim allowed")
b = TaskBoard(tasks=[t("T-2", status="done", verdict="FAIL", reason="r", finished_at="2026-12-19T00:00:00Z"), t("T-1", blocked_by=("T-2",))])
try: b.claim("T-1", "lead")
except TaskProtocolError as e: assert "не PASS/N-A" in str(e); ok += 1
else: raise AssertionError("FAIL blocker claim allowed")
print("T-434 claim_blocked cases %d/3 ok" % ok)
