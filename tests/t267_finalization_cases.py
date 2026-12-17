"""T-267: finalization separates execution/delivery/telemetry, recovers from journal."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept_finish  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def prepare(td: str) -> tuple[SimpleNamespace, Path, Path]:
    root = Path(td)
    runs = root / "runs" / "accept"
    runs.mkdir(parents=True)
    shutil.copyfile(ROOT / "lab" / "tasks" / "T-190-evidence" / "journal-9.bin", runs / "journal.bin")
    criteria = root / "criteria.json"
    criteria.write_text(json.dumps({"chat": False}), encoding="utf-8")
    stream = runs / "stream.jsonl"
    stream.write_text('{"type":"run_start","id":"T-267"}\n', encoding="utf-8")
    args = SimpleNamespace(
        root=str(root), journal=str(runs / "journal.bin"), criteria=str(criteria),
        verdict="FAIL", seconds=2.5, t_ms=-1, first_feedback_ms=123,
        warm_ask_ms=1500, accept_start_ms=int(time.time() * 1000) - 2500,
        run="T-267", cell="herness",
    )
    return args, stream, runs / "finalization.json"


def read_stream(stream: Path) -> list[dict]:
    out = []
    for line in stream.read_text(encoding="utf-8").splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            out.append(obj)
    return out


def run_in_temp(td: str, args, fn):
    stream_env = {"HERNESS_STREAM_FILE": str(Path(td) / "runs" / "accept" / "stream.jsonl")}
    with mock.patch.dict(os.environ, stream_env, clear=False), \
            mock.patch.object(accept_finish.user_message, "OUT",
                              Path(td) / "runs" / "accept" / "user-message.json"):
        try:
            rc = fn()
            return rc, None
        except BaseException as exc:  # noqa: BLE001 — RED test records old behavior
            return None, f"{type(exc).__name__}: {exc}"


def main() -> int:
    # 1. Telemetry throws AFTER done/message were written: delivery must survive,
    #    telemetry must be an explicit failed outcome, verdict must not change.
    with tempfile.TemporaryDirectory(prefix="t267-tel-") as td:
        args, stream, outcome_path = prepare(td)
        def telemetry_fail(_args):
            raise RuntimeError("simulated telemetry disk full")
        with mock.patch.object(accept_finish.telemetry, "main", side_effect=telemetry_fail):
            rc, err = run_in_temp(td, args, lambda: accept_finish.finish(args))
        outcome = json.loads(outcome_path.read_text(encoding="utf-8")) if outcome_path.exists() else {}
        message = Path(td) / "runs" / "accept" / "user-message.json"
        done = [e for e in read_stream(stream) if e.get("type") == "done"]
        check("telemetry failure after done: finish does not raise", err is None)
        check("telemetry failure after done: delivery exit 0", rc == 0)
        check("telemetry failure after done: explicit delivery ok / telemetry failed",
              outcome.get("delivery", {}).get("ok") is True
              and outcome.get("telemetry", {}).get("ok") is False)
        check("telemetry failure after done: verdict preserved and no UNKNOWN",
              outcome.get("verdict") == "FAIL"
              and outcome.get("execution", {}).get("verdict") == "FAIL"
              and done and done[-1].get("verdict") == "FAIL"
              and message.exists() and json.loads(message.read_text(encoding="utf-8")).get("verdict") == "FAIL")
        check("telemetry failure: outcome is separate from delivery error",
              "telemetry" in outcome and "delivery" in outcome and "execution" in outcome
              and outcome.get("telemetry", {}).get("error"))

    # 2. Delivery fails after journal execution (first user_message write):
    #    recover done/message from the journal without another model call.
    with tempfile.TemporaryDirectory(prefix="t267-recover-") as td:
        args, stream, outcome_path = prepare(td)
        real_write = accept_finish.user_message.write
        calls = {"write": 0}
        def flaky_write(*a, **kw):
            calls["write"] += 1
            if calls["write"] == 1:
                raise OSError("simulated message write failure")
            return real_write(*a, **kw)
        with mock.patch.object(accept_finish.user_message, "write", side_effect=flaky_write), \
                mock.patch.object(accept_finish.telemetry, "main", return_value=0) as tel:
            rc, err = run_in_temp(td, args, lambda: accept_finish.finish(args))
        outcome = json.loads(outcome_path.read_text(encoding="utf-8")) if outcome_path.exists() else {}
        message = Path(td) / "runs" / "accept" / "user-message.json"
        events = read_stream(stream)
        check("delivery failure: recovery succeeds without raising", err is None and rc == 0)
        check("delivery failure: outcome marks recovered delivery",
              outcome.get("delivery", {}).get("ok") is True
              and outcome.get("delivery", {}).get("recovered") is True
              and outcome.get("delivery", {}).get("status") == "recovered")
        check("delivery failure: message restored from journal",
              message.exists()
              and "В комнате нет /mnt/missing.txt" in json.loads(message.read_text(encoding="utf-8")).get("user_message", ""))
        check("delivery failure: terminal done restored from journal without duplicate terminal",
              sum(1 for e in events if e.get("type") == "done") == 1
              and next((e for e in events if e.get("type") == "done"), {}).get("verdict") == "FAIL"
              and any(e.get("type") == "run_start" for e in events))
        check("delivery failure: verdict unchanged", outcome.get("verdict") == "FAIL"
              and outcome.get("execution", {}).get("verdict") == "FAIL")
        check("delivery failure: recovery is journal-only (write retried, no model run)",
              calls["write"] >= 2 and tel.call_count == 1)

    # 3. Delivery fails while appending terminal done (after events/message/usage):
    #    recovery rebuilds a clean stream tail and writes done once.
    with tempfile.TemporaryDirectory(prefix="t267-done-") as td:
        args, stream, outcome_path = prepare(td)
        real_append = accept_finish.stream_base._append
        calls = {"append": 0}
        def flaky_append(event):
            calls["append"] += 1
            if event.get("type") == "done" and calls["append"] < 10:
                # Fail only the first terminal append; recovery invokes append again.
                calls["append"] = 10
                raise OSError("simulated done append failure")
            return real_append(event)
        with mock.patch.object(accept_finish.stream_base, "_append", side_effect=flaky_append), \
                mock.patch.object(accept_finish.telemetry, "main", return_value=0):
            rc, err = run_in_temp(td, args, lambda: accept_finish.finish(args))
        outcome = json.loads(outcome_path.read_text(encoding="utf-8")) if outcome_path.exists() else {}
        events = read_stream(stream)
        check("done delivery failure: recovery succeeds", err is None and rc == 0)
        check("done delivery failure: marked recovered and terminal done restored once",
              outcome.get("delivery", {}).get("recovered") is True
              and sum(1 for e in events if e.get("type") == "done") == 1
              and outcome.get("execution", {}).get("verdict") == "FAIL")

    # 4. Delivery failure after execution that cannot be recovered must not
    #    silently return the accept code or turn the verdict into UNKNOWN.
    with tempfile.TemporaryDirectory(prefix="t267-unrecovered-") as td:
        args, stream, outcome_path = prepare(td)
        def always_fail(*a, **kw):
            raise OSError("simulated persistent delivery failure")
        with mock.patch.object(accept_finish.user_message, "write", side_effect=always_fail), \
                mock.patch.object(accept_finish.telemetry, "main", return_value=0):
            rc, err = run_in_temp(td, args, lambda: accept_finish.finish(args))
        outcome = json.loads(outcome_path.read_text(encoding="utf-8")) if outcome_path.exists() else {}
        check("unrecoverable delivery: no exception escapes finish", err is None)
        check("unrecoverable delivery: nonzero finalization exit, delivery ok=false",
              isinstance(rc, int) and rc != 0
              and outcome.get("delivery", {}).get("ok") is False
              and outcome.get("delivery", {}).get("recovered") is False)
        check("unrecoverable delivery: verdict preserved, not UNKNOWN",
              outcome.get("verdict") == "FAIL"
              and outcome.get("execution", {}).get("verdict") == "FAIL")

    # 5. Direct offline recovery projects only the already executed journal;
    #    it must not launch any subprocess / model request.
    with tempfile.TemporaryDirectory(prefix="t267-direct-") as td:
        args, stream, _ = prepare(td)
        with mock.patch("subprocess.run", side_effect=AssertionError("model/subprocess called during recovery")):
            rc, err = run_in_temp(td, args, lambda: accept_finish.recover_delivery(args))
        events = read_stream(stream)
        message = Path(td) / "runs" / "accept" / "user-message.json"
        check("direct recovery: journal-only, no subprocess/model call", err is None and rc is None)
        check("direct recovery: message + single terminal done restored",
              message.exists() and sum(1 for e in events if e.get("type") == "done") == 1)

    # 6. accept-run must consume the finalization gate, not blindly return
    #    acceptCode after accept_finish; telemetry failure stays non-fatal.
    ps = (ROOT / "core-rs" / "accept-run.ps1").read_text(encoding="utf-8")
    check("accept-run captures finishRc and gates delivery failure",
          "$finishRc = $LASTEXITCODE" in ps and "Get-FinalizationExit" in ps
          and "finalization.json" in ps and "exit $finalizationExit" in ps)
    check("accept-run still calls hook from both finalization paths",
          ps.count("Invoke-SelfSpawnHook $") >= 2 and "FINALIZATION_FAILURE" in ps)

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-267: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
