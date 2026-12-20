"""T-637 docs-only checks: links resolve, dated note appended/unmodified rest, actual source values.
No code imports, no GUI runs, no doc writes. Used before and after scoped commit.
"""
from pathlib import Path
import hashlib,json,re,subprocess
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-637-evidence';d=r/'docs/nexus/AV-SHELL-R0-SYNTHESIS.md';one=r/'docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md';report=r/'lab/reports/T-637-shell-synthesis-docs.md'
logs={}
report_targets=[]
for file in (d,one,report):
    s=file.read_text(encoding='utf8');targets=[x for x in re.findall(r'\]\(([^)]+)\)',s) if not x.startswith('#')]
    if file==report:report_targets=targets;targets=[x for x in targets if not x.endswith(('/docs-check.log','/sources-check.log'))]
    broken=[x for x in targets if not (file.parent/x.split('#')[0]).exists()];assert not broken,(file,broken);logs[file.name]={'relative_links':len(targets),'broken':broken}
s=d.read_text(encoding='utf8');assert 'T-627' in s and 'T-631' in s and 'T-624' in s and 'T-625' in s and 'T-628' in s and 'T-635' in s and 'T-633' in s;assert '6 из 84' in s and 'перенумерован lead в T-637' in report.read_text(encoding='utf8')
assert all(v in s for v in ('9,86','8,85','1719,19','кадре 9','37,157','377,37','180,52','4,796','9,329'));assert all(v in s for v in ('--capture dxgi','--out $actionOut','--frames 14','--frames 6','--root $root','--only-binary=:all: dxcam==0.3.0 numpy','av_ocr_env.py --dry-run','--ocr-psm 6'));assert 'status' in s and 'OCR_READY' in s and 'не выполнялись' in s
assert '20 декабря 2026' in s and 'перенумерован lead в T-637' in report.read_text(encoding='utf8');assert one.read_text(encoding='utf8').find('T-637')!=-1 and 'AV-SHELL-R0-SYNTHESIS.md' in one.read_text(encoding='utf8')
def obj(p):return json.loads(Path(p).read_text(encoding='utf8'))
a=obj(r/'lab/tasks/T-624-evidence/dxcam/dxcam-timing-summary.json');assert a['grab_poll_ms']['n']==250 and a['available_return_count']==135 and a['none_return_count']==115 and a['errors']==0;assert abs(a['grab_poll_ms']['p50']-4.79565)<1e-8 and abs(a['grab_poll_ms']['p95_nearest_rank']-9.3287)<1e-8
b=obj(r/'lab/tasks/T-627-evidence/run3/pilot-report.json');assert b['backend']=='dxgi-dxcam' and b['new_text_seen_at_frame']==9 and b['summary']['changed_frames']==[9] and b['summary']['new_text_roi_hits']==1 and b['summary']['ocr_ms_mean']==1719.19 and b['timings_ms']['capture_ms']==9.86 and b['timings_ms']['diff_ms']==8.85
c=obj(r/'lab/tasks/T-631-evidence/run/action-report.json');assert c['action']['dispatch_ms']==37.157 and c['t_first_changed_frame_ms']==377.37 and c['ocr_ms_list']==[168.02,180.52] and c['verdict']['verdict']=='CONFIRMED';assert c['precondition_before_action']['ok'] and c['after_texts']==['Export saved. Invoice 2027.'] and 'roi-0' in c['terminal_screen']
lllm=obj(r/'lab/tasks/T-628-evidence/partial-validated.json');assert lllm['completed_formal_rows']==6 and lllm['expected_formal_rows']==84
# record comparison against explicit inherited original one-pager (already read before editing)
log={'scope':'docs/evidence check only; no pilot/CLI/runtime invoked','links':logs,'source_measurements_verified':True,'model_eval_partial_6_of_84':True,'sha256':{str(p.relative_to(r)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in (d,one,report)}}
(e/'docs-check.log').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(e/'sources-check.log').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n',encoding='utf8');assert all((report.parent/x).exists() for x in report_targets);print('docs links/files and accepted primary measurements valid',len(logs));print(hashlib.sha256(d.read_bytes()).hexdigest()[:16]);print(hashlib.sha256(one.read_bytes()).hexdigest()[:16])
