import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-420-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-420 — Build/room integrity (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `bin/build_room.py`). Done: stamp_fresh now hashes ALL manifest copy inputs (CLAIMS.md, NOT-CLAIMED.md, README.md, docs, lab/failures, runs/dump, history/gitlog.txt) + image + manifest, missing input fail-closed; check() normalizes leading `./` without corrupting dotfiles; rejects unexpected extra files in image not listed in manifest copy. NOT done: accept-run.ps1 stale-journal check before side effects, wsl argv quoting / unique per-run dirs, first-journal-remove check in caller. No sealed loopmod/accept touched.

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
'''
rep=r'C:\111\herness\lab\reports\T-420-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-420-evidence/unittest-t420-build-room.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t420-build-room.log'))},{"kind":"file","ref":"lab/tasks/T-420-evidence/test_t420_build_room.py","sha256":sha(os.path.join(ev,'test_t420_build_room.py'))},{"kind":"file","ref":repo+"\\bin\\build_room.py","sha256":sha(repo+"\\bin\\build_room.py")},{"kind":"report","ref":"lab/reports/T-420-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Slice 1: build_room stamp_fresh covers all manifest copy inputs (missing → stale), check() safe ./ normalization (dotfiles kept) and rejects unexpected extra files; unittests 2/2 + --stamp-fresh rc0. Not done: accept-run stale fail before side effects, wsl argv quoting/unique dirs, first-journal-remove checks.","evidence":evid,"limitations":"PARTIAL: accept-run.ps1 and wsl quoting/unique-dir/journal-remove not changed; no WSL full check; build_room only.","ui_evidence":"Backend build/room integrity task (no UI). Evidence unittest-t420-build-room.log 2/2 + build_room.py --stamp-fresh rc0; report lab/reports/T-420-EXECUTOR.md; source C:/111/herness/bin/build_room.py.","commit":commit,"agent_impact":"no","agent_note":"build_room.py is internal build/room tooling; не влияет на агентские контракты задач/UI"}
open(r'C:\111\herness\lab\tasks\T-420-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
