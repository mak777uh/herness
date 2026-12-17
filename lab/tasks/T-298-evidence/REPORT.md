# T-298 — v0.2.2 release candidate dry-run (runtime d3220c8c + UI ui-v0.2.6; no publish/tag)

**Verdict: PASS — RC built and verified in lab release/out; owner-facing notes draft written; no tag, no GitHub Release, no `verify_release` public run, no active/GUI calls/LLM, no raw/bank/sealed changes.** The build exposed two tooling issues (UI assets moved to main repo; active room image was stale vs runtime docs) and one payload cleanup issue; all were handled in the lab helper and the candidate was built/tested.

## Candidate

- Output: `C:\111\herness-lab\release\out\full-0.2.2` (outside repo; no publish).
- Bundle: `herness-v0.2.2-windows-x64.zip` — **48,161,182 bytes**, SHA256 **`d31d3e56981769f89ba8a643c3e472e14f24fbb4fde27909611588ea1e145089`**.
- Assets: `install.ps1` `e493884a…d72dc5`, `BUILD_INFO.txt` `a9debbb0…3eb399`, `herness-ui.exe` `ec6705e0…1777ea`, `herness-cli.exe` `98f3d903…fc65`; `SHA256SUMS.txt` contains all five.
- `BUILD_INFO.txt`: runtime commit **d3220c8c5f80e4a46473201544d650ede49f6f0f**, runtime CI **50103232687 (gates) success**; UI release **ui-v0.2.6**, UI commit **0a38879234d5a839e594c039301c85b379869df1**; built 2026-12-17 17:00:20 UTC.
- Composition: zip **8,591 entries**, no forbidden files (`intake`, `.git`, `logs`, `home`, `work`, `__pycache__`, `.pyc`, secrets, `runs/accept`, `acc.img.lkg`); zip includes runtime + `herness-ui.exe` + `herness-cli.exe` + `install.ps1`. Zip runtime `room_ui.py`, `telemetry.py`, `answer_finalization.py` match commit d3220c8c; top-level UI hashes match ui-v0.2.6 released assets (`sha256` in `assets-verify.json`).
- Notes draft: `notes.md` in output and `release-notes-draft.md` in evidence; generated generic notes preserved as `notes.generated.md`. Format follows `docs/RELEASE-FORMAT.md`: title, build/compare, Главное, Исправлено, Изменено, Установка, Проверка, Ограничения, Что дальше. Limitations include **M1 accepted provider-bound NOT PASS**, **T-286 first recovery slice host-level NOT deployed**, **T-285/E-0212 stopped**, **EXTERNAL-USE-1 v2 future bank NOT run/not unseen**, **BUG-007/BUG-009 open**; public-installer verification stated as **not performed** (dry-run).

## Tooling fixes (lab helper `C:\111\herness-lab\release\make_bundle.ps1`; not a repo code change)

1. **UI source migration.** Helper downloaded UI from archived `mak777uh/herness-ui`. Patched to prefer main repo `mak777uh/herness` with normalized `ui-vX.Y.Z` tag and retain archived-repo fallback; UI commit lookup now falls back from `C:\111\herness-ui-rs` to the runtime repo. Downloaded `herness-ui-v0.2.6-windows-x64.zip` (5,129,333 bytes; SHA256 `94e5a2f9…a240`) from main repo `ui-v0.2.6`; UI commit resolved `0a38879`.
2. **Stale active room image.** First build correctly failed at staged `build_room.py --check`: 2 of 256 docs differ from active core-rs/acc.img — `AGENT-GUIDE.md` and `RECOVERY.md` (active image older than commit docs). Did not touch active root. Added `-RebuildRoom`: rebuilds `acc.img` from staged runtime/commit (`build_room.py --build`) inside temp; active core-rs/acc.img mtime remains 19:25:47; PID 5904 alive; active guard ok. Fresh staged image check: 488 files/488 hashes, docs 0 mismatch, `образ совпадает с манифестом`.
3. **Release payload hygiene.** `build_room.py` verification writes `runs/accept/room-check.ok`, `acc.img.lkg`, and Python `__pycache__`; helper now removes these from staged runtime before zip (first successful build was rejected by helper's forbidden-file check on bin/__pycache__/active_guard.cpython-313.pyc; final zip clean). No `acc.img.lkg` in bundle; no `runs/accept`.
4. Helper current SHA256: `9cf3d4da…aeebb9`; copy `make_bundle-after.ps1`. No tag/release/publish path executed (`-Publish` not used).

## Build / install / test facts

- Helper build log (`build.log`): `build_room.py --build` + `--check` PASS; `zip: 8591 записей; запрещённых нет`; clean install `install.ps1` rc0; installed-copy `herness-cli --check --deep` rc0, `readiness: deep 3668 ms`.
- Independent verification (`verify_rc.ps1`, separate temp `t298-rc-verify-20261217-200348`): install 1 rc0; deep 1 rc0; inject temp intake/t298-preserve-marker.txt; install 2 (update) rc0; marker preserved `True`; deep 2 rc0; UI/cli present. No active root touched.
- Fresh temp evidence referenced by assignment: E2E `20261217-184437` **3/3 PASS**, calls 1/1/1, seconds 3.4/5.9/5.7, strict count 44; rough-10 `20261217-194234` **9 PASS + 1 accepted blocked** (`r-missing-file`, global FAIL/blocked, rubric accepted), PASS calls1, blocked calls2, 3.0–8.5s, no false-ready/UNKNOWN/stall. T-298 made **no new LLM/ask** calls.
- Assets/numbers verifier: 31/31 (assets-verify.json and assets-verify.txt); independent install log `independent-verify.txt`; helper build log `build.log`; initial mismatch diagnostic `docs-mismatch.txt`; stage rebuild/check logs.
- Not published/verifed public: `git tag -l v0.2.2` empty; `gh release view v0.2.2` → `release not found`; `verify_release.ps1` not run. This is a dry-run candidate, not a released version.

## Residual / boundaries

- Candidate is built/tested locally only; publishing requires a separate release gate and public-asset `verify_release`; no tag/Release created. Notes draft says so explicitly and contains no `verify-fact` placeholder.
- Active root prestart `build_room --check rc=1` warning (from T-296) remains; release candidate's stage image was rebuilt and passes; T-298 did not alter active root image, active process/GUI, intake/history, raw/bank/sealed files, or product repo code. No release/active/GUI calls.

Evidence: `REPORT.md`, `summary.json`, `build.log`, `independent-verify.txt`, assets-verify.json and assets-verify.txt, `release-notes-draft.md`, `notes.generated.md`, `make_bundle-after.ps1`, `verify_rc.ps1`, `verify_assets.py`, `docs-mismatch.txt`, `stage-room-build.log`, `stage-room-check-after-build.log`.
