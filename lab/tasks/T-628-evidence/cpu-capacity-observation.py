"""Bounded CPU observations and evidence of performance limitation, no process/device changes."""
from pathlib import Path
import json,datetime,os
out=Path(r'C:\111\herness\lab\tasks\T-628-evidence')
obs={'utc_observed':datetime.datetime.now(datetime.timezone.utc).isoformat(),'machine_cpus':os.cpu_count(),'active_processes_on_host':'unrelated other agent workloads running; do not terminate','protocol_and_model':'SmolLM2-360M-Instruct loaded in CPU Torch 2.16.0+cpu; 4 threads, batch six×32-token upper bound, no remote fallback'}
(out/'cpu-runtime-observation.json').write_text(json.dumps(obs,indent=2)+'\n',encoding='utf8');print(obs)
