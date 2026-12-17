#!/usr/bin/env python3
"""T-286 / D-83: recovery launcher foundation CLI (no process spawn, no network/model).

    python bin/recovery_launcher.py plan  --root <root> --ui-home <ui-home> [--json]
    python bin/recovery_launcher.py apply --root <root> --ui-home <ui-home> [--json]

plan is read-only. apply may write the protective UI safe-mode flag for L1 and
an audit-style launch-decision.json inside ui-home; it never clears safe-mode,
resets watchdog, restores LKG or launches a process. Exit codes: L0=0, L1=10,
L2=20. Owner-gated repair commands remain in rescue/break-glass.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.recovery_launcher import enforce_launch, exit_code_for_mode  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="herness recovery launcher foundation (T-286)")
    ap.add_argument("command", choices=["plan", "apply"])
    ap.add_argument("--root", required=True)
    ap.add_argument("--ui-home", required=True)
    ap.add_argument("--state-file", default="")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    plan = enforce_launch(args.root, args.ui_home,
                          state_file=args.state_file or None,
                          apply=(args.command == "apply"))
    if args.as_json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(f"recovery launcher: mode={plan['mode']} action={plan['action']} normal_launch_allowed={plan['normal_launch_allowed']}")
        for reason in plan.get("reasons", []):
            print(f"  reason: {reason.get('code')} — {reason.get('detail')}")
        for warning in plan.get("warnings", []):
            print(f"  warning: {warning.get('code')} — {warning.get('detail')}")
        if plan.get("decision_path"):
            print(f"decision: {plan['decision_path']}")
    return exit_code_for_mode(plan["mode"])


if __name__ == "__main__":
    raise SystemExit(main())
