"""T-294 / BUG-025: audit T-287 bank expected paths against actual lab/room.json copy destinations."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
EV.mkdir(parents=True, exist_ok=True)
BANK = ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json"
ROOM = ROOT / "lab/room.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


room = json.loads(ROOM.read_text(encoding="utf-8"))
bank = json.loads(BANK.read_text(encoding="utf-8"))


def covered(path: str) -> bool:
    if not path.startswith("/mnt/"):
        return False
    rel = path[len("/mnt/"):]
    for source, destination in room.get("copy", {}).items():
        d = str(destination).strip("/")
        if d == ".":
            if rel == source or rel.startswith(str(source).strip("/") + "/"):
                return True
        elif (ROOT / source).is_dir():
            if rel == d or rel.startswith(d + "/"):
                return True
        elif rel == d:
            return True
    return False


audit = {
    "schema": "herness.external-use-1.room-path-audit.v1",
    "task": "T-294 / BUG-025",
    "bank": str(BANK.relative_to(ROOT)).replace("\\", "/"),
    "bank_sha256": sha(BANK),
    "room_manifest": str(ROOM.relative_to(ROOT)).replace("\\", "/"),
    "room_manifest_sha256": sha(ROOM),
    "copy": room.get("copy", {}),
    "verify": room.get("verify", []),
    "mismatches": [],
    "intended_missing": [],
    "questions": {},
    "snapshot_paths": {},
}
all_expected = {}
for q in bank.get("questions", []):
    qid = q["id"]
    expected = q.get("expected_files", [])
    expected_missing = set(q.get("expected_missing_files", []))
    qa = {"expected_files": expected, "expected_missing_files": q.get("expected_missing_files", []),
          "paths": {}}
    for p in expected:
        cov = covered(p)
        rec = {"manifest_covered": cov, "expected_missing_declared": p in expected_missing}
        if cov:
            rec["status"] = "present_by_manifest"
        elif p in expected_missing:
            rec["status"] = "intended_missing_manifest_ok"
            audit["intended_missing"].append({"qid": qid, "path": p})
        else:
            suggestion = "/mnt/docs/STATUS.md" if p == "/mnt/STATUS.md" and covered("/mnt/docs/STATUS.md") else None
            rec["status"] = "UNEXPECTED_MISSING_MISMATCH"
            rec["suggested_path"] = suggestion
            audit["mismatches"].append({"qid": qid, "path": p, "suggested_path": suggestion, "reason": "not in room.json copy destinations"})
        qa["paths"][p] = rec
        all_expected.setdefault(p, []).append(qid)
    audit["questions"][qid] = qa
for p, qids in sorted(all_expected.items()):
    audit.setdefault("expected_paths", {})[p] = {"qids": qids, "manifest_covered": covered(p)}
for p in bank.get("file_snapshots_observed_local", {}):
    audit["snapshot_paths"][p] = {"manifest_covered": covered(p)}
# Raw confirmation from T-292 journals (U09/U12 read /mnt/STATUS.md -> S10_NOT_FOUND); U08 only read README before truncation.
raw_errors = {}
t292 = ROOT / "lab/tasks/T-292-evidence/per-question"
for u in ("U08", "U09", "U12"):
    p = t292 / f"journal-{u}.bin"
    err = False
    if p.is_file():
        try:
            import sys
            if str(ROOT) not in sys.path:
                sys.path.insert(0, str(ROOT))
            from bin import accept
            recs, _t, _pr = accept.parse_journal(p.read_bytes())
            evs = accept.events(recs)
            err = any(k == "tool/result" and "S10_NOT_FOUND: нет /mnt/STATUS.md" in x for k, x in evs)
        except Exception:
            err = False
    raw_errors[u] = {"journal_s10_not_found_root_status": err}
audit["raw_t292_status_errors"] = raw_errors
audit["counts"] = {
    "questions": len(bank.get("questions", [])),
    "expected_path_entries": sum(len(q.get("expected_files", [])) for q in bank.get("questions", [])),
    "unexpected_missing_mismatch_entries": len(audit["mismatches"]),
    "unexpected_missing_rows": sorted({m["qid"] for m in audit["mismatches"]}),
    "intended_missing_entries": len(audit["intended_missing"]),
    "all_other_expected_covered": True,
}
EV.joinpath("path-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = ["T-294 BUG-025 room-path audit",
         f"bank_sha256={audit['bank_sha256']}",
         f"room_manifest_sha256={audit['room_manifest_sha256']}",
         f"mismatches={audit['counts']['unexpected_missing_mismatch_entries']} rows={audit['counts']['unexpected_missing_rows']}",
         f"intended_missing={audit['counts']['intended_missing_entries']}"]
for m in audit["mismatches"]:
    lines.append(f"MISMATCH {m['qid']} {m['path']} -> {m['suggested_path']}")
lines.append("copy=" + json.dumps(room.get("copy", {}), ensure_ascii=False))
lines.append("raw_t292=" + json.dumps(raw_errors, ensure_ascii=False))
EV.joinpath("path-audit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
