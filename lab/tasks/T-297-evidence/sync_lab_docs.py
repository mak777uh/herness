"""T-297 docs-only reconciliation of durable lab GOAL/ROADMAP/STATE + new lab STATUS."""
from __future__ import annotations
import hashlib, json
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\111\herness")
LAB = Path(r"C:\111\herness-lab")
EV = Path(__file__).resolve().parent
EV.mkdir(parents=True, exist_ok=True)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


before = {name: sha(LAB / name) for name in ("GOAL.md", "ROADMAP.md", "STATE.md", "STATUS.md")}
now = "2026-12-17"

goal_path = LAB / "GOAL.md"
goal = goal_path.read_text(encoding="utf-8")
goal_block = f"""
## Owner decisions & EXTERNAL-USE-1 final (T-297, {now})

**Актуально; заменяет устаревшие формулировки в исторических снимках ниже.**
- **M1 — принят как provider-bound предел** (owner decision 17.12.2026 17:16): известное ограничение, **M1 НЕ PASS**; новые ресурсы на порог не тратить; G2/E-0195 отражает ограничение, не подменять приёмку.
- **BUG-014 CLOSED (production hook active)** — T-284 activated `--orphan-recovery` + `HERNESS_ORPHAN_RECOVERY=1`; current active room_ui **PID 5904** (T-296), startup hook `orphan recovery: recovered=0, skipped=1`; active legacy intake не удалён/не повторён; rollback documented.
- **T-285 / E-0212 STOPPED** — 4 dev asks; B1 5/10 host-valid slots, B5 0/10; 0/2 accepted; 3 truncated; caps respected; dev/post-hoc only, not held-out/rollout; E-0212 closed.
- **T-286 — first bounded recovery slice is host-level only and NOT deployed**: recovery launcher foundation (L0/L1/L2 decision, safe-mode/LKG/watchdog/owner-hint checks) + temp tests; remaining slices (real outer launcher/UI integration, Task Scheduler/service, signed LKG, immutable audit, live fault + active/G1 acceptance) not started.
- **EXTERNAL-USE-1 final (T-287…T-297):** 12 history questions (6 dev / 6 holdout); accepted without owner edit **3/12** (U01; U07,U11), partial **1/12** (U05), yes+partial 4/12; **false_ready 2** both dev pre-fix (U03,U04; fixed host finalization, BUG-024); **honest stops 6**; quotes **24/24**, false source binding **0**; reported calls **76** (corrected derived **78** after BUG-026: U09 21 vs 20, U06 12 vs 11), seconds **386.2**. Holdout path contamination U08/U09/U12 (`/mnt/STATUS.md` absent; actual `/mnt/docs/STATUS.md`) -> BUG-025; v2 corrected bank is **future pilot only, NOT unseen holdout**, 0 live runs. No impact/rollout/release/M1 claim; single-reviewer caveat.
- **Active/current:** active room_ui **PID 5904** on 8791, T-295 calls-metric host fix live; HEAD **cbb35dc4**, gates CI **50101088173 success** (T-296); root fast/lead OK; prestart preflight `build_room --check rc=1` nonfatal warning; warm 18520/qemu 8456. T-297 docs-only; repo `docs/STATUS.md` is a frozen snapshot source and was not rewritten.
"""
if "## Owner decisions & EXTERNAL-USE-1 final (T-297" not in goal:
    first, sep, rest = goal.partition("\n")
    goal = first + "\n" + goal_block + "\n" + rest
    goal_path.write_text(goal, encoding="utf-8")

road_path = LAB / "ROADMAP.md"
road = road_path.read_text(encoding="utf-8")
road = road.replace("(обновлено 17.12.2026 после T-283)", "(обновлено 17.12.2026 после T-297)")
lines = road.splitlines()
out = []
inserted = False
for line in lines:
    if line.startswith("## Волна 0 — сейчас (P0)") and not inserted:
        out.append("## Reconciliation 17.12.2026 (T-297) — актуально выше исторических волн")
        out.append("")
        out.append("- **M1 — provider-bound предел принят владельцем (17.12.2026 17:16): M1 НЕ PASS**; новые микроправки/ресурсы на порог не тратить; G2/E-0195 только отражает ограничение.")
        out.append("- **BUG-014 CLOSED**, hook active; **T-285 E-0212 STOPPED** (0/2 accepted, 3 truncated); **T-286 first recovery slice host-level only, NOT deployed** (remaining slices listed in `docs/RECOVERY.md`; launcher foundation tested only temp).")
        out.append("- **EXTERNAL-USE-1 final (T-287…T-297):** accepted yes 3/12 (dev U01; holdout U07,U11), partial 1/12 (U05), false_ready 2 (dev U03/U04 pre-fix, BUG-024 fixed host finalization), honest stops 6, quotes 24/24; holdout path contamination U08/U09/U12 (BUG-025; v2 future-only not unseen); BUG-026 calls corrected U09 21/U06 12. No impact/rollout/release claim; single-reviewer caveat; report `lab/reports/EXTERNAL-USE-1-FINAL-REPORT.md`.")
        out.append("- **Active/HEAD:** active room_ui PID **5904** (T-296; hook preserved; T-295 host calls fix live); HEAD **cbb35dc4**, gates CI **50101088173 success**; root fast/lead OK; warm 18520/qemu 8456; prestart preflight rc1 nonfatal warning. T-297 docs only.")
        out.append("")
        out.append(line)
        inserted = True
        continue
    if line.startswith("1. **M1 ≤4 с / G2 E-0195"):
        line = "1. **M1 — provider-bound предел принят владельцем (17.12.2026 17:16), НЕ PASS.** Известное ограничение; новые микроправки/ресурсы на порог не тратить; G2/E-0195 отражает ограничение, не подменять приёмку. E-0209/E-0210: provider/rounds-bound / low-effort no signal; default/threshold не менять."
    elif line.startswith("3. **Владелец как первый пользователь"):
        line = "3. **EXTERNAL-USE-1 — выполнено/синтезировано (T-287…T-297).** 12 вопросов: accepted без правки 3/12, partial 1/12, false_ready 2 (dev pre-fix, исправлено host finalization), honest stops 6, quotes 24/24, calls 76 reported (derived 78 после BUG-026), seconds 386.2; holdout path contamination U08/U09/U12 (BUG-025; v2 future-only, not unseen); impact/rollout/release НЕ заявлены; single-reviewer caveat. Отчёт: `lab/reports/EXTERNAL-USE-1-FINAL-REPORT.md`."
    elif line.startswith("4. **BUG-014 production CLOSED"):
        line = "4. **BUG-014 production CLOSED** — orphan hook активирован T-284 и сохранён; current active room_ui **PID 5904** (T-296), `--orphan-recovery` + `HERNESS_ORPHAN_RECOVERY=1`; startup hook `recovered=0, skipped=1`; active legacy intake не тронут; rollback documented. T-286 first recovery slice — host-level only, NOT deployed."
    elif line.startswith("5. **CI/root:"):
        line = "5. **CI/root:** HEAD **cbb35dc4**, gates CI **50101088173 success** (T-296); active PID 5904; root fast rc0 / lead_cycle ok=true; prestart preflight `build_room --check rc=1` (nonfatal; no ask); T-297 docs-only, repo `docs/STATUS.md` frozen snapshot untouched."
    elif line.startswith("- **task-59 (D-83) recovery**"):
        line = "- **task-59 (D-83) recovery** — T-286 delivered first bounded **host-only** slice (`core/recovery_launcher.py`, `bin/recovery_launcher.py`: L0/L1/L2 decision, safe-mode/LKG/watchdog/extension checks; 18/18 temp + regressions), **NOT deployed**. Remaining: real outer launcher/UI integration, Windows Task Scheduler/service+protected state, signed staged LKG, immutable audit/trust boundary, live QEMU/room fault + active/G1/owner acceptance (`docs/RECOVERY.md` §11)."
    out.append(line)
road = "\n".join(out) + "\n"
road_path.write_text(road, encoding="utf-8")

state_path = LAB / "STATE.md"
state = state_path.read_text(encoding="utf-8")
state_block = f"""
## T-297 / EXTERNAL-USE-1 final + owner decisions ({now} ~19:40 МСК) — newest snapshot, above older snapshots

- **Head/CI:** HEAD `cbb35dc4` (T-296); gates CI **50101088173** success. T-297 modifies docs/report only; no LLM calls, no raw/code/runtime/active changes; repo `docs/STATUS.md` is a frozen snapshot source and unchanged.
- **Active:** room_ui PID **5904** on 8791 (`--orphan-recovery`, `HERNESS_ORPHAN_RECOVERY=1`, `HERNESS_WARM_PRESTART=1`); startup hook `orphan recovery: recovered=0, skipped=1`; active pending intake `098fe9eb…` + history `e5c10f37…` unchanged; GUI 31092 alive; warm 18520/QEMU 8456 ready; root fast/lead OK. Prestart preflight `build_room --check rc=1` nonfatal warning; no new ask.
- **Owner decisions:** **M1 accepted as provider-bound limit, NOT PASS** (no new micro-optimizations; G2/E-0195 limitation only). **BUG-014 CLOSED** (T-284 hook, active PID 5904). **T-285/E-0212 STOPPED** (4 dev ask; B1 5/10, B5 0/10; 0/2 accepted; caps respected; dev/post-hoc only). **T-286 first recovery slice host-level only, NOT deployed** (T-286 tests; remaining slices not started). **EXTERNAL-USE-1 final** below; **T-294 v2 bank future-only, not unseen holdout**.
- **EXTERNAL-USE-1 final (T-287…T-297):** 6 dev + 6 holdout; **accepted without owner edit 3/12** (U01; U07,U11), **partial 1/12** (U05), no 8; yes+partial 4/12; **false_ready 2** both dev pre-fix (U03,U04; BUG-024 fixed host finalization, live PID 5904); **honest stops 6** (U02,U06,U08,U09,U10,U12); quotes **24/24** (dev 13/13 + holdout 11/11), false source binding **0**; reported calls **76** (dev31+holdout45; **corrected derived 78** due BUG-026: U09 21 vs 20, U06 12 vs 11); seconds **386.2** (153.1+233.1); runtime PASS/ok 6, FAIL/error 4, FAIL/stalled 2. Holdout path contamination U08/U09/U12 (`/mnt/STATUS.md` absent; actual `/mnt/docs/STATUS.md`; U09 intended lab missing too) -> BUG-025; T-294 v2 corrected bank schema/sha `977e182e…`, 26/26 verifier, 0 live runs. **No impact/rollout/release/M1 claim; single-reviewer caveat.**
- **Bugs:** BUG-024 false-ready fixed host finalization (T-290, sealed loopmod/accept untouched); BUG-025 v2 future-pilot bank (T-294, v1 frozen); BUG-026 calls metric fixed host-side (T-295, live after T-296). Docs: `lab/reports/EXTERNAL-USE-1-FINAL-REPORT.md`; lab STATUS updated; GOAL/ROADMAP reconciled.
"""
if "## T-297 / EXTERNAL-USE-1 final + owner decisions" not in state:
    first, sep, rest = state.partition("\n")
    state = first + "\n" + state_block + "\n" + rest
    state_path.write_text(state, encoding="utf-8")

status_path = LAB / "STATUS.md"
status_text = """# STATUS — снимок 17.12.2026 после T-297

**(docs-only synthesis; no live calls.)**

- **Head/CI:** `cbb35dc4`; gates CI `50101088173` success (T-296). T-297 docs-only.
- **Active:** room_ui **PID 5904** on 8791, `--orphan-recovery` + `HERNESS_ORPHAN_RECOVERY=1` + `HERNESS_WARM_PRESTART=1`; hook `recovered=0, skipped=1`; GUI 31092 alive; active pending intake/history unchanged; warm 18520/QEMU 8456; root/lead OK; prestart preflight rc1 nonfatal warning; no new LLM/ask.
- **M1:** accepted by owner as **provider-bound limit, NOT PASS**; no new minimal tweaks/threshold; G2/E-0195 reflects limitation.
- **BUG-014:** CLOSED (production orphan hook active since T-284; preserved in T-291/T-296).
- **T-285 / E-0212:** STOPPED (4 dev asks; B1 5/10, B5 0/10; 0/2 accepted; dev/post-hoc only).
- **T-286:** first recovery slice host-level only, **NOT deployed**; launcher foundation tests; remaining slices (real outer launcher/UI, service, signed LKG, immutable audit, live fault/assignment) not started.
- **EXTERNAL-USE-1 (T-287…T-297):** accepted without edit 3/12 (25%), partial 1/12 (8.3%), yes+partial 4/12 (33.3%), false_ready 2 (dev pre-fix; fixed BUG-024), honest stops 6, quotes 24/24, false source binding 0; reported calls 76 (corrected derived 78), seconds 386.2; single-reviewer; holdout path contamination U08/U09/U12 (BUG-025, v2 future-only not unseen); no impact/rollout/release/M1 claim.
- **Bugs:** BUG-024 closed (host finalization; sealed loopmod/accept untouched); BUG-025 closed fixture fixed in v2 future-pilot bank; BUG-026 closed host calls metric, live after T-296.
- **Report:** `C:/111/herness/reports/EXTERNAL-USE-1-FINAL-REPORT.md` (in repo: `lab/reports/EXTERNAL-USE-1-FINAL-REPORT.md`); evidence `lab/tasks/T-297-evidence/`.
"""
status_path.write_text(status_text, encoding="utf-8")

after = {name: sha(LAB / name) for name in ("GOAL.md", "ROADMAP.md", "STATE.md", "STATUS.md")}
(EV / "lab-docs-sync.json").write_text(json.dumps({
    "schema": "herness.t297.lab-docs-sync.v1", "task": "T-297",
    "lab": str(LAB), "before": before, "after": after,
    "changed": [name for name in after if before[name] != after[name]],
    "note": "Docs-only reconciliation; repo docs/STATUS.md frozen snapshot source not modified; no raw/code/runtime/active changes.",
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"changed": [name for name in after if before[name] != after[name]], "before": before, "after": after}, ensure_ascii=False, indent=2))
