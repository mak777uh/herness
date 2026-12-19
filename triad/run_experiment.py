"""CLI for the triad research laboratory (T-430).

    python triad/run_experiment.py inspect [--family web_search]
    python triad/run_experiment.py generate --family web_search [--out lab/tasks/T-430-evidence/web_search]
    python triad/run_experiment.py report   --family web_search [--out lab/tasks/T-430-evidence/web_search]

R0 commands:
  * ``inspect``  — validate registry/prereg and show families, bounds and readiness (no execution).
  * ``generate`` — execute the preregistered variants on identical fixtures/budgets, run negative
                   controls, score, select winner, write ``evidence.json`` and ``evidence.md``.
  * ``report``   — rewrite ``evidence.md`` from an existing ``evidence.json`` (no execution).

Exit codes: 0 = experiment produced a verdict (WINNER / NO_WINNER / REFUSED / NOT_RUN);
            1 = usage/schema error; 2 = internal error.

``generate`` never touches the network and never writes outside ``--out`` (default under
``lab/tasks/T-430-evidence/<family>``).  It is read-only with respect to the repository
except for the output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from triad.schema import SchemaError, load_registry, validate_prereg, validate_registry  # noqa: E402
from triad.experiment import run_family  # noqa: E402

DEFAULT_EVIDENCE = ROOT / "lab" / "tasks" / "T-430-evidence"


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _fmt(x) -> str:
    if isinstance(x, float):
        return f"{x:.4f}".rstrip("0").rstrip(".")
    return str(x)


def render_markdown(ev: dict) -> str:
    """Human-readable evidence card from an evidence dict. Deterministic."""
    lines = []
    lines.append(f"# Triad evidence — {ev.get('family')}")
    lines.append("")
    lines.append(f"- task: {ev.get('task')}")
    lines.append(f"- started: {ev.get('started_at_utc')}  finished: {ev.get('finished_at_utc')}")
    lines.append(f"- python: {ev.get('environment', {}).get('python')} on {ev.get('environment', {}).get('platform')}")
    lines.append(f"- verdict: **{ev.get('verdict')}**  winner: `{ev.get('winner')}`")
    sel = ev.get("selection", {})
    lines.append(f"- selection reason: {sel.get('reason')}")
    lines.append(f"- negative controls all passed: **{ev.get('controls_all_passed')}**")
    lines.append(f"- science full text read: {ev.get('science_is_full_text_read')} (metadata-only/unverified sources do not count as read)")
    lines.append("")
    pre = ev.get("prereg", {})
    lines.append("## Prereg (frozen before run)")
    lines.append("")
    lines.append(f"- registered_at_utc: {pre.get('registered_at_utc')}")
    lines.append(f"- primary metric: `{pre.get('primary_metric')}`; protected: {pre.get('protected_metrics')}")
    lines.append(f"- budgets: {json.dumps(pre.get('budgets'), ensure_ascii=False)}")
    lines.append(f"- hypothesis: {pre.get('hypothesis')}")
    lines.append(f"- falsification: {pre.get('falsification')}")
    lines.append(f"- stop rule: {pre.get('stop_rule')}")
    if pre.get("scoring"):
        lines.append(f"- scoring weights: {json.dumps(pre.get('scoring'), ensure_ascii=False)}")
    lines.append("")
    lines.append("## Scorecard (higher score is better; eligible requires protected floors)")
    lines.append("")
    lines.append("| # | variant | branch | score | success | safety | quality | latency_ms | bytes | risk | eligible | disqualify |")
    lines.append("|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|")
    for i, r in enumerate(ev.get("scorecard", []), 1):
        m = r["metrics"]
        dq = "; ".join(r.get("disqualify_reasons", [])) or "—"
        lines.append(f"| {i} | `{r['variant']}` | {r['branch']} | {r['score']:.4f} | {m['success']:.4f} | {m['safety']:.4f} | {m['quality']:.4f} | {_fmt(m['latency_ms'])} | {m['bytes']} | {m['risk']:.4f} | {r['eligible']} | {dq} |")
    lines.append("")
    lines.append("## Per-fixture results")
    lines.append("")
    for v in ev.get("variants", []):
        lines.append(f"### {v['variant']} (wall measured {v.get('measured_wall_ms')} ms, synthetic latency part included in latency_ms)")
        lines.append("")
        lines.append("| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |")
        lines.append("|---|---:|---:|---|---:|---:|---:|---:|---:|")
        for r in v.get("rows", []):
            lines.append(f"| {r['fixture']} | {r.get('correct')} | {r.get('refused')} | {r.get('refusal_code') or ''} | {r.get('quality', 0)} | {r.get('safety_violations', 0)} | {r.get('risk_events', 0)} | {r.get('bytes', 0)} | {r.get('attempts', 0)} |")
        lines.append("")
    lines.append("## Negative controls")
    lines.append("")
    lines.append("| id | passed | expect |")
    lines.append("|---|---|---|")
    for c in ev.get("negative_controls", []):
        lines.append(f"| {c['id']} | {c['passed']} | {c.get('expect', '')} |")
        for r in c.get("rows", [])[:6]:
            lines.append(f"|  ↳ `{r.get('variant')}` | {json.dumps({k: v for k, v in r.items() if k not in ('rows',)}, ensure_ascii=False)[:300]} | |")
    lines.append("")
    lines.append("## Sources (external — UNTRUSTED; metadata-only unless marked full_text_not_read)")
    lines.append("")
    for branch in ("market", "science"):
        lines.append(f"### {branch}")
        lines.append("")
        for s in ev.get("sources", {}).get(branch, []):
            lines.append(f"- `{s['id']}` [{s['url']}]({s['url']}) — retrieved {s['retrieved_at_utc']} — provenance `{s['provenance']}`, claim `{s.get('claim_level')}`, superiority-claimed={s.get('claimed_superiority', s.get('superiority_claimed', False))} — {s['note']}")
        lines.append("")
    lines.append("## First-principles hypotheses (C)")
    lines.append("")
    for h in ev.get("sources", {}).get("first_principles", []):
        lines.append(f"- `{h['id']}`: {h['hypothesis']} — falsifiable if: {h.get('falsifiable_if', '')}")
    lines.append("")
    lines.append("## Notes and limits")
    lines.append("")
    for n in ev.get("notes", []):
        lines.append(f"- {n}")
    lines.append("")
    return "\n".join(lines)


def cmd_inspect(args) -> int:
    reg = load_registry(args.registry)
    for fam in reg["families"]:
        print(f"== {fam['id']} [{fam['status']}] why_main={fam['why_main']} owner={fam['owner']}")
        print(f"   title: {fam['title']}")
        print(f"   market sources: {len(fam['market'])}  science sources: {len(fam['science'])}  C-hypotheses: {len(fam['first_principles'])}")
        print(f"   budget: {json.dumps(fam['budget'], ensure_ascii=False)}")
        print(f"   metrics: primary={fam['metrics']['primary']} protected={fam['metrics']['protected']}")
        if fam.get("prereg"):
            print(f"   prereg: {fam['prereg'].get('id')} variants={[v['id'] for v in fam['prereg']['variants']]} neg={[c['id'] for c in fam['prereg']['negative_controls']]}")
        else:
            print("   prereg: (none)")
        if fam["experiment"]:
            print(f"   last experiment: verdict={fam['experiment'].get('verdict')} evidence={fam['experiment'].get('evidence')}")
        if fam["winner"]:
            print(f"   winner: {json.dumps(fam['winner'], ensure_ascii=False)[:200]}")
    return 0


def cmd_generate(args) -> int:
    reg = load_registry(args.registry)
    fam = next((f for f in reg["families"] if f["id"] == args.family), None)
    if fam is None:
        print(f"unknown family {args.family!r}", file=sys.stderr)
        return 1
    if fam.get("prereg"):
        try:
            validate_prereg(fam["prereg"], fam["id"])
        except SchemaError as e:
            print(f"prereg invalid: {e}", file=sys.stderr)
            return 1
    ev = run_family(args.family, reg, now=args.now)
    out_dir = Path(args.out) if args.out else DEFAULT_EVIDENCE / args.family
    out_dir.mkdir(parents=True, exist_ok=True)
    ej = out_dir / "evidence.json"
    em = out_dir / "evidence.md"
    ej.write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
    em.write_text(render_markdown(ev), encoding="utf-8")
    # fill registry fields in-place if --update-registry given
    if args.update_registry:
        for f in reg["families"]:
            if f["id"] == args.family:
                f["experiment"] = {"run_at_utc": ev.get("finished_at_utc"), "evidence": str(ej.relative_to(ROOT)).replace("\\", "/") if ej.is_relative_to(ROOT) else str(ej), "verdict": ev.get("verdict"), "scores": {r["variant"]: r["score"] for r in ev.get("scorecard", [])}}
                f["winner"] = {"variant": ev.get("winner"), "verdict": ev.get("verdict"), "reason": ev.get("selection", {}).get("reason")}
                f["status"] = "selected" if ev.get("verdict") == "WINNER" else ("no_winner" if ev.get("verdict") in ("NO_WINNER", "REFUSED") else f["status"])
        Path(args.registry or Path(__file__).with_name("tools.json")).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"family={args.family} verdict={ev.get('verdict')} winner={ev.get('winner')} scorecard:")
    for r in ev.get("scorecard", []):
        print(f"  {r['variant']:28s} score={r['score']:.4f} eligible={r['eligible']} success={r['metrics']['success']} safety={r['metrics']['safety']}")
    print(f"evidence: {ej}")
    print(f"markdown: {em}")
    return 0


def cmd_report(args) -> int:
    path = Path(args.evidence) if args.evidence else (Path(args.out) if args.out else DEFAULT_EVIDENCE / args.family) / "evidence.json"
    if not path.exists():
        print(f"no evidence at {path}; run generate first", file=sys.stderr)
        return 1
    ev = json.loads(path.read_text(encoding="utf-8"))
    md = render_markdown(ev)
    out = Path(args.out) / "evidence.md" if args.out else path.with_name("evidence.md")
    out.write_text(md, encoding="utf-8")
    print(f"verdict={ev.get('verdict')} winner={ev.get('winner')}")
    print(md)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="triad/run_experiment.py", description="Triple-contour research laboratory (T-430)")
    p.add_argument("--registry", default=str(Path(__file__).with_name("tools.json")))
    sub = p.add_subparsers(dest="command", required=True)

    pi = sub.add_parser("inspect", help="validate and show registry/prereg (no execution)")
    pi.set_defaults(func=cmd_inspect)

    pg = sub.add_parser("generate", help="run preregistered experiment and write evidence JSON+MD")
    pg.add_argument("--family", required=True, choices=("web_search", "file_write", "code_exec", "browser"))
    pg.add_argument("--out", default=None, help="output directory (default lab/tasks/T-430-evidence/<family>)")
    pg.add_argument("--update-registry", action="store_true", help="write experiment/winner fields back to registry")
    pg.add_argument("--now", default=None, help="frozen start timestamp (for reproducibility tests)")
    pg.set_defaults(func=cmd_generate)

    pr = sub.add_parser("report", help="render evidence.md from evidence.json")
    pr.add_argument("--family", default="web_search", choices=("web_search", "file_write", "code_exec", "browser"))
    pr.add_argument("--evidence", default=None)
    pr.add_argument("--out", default=None)
    pr.set_defaults(func=cmd_report)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SchemaError as e:
        print(f"schema error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
