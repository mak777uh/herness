#!/usr/bin/env python3
"""T-364 slice: TaskHistory save interprocess lock + optimistic conflict; no lost update."""
import subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.task_history import TaskHistoryStore

script = r"""
import sys
sys.path.insert(0, sys.argv[1])
from core.task_history import TaskHistoryStore
p, name = sys.argv[2], sys.argv[3]
s = TaskHistoryStore.load(p)
s.append_action("T-1", "lead", name)
try:
    s.save(p)
    print("SAVED", name)
except Exception as e:
    print("CONFLICT", name, type(e).__name__, str(e)[:100])
    sys.exit(3)
"""

def main():
    tmp = Path(tempfile.mkdtemp(prefix="t364-")); hist = tmp / "history.json"; w = tmp / "w.py"; w.write_text(script, encoding="utf-8")
    ps = [subprocess.Popen([sys.executable, "-B", str(w), str(ROOT), str(hist), name], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") for name in ("A","B")]
    outs = [p.communicate(timeout=30) for p in ps]
    saved = TaskHistoryStore.load(hist)
    names = sorted(e.text for e in saved.entries)
    print("two_writers_names=", names, "revision=", saved.revision, "rcs=", [p.returncode for p in ps], "outs=", [o[0].strip() for o in outs])
    # exactly one of concurrent writers wins under optimistic conflict; neither stderr traceback is loss
    if len(names) != 1 or sorted(p.returncode for p in ps) != [0,3]:
        print("TWO_WRITER_FAILED"); return 1
    # retry path: winning state reloaded, second appends and saves -> both present (no lost update)
    s2 = TaskHistoryStore.load(hist); loser = "B" if names == ["A"] else "A"; s2.append_action("T-1", "lead", loser); s2.save(hist)
    final = sorted(e.text for e in TaskHistoryStore.load(hist).entries)
    print("after_retry=", final, "revision=", TaskHistoryStore.load(hist).revision)
    if final != ["A","B"]: print("LOST_UPDATE"); return 1
    # sequential stale snapshot save must refuse conflict
    fresh = TaskHistoryStore.load(hist); stale = TaskHistoryStore.load(hist); fresh.append_action("T-1", "lead", "C"); fresh.save(hist)
    stale.append_action("T-1", "lead", "D")
    try: stale.save(hist); print("STALE_OVERWRITE_ALLOWED"); return 1
    except Exception as e: print("stale_refused=", type(e).__name__)
    return 0

if __name__ == "__main__": raise SystemExit(main())
