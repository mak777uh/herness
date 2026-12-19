"""T-415 coordination state fail-closed/CAS/idempotent events/lost-wakeup/md tests."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import coordination  # noqa: E402
from core.coordination import (  # noqa: E402
    CoordinationConflict, CoordinationError, CoordinationLocked, sync,
)

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def write(path: Path, text="hello"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_dirs(td):
    root = Path(td) / "root"; lab = Path(td) / "lab"
    inbox = root / "coordination" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    return root, lab, inbox


def expect_conflict(fn, code="CONFLICT"):
    try:
        fn()
    except CoordinationError as error:
        return error.code == code, error
    return False, None


with tempfile.TemporaryDirectory(prefix="t415-") as td:
    root, lab, inbox = make_dirs(td)
    write(inbox / "2026-12-17-hello.md", "---\nsubject: hello\n---\n# hi\n")
    r1 = sync(root=root, lab=lab)
    state_path = lab / "coordination" / "state.json"
    events_path = lab / "coordination" / "events.jsonl"
    report_path = lab / "ops" / "COORDINATION.md"
    state1 = json.loads(state_path.read_text(encoding="utf-8"))
    events1 = [json.loads(x) for x in events_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    check("normal sync: new + revision + deterministic event_id",
          len(r1["new"]) == 1 and state1["revision"] == 1
          and len(events1) == 1 and events1[0]["event_id"].startswith("ce-")
          and r1["event_ids"] == [events1[0]["event_id"]])
    r2 = sync(root=root, lab=lab)
    events2 = [json.loads(x) for x in events_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    check("second sync idempotent: no new/changed, no duplicate event",
          not r2["new"] and not r2["changed"] and len(events2) == 1
          and json.loads(state_path.read_text(encoding="utf-8"))["revision"] == 2)

    # 1. Corrupt state -> CONFLICT + quarantine, never empty re-seen.
    corrupt_lab = Path(td) / "corrupt_lab"
    corrupt_state = corrupt_lab / "coordination" / "state.json"
    corrupt_state.parent.mkdir(parents=True, exist_ok=True)
    corrupt_state.write_text("{broken json", encoding="utf-8")
    corrupt_before = corrupt_state.read_bytes()
    ok, err = expect_conflict(lambda: sync(root=root, lab=corrupt_lab))
    quarantines = list((corrupt_lab / "coordination").glob("state.json.quarantine.*"))
    check("corrupt state -> CONFLICT + quarantine copy, original not empty/overwritten",
          ok and err is not None and err.code == "CONFLICT" and len(quarantines) == 1
          and quarantines[0].read_bytes() == corrupt_before
          and corrupt_state.read_bytes() == corrupt_before)
    ok2, err2 = expect_conflict(lambda: sync(root=root, lab=corrupt_lab))
    check("corrupt state remains CONFLICT on retry (no empty re-seen)",
          ok2 and err2 is not None and not (corrupt_lab / "coordination" / "events.jsonl").exists())
    bad_schema = Path(td) / "badschema"
    write(bad_schema / "coordination" / "state.json", json.dumps({"schema": "nope", "seen": {}}))
    ok3, _ = expect_conflict(lambda: sync(root=root, lab=bad_schema))
    check("invalid schema -> CONFLICT", ok3)

    # 2. Lock excludes concurrent writer, releases only own token.
    lock_root, lock_lab, lock_inbox = make_dirs(Path(td) / "lockcase")
    write(lock_inbox / "2026-12-17-lock.md", "subject: lock")
    lock_path = lock_lab / "coordination" / "state.json.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text("other-owner", encoding="utf-8")
    ok_lock, err_lock = expect_conflict(lambda: sync(root=lock_root, lab=lock_lab), "LOCKED")
    check("held lock -> LOCKED, no state/report write, foreign lock preserved",
          ok_lock and isinstance(err_lock, CoordinationLocked)
          and not (lock_lab / "coordination" / "state.json").exists()
          and not (lock_lab / "ops" / "COORDINATION.md").exists()
          and lock_path.read_text(encoding="utf-8") == "other-owner")
    lock_path.unlink()
    lock_result = sync(root=lock_root, lab=lock_lab)
    check("lock released after sync; retry succeeds", len(lock_result["new"]) == 1
          and not lock_path.exists())

    # 3. Lost wakeup: failure before events/report leaves seen untouched; retry finds message.
    fault_root, fault_lab, fault_inbox = make_dirs(Path(td) / "fault_events")
    write(fault_inbox / "2026-12-17-wake.md", "subject: wake")
    original_append = coordination._append_events

    def fail_events(path, records):
        raise OSError("injected events failure")

    coordination._append_events = fail_events
    try:
        try:
            sync(root=fault_root, lab=fault_lab)
            failed_events_ok = False
        except OSError:
            failed_events_ok = True
    finally:
        coordination._append_events = original_append
    check("events failure: no state/seen/report commit (no lost wakeup)",
          failed_events_ok and not (fault_lab / "coordination" / "state.json").exists()
          and not (fault_lab / "ops" / "COORDINATION.md").exists())
    retry = sync(root=fault_root, lab=fault_lab)
    event_rows = [json.loads(x) for x in
                  (fault_lab / "coordination" / "events.jsonl").read_text(encoding="utf-8").splitlines()
                  if x.strip()]
    check("retry after events failure still reports new + one event", len(retry["new"]) == 1
          and len(event_rows) == 1 and event_rows[0]["event_id"].startswith("ce-"))
    retry2 = sync(root=fault_root, lab=fault_lab)
    rows2 = [json.loads(x) for x in
             (fault_lab / "coordination" / "events.jsonl").read_text(encoding="utf-8").splitlines()
             if x.strip()]
    check("after recovery, seen committed; retry no duplicate event/no new",
          not retry2["new"] and len(rows2) == 1)

    # 4. Report failure after events: state not advanced; retry reuses event id.
    report_root, report_lab, report_inbox = make_dirs(Path(td) / "fault_report")
    write(report_inbox / "2026-12-17-report.md", "subject: report")
    original_atomic = coordination._atomic_write

    def fail_report(path, text, *, expected=...):
        if Path(path).name == "COORDINATION.md":
            raise OSError("injected report failure")
        return original_atomic(path, text, expected=expected)

    coordination._atomic_write = fail_report
    try:
        try:
            sync(root=report_root, lab=report_lab)
            report_failed_ok = False
        except OSError:
            report_failed_ok = True
    finally:
        coordination._atomic_write = original_atomic
    check("report failure: state not updated, event already durable",
          report_failed_ok and not (report_lab / "coordination" / "state.json").exists()
          and (report_lab / "coordination" / "events.jsonl").exists())
    report_retry = sync(root=report_root, lab=report_lab)
    report_rows = [json.loads(x) for x in
                   (report_lab / "coordination" / "events.jsonl").read_text(encoding="utf-8").splitlines()
                   if x.strip()]
    check("retry after report failure re-reports new, same event id no duplicate",
          len(report_retry["new"]) == 1 and len(report_rows) == 1
          and report_rows[0]["event_id"].startswith("ce-")
          and (report_lab / "ops" / "COORDINATION.md").exists())

    # 5. CAS: state changed between load and commit -> CONFLICT, no overwrite.
    cas_root, cas_lab, cas_inbox = make_dirs(Path(td) / "cas")
    write(cas_inbox / "2026-12-17-cas.md", "subject: cas")
    sync(root=cas_root, lab=cas_lab)
    state_file = cas_lab / "coordination" / "state.json"
    write(cas_inbox / "2026-12-17-cas2.md", "subject: cas2")
    original_append2 = coordination._append_events

    def mutate_state(path, records):
        out = original_append2(path, records)
        state_file.write_text(state_file.read_text(encoding="utf-8") + " ", encoding="utf-8")
        return out

    coordination._append_events = mutate_state
    try:
        cas_ok, _ = expect_conflict(lambda: sync(root=cas_root, lab=cas_lab))
    finally:
        coordination._append_events = original_append2
    check("CAS detects external state change during sync (CONFLICT)",
          cas_ok and state_file.read_text(encoding="utf-8").endswith(" "))

    # 6. Markdown subject escaping.
    md_root, md_lab, md_inbox = make_dirs(Path(td) / "md")
    write(md_inbox / "2026-12-17-md.md",
          "subject: ](https://evil.example) **bold** <script> | `x`\n")
    sync(root=md_root, lab=md_lab)
    report = (md_lab / "ops" / "COORDINATION.md").read_text(encoding="utf-8")
    check("untrusted Markdown subject is escaped in report",
          "](https://evil" not in report and "**bold**" not in report
          and "<script>" not in report and "\\]" in report and "\\*" in report)
    check("events filenames/paths remain valid JSON after sync",
          all(isinstance(json.loads(x).get("event_id"), str)
              for x in (md_lab / "coordination" / "events.jsonl").read_text(encoding="utf-8").splitlines()
              if x.strip()))
    # read-only sync never writes state/report (even though now valid state exists).
    ro_root, ro_lab, ro_inbox = make_dirs(Path(td) / "ro")
    write(ro_inbox / "2026-12-17-ro.md", "ro")
    ro = sync(root=ro_root, lab=ro_lab, write=False)
    check("read-only sync returns new without writing state/report",
          len(ro["new"]) == 1 and not (ro_lab / "coordination" / "state.json").exists()
          and not (ro_lab / "ops" / "COORDINATION.md").exists())

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-415 coordination: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
