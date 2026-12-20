"""T-628 offline actual benchmark: same T-626 local snapshot, frozen QA, three views, temperature 0,
32 output cap. Group batch=6 with left padding to reduce Python/safetensors overhead; no prompt change.
Save append-only raw answer records outside repo tracking for crash recovery; successful official
results.json only from full 84 calls. No capture/GPU/network/model substitution. Scoring via unchanged
T-626 correct(); direct torch in local venv. Batch synchronization changes scheduling, not answers.
"""
from pathlib import Path
import json,sys,time,hashlib
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-626-evidence';out=r/'lab/tasks/T-628-evidence';dest=out/'model-run';dest.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(r));from tools import av_terminal_llm_eval as ben
meta0={'model_source':'pinned SmolLM2-360M-Instruct local safetensors','revision':'a10cc1512eabd3dde888204e902eca88bddb4951','runs':1,'temperature':0.0,'batch_decode_size':6,'threads':4,'max_new_tokens':32,'time_budget_seconds':340}
t0=time.monotonic();fix=ben.fixtures();qs=ben.questions(fix);prompt_rows=ben.preflight(fix,qs,dest);meta={'dataset_sha256':hashlib.sha256((dest/'qa.json').read_bytes()).hexdigest(),'questions':len(qs),'views':3,'runs':1,'temperature':0.0,'max_new_tokens':32,'batch_decode_size':6,'threads':4,'prompt_count':len(prompt_rows),'numbered_output_measurement':'stop-sequence tokens excluded (consistent with transformers stop_strings); raw output_tokens excludes padding and saved generation stop IDs','llm_executed':False};raw=[];t1=time.monotonic()
try:
    model=e/'model-snapshot';assert (model/'model.safetensors').stat().st_size==723674912 and meta0['revision'];print('loading local model',flush=True);loaded=ben.local_load({'model':str(model),'threads':4});meta.update({'model':str(model.resolve()),'versions':loaded['versions'],'loaded_model_bytes_on_disk':723674912,'model_load_seconds':loaded['load_seconds'],'torch_threads':4,'completion_complete':False});print('loaded',loaded['load_seconds'],flush=True)
    with (out/'raw-partial.jsonl').open('a',encoding='utf8') as trace:
        for start in range(0,len(prompt_rows),6):
            assert time.monotonic()-t0<meta0['time_budget_seconds'],'call-time budget exceeded; complete partial rows kept separately'
            block=prompt_rows[start:start+6];tt=time.monotonic()
            answers,sec=ben.generate(loaded,[p['messages'] for p in block],{'seed':626,'max_new_tokens':32})
            assert answers and len(answers)==len(block)
            for item,p in zip(answers,block):
                row={'id':p['id'],'fixture':p['fixture'],'question':p['question']['question'],'view':p['view'],'rev':p['rev'],'run':0,'exact_correct':ben.correct(item['raw'],p['question']),'expected':p['question']['answer'],'answer_raw':item['raw'],'answer_normalized_first_line':ben.normalized_response(item['raw']),'category':p['question']['category'],'estimate_chars4':(len(p['messages'][0]['content'])+len(p['messages'][1]['content'])+3)//4,'input_tokens':item['input_tokens'],'output_tokens':item['output_tokens'],'latency_seconds':round(sec/len(block),6),'batch_decode_seconds':sec,'prompt_messages_sha256':hashlib.sha256(json.dumps(p['messages'],ensure_ascii=False,sort_keys=True).encode('utf8')).hexdigest()}
                raw.append(row);trace.write(json.dumps(row,ensure_ascii=False)+'\n');trace.flush()
            print('done',len(raw),'batch sec',sec,'elapsed',round(time.monotonic()-t0,2),flush=True)
    meta.update({'llm_executed':True,'completion_complete':True,'elapsed_seconds':round(time.monotonic()-t0,4),'model_output_budget_at_32_calls':sum(q['output_tokens']>=32 for q in raw),'inference_loop_seconds':round(time.monotonic()-t1,3),'unattempted_or_exceptions':[]});ben.summarize(raw,[],dest,meta);print('complete',len(raw),flush=True)
except Exception as err:
    meta.update({'llm_executed':bool(raw),'completion_complete':False,'elapsed_seconds':round(time.monotonic()-t0,4),'failure':type(err).__name__+': '+str(err)[:220],'successfully_generated_rows':len(raw),'unattempted_or_exceptions':[{'unattempted':84-len(raw)}]});ben.summarize(raw,[],dest,meta);print('partial-success',len(raw),meta['failure'],flush=True);raise SystemExit(3)
