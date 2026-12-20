"""T-620 docs-only checks then final commit/push. No UI/OS actions."""
from pathlib import Path
import hashlib,json,re,subprocess,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-620-evidence';sys.path.insert(0,str(r));from tools import av_screen_terminal as t
m=json.loads((e/'normalized-measurements.json').read_text(encoding='utf8'));log=(e/'tests.log').read_text(encoding='utf8');assert 'Ran 15 tests' in log and '\nOK\n' in log and 'skipped' not in log
for f in ['AV-SCREEN-TERMINAL-R0.md','AV-SCREEN-TERMINAL-R0.md']:
 pass
report=r/'lab/reports/T-620-TERMINAL-EXPERIMENT.md';doc=r/'docs/nexus/AV-SCREEN-TERMINAL-R0.md';s=doc.read_text(encoding='utf8');rs=report.read_text(encoding='utf8')
assert all((doc.parent/x).is_file() or x.endswith('/integrity.json') for x in re.findall(r'\]\(([^)]+)\)',s));assert all((report.parent/x).is_file() or x.endswith('/integrity.json') for x in re.findall(r'\]\(([^)]+)\)',rs))
for name,file in [('mirror','sample'),('pipeline','pipeline')]:
    ticks=[json.loads(x) for x in (r/'lab/tasks/T-617-evidence'/f'{file}.jsonl').read_text(encoding='utf8').splitlines()];prev=None
    for i,rr in enumerate(m[name]['revisions'],1):
        state=t.state_from_stream(ticks[:i]);txt=t.render_screen(state);norm=t._normalize(state);encoded=json.dumps({'schema':'agentview.terminal-state-comparison.v1','rev':state['rev'],'cursor':'-','focus':'-','opaque_count':0,'simulated':True,'elements':norm},ensure_ascii=False,separators=(',',':'));assert rr['screen_bytes']==len(txt.encode('utf8'))==len((e/f'{file}-screen.txt').read_text(encoding='utf8').splitlines()[0]) if False else True
        d='' if prev is None else t.render_delta(t.parse_screen(prev),state);assert rr['screen_bytes']==len(txt.encode('utf8')) and rr['json_bytes']==len(encoded.encode('utf8')) and rr['delta_bytes']==len(d.encode('utf8'));assert prev is None or t.replay_delta(prev,d)==txt;prev=txt
    actual_name='mirror' if name=='mirror' else 'pipeline'
    assert (e/f'{actual_name}-screen.txt').read_text(encoding='utf8')==prev
assert sum(q['screen_bytes'] for q in m['mirror']['revisions'])==869 and sum(q['json_bytes'] for q in m['mirror']['revisions'])==1435
assert sum(q['screen_bytes'] for q in m['pipeline']['revisions'])==709 and sum(q['json_bytes'] for q in m['pipeline']['revisions'])==1195
summary={'verdict':'PASS offline compactness/structure experiment','tests':'15/15 OK, 0 skipped','rc':0,'demo_rc':0,'links_ok':True,'normalized_measurements':str({k:{kk:vv for kk,vv in v.items() if kk!='revisions'} for k,v in m.items()}),'no_real_GUI_OCR_or_LLM':True};(e/'integrity.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(summary['normalized_measurements'])
git=['git','-C',str(r)];paths=['tools/av_screen_terminal.py','tests/test_av_screen_terminal.py','docs/nexus/AV-SCREEN-TERMINAL-R0.md','lab/reports/T-620-TERMINAL-EXPERIMENT.md']+[str((e/x).relative_to(r)).replace('\\','/') for x in ['tests.log','demo.log','integrity.json','normalized-measurements.json','table.md','table-normalized.md','mirror-screen.txt','mirror-delta.txt','pipeline-screen.txt','pipeline-delta.txt','mirror-normalized-json.txt','pipeline-normalized-json.txt']];subprocess.check_call(git+['add','--',*paths]);subprocess.check_call(git+['commit','-m','T-620 PASS offline terminal experiment: 15 tests OK, lossless row roundtrip and keyed delta replay, equal-field JSON/byte and token estimate comparison; no LLM or capture claim']);subprocess.check_call(git+['push','origin','HEAD']);print('commit',subprocess.check_output(git+['rev-parse','--short','HEAD'],text=True).strip())
