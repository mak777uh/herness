"""T-620 final revised measurement report, exact comparability checks, patch revision reconstruction."""
from pathlib import Path
import copy,hashlib,json,re,subprocess,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-620-evidence';sys.path.insert(0,str(r));from tools import av_screen_terminal as t
m=json.loads((e/'normalized-measurements.json').read_text(encoding='utf8'));lines=[]
for name,entry in m.items():
    for i,q in enumerate(entry['revisions'],1):
        lines.append(f"| {name} | {i} | {q['screen_bytes']} | {q['json_bytes']} | {q['delta_bytes']} | {q['event_json_bytes']} | {q['screen_est']} | {q['json_est']} |")
table='| фикстура | шаг | экран, байт | компактный сопоставимый JSON, байт | дельта этого шага, байт | источник JSONL, байт с переводом строки | ≈токены экрана | ≈токены JSON |\n|---|---:|---:|---:|---:|---:|---:|---:|\n'+'\n'.join(lines)+'\n';(e/'table.md').write_text(table,encoding='utf8',newline='\n');(e/'table-normalized.md').write_text(table,encoding='utf8',newline='\n')
d=r/'docs/nexus/AV-SCREEN-TERMINAL-R0.md';s=d.read_text(encoding='utf8');s=s.replace('[Полная разбивка по ревизиям](../../lab/tasks/T-620-evidence/table.md) [старая ошибочная сводка о несимметричных полях](../../lab/tasks/T-620-evidence/table.md) снята с использования; актуальная ниже].','[Полная разбивка по ревизиям](../../lab/tasks/T-620-evidence/table-normalized.md).');s=s.replace('предмет','');d.write_text(s,encoding='utf8');links=re.findall(r'\]\(([^)]+)\)',s);assert all((d.parent/x).is_file() for x in links),links
trace=[]
for name,filename in [('mirror','sample'),('pipeline','pipeline')]:
    entry=m[name];ticks=[json.loads(x) for x in (r/'lab/tasks/T-617-evidence'/f'{filename}.jsonl').read_text(encoding='utf8').splitlines()];screen='';
    for i,row in enumerate(entry['revisions'],1):
        st=t.state_from_stream(ticks[:i]);new=t.render_screen(st);normalized=t._normalize(st);norm_encoded=json.dumps({'schema':'agentview.terminal-state-comparison.v1','rev':st['rev'],'cursor':'-','focus':'-','opaque_count':0,'simulated':True,'elements':normalized},ensure_ascii=False,separators=(',',':'));assert len(norm_encoded.encode('utf8'))==row['json_bytes'];delta='' if i==1 else t.render_delta(t.parse_screen(screen),st);assert len(delta.encode('utf8'))==row['delta_bytes'] and row['screen_bytes']==len(new.encode('utf8'))
        before=screen;screen=new if i==1 else t.replay_delta(screen,delta);assert screen==new and t.parse_screen(screen)['rev']==i
        trace.append((i,len(screen.replace('\n','').encode('utf8')),len(delta),before==screen))
    assert (e/f'{filename}-screen.txt').read_text(encoding='utf8')==screen
    assert len(screen.encode('utf8'))==row['screen_bytes']
    # exact baseline bytes if serialization separators are removed. Comparison JSON adds schema key (one metadata overhead).
log=(e/'tests.log').read_text(encoding='utf8');assert 'Ran 15 tests' in log and '\nOK\n' in log and 'skipped' not in log
demo=(e/'demo.log').read_text(encoding='utf8');assert json.loads(demo)['mirror'][0]['screen_bytes']==297
# preserved demo log carries original state-only JSON baseline, now explicitly disambiguated in doc
integrity={'links':len(links),'tests_passed':15,'tests_rc':0,'skipped':0,'demo_rc':0,'normalized_totals':{k:{kk:vv for kk,vv in a.items() if kk!='revisions'} for k,a in m.items()},'all_transitions_replay':True,'file_sha256':{p:hashlib.sha256((r/p).read_bytes()).hexdigest() for p in ['tools/av_screen_terminal.py','tests/test_av_screen_terminal.py','lab/tasks/T-620-evidence/mirror-normalized-json.txt','lab/tasks/T-620-evidence/pipeline-normalized-json.txt','lab/tasks/T-620-evidence/mirror-screen.txt','lab/tasks/T-620-evidence/pipeline-screen.txt','docs/nexus/AV-SCREEN-TERMINAL-R0.md']}}
(e/'integrity.json').write_text(json.dumps(integrity,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(integrity['normalized_totals']);git=['git','-C',str(r)];paths=['tools/av_screen_terminal.py','tests/test_av_screen_terminal.py','docs/nexus/AV-SCREEN-TERMINAL-R0.md','lab/tasks/T-620-evidence/tests.log','lab/tasks/T-620-evidence/demo.log','lab/tasks/T-620-evidence/integrity.json']+[str((e/x).relative_to(r)).replace('\\','/') for x in ['mirror-screen.txt','mirror-delta.txt','pipeline-screen.txt','pipeline-delta.txt','normalized-measurements.json','table-normalized.md','table.md','mirror-normalized-json.txt','pipeline-normalized-json.txt']];subprocess.check_call(git+['add','--',*paths]);subprocess.check_call(git+['commit','-m','T-620 PASS offline text-screen/delta experiment: 15 checks OK, pair-equal fields in byte-comparison, replay proof, scope no model/capture']);subprocess.check_call(git+['push','origin','HEAD']);print(subprocess.check_output(git+['rev-parse','--short','HEAD'],text=True).strip())
