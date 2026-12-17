from pathlib import Path
p = Path(r"C:\111\herness-lab\ISSUES.md")
s = p.read_text(encoding="utf-8")
needle = "- **T-295 close (17.12.2026):**"
note = "- **T-296 production activation (17.12.2026):** active room_ui 8791 restarted under free active-guard PID 9624 -> **5904** with `--orphan-recovery`, `HERNESS_ORPHAN_RECOVERY=1`, `HERNESS_WARM_PRESTART=1`; HTTP `/history`/`/` 200; startup hook `orphan recovery: recovered=0, skipped=1`; active pending intake/history hashes unchanged; GUI 31092 alive; new warm daemon 18520/qemu 8456 ready; lead_cycle ok=true, root fast rc0 after deep stamp heal. T-295 host calls-metric fix now live for future /ask (U09/U06 derived calls 21/12); no new LLM/ask was issued; raw T-288/T-292 rows remain frozen. Rollback recorded in lab/tasks/T-296-evidence/REPORT.md. Prestart preflight logged `build_room --check rc=1 — первый ask проверит снова` (nonfatal, no ask performed)."
if "**T-296 production activation" not in s:
    if needle in s:
        idx = s.index(needle)
        end = s.find("\n", idx)
        if end == -1:
            s = s.rstrip() + "\n" + note + "\n"
        else:
            s = s[:end+1] + note + "\n" + s[end+1:]
    else:
        s = s.rstrip() + "\n" + note + "\n"
p.write_text(s, encoding="utf-8")
print("ISSUES updated")
