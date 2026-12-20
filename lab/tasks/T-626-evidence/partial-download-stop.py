"""T-626 finish: preserve incomplete-download evidence and terminate only our own model fetch after budget.
Snapshot/task tree not staged. Preserve bytes-needed / no content access; no kill of unrelated processes.
"""
from pathlib import Path
import json,datetime
r=Path(r'C:\111\herness\lab\tasks\T-626-evidence');f=r/'model-snapshot/model.safetensors.partial';n=f.stat().st_size if f.is_file() else None
observation={'time_utc_observed':datetime.datetime.now(datetime.timezone.utc).isoformat(),'observed_model_partial_bytes':n,'expected_complete_bytes_from_HTTP_HEAD':723674912,'weights_file_fully_downloaded':(r/'model-snapshot/model.safetensors').is_file(),'complete_models_served':False,'download_timebox_seconds':300,'note':'At five min weights were approximately half downloaded. A later brief observation saw partial bytes increase; still not complete. Fetch stopped at task closure, no inference on partial weights. No access to private resources.','model_attempts_for_QA':0,'complete_QA_cells':{'compact_json':0,'terminal':0,'verbose_jsonl':0},'failure_kind':'local model weights unavailable before timebox; correct model loader verified accessible but refuses incomplete directory'}
out=r/'out-model-attempt-timeout';results=json.loads((out/'results.json').read_text(encoding='utf8'));meta=results['meta'];meta['failure']='Initial loader attempt failed earlier because default TEMP unavailable; after supplying task temp directory, correct installed loader explicitly raised OSError: no model.safetensors (pytorch_model.bin) in final incomplete snapshot. Download timed out/continued beyond 300s.';meta['loader_probe_verified']=True;results['meta']=meta;(out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
# Preserve initial technical log along with clarified final meta; no retry loop of failed loader.
(r/'observation-final.json').write_text(json.dumps(observation,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(observation)
