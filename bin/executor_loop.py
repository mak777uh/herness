#!/usr/bin/env python3
"""T-449 continuous executor loop (owner 19.12.2026).

One pulse -> assignments -> lead sends -> executors finish -> pulse again, automatically.
DSH has no resident subagent daemon: this script loops locally, detects newly closed
executor tasks in the board/assignments and immediately runs subagent_pulse --all --json
to assign the next task to every idle executor, writing an outbox event that the lead
(wake cycle) reads and forwards as send_message. Optionally invokes a pluggable sender
(e.g. --command) or just appends to lab/tasks/executor-autodispatch.jsonl.

Usage:
  python bin/executor_loop.py --once            # single pass (check closures, pulse, outbox)
  python bin/executor_loop.py --watch --interval 20  # keep watching until Ctrl+C
  python bin/executor_loop.py --json            # machine output last pass
"""
from __future__ import annotations
import argparse, datetime, json, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
OUTBOX = ROOT / "lab/tasks/executor-autodispatch.jsonl"
STATE = ROOT / "lab/tasks/executor-loop-state.json"
ASSIGN = ROOT / "lab/tasks/executor-assignments.jsonl"

def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def load_assignments(path=None):
    # Default resolved at call time so tests can redirect ASSIGN to a temp file.
    if path is None: path = ASSIGN
    if not path.exists(): return []
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try: out.append(json.loads(line))
            except ValueError: pass
    return out

def closed_since_last_state():
    prev=set()
    if STATE.exists():
        try: prev=set(json.loads(STATE.read_text(encoding="utf-8")).get("closed", []))
        except ValueError: prev=set()
    items=load_assignments(); closed=[]
    for a in items:
        if a.get("event") == "closed" and a.get("task_id"):
            key=f"{a.get('executor')}:{a.get('task_id')}:{a.get('closed_at','')}"
            if key not in prev: closed.append({"executor":a.get("executor"),"task_id":a.get("task_id"),"verdict":a.get("verdict"),"status":a.get("status"),"closed_at":a.get("closed_at")})
    return closed

def write_state(extra=None):
    keys=[]
    for a in load_assignments():
        if a.get("event") == "closed" and a.get("task_id"):
            keys.append(f"{a.get('executor')}:{a.get('task_id')}:{a.get('closed_at','')}")
    data={"at":now(),"closed":keys,"extra":extra or {}}
    STATE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def liveness_diag(board=None, attempts=None, assignments=None):
    """Read-only liveness summary for outbox diagnostics (claim != execution).

    Returns counts only, or None when local artifacts are unavailable in an
    isolated test environment (never fail the loop on diagnostic errors).
    """
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from bin.executor_liveness_report import build_report
        from pathlib import Path as _Path
        b = _Path(board) if board else ROOT / "lab/tasks/board.json"
        a = _Path(attempts) if attempts else ROOT / "lab/tasks/attempts.jsonl"
        s = _Path(assignments) if assignments else ASSIGN
        if not b.exists():
            return None
        r = build_report(b, a, s)
        return {"counts": r.get("counts"), "dead_ids": [c["task_id"] for c in r.get("claims", []) if c.get("liveness") == "dead"]}
    except Exception:  # diagnostics must never break assignment
        return None

def run_pulse(release_stale: int = 0):
    cmd=[PY,str(ROOT/"bin/subagent_pulse.py"),"--all","--json"]
    if release_stale and release_stale > 0:
        cmd += ["--release-stale", str(int(release_stale))]
    p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60)
    if p.returncode!=0: return None,p.stderr[-500:]
    try: return json.loads(p.stdout),None
    except json.JSONDecodeError: return None,p.stdout[-500:]

def append_outbox(obj):
    with OUTBOX.open("a",encoding="utf-8") as fh: fh.write(json.dumps(obj,ensure_ascii=False)+"\n")

def one_pass(interval_event=None, release_stale: int = 0):
    closed=closed_since_last_state()
    result,err=run_pulse(release_stale)
    if result is None:
        append_outbox({"at":now(),"event":"pulse_error","error":err}); return {"ok":False,"error":err}
    assigned=[r for r in result.get("executors",[]) if r.get("assigned")]
    # T-449b: if nothing assigned but an idle executor reports no_eligible_task, flag
    # starvation loudly in the outbox so lead knows the queue is empty (not silently idle).
    idle_empty=[r.get("executor") for r in result.get("executors",[]) if not r.get("assigned") and r.get("reason")=="no_eligible_task"]
    if not assigned and idle_empty:
        append_outbox({"at":now(),"event":"queue_starved","idle_executors":idle_empty})
    summary={"at":now(),"event":"loop_pass","closed_since_last":closed,"assigned":len(assigned),
             "assignments":[{"executor":r.get("executor"),"task_id":r.get("task_id"),"assignment_id":r.get("assignment_id")} for r in assigned]}
    live = liveness_diag()
    if live is not None:
        summary["liveness"] = live
    append_outbox(summary)
    write_state({"last_pass":summary})
    return {"ok":True,"closed":closed,"assigned":assigned,"all":result}

def main(argv=None):
    ap=argparse.ArgumentParser(description="T-449 continuous executor loop"); ap.add_argument("--once",action="store_true"); ap.add_argument("--watch",action="store_true"); ap.add_argument("--interval",type=float,default=20.0); ap.add_argument("--json",action="store_true")
    ap.add_argument("--release-stale",type=int,default=0,metavar="SECONDS",help="T-515 follow-up: before assigning pass --release-stale SECONDS to pulse (0=off; e.g. 3600 releases claims older than 1h)")
    a=ap.parse_args(argv)
    if a.watch:
        try:
            while True:
                res=one_pass(release_stale=a.release_stale); print(json.dumps(res,ensure_ascii=False) if a.json else f"loop at {res.get('at')} closed={len(res.get('closed',[]))} assigned={len(res.get('assigned',[]))}",flush=True)
                time.sleep(max(2.0,a.interval))
        except KeyboardInterrupt: return 0
    res=one_pass(release_stale=a.release_stale); print(json.dumps(res,ensure_ascii=False) if a.json else f"loop at {res.get('at')} closed={len(res.get('closed',[]))} assigned={len(res.get('assigned',[]))}"); return 0 if res.get("ok") else 2

if __name__=="__main__": raise SystemExit(main())
