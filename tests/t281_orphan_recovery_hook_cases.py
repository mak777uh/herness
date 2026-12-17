"""T-281: opt-in room_ui startup orphan-recovery hook tests (temp-only, no LLM)."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import room_ui  # noqa: E402

JOURNAL = ROOT / "lab" / "tasks" / "T-172-evidence" / "live-journal-2.bin"
CRITERIA = {
    "task": "тест orphan hook",
    "require_status": "done",
    "allow_direct": True,
    "max_steps": 24,
    "max_allowance": 0.1,
    "must_not_call": ["write"],
    "tools": ["search", "list", "read"],
}
CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def prepare(td: str, *, complete: bool = True, history: bool = True) -> tuple[Path, str]:
    root = Path(td)
    intake = root / "intake"
    runs = root / "runs" / "accept"
    intake.mkdir(parents=True)
    runs.mkdir(parents=True)
    name = "T-20261217T130000-orphan-hook"
    (intake / f"{name}.json").write_text(json.dumps(CRITERIA, ensure_ascii=False), encoding="utf-8")
    if history:
        (intake / "history.jsonl").write_text(json.dumps({
            "id": name, "task": CRITERIA["task"], "display": CRITERIA["task"], "answer": "",
            "verdict": "PENDING", "pending": True, "at": "2026-12-17T13:00:00+00:00",
            "asked_at": "2026-12-17T13:00:00+00:00", "kind": "pending", "seconds": None,
        }, ensure_ascii=False) + "\n", encoding="utf-8")
    stream = runs / "stream.jsonl"
    stream.write_text(json.dumps({"type": "run_start", "id": name, "t_ms": 0}) + "\n"
                      + json.dumps({"type": "phase", "phase": "thinking", "t_ms": 0}) + "\n",
                      encoding="utf-8")
    if complete:
        shutil.copyfile(JOURNAL, runs / "journal.bin")
    else:
        raw = JOURNAL.read_bytes()
        (runs / "journal.bin").write_bytes(raw[: max(32, len(raw) // 3)])
    old = time.time() - 600
    for p in (intake / f"{name}.json", stream, runs / "journal.bin"):
        os.utime(p, (old, old))
    return root, name


def history_rows(root: Path) -> list[dict]:
    path = root / "intake/history.jsonl"
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def fake_server_factory(root: Path, seen: list[dict]):
    class FakeServer:
        def __init__(self, addr, handler):
            rows = history_rows(root)
            seen.append({
                "addr": addr, "handler": handler,
                "history": rows[-1] if rows else None,
                "pending_intakes": [p.name for p in (root / "intake").glob("T-*.json")],
            })
        def serve_forever(self):
            return None
    return FakeServer


def patch_room_globals(root: Path):
    return mock.patch.multiple(room_ui,
                               ROOT=root, INTAKE=root / "intake",
                               DONE=root / "intake" / "done",
                               HISTORY=root / "intake" / "history.jsonl")


def main() -> int:
    # 1. Default OFF: helper no-op even with complete orphan; no mutation.
    with tempfile.TemporaryDirectory(prefix="t281-off-") as td:
        root, name = prepare(td)
        before = (root / "intake" / f"{name}.json").read_bytes()
        env = dict(os.environ); env.pop("HERNESS_ORPHAN_RECOVERY", None)
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("core.orphan_recovery.recover_orphans", side_effect=AssertionError("must not call when disabled")):
            res = room_ui.run_orphan_recovery_hook(root=root)
        check("default OFF: hook returns disabled, does not call recovery/mutate",
              res.get("enabled") is False and res.get("recovered") == 0
              and (root / "intake" / f"{name}.json").read_bytes() == before
              and history_rows(root)[-1].get("pending") is True
              and not (root / "runs/accept/orphan-recovery.jsonl").exists())

    # 2. Env ON: helper recovers complete journal; history final; intake moved; ledger once.
    with tempfile.TemporaryDirectory(prefix="t281-env-") as td:
        root, name = prepare(td)
        env = dict(os.environ); env["HERNESS_ORPHAN_RECOVERY"] = "1"
        with mock.patch.dict(os.environ, env, clear=True):
            res = room_ui.run_orphan_recovery_hook(root=root)
        check("env HERNESS_ORPHAN_RECOVERY=1 hook recovers complete orphan PASS",
              res.get("enabled") is True and res.get("counts", {}).get("recovered") == 1
              and res.get("recovered", [{}])[0].get("verdict") == "PASS"
              and not (root / "intake" / f"{name}.json").exists()
              and (root / "intake/done" / f"{name}.json").exists()
              and history_rows(root)[-1].get("pending") is False)
        check("env ON hook creates exactly one ledger line / no duplicate history",
              len((root / "runs/accept/orphan-recovery.jsonl").read_text(encoding="utf-8").splitlines()) == 1
              and len([r for r in history_rows(root) if r.get("id") == name]) == 1)

    # 3. CLI flag ON with env OFF; helper direct flag only.
    with tempfile.TemporaryDirectory(prefix="t281-flag-") as td:
        root, name = prepare(td)
        env = dict(os.environ); env.pop("HERNESS_ORPHAN_RECOVERY", None)
        with mock.patch.dict(os.environ, env, clear=True):
            res = room_ui.run_orphan_recovery_hook(cli_flag=True, root=root)
        check("--orphan-recovery flag works independently of env (opt-in)",
              res.get("enabled") is True and res.get("counts", {}).get("recovered") == 1
              and history_rows(root)[-1].get("verdict") == "PASS"
              and (root / "intake/done" / f"{name}.json").exists())

    # 4. main() default OFF: no startup regression, no recovery, server created.
    with tempfile.TemporaryDirectory(prefix="t281-main-off-") as td:
        root, name = prepare(td)
        seen: list[dict] = []
        env = dict(os.environ); env.pop("HERNESS_ORPHAN_RECOVERY", None); env["HERNESS_WARM_PRESTART"] = "0"
        with mock.patch.dict(os.environ, env, clear=True), patch_room_globals(root), \
                mock.patch("core.orphan_recovery.recover_orphans", side_effect=AssertionError("must not call when disabled")), \
                mock.patch.object(room_ui, "ThreadingHTTPServer", fake_server_factory(root, seen)), \
                mock.patch("sys.stdout"):
            rc = room_ui.main(["--port", "0"])
        check("main default OFF: returns 0, server starts, orphan untouched, no recovery called",
              rc == 0 and len(seen) == 1 and (root / "intake" / f"{name}.json").exists()
              and history_rows(root)[-1].get("pending") is True
              and not (root / "runs/accept/orphan-recovery.jsonl").exists())

    # 5. main env ON: history upsert happens BEFORE hook; recovery BEFORE server construction.
    with tempfile.TemporaryDirectory(prefix="t281-main-order-") as td:
        root, name = prepare(td, history=False)
        seen: list[dict] = []
        env = dict(os.environ); env["HERNESS_ORPHAN_RECOVERY"] = "1"; env["HERNESS_WARM_PRESTART"] = "0"
        with mock.patch.dict(os.environ, env, clear=True), patch_room_globals(root), \
                mock.patch.object(room_ui, "ThreadingHTTPServer", fake_server_factory(root, seen)), \
                mock.patch("sys.stdout"):
            rc = room_ui.main(["--port", "0"])
        rows = history_rows(root)
        check("main env ON (missing history): pending row upserted then orphan recovered before server sees it",
              rc == 0 and len(seen) == 1 and seen[0]["history"] is not None
              and seen[0]["history"].get("pending") is False
              and seen[0]["history"].get("verdict") == "PASS"
              and seen[0]["pending_intakes"] == []
              and len([r for r in rows if r.get("id") == name]) == 1
              and (root / "intake/done" / f"{name}.json").exists())

    # 6. main --orphan-recovery flag ON with env OFF.
    with tempfile.TemporaryDirectory(prefix="t281-main-flag-") as td:
        root, name = prepare(td)
        seen: list[dict] = []
        env = dict(os.environ); env.pop("HERNESS_ORPHAN_RECOVERY", None); env["HERNESS_WARM_PRESTART"] = "0"
        with mock.patch.dict(os.environ, env, clear=True), patch_room_globals(root), \
                mock.patch.object(room_ui, "ThreadingHTTPServer", fake_server_factory(root, seen)), \
                mock.patch("sys.stdout"):
            rc = room_ui.main(["--port", "0", "--orphan-recovery"])
        check("main --orphan-recovery recovers before serving (flag path)",
              rc == 0 and len(seen) == 1 and seen[0]["pending_intakes"] == []
              and history_rows(root)[-1].get("verdict") == "PASS"
              and history_rows(root)[-1].get("pending") is False)

    # 7. main env ON + live worker: active guard skips, startup still works, no mutation.
    with tempfile.TemporaryDirectory(prefix="t281-live-") as td:
        root, name = prepare(td)
        seen: list[dict] = []
        env = dict(os.environ); env["HERNESS_ORPHAN_RECOVERY"] = "1"; env["HERNESS_WARM_PRESTART"] = "0"
        with mock.patch.dict(os.environ, env, clear=True), patch_room_globals(root), \
                mock.patch("bin.active_guard._active_worker", return_value=["fake accept-run"]), \
                mock.patch.object(room_ui, "ThreadingHTTPServer", fake_server_factory(root, seen)), \
                mock.patch("sys.stdout"):
            rc = room_ui.main(["--port", "0"])
        check("main env ON live worker: active guard skips recovery; server starts; pending intake untouched",
              rc == 0 and len(seen) == 1 and seen[0]["pending_intakes"] == [f"{name}.json"]
              and history_rows(root)[-1].get("pending") is True
              and not (root / "runs/accept/orphan-recovery.jsonl").exists())

    # 8. main env ON incomplete journal: honest UNKNOWN consumed once; startup okay.
    with tempfile.TemporaryDirectory(prefix="t281-incomplete-") as td:
        root, name = prepare(td, complete=False)
        seen: list[dict] = []
        env = dict(os.environ); env["HERNESS_ORPHAN_RECOVERY"] = "1"; env["HERNESS_WARM_PRESTART"] = "0"
        with mock.patch.dict(os.environ, env, clear=True), patch_room_globals(root), \
                mock.patch.object(room_ui, "ThreadingHTTPServer", fake_server_factory(root, seen)), \
                mock.patch("sys.stdout"):
            rc = room_ui.main(["--port", "0"])
        check("main env ON incomplete journal: honest UNKNOWN, intake moved, server starts",
              rc == 0 and len(seen) == 1 and seen[0]["history"].get("verdict") == "UNKNOWN"
              and seen[0]["history"].get("pending") is False
              and seen[0]["pending_intakes"] == []
              and (root / "intake/done" / f"{name}.json").exists())

    # 9. Hook failure never blocks startup.
    with tempfile.TemporaryDirectory(prefix="t281-fail-") as td:
        root, name = prepare(td)
        seen: list[dict] = []
        env = dict(os.environ); env["HERNESS_ORPHAN_RECOVERY"] = "1"; env["HERNESS_WARM_PRESTART"] = "0"
        with mock.patch.dict(os.environ, env, clear=True), patch_room_globals(root), \
                mock.patch("core.orphan_recovery.recover_orphans", side_effect=RuntimeError("simulated hook error")), \
                mock.patch.object(room_ui, "ThreadingHTTPServer", fake_server_factory(root, seen)), \
                mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            rc = room_ui.main(["--port", "0"])
        check("hook exception is swallowed and startup still returns 0/server starts",
              rc == 0 and len(seen) == 1 and (root / "intake" / f"{name}.json").exists())

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-281 orphan recovery hook: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
