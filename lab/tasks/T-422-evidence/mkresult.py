import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-422-evidence'
repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-422 — Automation truth: lead_cycle E2E selection by content/verdict/freshness; honest Check/overall

**Status: PASS (tested local slice, herness commit `{commit}`).** Lead cycle is NOT a release gate; no deploy of UI or root; files touched: `bin/lead_cycle.py`, `core/lead_cycle.py` only.

## Root cause (F-35/F-36; wide audit v2 §12.11)
- `_last_e2e(lab)` picked the newest `results/E2E-PERIODIC/*/result.json` **by file mtime only**, ignoring content: a fresh `status=ABORTED_BEFORE_TASKS` (no rows), a FAIL verdict, empty rows, or unreadable JSON would be reported as «последний …, 0.1 ч назад» with `ok=True, info`; mtime was the only freshness signal. An aborted run stored as `aborted-result.json` was invisible to the glob `result.json` altogether.
- `core.lead_cycle.summarize()` computed `ok = not failures` only: `Check(ok=False, severity="warn")` (degraded state) still produced overall OK / green exit; unknown severity fell into `infos`.
- `lead_cycle` gave no statement that it does not check the actual release channel/artifact (accepted≠integrated≠released).

## Implemented
- `bin/lead_cycle.py`:
  - `_e2e_results(lab)`: all `*/ *_result_*.json`-style ids — any `*result*.json` except `user-message`, so `aborted-result.json` is evaluated too.
  - `_e2e_file_identity(path)`: content identity — stamp (dir + `stamp` field), run identity (`run_id`/`run`/telemetry.run/trace_id), sha256 of file, path; corrupt JSON → explicit `unreadable`.
  - `_e2e_verdict(ident, now)`: checks `status`/`verdict` (ABORT*/FAIL/error or non-PASS global verdict → not ok), rows must exist (0 rows → not ok), every row `verdict` must PASS/OK and `kind` ok, `delivery_failed=true` → not ok, stamp vs directory mismatch → not ok; freshness by mtime ≤ 2h (`E2E_FRESH_HOURS`); returns reasons.
  - `_e2e_overall(lab)`: statuses `not_run` (no results) / `stale` (only old results) / `stale_fail` (only old/unconfirmed fail) / `ok` (fresh valid PASS and no fresh unreadable) / `fail` (fresh FAIL/abort/empty rows/unreadable JSON). Fresh FAIL wins over newer PASS regardless of mtime order; corrupt JSON is never green; stale PASS is **warn, not ok**; chosen result carries identity/digest/reasons/age/rows.
  - `lead_cycle main`: adds real `e2e` Check (info only for fresh verified PASS; fail for fresh non-PASS; warn for stale/stale_fail/not_run) and explicit `release-channel` warn «release gate НЕ проверен… accepted≠integrated≠released». Exit code is 0 only when overall is green (`fail` none and degraded none), 1 otherwise.
- `core/lead_cycle.py` `summarize()`: keeps `ok = not failures` (T-131 contract intact) and adds `green = not failures and not degraded`, `status` in `OK | DEGRADED | FAIL`, `degraded` list (all ok=False non-fail, including unknown severity), `unknown_severity`; `render_markdown` prints `**Итог: DEGRADED**` instead of OK/FAIL fiction.
- CLI print now uses `result["status"]`.

## Evidence (lab/tasks/T-422-evidence; rc/sha256 in result)
- `test_t422_e2e_truth.py` + `unittest-t422.log` — **7/7 unittest OK rc0**: not_run when missing; fresh PASS ok; fresh FAIL beats newer-by-mtime PASS; row-level FAIL / ABORTED_BEFORE_TASKS / empty rows / delivery_failed row / UNKNOWN verdict all not green; stale PASS is `stale` warn not ok; corrupt JSON nearest by mtime is `fail` unreadable (content, not mtime); summarize semantics OK/DEGRADED/FAIL + markdown header + unknown severity degraded.
- `lead-cycle-real.json` — real `python bin/lead_cycle.py --root C:\111\herness --lab C:\111\herness-lab --ui-repo C:\111\herness-ui-rs --no-write --json`: rc 1, `status=FAIL`, 15 checks, fail 1 (ui-deploy STALE — active exe older than UI HEAD), warn 4 incl. `release-channel` and `e2e` (only old/stale results exist; honestly not green). Real lab/results untouched (`--no-write`, no ops write).
- T-131 contract check inline: red with fail lab + warn e2e → ok False, failures [lab], warnings [e2e]; green single info → ok True/green True/OK — passed.
- `py_compile bin/lead_cycle.py core/lead_cycle.py` rc 0.
- `tests.test_t421_governance` 18/21 with 3 pre-existing errors in task_protocol staged/verification fixture (unrelated to lead_cycle; that test file is untracked by another executor).

## Limitations
- UI audit label «no UI» — lead-cycle automation only; not deployed to active root service.
- Wide audit §12.11 actual release channel/artifact verification not implemented — surfaced honestly as a `release-channel` warn; `lead_cycle` remains a local readiness probe, not a release gate.
- `lead_cycle` fresh check treats global `verdict` absent with all PASS rows as ok (noted reason «нет глобального verdict — оценено по строкам») for legacy results compatibility.
- `lead_cycle` run with `--no-write` only; nothing from it written into `lab/ops`.
'''
rep=r'C:\111\herness\lab\reports\T-422-EXECUTOR.md'
open(rep,'w',encoding='utf-8').write(report)
evid=[]
for n,kind,rc in [('test_t422_e2e_truth.py','file',None),('unittest-t422.log','test',0),('lead-cycle-real.json','command',1)]:
    e={"kind":"test" if kind=='command' else kind,"ref":"lab/tasks/T-422-evidence/"+n,"sha256":sha(os.path.join(ev,n))}
    if rc is not None: e["rc"]=rc
    evid.append(e)
for src in ['bin/lead_cycle.py','core/lead_cycle.py']:
    evid.append({"kind":"file","ref":src,"sha256":sha(os.path.join(repo,src))})
evid.append({"kind":"report","ref":"lab/reports/T-422-EXECUTOR.md","sha256":sha(rep)})
res={"verdict":"PASS","reason":"lead_cycle now selects/evaluates E2E results by content (verdict/rows/run identity/freshness) not mtime; fresh FAIL/abort/empty/unreadable never green; stale PASS warn not ok; Check summary exposes DEGRADED for warn/degraded and overall green requires no fail/warn; explicit release-channel not-verified warn. 7/7 unittest + real --no-write CLI run.","evidence":evid,"limitations":"Automation-only slice, not deployed to active root; lead_cycle remains a local readiness probe, actual release channel/artifact is not verified (honest release-channel warn). Legacy global-verdict-absent E2E evaluated by rows. T-421 governance test suite has 3 pre-existing unrelated errors. Real lab untouched (--no-write).","commit":commit}
open(r'C:\111\herness\lab\tasks\T-422-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print("written",commit)
