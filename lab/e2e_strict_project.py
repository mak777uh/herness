"""T-263: project strict numeric answer/evidence verdicts into e2e-headless rows.

The headless E2E script records the room runtime verdict only. This pure
post-processor adds a separate strict verdict for `number_file` checks, using
lab/e2e_strict; it never changes runtime verdict/kind/answer or the shown text.
The answer stays the raw model answer; evidence metadata is separate.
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

from lab.e2e_instruction import build_prompts  # noqa: E402
from lab.e2e_strict import evaluate_number_answer, line_count_evidence  # noqa: E402


def _find_question(row: dict, questions: list[dict]) -> dict | None:
    qid = row.get("question_id")
    if qid:
        for question in questions:
            if question.get("id") == qid:
                return question
    task = row.get("task")
    for question in questions:
        if not task:
            break
        prompts = [question.get("prompt") or ""]
        try:
            prompts.extend(build_prompts(question))
        except Exception:
            pass
        if task in prompts:
            return question
    return None


def _file_count_and_digest(path: Path) -> tuple[int, str]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    return len(text.splitlines()), hashlib.sha256(raw).hexdigest()


def project_result(result: dict, questions: list[dict], repo_root: Path = ROOT) -> dict:
    """Annotate number_file rows in-place and return the result with summary."""
    checked = passed = failed = errors = 0
    for row in result.get("rows", []):
        question = _find_question(row, questions)
        check = (question or {}).get("check", {})
        if check.get("kind") != "number_file":
            continue
        checked += 1
        name = str(check.get("file", ""))
        candidates = []
        root = result.get("root")
        if root:
            candidates.append(Path(root) / name)
        candidates.append(Path(repo_root) / name)
        source = next((path for path in candidates if path.is_file()), None)
        if source is None:
            row["strict_only_number"] = False
            row["answer_ok"] = False
            row["strict_evidence_ok"] = False
            row["strict_result"] = "error"
            row["strict_verdict"] = "UNKNOWN"
            row["strict_error"] = f"file not found for strict check: {name}"
            errors += 1
            continue
        count, digest = _file_count_and_digest(source)
        evidence = line_count_evidence(name, count, digest, complete=True)
        ev = evaluate_number_answer(row.get("answer", ""), count, evidence)
        # Keep runtime verdict/kind/answer/evidence intact; put strict verdict separately.
        row["strict_only_number"] = ev["answer_ok"]
        row["answer_ok"] = ev["answer_ok"]
        row["strict_evidence_ok"] = ev["evidence_ok"]
        row["strict_evidence"] = evidence
        row["strict_result"] = ev["result"]
        row["strict_verdict"] = "PASS" if ev["result"] == "ok" else "FAIL"
        row["answer_vs_evidence"] = ev
        if ev["result"] == "ok":
            passed += 1
        else:
            failed += 1
    result["strict_summary"] = {
        "rule": "lab/e2e_strict.strict_only_number",
        "checked": checked,
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "note": "separate strict numeric answer/evidence verdict; runtime verdict/kind/answer unchanged; answer field raw, evidence metadata separate",
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-263 strict numeric E2E result projection")
    parser.add_argument("--result", required=True)
    parser.add_argument("--questions", required=True)
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    result_path = Path(args.result)
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8-sig")).get("questions", [])
    result = project_result(result, questions, Path(args.repo))
    if args.write:
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result.get("strict_summary", {}), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
