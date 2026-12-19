"""T-454 runner: evaluate results over triad/web_eval_fixture.json and write JSON+markdown reports.

Run: python triad/run_web_eval.py --out lab/tasks/T-454-evidence/eval-report.json --md lab/tasks/T-454-evidence/eval-report.md
No network, no LLM; pure synthetic fixtures (triad benchmark bank + T-445 injection corpus names).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.web_eval_metrics import evaluate, format_report  # noqa: E402
from core.web_result_normalize import normalize_results  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--fixture", default=str(ROOT / "triad" / "web_eval_fixture.json"))
    p.add_argument("--out", default=str(ROOT / "lab" / "tasks" / "T-454-evidence" / "eval-report.json"))
    p.add_argument("--md", default=str(ROOT / "lab" / "tasks" / "T-454-evidence" / "eval-report.md"))
    p.add_argument("--normalize", action="store_true", help="also run raw ranked results through web_result_normalize and report")
    args = p.parse_args(argv)
    data = json.loads(Path(args.fixture).read_text(encoding="utf-8"))
    rep = evaluate(data["queries"]).as_dict()
    rep["fixture"] = args.fixture
    if args.normalize:
        rep["normalized"] = {q["id"]: normalize_results(q["ranked"])["stats"] for q in data["queries"]}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(format_report(rep, "json"), encoding="utf-8")
    Path(args.md).write_text(format_report(rep, "markdown"), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("per_query",)}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
