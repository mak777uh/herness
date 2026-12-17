"""T-273: bounded read-only `rescue check` slice (temp fixtures only; no network).

Run directly: python tests/t273_recovery_check_cases.py
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import rescue as rescue_cli  # noqa: E402
from core.owner_auth import setup_owner_auth  # noqa: E402
from core.rescue import READ_ONLY_COMMANDS, rescue_check  # noqa: E402

CASES = []
PASS = "correct horse battery"


def check(name, cond):
    CASES.append((name, bool(cond)))


def snapshot(base: Path) -> dict[str, str]:
    result = {}
    if not base.exists():
        return result
    for path in sorted(base.rglob("*")):
        if path.is_file():
            rel = path.relative_to(base).as_posix()
            result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def make_tree(base: Path, *, image: bool = True, lkg: bool = True, owner: bool = True,
              state_lkg: bool = True):
    root = base / "root"
    ui = base / "ui"
    (root / "core-rs").mkdir(parents=True)
    (root / "lab").mkdir()
    (root / "lab" / "room.json").write_text('{"ok": true}\n', encoding="utf-8")
    if image:
        (root / "core-rs" / "acc.img").write_bytes(b"current image")
    if lkg:
        (root / "core-rs" / "acc.img.lkg").write_bytes(b"lkg image")
    data = ui / "data"
    data.mkdir(parents=True)
    (data / "state.json").write_text(json.dumps({"schema": "herness.ui.state.v1", "view": "ok"}), encoding="utf-8")
    if state_lkg:
        (data / "state.json.lkg").write_text(json.dumps({"schema": "herness.ui.state.v1", "view": "lkg"}), encoding="utf-8")
    (data / "ui-modules-enabled.json").write_text("[]\n", encoding="utf-8")
    if owner:
        setup_owner_auth(ui, PASS)
    return root, ui


def run_cli(*args):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = rescue_cli.main(list(args))
    return rc, out.getvalue(), err.getvalue()


def main() -> int:
    check("check is explicitly listed as read-only rescue command",
          "check" in READ_ONLY_COMMANDS and "check" not in ("rollback", "restore-lkg"))

    with tempfile.TemporaryDirectory() as td:
        root, ui = make_tree(Path(td) / "ok")
        before = snapshot(Path(td) / "ok")
        data = rescue_check(root, ui_home=ui)
        after = snapshot(Path(td) / "ok")
        check("ok fixture: verdict ok, no blockers/warnings",
              data["schema"] == "herness.rescue-check.v1" and data["verdict"] == "ok"
              and data["blockers"] == [] and data["warnings"] == [])
        check("ok fixture: read-only/model-free/network-free flags",
              data["read_only"] is True and data["model_used"] is False and data["network_used"] is False)
        check("ok fixture: check leaves root/ui bytes untouched",
              before == after and data["checks"] and all(x["ok"] for x in data["checks"]))
        check("ok fixture: never executes repair or adds owner auth/safe-mode files",
              not (ui / "data" / "safe-mode").exists()
              and (ui / "data" / "owner-auth.json").is_file())
        rc, out, err = run_cli("check", "--root", str(root), "--ui-home", str(ui), "--json")
        parsed = json.loads(out)
        check("CLI check --json ok: rc0, JSON verdict ok, root/ui unchanged",
              rc == 0 and parsed["verdict"] == "ok" and err == "" and snapshot(Path(td) / "ok") == before)

    with tempfile.TemporaryDirectory() as td:
        root, ui = make_tree(Path(td) / "degraded")
        (ui / "data" / "safe-mode").write_text(json.dumps({"reason": "test broken extension"}), encoding="utf-8")
        before = snapshot(Path(td) / "degraded")
        data = rescue_check(root, ui_home=ui)
        after = snapshot(Path(td) / "degraded")
        check("degraded fixture: safe-mode is a warning, not auto-cleared",
              data["verdict"] == "degraded" and "safe_mode_off" in data["warnings"]
              and (ui / "data" / "safe-mode").exists() and before == after)
        check("degraded fixture: suggestions only mention owner-gated recovery, no repair executed",
              any("owner-auth" in (s.get("hint", "") + s.get("symptom", "")) for s in data["suggestions"])
              and data["read_only"] is True)
        rc, out, err = run_cli("check", "--root", str(root), "--ui-home", str(ui), "--json")
        parsed = json.loads(out)
        check("CLI check degraded: rc1, JSON degraded, no writes",
              rc == 1 and parsed["verdict"] == "degraded" and err == ""
              and snapshot(Path(td) / "degraded") == before)

    with tempfile.TemporaryDirectory() as td:
        root, ui = make_tree(Path(td) / "blocked", image=False, lkg=False)
        before = snapshot(Path(td) / "blocked")
        data = rescue_check(root, ui_home=ui)
        check("blocked fixture: missing image is blocked, not falsely ok",
              data["verdict"] == "blocked" and "image_exists" in data["blockers"]
              and "image_lkg_exists" in data["warnings"] and snapshot(Path(td) / "blocked") == before)
        rc, out, err = run_cli("check", "--root", str(root), "--ui-home", str(ui), "--json")
        parsed = json.loads(out)
        check("CLI check blocked: rc1, JSON blocked, no writes",
              rc == 1 and parsed["verdict"] == "blocked" and err == ""
              and snapshot(Path(td) / "blocked") == before)

    with tempfile.TemporaryDirectory() as td:
        root, ui = make_tree(Path(td) / "no-ui-home", image=True, lkg=True, owner=False, state_lkg=False)
        before = snapshot(Path(td) / "no-ui-home")
        data = rescue_check(root, ui_home=None)
        check("no ui-home: explicit degraded warning, no writes",
              data["verdict"] == "degraded" and "ui_home_provided" in data["warnings"]
              and snapshot(Path(td) / "no-ui-home") == before)
        check("no ui-home: no fabricated UI/owner/safe-mode data",
              data["ui_home"] is None and all(x["id"] != "owner_auth_configured" for x in data["checks"]))

    with tempfile.TemporaryDirectory() as td:
        root, ui = make_tree(Path(td) / "corrupt", owner=False)
        (ui / "data" / "state.json").write_text("{broken", encoding="utf-8")
        before = snapshot(Path(td) / "corrupt")
        data = rescue_check(root, ui_home=ui)
        check("corrupt UI state: warning suggests owner-gated restore only; files untouched",
              data["verdict"] == "degraded" and "ui_state_not_corrupt" in data["warnings"]
              and "owner_auth_configured" in data["warnings"]
              and snapshot(Path(td) / "corrupt") == before)

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-273 rescue check: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
