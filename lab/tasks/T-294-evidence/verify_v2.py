"""T-294 / BUG-025: actual-room precondition + versioned v2 bank checks (no LLM/rerun)."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
V1 = ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json"
V2 = ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json"
ROOM = ROOT / "lab/room.json"
checks: list[dict] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(name: str, ok: object, detail: str = "") -> None:
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("[ok] " if ok else "[FAIL] ") + name + (f" :: {detail}" if detail and not ok else ""))


v1 = json.loads(V1.read_text(encoding="utf-8"))
v2 = json.loads(V2.read_text(encoding="utf-8"))
room = json.loads(ROOM.read_text(encoding="utf-8"))
V1_SHA = "50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577"
ROOM_SHA = "457f7e9c4a7c2e4a5340b42eda256eff149af3e9709d4d31aee51a75acd3db6c"
check("v1 T-287 bank untouched sha", sha(V1) == V1_SHA, sha(V1))
check("room manifest sha matches audited manifest", sha(ROOM) == ROOM_SHA, sha(ROOM))
check("v2 bank exists, versioned schema, not overwriting v1", V2.exists() and V2 != V1 and v2.get("bank_version") == "v2" and v2.get("schema") == "herness.external-use-1.history-bank.v2")
check("v2 supersedes v1 sha and records frozen_unchanged", v2.get("supersedes", {}).get("sha256") == V1_SHA and v2.get("supersedes", {}).get("frozen_unchanged") is True)
check("v2 provenance records source bank + room manifest sha", v2.get("provenance", {}).get("source_bank_sha256") == V1_SHA and v2.get("provenance", {}).get("room_manifest_sha256") == ROOM_SHA)
check("v2 status/run_plan future-pilot not run, 0 live calls", v2.get("status") == "corrected_v2_future_pilot_not_run" and v2.get("run_plan", {}).get("status") == "not_run_corrected_v2_future_pilot" and v2.get("run_plan", {}).get("corrected_v2", {}).get("live_calls") == 0)
check("v2 provenance explicitly not unseen holdout", v2.get("provenance", {}).get("not_unseen_holdout") is True and v2.get("run_plan", {}).get("corrected_v2", {}).get("not_for") == "unseen holdout metrics, tuning, rollout/release/impact claims")
check("exactly 12 questions preserved", len(v1["questions"]) == len(v2["questions"]) == 12)
corrected = {"U08", "U09", "U12"}
q1 = {q["id"]: q for q in v1["questions"]}
q2 = {q["id"]: q for q in v2["questions"]}
check("only U08/U09/U12 questions differ from v1; all other questions byte-equal as JSON", set(q1) == set(q2) and all(q1[i] == q2[i] for i in q1 if i not in corrected))
check("v2 U08/U09/U12 prompts replace /mnt/STATUS.md with /mnt/docs/STATUS.md", all("/mnt/STATUS.md" not in q2[i]["text"] and "/mnt/docs/STATUS.md" in q2[i]["text"] for i in corrected) and all(q1[i]["text"].replace("/mnt/STATUS.md", "/mnt/docs/STATUS.md") == q2[i]["text"] for i in corrected))
check("v2 U08/U09/U12 expected_files replace root STATUS with docs STATUS", all(q2[i]["expected_files"] == [("/mnt/docs/STATUS.md" if p == "/mnt/STATUS.md" else p) for p in q1[i]["expected_files"]] for i in corrected))
check("v2 preserves U09 intended lab expected_missing_files", q2["U09"]["expected_missing_files"] == ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json"] == q1["U09"]["expected_missing_files"])
check("v2 corrected questions preserve v1_frozen original text/expected_files", all(q2[i]["v1_frozen"]["text"] == q1[i]["text"] and q2[i]["v1_frozen"]["expected_files"] == q1[i]["expected_files"] for i in corrected))
check("v2 has correction entries only for U08/U09/U12", [c["question_id"] for c in v2.get("corrections", [])] == ["U08", "U09", "U12"])

def covered(path: str) -> bool:
    if not path.startswith("/mnt/"):
        return False
    rel = path[len("/mnt/"):]
    for source, destination in room.get("copy", {}).items():
        d = str(destination).strip("/")
        if (ROOT / source).is_dir():
            if rel == d or rel.startswith(d + "/"):
                return True
        elif rel == d:
            return True
    return False

all_expected = {}
for q in v2["questions"]:
    miss = set(q.get("expected_missing_files", []))
    for p in q.get("expected_files", []):
        all_expected.setdefault(p, []).append({"qid": q["id"], "expected_missing": p in miss})
check("actual room manifest covers /mnt/docs/STATUS.md", covered("/mnt/docs/STATUS.md") is True)
check("actual room manifest does NOT cover root /mnt/STATUS.md", covered("/mnt/STATUS.md") is False)
bad_nonmissing = [p for p, rows in all_expected.items() if any(not r["expected_missing"] for r in rows) and not covered(p)]
bad_missing_present = [p for p, rows in all_expected.items() if all(r["expected_missing"] for r in rows) and covered(p)]
check("all v2 non-missing expected files covered by actual room manifest", not bad_nonmissing, str(bad_nonmissing))
check("all v2 expected_missing files absent by actual room manifest", not bad_missing_present, str(bad_missing_present))
check("v2 intended missing preserved (U03 VecDHT README; U09 lab ISSUES+board)", sorted(q2["U03"]["expected_missing_files"]) == ["/mnt/parts/VecDHT/README.md"] and sorted(q2["U09"]["expected_missing_files"]) == ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json"])
check("v2 room_path_audit says all non-missing covered and lists 3 mismatches", v2.get("room_path_audit", {}).get("v2_all_non_missing_expected_covered") is True and len(v2.get("room_path_audit", {}).get("mismatches_v1", [])) == 3)

# Actual T-292 raw journal confirmation (not local-snapshot-only precondition).
t292 = ROOT / "lab/tasks/T-292-evidence/per-question"
sys.path.insert(0, str(ROOT))
from bin import accept  # noqa: E402
raw = {}
for u in ("U08", "U09", "U12"):
    recs, _t, _p = accept.parse_journal((t292 / f"journal-{u}.bin").read_bytes())
    evs = accept.events(recs)
    raw[u] = any(k == "tool/result" and "S10_NOT_FOUND: нет /mnt/STATUS.md" in x for k, x in evs)
check("T-292 raw U09/U12 prove root /mnt/STATUS.md S10_NOT_FOUND", raw["U09"] and raw["U12"])
check("T-292 raw U08 did not hit STATUS before truncation (still fixture mismatch)", raw["U08"] is False)
# Frozen evidence integrity: verify every entry in T-292/T-288 manifest.
for label, manifest_path in (("T-292", ROOT / "lab/tasks/T-292-evidence/manifest.json"), ("T-288", ROOT / "lab/tasks/T-288-evidence/manifest.json")):
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    bad = []
    for rel, rec in m.get("files", {}).items():
        p = manifest_path.parent / rel
        if not p.is_file() or sha(p) != rec.get("sha256"):
            bad.append(rel)
    check(f"{label} frozen raw/evidence manifest unchanged ({len(m.get('files', {}))} files)", not bad, str(bad[:3]))
check("T-292 frozen bank snapshot / T-287 history hashes recorded", v2.get("provenance", {}).get("source_history_sha256") == "e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e")
# Check v2 md exists and says future pilot not unseen.
md = (ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.md").read_text(encoding="utf-8")
check("v2 markdown declares future pilot, not unseen holdout, correction U08/U09/U12", "future-pilot" in md.lower() and "not unseen holdout" in md.lower() and all(x in md for x in ("U08", "U09", "U12")))

failed = sum(1 for c in checks if not c["ok"])
(EV / "verify-v2.json").write_text(json.dumps({"schema": "herness.external-use-1.verify-v2.v1", "checks": checks, "passed": len(checks) - failed, "total": len(checks), "failed": failed, "v2_sha256": sha(V2), "v1_sha256": sha(V1), "room_manifest_sha256": sha(ROOM)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "verify-v2.txt").write_text("\n".join(("[ok] " if c["ok"] else "[FAIL] ") + c["name"] + (f" :: {c['detail']}" if c["detail"] else "") for c in checks) + f"\nT-294 verify: {len(checks)-failed}/{len(checks)} ok; failed={failed}\n", encoding="utf-8")
print(f"T-294 verify: {len(checks)-failed}/{len(checks)} ok; failed={failed}; v2_sha={sha(V2)}")
raise SystemExit(0 if failed == 0 else 1)
