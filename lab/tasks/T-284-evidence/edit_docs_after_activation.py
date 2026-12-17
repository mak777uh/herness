from pathlib import Path

issues = Path(r"C:\111\herness-lab\ISSUES.md")
text = issues.read_text(encoding="utf-8")
lines = text.splitlines()
idx = next(i for i, line in enumerate(lines) if line.startswith("| BUG-014 |"))
old = lines[idx]
new = ("| BUG-014 | P0 | Активный «шалом» 17:38:46 → UNKNOWN через 458,1 с, raw пуст, «Не получилось выполнить задачу…»; intake не перемещён | intake/T-20261215T173846-aa9b010f.json; runs/accept/stream.jsonl (done UNKNOWN 458100ms, first_feedback 152ms); room-ui аудит: warm daemon 17:38:53, **GUI перезапущен деплоем BUG-010 в 17:39:19 (30052→29892) во время прогона** → воркер умер, accept-run осиротел; 17:46:25 done | task-37/56/57; room-ui b91423d; T-280/T-281/T-284 | **CLOSED (production hook active 17.12.2026)** — active room_ui PID 7124 с --orphan-recovery + HERNESS_ORPHAN_RECOVERY=1 под active guard (worker [], detect []); startup summary recovered=0 skipped=1; T-280 backend/T-281 hook in active root; старый pending intake T-20261215T173846-aa9b010f не тронут (stream.run_start.id T-20261217... не совпадает; owner instruction — активный прогон владельца не трогать); health/root deep/lead OK; rollback: restart room_ui без flag/env. | Наблюдать новые orphan; старый intake не трогать без owner. |")
lines[idx] = new
text = "\n".join(lines) + "\n"
note = """

## T-284 — BUG-014 production hook activation (17.12.2026; owner decision 17:16)

- Owner authorized activating `HERNESS_ORPHAN_RECOVERY=1` / `--orphan-recovery` on active root/GUI under active guard. Before activation: active room_ui PID 32508 (started 15.12), GUI PID 31092, active guard worker []/detect [], stream last `done PASS` 7.4s (no active worker), only legacy pending intake T-20261215T173846-aa9b010f (sha 098fe9eb…), history sha e5c10f37….
- Activated at 17:26–17:28 MSK by restarting active room_ui (old PID 32508 → 16144 → 29972 → final **7124**). Final command: `C:\\Users\\Admin\\AppData\\Local\\Programs\\Python\\Python313\\python.exe -u C:\\111\\herness\\bin\\room_ui.py --port 8791 --orphan-recovery`; env `HERNESS_ORPHAN_RECOVERY=1`; process logs `lab/tasks/T-284-evidence/active-room-ui-v3.out.txt`: warmth ready (daemon 6248) → **`orphan recovery: recovered=0, skipped=1`** → окно 8791.
- Fixed T-281 summary-only bug discovered during activation: `run_orphan_recovery_hook` returned `recover_orphans` dict without `enabled`, so startup summary was not printed; added `result["enabled"]=True` in `bin/room_ui.py`; T-281 tests 10/10 (assert enabled true); final restart printed summary. Hook recovery semantics unchanged.
- Verification: active guard remained worker []/detect []; old pending intake and history hashes **unchanged** before/after (pending intake not moved because exact stream.run_start.id does not match; owner instruction not to touch active owner run); no ledger line; no new LLM/QEMU ask; port 8791 PID 7124; GUI PID 31092 alive; HTTP /history 200, / 200; root deep rc0 (709ms, stamp saved), root fast rc0 (96ms cached); `lead_cycle --no-write --json` ok true, failures []/warnings []; no active ask.
- Rollback: stop PID 7124 and restart the same room_ui command **without** `--orphan-recovery` and without `HERNESS_ORPHAN_RECOVERY=1` (then health checks). Activation is process-invocation config (flag/env), no user/system env or code default change. Future restarts must include the same flag/env to keep hook active. Legacy active intake untouched; do not delete/re-run it without owner action.
"""
if "## T-284 — BUG-014 production hook activation" not in text:
    text = text.rstrip() + note
issues.write_text(text, encoding="utf-8")

roadmap = Path(r"C:\111\herness-lab\ROADMAP.md")
rt = roadmap.read_text(encoding="utf-8")
old_done = "T-280/T-281 BUG-014 orphan backend + opt-in room_ui hook (default off; production open); T-282 OPT-025 observation (extra model tool round, not regression)."
new_done = "T-280/T-281 BUG-014 orphan backend + opt-in room_ui hook; T-282 OPT-025 observation (extra model tool round, not regression); T-283 ISSUES audit (BUG-003/006 closed; 007/009 open gaps); T-284 production hook activated on active room_ui (PID 7124, --orphan-recovery + HERNESS_ORPHAN_RECOVERY=1; startup summary recovered=0 skipped=1)."
assert rt.count(old_done) == 1
rt = rt.replace(old_done, new_done)
old_item = "4. **BUG-014 production OPEN** — T-280 orphan-recovery backend + T-281 opt-in room_ui startup hook (env/flag, default off) готовы и temp-tested; активация/проверка на active root не выполнена, owner-gated; orphan-recovery/active intake не трогать без owner-guard; recovery task-59 — первый P1 после P0."
new_item = "4. **BUG-014 production CLOSED (17.12.2026)** — T-280 backend + T-281 opt-in room_ui hook активированы на active room_ui PID 7124 (`--orphan-recovery` + `HERNESS_ORPHAN_RECOVERY=1`) под active guard; startup summary `recovered=0, skipped=1`; health/root deep/lead OK; старый pending intake T-20261215T173846-aa9b010f не тронут (stream id не совпадает; owner instruction), rollback — restart без flag/env. Recovery task-59 — первый P1 после P0."
assert rt.count(old_item) == 1
rt = rt.replace(old_item, new_item)
roadmap.write_text(rt, encoding="utf-8")
print("T-284 docs updated")
