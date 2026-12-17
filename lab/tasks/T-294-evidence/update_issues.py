from pathlib import Path
p = Path(r"C:\111\herness-lab\ISSUES.md")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "## BUG-025 — P1: EXTERNAL-USE-1 bank path mismatch (`/mnt/STATUS.md` absent; actual `/mnt/docs/STATUS.md`)",
    "## BUG-025 — P1: EXTERNAL-USE-1 bank path mismatch (`/mnt/STATUS.md` absent; actual `/mnt/docs/STATUS.md`) — CLOSED (v2 future-pilot bank, 17.12.2026)",
)
s = s.replace(
    "- **BUG-025 (P1, OPEN):**",
    "- **BUG-025 (P1, CLOSED — fixture fixed in v2 future-pilot bank, 17.12.2026):**",
)
note = "- **T-294 close (17.12.2026):** audited T-287 bank against actual `lab/room.json` copy destinations: 3 unexpected missing entries only U08/U09/U12 `/mnt/STATUS.md` -> actual `/mnt/docs/STATUS.md`; 3 intended missing entries preserved (U03 `/mnt/parts/VecDHT/README.md`, U09 `/mnt/lab/ISSUES.md` + `/mnt/lab/tasks/board.json`). Created versioned `lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json` + `.md`: v1 T-287 bank sha `50f7f4c4…` untouched; v2 preserves `v1_frozen` originals/provenance and corrects only U08/U09/U12 text+expected_files; U09 lab expected_missing unchanged. v2 `run_plan` is `not_run_corrected_v2_future_pilot` (0 live calls), explicitly future pilot only and NOT unseen holdout; T-288/T-292 raw manifests 60 files each unchanged. Actual-room precondition verifier `lab/tasks/T-294-evidence/verify_v2.py` passes 26/26 (path audit + raw T-292 S10_NOT_FOUND confirmation + frozen integrity), replacing local-snapshot-only check. No LLM rerun, no active/GUI/history changes. Residual: U09 lab sources remain intentionally absent; v2 is not executed/validated live. Evidence: `lab/tasks/T-294-evidence/`."
if "**T-294 close" not in s:
    s = s.rstrip() + "\n" + note + "\n"
p.write_text(s, encoding="utf-8")
print("ISSUES updated")
