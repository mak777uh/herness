"""T-626 report tables from actual protocol outputs or completed local model results; zero invention."""
from pathlib import Path
import json
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-626-evidence'
for label in sysmods if False else []:pass
import sys;sys.path.insert(0,str(r));from tools import av_terminal_llm_eval as ev
if not (e/'results.json').exists():raise FileNotFoundError('No results from executed LLM; don't write scored accuracy')
d=json.loads((e/'results.json').read_text(encoding='utf8'));coverage=json.loads((e/'completeness.json').read_text(encoding='utf8'))
lines=['| Представление | Ревизия | Байты view | ≈ токены view |','|---|---:|---:|---:|']
for q in coverage['questions']:
    lines.append('| '+q['id']+' '+q['fixture']+' | '+str(q['rev'])+' | '+' | '.join(str(q['views'][k]['utf8_bytes'])+' / '+str(q['views'][k]['estimate_chars4']) for k in ('compact_json','terminal','verbose_jsonl'))+' |')
# Combined values are CSV, layout explained in report, not a misleading multi-column numeric format.
(e/'size-table.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
print(json.dumps({'meta':d['meta'],'views':d['views']},ensure_ascii=False,indent=2))
