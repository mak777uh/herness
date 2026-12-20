"""T-628 offline checks of actual local model logs/answers and exact protocol denominators.
No actual GUI or capture. Generates only from actual model-run/results.json after complete run.
"""
from pathlib import Path
import collections,hashlib,json,statistics,struct,datetime
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-628-evidence';out=e/'model-run';res=json.loads((out/'results.json').read_text(encoding='utf8'));meta=res['meta'];rows=res['rows'];qa=json.loads((out/'qa.json').read_text(encoding='utf8'))
assert meta.get('llm_executed') is True and meta.get('completion_complete') is True,(meta.get('failure'),meta);assert len(qa)==28 and len(rows)==84
assert meta['temperature']==0.0 and meta['runs']==1 and meta['max_new_tokens']==32 and meta['model_load_seconds']>0
assert not res['unattempted_or_exceptions'];ids={(q['id'],q['view'],q['run']) for q in rows};assert len(ids)==84;assert {(x['id'],v['id'],0) for x in rows for v in qa}==ids
views={};cases={q['id']:q for q in qa};rows_by_case=collections.defaultdict(dict);verdicts=collections.defaultdict(list);rows_by_question=collections.defaultdict(list)
for row in rows:
    q=cases[row['id']];assert row['question']==q['question'] and row['expected']==q['answer'] and row['fixture']==q['fixture'] and row['rev']==q['rev'] and row['category']==q['category'];assert type(row['exact_correct']) is bool and isinstance(row['answer_raw'],str) and 0<=row['output_tokens']<=32 and 0<=row['latency_seconds']<200 and row['input_tokens']>=10 and isinstance(row['rev'],int)
    rows_by_case[row['id']][row['view']]=row['answer_normalized_first_line'];verdicts[(row['id'],row['view'])].append(row['exact_correct']);rows_by_question[row['id']].append(row)
validate={}
for name in ('compact_json','terminal','verbose_jsonl'):
    a=[q for q in rows if q['view']==name];assert len(a)==28
    # Same deterministic output from same snapshot/model, temperature zero. No claim every arbitrary hardware may sample same.
    for case in rows_by_case.values():assert len(set(case.values()))==1,(case,'output disagrees across view')
    assert all(len(set(v))==1 for (cid,k),v in verdicts.items())
    validate[name]={'calls':len(a),'exact_correct':sum(q['exact_correct'] for q in a),'accuracy_percent':round(sum(q['exact_correct'] for q in a)*100/28,2),'input_tokens_total':sum(q['input_tokens'] for q in a),'output_tokens_total':sum(q['output_tokens'] for q in a),'output_tokens_min':min(q['output_tokens'] for q in a),'output_tokens_median':statistics.median(q['output_tokens'] for q in a),'latency_sum_seconds':round(sum(q['latency_seconds'] for q in a),4),'latency_mean_seconds':round(statistics.mean(q['latency_seconds'] for q in a),4),'latency_median_seconds':round(statistics.median(q['latency_seconds'] for q in a),4),'latency_min_seconds':round(min(q['latency_seconds'] for q in a),4),'latency_max_seconds':round(max(q['latency_seconds'] for q in a),4)}
# parse downloaded original safetensors header for initial factual file check; not substitute external immutable integrity verification
model=r/'lab/tasks/T-626-evidence/model-snapshot';safetensors=model/'model.safetensors';full=safetensors.stat().st_size;assert full==723674912;assert not (model/'model.safetensors.partial').exists();mm=hashlib.sha256()
with safetensors.open('rb') as f:
    header=struct.unpack('<Q',f.read(8))[0];meta_header=json.loads(f.read(header));maxend=max(k['data_offsets'][1] for k,v in meta_header.items() if isinstance(v,dict) and 'data_offsets' in v);assert 8+header+maxend<=full
    while chunk:=f.read(2**20):mm.update(chunk)
summary={'meta':meta,'validation':validate,'exact_safetensors_sha256':mm.hexdigest(),'session_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'token_and_latency_scope':'CPU single-request CPU time measured around model.generate, not network/tokenizer/first load/full host=client; output token counter per backend formula. No ISE significance claimed.','not_measured':'real GUI capture or actions, automatic semantic judge, other stronger models, independent test split','synthetic_questions':28,'categories':dict(collections.Counter(q['category'] for q in qa))}
(e/'validated-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(summary,ensure_ascii=False,indent=2))
lines=['| ID | subset | expected | three-view normalized first line | correct /3? | input / output token | latency s (per view) |','|---|---|---|---|---|---|---|']
for q in qa:
    a=sorted(rows_by_question[q['id']],key=lambda z:('compact_json','terminal','verbose_jsonl').index(z['view']))
    vals=sorted(set(z['answer_normalized_first_line'] for z in a));ans=' = '.join(v.replace('|','\\|').replace('\n',' ') for v in vals);assert len(str(q['answer']))>0
    lines.append(f"| {q['id']} | {q['fixture']}/r{q['rev']} | {q['answer']} | {ans or 'EMPTY'} | {'Y' if all(z['exact_correct'] for z in a) else ('MIX' if any(z['exact_correct'] for z in a) else 'N')} | {'/'.join(str(z['input_tokens']) for z in a)} / {'/'.join(str(z['output_tokens']) for z in a)} | {'/'.join(str(round(z['latency_seconds'],3)) for z in a)} |")
(e/'answers-table.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
