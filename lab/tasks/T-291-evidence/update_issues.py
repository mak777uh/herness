from pathlib import Path
p = Path(r"C:\111\herness-lab\ISSUES.md")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "## BUG-024 — P0: runtime PASS/ok on raw protocol fragments (false ready), EXTERNAL-USE-1 dev U03/U04",
    "## BUG-024 — P0: runtime PASS/ok on raw protocol fragments (false ready), EXTERNAL-USE-1 dev U03/U04 — CLOSED (production host finalization active 17.12.2026)",
)
s = s.replace(
    "- **BUG-024 (P0, OPEN):**",
    "- **BUG-024 (P0, CLOSED — host finalization live 17.12.2026):**",
)
note = "- **T-290/T-291 close (17.12.2026):** T-290 host finalization guard (commit b2161565 + CI-fix d4e540f9) rejects raw DSML/tool-command fragments: T-288 U03/U04 PASS/ok -> FAIL/error PROTOCOL_FRAGMENT, U01/U05 remain PASS/ok; exact raw fixtures; tests t290 12/12, test_accept 41/41, test_contracts 91/91. T-291 active room_ui restarted under active-guard PID 7124 -> 9624 on 8791 with --orphan-recovery and HERNESS_ORPHAN_RECOVERY=1; HTTP /history 200, / 200; root fast rc0; lead-cycle ok=true failures=[]; startup hook summary orphan recovery: recovered=0, skipped=1; active pending intake + history hashes unchanged; warm daemon 26260/qemu 9900 untouched; GUI 31092 alive. BUG-024 closed for active /ask host-finalization path. Residual: sealed core-rs/src/loopmod.rs and bin/accept.py unchanged (W03/E-0207 + canonical pin intact); direct accept.check on legacy journals remains PASS in isolation; host finalization is authoritative. Full core-loopmod change requires a legitimate sealed successor prereg; not done. No new LLM/ask during activation. Evidence: lab/tasks/T-291-evidence/ and lab/tasks/T-290-evidence/."
if "**T-290/T-291 close" not in s:
    s = s.rstrip() + "\n" + note + "\n"
p.write_text(s, encoding="utf-8")
print("ISSUES updated")
