# T-420 — Build/room integrity (slice 1)

**Verdict: PARTIAL** (herness commit `2f38f414`, `bin/build_room.py`). Done: stamp_fresh now hashes ALL manifest copy inputs (CLAIMS.md, NOT-CLAIMED.md, README.md, docs, lab/failures, runs/dump, history/gitlog.txt) + image + manifest, missing input fail-closed; check() normalizes leading `./` without corrupting dotfiles; rejects unexpected extra files in image not listed in manifest copy. NOT done: accept-run.ps1 stale-journal check before side effects, wsl argv quoting / unique per-run dirs, first-journal-remove check in caller. No sealed loopmod/accept touched.

## Implemented (bin/build_room.py)
- `stamp_fresh()`: derives sources from manifest `copy` keys (+ image/manifest; verify only when host path exists) instead of hardcoded list `("core-rs/acc.img","README.md","lab/room.json","docs")`; missing manifest input → returns False (stale).
- `check()`: sha256sum paths normalized by replacing backslashes and stripping only repeated `./` prefixes (`while rel.startswith("./"): rel = rel[2:]`) — fixes `.env`→`env` / `../` corruption from `lstrip("./")`; expected image path set collected from manifest copy; any image file key not in manifest copy → problem «в образе лишний файл вне манифеста: <path>», returns 1 (stale extra files rejected).

## Evidence (lab/tasks/T-420-evidence)
- `test_t420_build_room.py` + `unittest-t420-build-room.log`: **2 passed** rc0 (stamp_fresh fresh after all inputs; touching CLAIMS.md / history/gitlog.txt / runs/dump invalidates; missing NOT-CLAIMED.md → stale; check with `.env` extra → rc1 «лишний файл вне манифеста», without extra → rc0).
- `build_room.py --stamp-fresh` on real root rc 0 (existing stamp fresh).
- `py_compile bin/build_room.py` rc0.

## Limitations
- accept-run.ps1 changes (fail stale before side effects) NOT made — sealed/read-only scope; rely on build_room.stamp_fresh.
- wsl argv quoting/unique per-run dirs and first-journal-remove checks NOT done in this slice.
- No full WSL image check (requires room; not run).
