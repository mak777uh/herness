"""T-626 typed failure: a supplied incomplete public snapshot cannot be loaded locally."""
from pathlib import Path
import json
r=Path(r'C:\111\herness\lab\tasks\T-626-evidence');d=r/'out-model-attempt-timeout';d.mkdir(exist_ok=True)
config=(r/'model-snapshot/config.json').read_bytes();size=(r/'model-snapshot/model.safetensors.partial').stat().st_size
# Use a minimal local directory that mirrors observed not-yet-complete snapshot, not an invented model name.
# No preexisting actual config is replaced: copy; no weights from arbitrary local file interpreted as model.
model=r/'tmp-model-incomplete';model.mkdir(exist_ok=True)
for name in ('config.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','generation_config.json'):
    (model/name).write_bytes((r/'model-snapshot'/name).read_bytes())
(r/'timeout-observed.json').write_text(json.dumps({'model_directory':'tmp-model-incomplete','public_model':'HuggingFaceTB/SmolLM2-360M-Instruct','snapshot_files_byte_size_observed':size,'expected_weights_minimum_bytes':723674912,'weights_complete':False,'reason':'Model download beyond overall five-minute timebox; no inference call attempted on incomplete weights; no accuracy claimed.'},indent=2)+'\n',encoding='utf8')
print('Captured incomplete snapshot',size,'bytes; launching bounded loader probe')
