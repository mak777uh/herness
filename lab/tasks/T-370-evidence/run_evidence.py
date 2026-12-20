"""T-370 evidence run: unit tests, inbox probe, live read-only check, controls.

Run: python lab/tasks/T-370-evidence/run_evidence.py
Writes only into lab/tasks/T-370-evidence/. Never modifies gtd.json.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVID = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=str(ROOT), env=ENV, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout + proc.stderr


from core.inbox_r2 import check_conservation  # noqa: E402
from core.inbox_r2_metrics import collect_metrics  # noqa: E402
from core import inbox_dispatch as dispatch  # noqa: E402
from core import scheduler_r0 as sched  # noqa: E402
from bin import gate_probe  # noqa: E402

summary: dict = {}

# 1. unit tests
rc, out = run([sys.executable, "tests/test_inbox_r2.py"])
(EVID / "unittest-inbox-r2.log").write_text(out, encoding="utf-8")
summary["unittest_inbox_r2"] = {"rc": rc, "tail": out.strip().splitlines()[-3:]}

# 2. inbox probe (CLI), report goes to research/outputs by design; save copy
rc2, out2 = run([sys.executable, "bin/gate_probe.py", "--profile", "inbox"])
(EVID / "gate-probe-inbox.txt").write_text(out2, encoding="utf-8")
summary["gate_probe_inbox"] = {"rc": rc2, "tail": out2.strip().splitlines()[-4:]}

# 3. negative control: blind gate must make probe red
from core import inbox_r2  # noqa: E402
orig = inbox_r2.check_conservation


class _Blind:
    ok = True
    problems: list = []
    metrics = {"orphan": 0, "undecided_age_max": 0.0, "fallback_share": 0.0,
               "needs_context_share": 0.0, "undecided": [], "needs_context": [],
               "orphan_decisions": 0, "lost_raw": 0, "uncovered_raw": 0,
               "atoms_total": 0, "raw_total": 0, "decisions_total": 0}


inbox_r2.check_conservation = lambda *a, **k: _Blind()  # type: ignore[assignment]
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf):
        rc_blind = gate_probe.run(["lost_raw", "orphan_decision", "eternal_pending"],
                                  profile="inbox")
finally:
    inbox_r2.check_conservation = orig
summary["negative_control_blind_gate"] = {"rc": rc_blind, "red": rc_blind == 1,
                                          "out_tail": buf.getvalue().strip().splitlines()[-5:]}
(EVID / "negative-control.txt").write_text(buf.getvalue(), encoding="utf-8")

# 4. legacy probe without fix: prove it catches bad data
rc3, out3 = run([sys.executable, "bin/gate_probe.py", "--profile", "inbox", "--only", "control_stop_dispatcher"])
summary["probe_only_control"] = {"rc": rc3, "tail": out3.strip().splitlines()[-4:]}

# 5. live gtd read-only check (data only; never modified)
live = Path(os.environ.get("LOCALAPPDATA", "")) / "herness-ui" / "data" / "gtd.json"
if live.exists():
    before = sha(live)
    data = json.loads(live.read_text(encoding="utf-8"))
    rep = check_conservation(data, now="2026-12-19T09:20:00Z")
    met = collect_metrics(data, now="2026-12-19T09:20:00Z")
    after = sha(live)
    summary["live_gtd_readonly"] = {
        "path": str(live), "sha256_before": before, "sha256_after": after,
        "unchanged": before == after, "ok": rep.ok, "layout": rep.metrics.get("layout"),
        "items": len(data.get("items", [])), "decisions": len(data.get("decisions", [])),
        "raw_messages": len(data.get("raw_messages", [])),
        "problems": [p.as_dict() for p in rep.problems],
        "metrics": {k: met[k] for k in ("orphan", "undecided_age_max", "undecided",
                                        "fallback_share", "needs_context_share",
                                        "reply_latency_p95", "revoke_latency_p95",
                                        "replay_agreement", "thresholds")},
    }
else:
    summary["live_gtd_readonly"] = {"absent": str(live)}

# 6. T-357 fixture read-only
fixture = ROOT / "lab/tasks/T-357-evidence/fixture-gtd-r1-t357.json"
if fixture.exists():
    rep = check_conservation(json.loads(fixture.read_text(encoding="utf-8")), now="2026-12-19T04:00:00Z")
    summary["t357_fixture"] = {"ok": rep.ok, "layout": rep.metrics.get("layout"),
                               "items": rep.items, "metrics": {k: rep.metrics[k] for k in
                               ("orphan", "undecided_age_max", "fallback_share", "needs_context_share")}}

# 7. shadow control demonstration (state before -> after stop), nothing executed
state = sched.SchedulerState(phase=sched.SchedulerPhase.BACKGROUND_ALLOWED, background_allowed=True,
                             owner_presence_known=True, host_confirmed_idle=True,
                             quiet_window_elapsed=True, ready_tasks=("T-1",), free_slot=True,
                             inbox_new=2, epoch=7)
before_view = dispatch.inbox_view(state, 100.0)
after_view = dispatch.inbox_view(state, 100.0,
                                 control_messages=[{"text": "стоп", "author": "owner", "source": "chat"}])
summary["shadow_control"] = {"before": before_view, "after_stop": after_view,
                             "state_phase_persisted": state.phase.value,
                             "note": "pure shadow; no dispatcher/lease/UI touched"}

# 8. source hashes
for rel in ("core/inbox_r2.py", "core/inbox_r2_metrics.py", "core/inbox_dispatch.py",
            "bin/inbox_check.py", "bin/gate_probe.py", "tests/test_inbox_r2.py"):
    summary.setdefault("sha256", {})[rel] = sha(ROOT / rel)

(EVID / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in summary.items() if k != "sha256"}, ensure_ascii=False, indent=2))
