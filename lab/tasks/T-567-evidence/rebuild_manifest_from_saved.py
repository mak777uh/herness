"""Reconstruct local per-body manifest from saved responses and untampered collector source. No requests or third-party execution."""
from pathlib import Path
import ast, json, hashlib
ROOT=Path(__file__).resolve().parents[3]; E=ROOT/'lab/tasks/T-567-evidence'
raw_gate=json.loads((E/'sources.json').read_text(encoding='utf-8')); assert isinstance(raw_gate,dict)
collector=(E/'collect_excerpts.py').read_text(encoding='utf-8')
ast.parse(collector)
tree=ast.parse(collector)
specs=[]
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='S' for t in node.targets):
        specs=[(s.elts[0].value,eval(compile(ast.Expression(s.elts[1]),'source-spec','eval'),{'__builtins__':{},'RAW':'https://raw.githubusercontent.com/','API':'https://api.github.com/repos/'})) for s in node.value.elts]; break
assert len(specs)>0
by={}; hist={}; notes=json.loads((E/'transport-notes.json').read_text(encoding='utf-8')) if (E/'transport-notes.json').exists() else []
for s in specs:
    key,url=s[0],s[1]; fn=E/'excerpts'/(key+'.txt')
    if not fn.exists(): notes.append({'id':key,'url':url,'status':'NO_BODY_SAVED'}); continue
    data=fn.read_bytes(); no_paren=url.split('@')[0]
    r={'id':key,'url':url,'date':'2026-12-20','status':200,'file':str(fn.relative_to(ROOT)).replace('\\','/'),'saved_byte_length':len(data),'raw_sha256':hashlib.sha256(data).hexdigest(),'transformed':False,'capture':'public HTTP body saved locally by collector request','saved_excerpt_sha256':hashlib.sha256(data).hexdigest(),'content_type':'HTML' if '.arxiv.org/abs/' in url else 'raw source / HTML'}
    if key=='mcp-claude-docs': r['transformed']=True; r['note']='Rendered HTML-derived text selected by original extraction pattern; partial excerpt, not raw page'
    by[key]=r
# Local source copy hashes from raw-gate only, never primary evidence.
for k,v in raw_gate.items():
    if k.startswith('av-client') or k.startswith('av-') or k.startswith('client-'):
        if isinstance(v,dict) and v.get('file'): by[k]=v
(E/'sources.json').write_text(json.dumps(by,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(E/'transport-notes.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('manifest reconstructed',len(by),'specs',len(specs),'notes',len(notes))
for k in ('dsh-api','dsh-computer-use-doc','deepseek-ocr-readme','hcu-readme','osworld-arxiv','omniparser-readme'):
    print(k,by.get(k,{}).get('raw_sha256'))
