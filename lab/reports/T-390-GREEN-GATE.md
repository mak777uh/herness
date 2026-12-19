# T-390 / P0 green gate — broken refs, external-evidence manifest, UI source snapshots, gates rerun

**Status: PASS for T-390 scope; docs/evidence-only changes; no product runtime changes, no gate weakening, no invented links.** Lead owns T-379 board archive (47d1d977 / 2581ee6e; board now 247,677 bytes); **this task did not modify lab/tasks/board.json or lab/tasks/archive/**. T-369 (reproducible UI source snapshots) is merged here.

## What was fixed

### 1. Broken links / absolute paths — pointers.py 0
- lab/reports/T-361-SUBTREE-ASSIGNMENT-S1.md: absolute Windows links replaced with correct repo-relative links ../../docs/SUBTREE-ASSIGNMENT-S1.md / ../../docs/SUBTREE-ASSIGNMENT-R0.md.
- lab/reports/T-385-LEAD-DEPLOY-VERIFY.md: non-repo local backup/temp template paths made explicit prose (not fake links; backup/template not in git).
- docs/audits/HERNESS-AGENT-CONTOUR-INBOX-R1-20261219.md: knowledge:// external link described as external (not a markdown link); unresolved UI/runtime paths (src/gtd.rs, src/app.rs, data/gtd.json) explained as external UI-repo/runtime paths, no backticked dead tokens.
- docs/audits/HERNESS-INBOX-R2-20261219.md, docs/AGENT-ENV-SYSTEM-AUDIT-TRIAGE-20261219.md, docs/audits/HERNESS-SYSTEM-AUDIT-2026-12-19.md, docs/audits/HERNESS-UI-CODE-REVIEW-20261219.md: unresolved references converted to plain explanatory text; removed raw T-361 paths replaced by external-evidence-manifest references. Audit substance/claims not rewritten, only link presentation made honest.
- python bin/pointers.py --check → **проблем: 0** (pointers-after-3.log). No ratchet baseline edited/relaxed.

### 2. External evidence manifest — no proof deleted
- lab/tasks/T-390-evidence/external-evidence-manifest.json (`herness.external-evidence.r1`) records original paths, byte sizes, SHA-256, removal commit and the remaining compressed screenshot + SHA for every removed >1 MiB raw:
  - T-361 task-chooser raw 1,372,901 B sha `ac06ff16…` → compressed screen sha `daea431f…` (lead removal c7a3c64f);
  - T-361 tree-chooser raw 1,267,871 B sha `b2215d9a…` → compressed screen sha `4e0b4315…` (lead removal c7a3c64f);
  - T-357 inbox-note raw 1,146,652 B sha `a7c5b40b…` → compressed screen sha `28815fa0…` (6df93b3c);
  - T-385 confirm-delete-schedule raw 1,117,538 B sha `aa98911d…` → compressed screen sha `18921415…` (removed here; screen remains).
- All compressed screens exist; raw originals remain recoverable from git history in their removed commits; no binary raw stored in active tree. T-385 evidence still has all readable screenshots; only the oversized raw was removed.
- `large files gate: 0 problems in current tree (lead T-379 already shrank board to 247,677 B; T-379 untouched here).

### 3. Reproducible UI source snapshots (merged T-369) — from local archived herness-ui-rs
- lab/tasks/T-390-evidence/ui-snapshots/: immutable git archive source zips (src/ tests/ Cargo.toml Cargo.lock README.md) for **7 commits**: e338bc5 (T-350), 691df88 (T-354), 7ad5975 (T-355), 67ffc3e (T-357), 1112531 (T-361), 3c943c7 (T-360), c8e2a7f (T-385).
- manifest.json records full commit/parent, subject, archive bytes and SHA-256; all 7 zip hashes verified (ui zips ok True 7). README.md explains verification. Remote UI repo is archived/403; snapshots provide portable source. No keys/secrets/binaries/data included; no behavior change.
- Note: T-360 app.rs hunks were concurrently landed in 1112531; both 1112531 and 3c943c7 snapshots included.

## Gates rerun (gates --profile auto`)

- Baseline before fixes (gates-auto-before.log): exit 1; pointer 15 broken + 1 exists_elsewhere; links 23; big-files 2 (T-385 raw 1,117,538 B, board 1,133,995 B); claims-verify failed locally because `python resolved to WindowsApps stub; runs index local artifact; N/A journals. (Claims with real Python PATH: 0 problems; local runs index failure is caused by ignored local runs/accept/journal.bin`, not by tracked tree.)
- After fixes on working tree (gates-auto-postfix.log): only `индекс прогонов` fails because local ignored runs/accept/journal.bin has no index; **big-files 0, links pass, claims-verify 0, pointers 0**. Local runs/ are untracked runtime artifacts; do not delete user/agent runtime logs to force a gate.
- **Clean clone/worktree gate** (no local runs artifacts; same committed HEAD, PATH includes real Python): see gates-auto-clean.log in evidence; authoritative result recorded there. N/A gates are named explicitly, not called green (clean clone has no runs/accept/*.bin).
- CI conclusion is a separate axis; no claim of CI green until run checked.

## Evidence

- lab/reports/T-390-GREEN-GATE.md/.json; lab/tasks/T-390-evidence/: external-evidence-manifest.json, ui-snapshots/ (7 zips + manifest + README), gates-auto-before.log, gates-auto-postfix.log, gates-auto-clean.log, pointers-after-*.log.
- Pointer gate 0; no board/archive changes from this task; no active prod/root touched; no gate weakened; no invented links; no new powers/agents/network; T-347/T-355/T-357/T-360/T-361/T-385 behavior unchanged. T-379 remains lead's scope.
