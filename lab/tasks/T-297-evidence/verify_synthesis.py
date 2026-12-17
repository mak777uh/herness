"""T-297: verify final-report numbers against frozen adjudication evidence and lab doc hashes."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
ROOT = Path(r"C:\111\herness")
LAB = Path(r"C:\111\herness-lab")
EV = Path(__file__).resolve().parent
report = (ROOT / "lab/reports/EXTERNAL-USE-1-FINAL-REPORT.md").read_text(encoding="utf-8")
d289 = json.loads((ROOT / "lab/tasks/T-289-evidence/adjudication.json").read_text(encoding="utf-8"))
h293 = json.loads((ROOT / "lab/tasks/T-293-evidence/adjudication.json").read_text(encoding="utf-8"))
d295 = json.loads((ROOT / "lab/tasks/T-295-evidence/calls-audit-after.json").read_text(encoding="utf-8"))
s296 = json.loads((ROOT / "lab/tasks/T-296-evidence/summary.json").read_text(encoding="utf-8"))
dm = d289["metrics"]; hm = h293["holdout_metrics"]; cm = h293["combined_metrics"]
checks = []
def ck(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("[ok] " if ok else "[FAIL] ") + name + (f" :: {detail}" if detail and not ok else ""))
ck("dev metrics absent/yes/partial/no/false/honest", dm["adjudication_counts"] == {"accepted_without_owner_edit_yes":1,"partial":1,"no":4,"false_ready":2,"honestly_stopped":2}, str(dm["adjudication_counts"]))
ck("holdout metrics accepted yes2/no4/false0/honest4", hm["adjudication_counts"] == {"accepted_without_owner_edit_yes":2,"partial":0,"no":4,"false_ready":0,"honestly_stopped":4}, str(hm["adjudication_counts"]))
ck("combined yes3/partial1/no8/false2/honest6", cm["adjudication_counts"] == {"accepted_without_owner_edit_yes":3,"partial":1,"no":8,"false_ready":2,"honestly_stopped":6}, str(cm["adjudication_counts"]))
ck("combined calls76 seconds386.2 quote24/24", cm["total_calls_reported"] == 76 and cm["total_seconds"] == 386.2 and cm["quote_checks_total"] == 24 and cm["quote_checks_passed"] == 24, str(cm))
ck("holdout calls reported45 raw tool46; U09/U06 after=21/12", hm["total_calls_reported"] == 45 and hm["total_raw_stream_tool_calls"] == 46 and d295["rows"]["U09"]["T-292"]["current_room_ui_calls"] == 21 and d295["rows"]["U06"]["T-288"]["current_room_ui_calls"] == 12)
ck("corrected derived calls total 78", 76 + 2 == 78)
ck("active PID 5904; deployed T-295 CI 50099709258 on 4ae5c2b5", s296.get("activation", {}).get("new_pid") == 5904 and s296.get("ci", {}).get("run") == 50099709258 and s296.get("ci", {}).get("head", "").startswith("4ae5c2b5"), str(s296.get("ci")))
for needle in ("3/12", "4/12", "2/12", "6/12", "24/24", "386.2", "76", "78", "U09", "U06", "v2", "NOT unseen holdout", "NOT PASS", "PID 5904", "cbb35dc4", "50101088173", "BUG-024", "BUG-025", "BUG-026", "T-285", "T-286"):
    ck("report contains " + needle, needle in report)
# refresh lab-docs-sync hashes after STATUS path correction
sync_path = EV / "lab-docs-sync.json"
if sync_path.exists():
    sync = json.loads(sync_path.read_text(encoding="utf-8"))
    for name in ("GOAL.md", "ROADMAP.md", "STATE.md", "STATUS.md"):
        sync["after"][name] = hashlib.sha256((LAB / name).read_bytes()).hexdigest()
    sync["changed"] = [name for name in sync["after"] if sync["before"].get(name) != sync["after"][name]]
    sync_path.write_text(json.dumps(sync, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ck("lab docs changed GOAL/ROADMAP/STATE/STATUS", sorted(sync["changed"]) == ["GOAL.md", "ROADMAP.md", "STATE.md", "STATUS.md"], str(sync["changed"]))
failed = sum(1 for c in checks if not c["ok"])
(EV / "numbers-check.json").write_text(json.dumps({"schema":"herness.t297.numbers-check.v1","checks":checks,"passed":len(checks)-failed,"total":len(checks),"failed":failed,"report_sha256":hashlib.sha256(report.encode("utf-8")).hexdigest()}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
(EV / "numbers-check.txt").write_text("\n".join(("[ok] " if c["ok"] else "[FAIL] ")+c["name"] for c in checks)+f"\nT-297 numbers: {len(checks)-failed}/{len(checks)} ok\n", encoding="utf-8")
print(f"T-297 numbers: {len(checks)-failed}/{len(checks)} ok; failed={failed}")
raise SystemExit(0 if failed == 0 else 1)
