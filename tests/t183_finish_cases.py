"""T-183: merged accept-run postprocess keeps stream/user_message/telemetry order."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept_finish  # noqa: E402


def run(protocol, criteria, verdict="PASS", first=123, seconds=1.2, usage=True):
    calls = []
    journal = ROOT / "no-journal-for-mock"
    with mock.patch.object(accept_finish.stream_base, "_events_from_journal", side_effect=lambda j: calls.append(("events", j))), \
         mock.patch.object(accept_finish.stream_base, "_usage_from_journal", side_effect=lambda j: (calls.append(("usage", j)) or ("usage" if usage else None))), \
         mock.patch.object(accept_finish.stream_base, "_append", side_effect=lambda e: calls.append(("append", e))), \
         mock.patch.object(accept_finish.user_message, "write", side_effect=lambda j, v, c: calls.append(("user", j, v, c))), \
         mock.patch.object(accept_finish.telemetry, "main", side_effect=lambda a: (calls.append(("telemetry", a)) or 0)):
        args = SimpleNamespace(root="/tmp/root", journal=str(journal), criteria=str(criteria),
                               verdict=verdict, seconds=seconds, t_ms=-1, first_feedback_ms=first,
                               warm_ask_ms=1500, accept_start_ms=1000, run="run1", cell="herness")
        rc = accept_finish.finish(args)
    return rc, calls


def main() -> int:
    checks = []
    with tempfile.TemporaryDirectory() as td:
        c = Path(td) / "criteria.json"
        c.write_text(json.dumps({"chat": True}), encoding="utf-8")
        rc, calls = run("", c)
        events = [x for x in calls if x[0] == "events"]
        appends = [x[1] for x in calls if x[0] == "append"]
        user = [x for x in calls if x[0] == "user"]
        tel = [x[1] for x in calls if x[0] == "telemetry"]
        checks.append(("return 0", rc == 0))
        checks.append(("events first, telemetry last", calls and calls[0][0] == "events" and calls[-1][0] == "telemetry"))
        checks.append(("one usage projection + done in order", len(appends) == 2 and appends[0]["type"] == "usage" and appends[1]["type"] == "done"))
        checks.append(("done verdict/seconds/first_feedback preserved", appends[1]["verdict"] == "PASS" and appends[1]["seconds"] == 1.2 and appends[1]["first_feedback_ms"] == 123 and appends[1]["t_ms"] == 1200))
        checks.append(("user_message gets verdict and criteria chat=True", len(user) == 1 and user[0][2] == "PASS" and user[0][3] is True))
        checks.append(("telemetry argv keeps root/run/cell/verdict/warm/first", len(tel) == 1 and "--root" in tel[0] and "/tmp/root" in tel[0] and "run1" in tel[0] and "--warm-ask-ms" in tel[0] and "1500" in tel[0] and "123" in tel[0] and "PASS" in tel[0]))
        wall_idx = tel[0].index("--wall-ms") + 1 if tel and "--wall-ms" in tel[0] else -1
        checks.append(("wall_ms computed in helper (non-negative)", wall_idx > 0 and int(tel[0][wall_idx]) >= 0))
        rc2, calls2 = run("", c, verdict="FAIL", first=-1, usage=False)
        app2 = [x[1] for x in calls2 if x[0] == "append"]
        checks.append(("no usage → only done; first_feedback omitted", rc2 == 0 and len(app2) == 1 and app2[0]["type"] == "done" and app2[0]["verdict"] == "FAIL" and "first_feedback_ms" not in app2[0]))
    failed = sum(1 for _, ok in checks if not ok)
    for name, ok in checks:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-183 finish: {len(checks) - failed}/{len(checks)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
