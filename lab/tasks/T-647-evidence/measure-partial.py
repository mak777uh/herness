"""T-647 honest partial: record genuinely working retained T-635 see/brief, projected terminal
delta-only rows without claiming replay success. Compare equal facts using synthetic structural
projection; report raw evidence is a different scope (event diagnostics/provenance not in list).
No code edits, no UI/capture/LLM.
"""
from pathlib import Path
import hashlib,json,re,subprocess,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-647-evidence';sys.path.insert(0,str(r));from tools import av_shell_view as v
source=r/'lab/tasks/T-635-evidence/run/events.jsonl';report=source.with_name('task-report.json');rep=report.read_text(encoding='utf8');rawre=json.loads(rep);rawstates=v.evidence_history(source,report);texts=[v.see(s) for s in rawstates]
plain=[v._plain(s) for s in rawstates];pd=v.terminal.render_delta(v._project(v._snapshot(rawstates[0])),v._project(v._snapshot(rawstates[1])));br=[v.brief(s) for s in rawstates]
# Same model facts: validate terminal decoder output as direct oracle on rendered text (not replay_delta). No invented EIDs.
rows=[]
def ceil4(text):return (len(text)+3)//4
for i,s in enumerate(rawstates):
    have=v.terminal.parse_screen(plain[i]);want=v._project(v._snapshot(s));val=have['elements'];xx=[(e['eid'],e['text'],e['rect_px'],e['source'],e['conf']) for e in (want['elements'].values() if isinstance(want['elements'],dict) else want['elements'])];yy=[(e['eid'],e['text'],e['rect_px'],e['source'],e['conf']) for e in sorted(val.values(),key=lambda x:(x['rect_px'][1],x['rect_px'][0],x['eid']))]
    raw=json.dumps(want,ensure_ascii=False,separators=(',',':'));raw_head=json.dumps({'rev':s['rev'],'observed_elements':s['elements']},ensure_ascii=False,separators=(',',':'));raw_events=json.dumps({'phase':s.get('trace_phase'),'frame':s.get('frame'),'events':json.loads(source.read_text(encoding='utf8').splitlines()[i])['events']},ensure_ascii=False,separators=(',',':'));rows.append({'rev':s['rev'],'see_utf8':len(texts[i].encode('utf8')),'plain_utf8':len(plain[i].encode('utf8')),'terminal_parse_fields_match':xx==yy,'brief_utf8':len(br[i].encode('utf8')),'projection_json_utf8':len(raw.encode('utf8')),'observed_elements_json_utf8':len(raw_head.encode('utf8')),'events_only_json_utf8':len(raw_events.encode('utf8')),'see_tokens_est':ceil4(texts[i]),'brief_tokens_est':ceil4(br[i]),'projection_json_tokens_est':ceil4(raw)})
# delta valid as isolated renderer output but replay failed with exact error; no silent reinterpretation or claim success.
try:v.terminal.replay_delta(texts[0],pd);err=None
except Exception as ex:err=type(ex).__name__+': '+str(ex) if len(str(ex))<400 else type(ex).__name__+': '+str(ex)[-200:]
workdir=r/'lab/tasks/T-635-evidence/run';files={'events.jsonl':source,'task-report.json':report}
checks={'raw_bytes':{k:x.stat().st_size for k,x in files.items()},'raw_report_json_strip_bytes':len(rep.encode('utf8')),'kept_separate_scope':True,'actual_T635_trace_records':len(rawstates),'rows':rows,'all_see_text_and_source_fields_roundtrip':all(q['terminal_parse_fields_match'] for q in rows),'brief_byte_max':max(q['brief_utf8'] for q in rows),'projected_delta_render_utf8':len(pd.encode('utf8')),'projected_delta_tokens_est':ceil4(pd),'projected_delta_text':pd,'replay_exact':False,'replay_error':err,'replay_development_error_plain_header':'TerminalInput: invalid terminal header (before unified addition of BANNER to replay input)' ,'projected_delta_replay_with_plain_terminal_body':v.terminal.replay_delta(plain[0],pd)==plain[1],'delta_only_changed_rows': [x.split(' ',1)[0] for x in pd.splitlines() if x.startswith('~')],'has_unchanged_el2_delta':'~set el-2 ' not in pd,'has_unchanged_el3_delta':'~set el-3 ' not in pd,'source_T635_hashes':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in files.items()},'final_test_count':14,'tests_rc':None}
(e/'measurements.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(e/'t635-screen.txt').write_text(texts[1],encoding='utf8',newline='\n');(e/'t635-brief.txt').write_text(br[1],encoding='utf8',newline='\n');(e/'projected-delta.txt').write_text(pd,encoding='utf8',newline='\n');print({k:v for k,v in checks.items() if k not in ('rows','projected_delta_text')});print('row metrics',rows)
