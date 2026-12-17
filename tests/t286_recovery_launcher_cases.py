"""T-286 / D-83: temp tests for recovery launcher foundation (no active/deploy)."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import recovery_launcher as launcher  # noqa: E402
from core import watchdog  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def prepare(td: str, *, image: bool = True) -> tuple[Path, Path]:
    root = Path(td) / "root"
    ui = Path(td) / "ui"
    (root / "core-rs").mkdir(parents=True)
    (ui / "data").mkdir(parents=True)
    if image:
        (root / "core-rs" / "acc.img").write_bytes(b"mock-image")
        (root / "core-rs" / "acc.img.lkg").write_bytes(b"mock-lkg")
    return root, ui


def write_manifest(ui: Path, *, valid: bool = True, ident: str = "quick", filename: str = "quick.json") -> None:
    manifest = {
        "schema": "herness.ui-module.v1", "id": ident, "version": "1.0.0", "slot": "panel",
        "title": "Quick", "description": "Test module", "permissions": ["declarative"],
        "actions": [{"label": "Ask", "prompt": "test prompt"}],
    }
    manifest["digest"] = launcher._manifest_digest(manifest)
    if not valid:
        manifest["digest"] = "sha256:" + "0" * 64
    d = ui / "data" / "ui-modules"
    d.mkdir(parents=True, exist_ok=True)
    (d / filename).write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    # 1. Healthy root/UI -> L0; valid manifest still L0; no writes on plan.
    with tempfile.TemporaryDirectory(prefix="t286-l0-") as td:
        root, ui = prepare(td)
        (ui / "data" / "state.json").write_text('{"theme":"dark"}', encoding="utf-8")
        write_manifest(ui)
        (ui / "data" / "ui-modules-enabled.json").write_text('["quick"]', encoding="utf-8")
        before = sorted((p.relative_to(ui).as_posix(), p.read_bytes()) for p in ui.rglob("*") if p.is_file())
        with mock.patch("subprocess.Popen", side_effect=AssertionError("launcher must not spawn")):
            plan = launcher.enforce_launch(root, ui, apply=False)
        after = sorted((p.relative_to(ui).as_posix(), p.read_bytes()) for p in ui.rglob("*") if p.is_file())
        check("healthy L0: normal mode, no reasons, no process spawn, plan read-only",
              plan["mode"] == "L0" and plan["action"] == "normal" and plan["reasons"] == []
              and plan["normal_launch_allowed"] is True and plan["process_spawned"] is False
              and plan["applied"] is False and before == after
              and (not (ui / "data" / "launch-decision.json").exists()))
        check("healthy L0: exit code 0", launcher.exit_code_for_mode(plan["mode"]) == 0)

    # 2. Safe-mode already active -> L1; apply must not rewrite or clear flag; no launch.
    with tempfile.TemporaryDirectory(prefix="t286-safe-") as td:
        root, ui = prepare(td)
        flag = ui / "data" / "safe-mode"
        flag.write_text('{"enabled":true,"reason":"existing"}', encoding="utf-8")
        before_flag = flag.read_bytes()
        plan = launcher.enforce_launch(root, ui, apply=True)
        check("safe-mode active: L1 safe mode, no normal launch, flag preserved (not rewritten/cleared)",
              plan["mode"] == "L1" and plan["normal_launch_allowed"] is False
              and any(r["code"] == "safe_mode_active" for r in plan["reasons"])
              and flag.read_bytes() == before_flag and plan["safe_mode_written"] is False
              and plan["safe_mode_already_active"] is True and plan["decision_path"])
        check("safe-mode L1 exit code 10", launcher.exit_code_for_mode(plan["mode"]) == 10)

    # 3. Broken state.json + valid LKG -> L1; apply enters protective safe-mode only; no restore/owner bypass.
    with tempfile.TemporaryDirectory(prefix="t286-state-") as td:
        root, ui = prepare(td)
        state = ui / "data" / "state.json"
        lkg = ui / "data" / "state.json.lkg"
        state.write_text("{broken", encoding="utf-8")
        lkg.write_text('{"theme":"lkg"}', encoding="utf-8")
        state_before, lkg_before = state.read_bytes(), lkg.read_bytes()
        plan = launcher.enforce_launch(root, ui, apply=True)
        check("broken state + valid LKG: L1 safe mode, state/LKG unchanged, owner restore suggestion only",
              plan["mode"] == "L1" and any(r["code"] == "ui_state_invalid" for r in plan["reasons"])
              and any(a["action"] == "restore-ui-state" for a in plan["owner_actions"])
              and state.read_bytes() == state_before and lkg.read_bytes() == lkg_before
              and (ui / "data" / "safe-mode").is_file() and plan["safe_mode_written"] is True)
        check("apply writes launch-decision.json with L1/reason and no normal launch",
              json.loads((ui / "data" / "launch-decision.json").read_text(encoding="utf-8")).get("mode") == "L1"
              and json.loads((ui / "data" / "launch-decision.json").read_text(encoding="utf-8")).get("normal_launch_allowed") is False)

    # 4. Broken enabled extension (digest mismatch) -> L1; enabled/manifest bytes untouched; no delete.
    with tempfile.TemporaryDirectory(prefix="t286-ext-") as td:
        root, ui = prepare(td)
        write_manifest(ui, valid=False)
        enabled = ui / "data" / "ui-modules-enabled.json"
        enabled.write_text('["quick"]', encoding="utf-8")
        manifest_path = ui / "data" / "ui-modules" / "quick.json"
        before_enabled, before_manifest = enabled.read_bytes(), manifest_path.read_bytes()
        plan = launcher.enforce_launch(root, ui, apply=True)
        check("broken enabled extension: L1, manifest/enabled unchanged, safe-mode flag created",
              plan["mode"] == "L1" and any(r["code"] == "enabled_module_invalid" for r in plan["reasons"])
              and enabled.read_bytes() == before_enabled and manifest_path.read_bytes() == before_manifest
              and (ui / "data" / "safe-mode").is_file() and plan["normal_launch_allowed"] is False)
        check("broken extension plan has no owner bypass: no state restore and no module deletion",
              not (ui / "data" / "state.json").exists() and manifest_path.exists())

    # 5. Corrupt enabled list -> L1; corrupt watchdog state -> L1.
    with tempfile.TemporaryDirectory(prefix="t286-corrupt-") as td:
        root, ui = prepare(td)
        (ui / "data" / "ui-modules-enabled.json").write_text('{"not":"a-list"}', encoding="utf-8")
        plan = launcher.enforce_launch(root, ui, apply=False)
        check("corrupt enabled list: L1 enabled_modules_invalid",
              plan["mode"] == "L1" and any(r["code"] == "enabled_modules_invalid" for r in plan["reasons"]))
    with tempfile.TemporaryDirectory(prefix="t286-wd-") as td:
        root, ui = prepare(td)
        (ui / "data" / "watchdog.json").write_text("{not-json", encoding="utf-8")
        plan = launcher.enforce_launch(root, ui, apply=False)
        check("corrupt watchdog state: L1 watchdog_state_corrupt, not silently normal",
              plan["mode"] == "L1" and any(r["code"] == "watchdog_state_corrupt" for r in plan["reasons"]))

    # 6. Watchdog crash-loop triggered -> L1; apply doesn't reset/clear watchdog; safe-mode already set by watchdog.
    with tempfile.TemporaryDirectory(prefix="t286-trigger-") as td:
        root, ui = prepare(td)
        for i in range(3):
            watchdog.record_health(ui, False, reason="simulated crash", fail_threshold=3, window_seconds=60, cooldown_seconds=0, now=1000.0 + i)
        wd_path = ui / "data" / "watchdog.json"
        wd_before = wd_path.read_bytes()
        plan = launcher.enforce_launch(root, ui, apply=True)
        wd_after = json.loads(wd_path.read_text(encoding="utf-8"))
        check("watchdog triggered: L1 triggered, apply preserves watchdog state, safe-mode not cleared",
              plan["mode"] == "L1" and any(r["code"] == "watchdog_triggered" for r in plan["reasons"])
              and wd_path.read_bytes() == wd_before and wd_after.get("triggered") is True
              and wd_after.get("failures") == 3 and plan["normal_launch_allowed"] is False)
        check("watchdog L1 has owner action; no auto retry/process spawn flags",
              any(a["action"] == "fix_reason_then_owner_break_glass" for a in plan["owner_actions"])
              and plan["auto_retry"] is False and plan["process_spawned"] is False)

    # 7. Missing image -> L2 rescue; no safe-mode flag write; no normal launch.
    with tempfile.TemporaryDirectory(prefix="t286-image-") as td:
        root, ui = prepare(td, image=False)
        plan = launcher.enforce_launch(root, ui, apply=True)
        check("missing acc.img: L2 rescue, reason image_missing, no normal launch",
              plan["mode"] == "L2" and plan["action"] == "rescue"
              and any(r["code"] == "image_missing" for r in plan["reasons"])
              and plan["normal_launch_allowed"] is False and not (ui / "data" / "safe-mode").exists())
        check("L2 exit code 20 and decision records rescue", launcher.exit_code_for_mode(plan["mode"]) == 20
              and json.loads((ui / "data" / "launch-decision.json").read_text(encoding="utf-8")).get("mode") == "L2")

    # 8. Missing root -> L2; missing UI home -> L2.
    with tempfile.TemporaryDirectory(prefix="t286-missing-") as td:
        root, ui = prepare(td)
        missing_root = Path(td) / "nope"
        plan = launcher.enforce_launch(missing_root, ui, apply=False)
        check("missing root: L2 rescue", plan["mode"] == "L2" and any(r["code"] == "root_missing" for r in plan["reasons"]))
        plan2 = launcher.enforce_launch(root, Path(td) / "no-ui", apply=False)
        check("missing ui-home: L2 rescue", plan2["mode"] == "L2" and any(r["code"] == "ui_home_missing" for r in plan2["reasons"]))

    # 9. CLI plan (read-only) and apply (temp only), JSON + exit code.
    with tempfile.TemporaryDirectory(prefix="t286-cli-") as td:
        root, ui = prepare(td)
        (ui / "data" / "state.json").write_text("{bad", encoding="utf-8")
        env = dict(os.environ); env["PYTHONPATH"] = str(ROOT)
        proc = subprocess.run([sys.executable, str(ROOT / "bin" / "recovery_launcher.py"), "plan",
                               "--root", str(root), "--ui-home", str(ui), "--json"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        data = json.loads(proc.stdout) if proc.stdout.strip() else {}
        check("CLI plan is read-only L1 exit 10 and does not create safe-mode/decision",
              proc.returncode == 10 and data.get("mode") == "L1" and data.get("read_only") is True
              and not (ui / "data" / "safe-mode").exists() and not (ui / "data" / "launch-decision.json").exists())
        proc2 = subprocess.run([sys.executable, str(ROOT / "bin" / "recovery_launcher.py"), "apply",
                                "--root", str(root), "--ui-home", str(ui), "--json"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        check("CLI apply writes safe-mode/decision but still exits 10 (normal launch not allowed)",
              proc2.returncode == 10 and (ui / "data" / "safe-mode").is_file()
              and (ui / "data" / "launch-decision.json").is_file() and json.loads(proc2.stdout).get("mode") == "L1")

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-286 recovery launcher: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
