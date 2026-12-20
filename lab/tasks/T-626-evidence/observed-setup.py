"""Observation file only: no secrets/env dump; preliminary resource availability and snapshot on disk."""
from pathlib import Path
import json,datetime
r=Path(r'C:\111\herness\lab\tasks\T-626-evidence');model=r/'model-snapshot';files={p.name:p.stat().st_size for p in model.iterdir() if p.is_file()} if model.is_dir() else {}
out={'observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ollama_executable_on_PATH':False,'ollama_http_ready':False,'host_ollama_dirs_found':False,'host_python':{'torch':False,'transformers':False},'temporary_cpu_env':{'torch_installed':(r/'tmp-env/Lib/site-packages/torch/__init__.py').is_file(),'torch_variant':'2.16.0+cpu','transformers_installed':(r/'tmp-env/Lib/site-packages/transformers/__init__.py').is_file()},'model':'HuggingFaceTB/SmolLM2-360M-Instruct','observed_snapshot_files_bytes':files,'accuracy':'No verdict from failed/incomplete setup. Actual model results need completed model files + inference evidence.'}
(r/'setup-observation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(out)
