"""T-142: citizen-cell law→software bridge pilot — tests/negative (temp only).

Проверяет: lexspec CHECKED_ANCHORED; nomos COMPATIBLE/gaps 0; norms_pipeline 6 шагов;
bridge_contract A⊆G + F-0095; generated policy-bundle/read-only bridge/tests/deed;
T-141 provider positive allow + fail-closed CONFLICT/UNDETERMINED/UNCOVERED/liveness/
lexspec REFUSED; mutations норм/lexspec → отказ; никаких записей в pilot/активный root;
Union/family/domus/territory/country не реализуются (citizen-only).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import cryptography  # noqa: F401
except Exception as exc:  # pragma: no cover — Windows dev без cryptography
    print(f"T-142: SKIP (нет cryptography: {type(exc).__name__})")
    raise SystemExit(0)

CASES = []


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot(base: Path) -> dict[str, str]:
    return {str(p.relative_to(base)): _hash(p) for p in base.rglob("*") if p.is_file()
            and "__pycache__" not in p.parts}


def _env() -> dict:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def main() -> int:
    pilot = ROOT / "pilot" / "citizen-cell"
    before = _snapshot(pilot)
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        out = td / "out"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "law_bridge_pilot.py"),
             "--pilot", str(pilot), "--out", str(out)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=240, env=_env())
        summary = {}
        if proc.stdout.strip().startswith("{"):
            try:
                summary = json.loads(proc.stdout)
            except ValueError:
                summary = {}
        check("pilot: driver rc=0, summary JSON", proc.returncode == 0 and bool(summary),
              (proc.stdout[-300:] + proc.stderr[-500:]))
        lex = summary.get("lexspec", {})
        check("lexspec: CHECKED_ANCHORED, coverage 1.0, 2/2 anchored",
              lex.get("verdict") == "CHECKED_ANCHORED" and lex.get("coverage") == 1.0
              and lex.get("atoms", {}).get("anchored") == 2 and lex.get("findings") == [])
        norms = summary.get("norms_pipeline", {})
        check("norms_pipeline: 6 шагов rc=0, sources/rules/edges/refusals",
              norms.get("norms_rc") == 0 and norms.get("norms_six_steps_ok") is True
              and norms.get("sources") == 3 and norms.get("rules") == 7
              and norms.get("edges") == 5 and norms.get("refusals") == 1)
        check("bridge_contract: rc=0, порты A/G/R и coverage (allow/deny/closure/runtime/refused)",
              norms.get("bridge_contract_rc") == 0
              and norms.get("ports", {}).get("read") == {"A": ["a2", "a4"], "G": ["a3", "a5"], "R": ["a1"]}
              and norms.get("coverage") == {"policy-allow": 2, "policy-deny": 3, "closure": 2,
                                            "runtime-delegated": 2, "refused-liveness": 1})
        check("provider: positive allow read/search + negatives fail-closed",
              summary.get("provider_ok") is True)
        for name in ("policy-bundle.json", "read_only_bridge.py", "test_read_only_bridge.py",
                     "summary.json", "evidence/deed.json"):
            check(f"generated: {name} создан", (out / name).is_file())
        bundle = json.loads((out / "policy-bundle.json").read_text(encoding="utf-8"))
        check("policy bundle: citizen-only, read-only read/search archive:citizen, refusals F-0095",
              bundle.get("cell_id") == "citizen:pilot" and bundle.get("cell_kind") == "citizen"
              and bundle.get("read_only") is True
              and bundle.get("allowed_actions") == ["read", "search"]
              and bundle.get("resources") == ["archive:citizen"]
              and any(r.get("finding") == "F-0095" and r.get("code") == "NOT-TRANSLATABLE-LIVENESS"
                      for r in bundle.get("refusals", []))
              and bundle.get("policy_digest", "").startswith("sha256:"))
        negatives = bundle.get("provider", {}).get("negatives", {})
        check("fail-closed: CONFLICT/UNDETERMINED/UNCOVERED/LIVENESS/LEXSPEC_REFUSED",
              "LAW_CONFLICT" in negatives.get("citizen:conflict", {}).get("refusal_codes", [])
              and "LAW_UNDETERMINED" in negatives.get("citizen:undet", {}).get("refusal_codes", [])
              and "UNCOVERED-ATOM" in negatives.get("citizen:gaps", {}).get("refusal_codes", [])
              and "NOT-TRANSLATABLE-LIVENESS" in negatives.get("citizen:live", {}).get("refusal_codes", [])
              and "LEXSPEC_REFUSED" in negatives.get("citizen:lexrefused", {}).get("refusal_codes", [])
              and all(v.get("decision") == "deny" for v in negatives.values()))
        pos = bundle.get("provider", {}).get("positive", {})
        check("provider positive: read/search allow; write/cite deny",
              pos.get("read", {}).get("decision") == "allow"
              and pos.get("search", {}).get("decision") == "allow"
              and pos.get("write", {}).get("decision") == "deny"
              and pos.get("cite", {}).get("decision") == "deny")
        neg_bridge = bundle.get("bridge_contract", {}).get("failed_closed_negative", {})
        check("bridge_contract negative: удаление read-allow → UNCOVERED-ATOM/rc≠0",
              neg_bridge.get("fail_closed") is True and neg_bridge.get("rc") != 0
              and "UNCOVERED-ATOM" in neg_bridge.get("sample_problem", ""))
        bridge_src = (out / "read_only_bridge.py").read_text(encoding="utf-8")
        check("generated bridge: read-only, без write/shell/network/socket/subprocess",
              all(word not in bridge_src for word in ("write_text", "write_bytes", "socket", "subprocess",
                                                      "urllib", "requests", "os.system", "open(")))
        gen_test = subprocess.run(
            [sys.executable, "test_read_only_bridge.py"], cwd=out,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, env=_env())
        check("generated tests: 6/6 ok (allow read/search; deny write/cite/outside/subject)",
              gen_test.returncode == 0 and "6/6 ok" in gen_test.stdout, gen_test.stderr)
        cli = subprocess.run(
            [sys.executable, "read_only_bridge.py", "agent:main", "write", "archive:citizen"],
            cwd=out, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, env=_env())
        cli_data = json.loads(cli.stdout) if cli.stdout.strip().startswith("{") else {}
        check("generated bridge CLI: write → deny ACTION_NOT_ALLOWED, read_only",
              cli.returncode == 0 and cli_data.get("decision") == "deny"
              and "ACTION_NOT_ALLOWED" in cli_data.get("refusal_codes", [])
              and cli_data.get("read_only") is True)
        deed = json.loads((out / "evidence" / "deed.json").read_text(encoding="utf-8"))
        check("deed: citizen-only, unsigned (signed=false/signature=null), digests, not_claimed",
              deed.get("cell_id") == "citizen:pilot" and deed.get("cell_kind") == "citizen"
              and deed.get("signed") is False and deed.get("signature") is None
              and deed.get("law_stack_digest", "").startswith("sha256:")
              and deed.get("policy_bundle_digest", "").startswith("sha256:")
              and deed.get("bridge_sha256", "").startswith("sha256:")
              and any("legal validity" in str(x) for x in deed.get("not_claimed", []))
              and any("T-146" in str(x) for x in deed.get("not_claimed", [])))
        check("deed/policy: нет private key/sig владельца; provider key не в артефактах",
              all("private" not in json.dumps(x).lower() for x in (deed, bundle))
              and "BEGIN PRIVATE" not in json.dumps(deed) + json.dumps(bundle))
        # committed generated артефакты совпадают по policy_digest и проходят свои тесты
        committed = pilot / "generated"
        committed_bundle = json.loads((committed / "policy-bundle.json").read_text(encoding="utf-8"))
        check("committed generated/policy-bundle.json: digest совпадает с regeneration",
              committed_bundle.get("policy_digest") == summary.get("policy_digest")
              and committed_bundle.get("cell_kind") == "citizen")
        committed_test = subprocess.run(
            [sys.executable, "test_read_only_bridge.py"], cwd=committed,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, env=_env())
        check("committed generated tests: 6/6 ok", committed_test.returncode == 0
              and "6/6 ok" in committed_test.stdout, committed_test.stderr)
        # pilot не изменён драйвером; никаких новых файлов в pilot
        after = _snapshot(pilot)
        check("read-only: pilot (включая generated) не изменён driver-ом; новых файлов нет",
              before == after)
        # mutations: (a) удалить read-allow → norms/bridge refuse; (b) сломать anchor → lexspec refuse
        for label, mutator in (("policy-remove-allow", "policy"), ("lexspec-bad-anchor", "lexspec")):
            mut = td / f"mut-{label}"
            shutil.copytree(pilot, mut)
            if mutator == "policy":
                path = mut / "lab" / "tools" / "policy.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                data["rules"] = [r for r in data["rules"] if r.get("id") != "read-allow"]
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            else:
                path = mut / "law" / "lexspec" / "citizen-access.lex.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                data["atoms"][0]["anchor"]["span"] = "НЕТ ТАКОГО ТЕКСТА"
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            mproc = subprocess.run(
                [sys.executable, str(ROOT / "bin" / "law_bridge_pilot.py"),
                 "--pilot", str(mut), "--out", str(td / f"out-{label}")],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=180, env=_env())
            check(f"mutation {label}: fail-closed (rc≠0, без успешного generated)",
                  mproc.returncode != 0 and not (td / f"out-{label}" / "evidence" / "deed.json").exists(),
                  (mproc.stdout[-200:] + mproc.stderr[-300:]))

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-142: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
