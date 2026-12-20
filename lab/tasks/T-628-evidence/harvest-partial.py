"""T-628 collect actually generated rows if overall 340s batch time budget reached. Preserve raw
batch response/partial file; record completions honestly as partial, no zero substitution, no
accuracy extrapolation. Not cancel a complete run or ongoing call without checking evidence.
"""
from pathlib import Path
import json
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-628-evidence';dest=e/'model-run';trace=e/'raw-partial.jsonl';rows=[json.loads(x) for x in trace.read_text(encoding='utf8').splitlines() if x.strip()] if trace.exists() else []
probe=json.loads((e/'single-answer-probes.json').read_text(encoding='utf8')) if (e/'single-answer-probes.json').is_file() else None
print('records', [x['id'] for x in rows]);out={'partial':not (dest/'results.json').is_file(),'completed_formal_rows':len(rows),'expected_formal_rows':84,'missing_formal_rows':84-len(rows),'per_view_counts':{k:sum(x['view']==k for x in rows) for k in ('compact_json','terminal','verbose_jsonl')},'probes_for_these_ids':bool(probe),'do_not_pool_partial_and_probe_as_one_matrix':True,'by_view_observed_only':{}}
for k in ('compact_json','terminal','verbose_jsonl'):
 a=[x for x in rows if x['view']==k];out['by_view_observed_only'][k]={'n_generated':len(a),'correct':sum(x['exact_correct'] for x in a),'mean_output_tokens':round(sum(x['output_tokens'] for x in a)/len(a),3) if a else None,'batch_wall_least_wall_seconds':len(set(x['batch_decode_seconds'] for x in a)) and max([x['batch_decode_seconds'] for x in a],default=None),'records':[{kk:x[kk] for kk in ('id','expected','answer_normalized_first_line','exact_correct','input_tokens','output_tokens')} for x in a]}
if probe:out['probes_Q01']=probe['results']
(e/'partial-validated.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(out,ensure_ascii=False,indent=2))
