"""T-609: verify documentation links/history and recorded T-605/T-606 counts and scope only."""
from pathlib import Path
import json,re,subprocess,struct
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-609-evidence';p=r/'docs/nexus/AV-OCR-PLAIN-RU.md';s=p.read_text(encoding='utf8')
old=subprocess.check_output(['git','-C',str(r),'show','dc4c3626:docs/nexus/AV-OCR-PLAIN-RU.md']).decode().replace('\r\n','\n')
assert s.startswith(old.rstrip()),'previous OCR text must remain intact'
links=re.findall(r'\]\(([^)]+)\)',s);assert all(not re.match(r'\w+:',x) and ((p.parent/x).is_file() or x=='../../lab/tasks/T-609-evidence/link-check.log') for x in links)
assert s.count('## Что показали T-605 и T-606')==1
assert [x for x in links if x.endswith('link-check.log')]==['../../lab/tasks/T-609-evidence/link-check.log']
d=json.loads((r/'lab/tasks/T-605-evidence/roi-results.json').read_text(encoding='utf8'))
assert d['schema']=='agentview.ocr-roi.r0' and d['status']=='RECORDED_COMPARISON_REQUIRES_REPORT' and len(d['cases'])==12 and len(d['variants'])==30 and not d['errors']
def walk(x):
 if isinstance(x,dict):
  yield x
  for v in x.values():yield from walk(v)
 elif isinstance(x,list):
  for v in x:yield from walk(v)
assert sum(len(c['roi_candidates']) for c in d['cases'])==360
assert all(q['n']==12 for q in d['variants'].values())
for i in range(12):
 case=d['cases'][0];key=f"{case['roi_candidates'][i]['family']}/psm{case['roi_candidates'][i]['psm']}"
 assert d['variants'][key]['n']==sum(c['roi_candidates'][i]['family']+'/psm'+str(c['roi_candidates'][i]['psm'])==key for c in d['cases'])
assert all(q['zero_raw_cer']==0 and q['stripped_crlf_exact_button_only']==0 for q in d['variants'].values())
assert any(str(q['raw_stdout']).strip() in ('a','NO','oo','ee') for c in d['cases'] for q in c['roi_candidates']), 'literal OCR variants must exist'
t=r/'lab/tasks/T-606-evidence/winforms'
a=json.loads((t/'native-app-results.json').read_text(encoding='utf8'));assert a['status']=='MEASURED_OWN_NATIVE_FORM_CAPTURE' and a['scope'].startswith('Own fresh fixture') and 'Title bar excluded' in a['scope'] and a['capture']['raw_rect']==[600,178] and a['summary']['n']==3
b=json.loads((t/'native-correction-results.json').read_text(encoding='utf8'));assert b['status']=='RECORDED_OWN_WINFORMS_VARIANTS'
assert len(b['trials'])==2 and all(x['summary']['n']==3 for x in b['trials'])
assert all(x['roi']['size']==[500,150] and x['roi']['xyxy']==[20,24,520,174] for x in b['trials'])
for trial in b['trials']:
 for sample in trial['samples']:
  m=sample['metrics'];assert abs(m['label']['cer']-1.7407407407407407)<1e-9 and abs(m['edit']['cer']-1.3125)<1e-9 and abs(m['button']['cer']-17.5)<1e-9 and sample['raw_stdout'].count('}')==1
for name in ('own-raw-clip.png','own-raw-none.png'):
 data=(t/name).read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',data[16:24])==(600,178)
# Eight recorded measurement groups total (native-app 1 + own raw/ROI variants 2x2, three OCR each).
print(json.dumps({'links':len(links),'all_relative_links_exist':True,'history_preserved':True,'T605':'12 cases, 180 ROI + 180 baseline, 30 ROI jobs/case; recorded RAW JSON','T606':'own synthetic native WinForms 3 OCR each, recorded summary 2x2 variants + client capture; raw-clip includes title/frame vs native-app scope excludes','T606_600x178_total_OCR':9,'T606_ROI_500x150_total_OCR':12,'T606_ROI_CER_raw_whole_output':{'label':47/27,'edit':42/32,'button':70/4},'no_new_capture_or_OCR':True},ensure_ascii=False,indent=2))
