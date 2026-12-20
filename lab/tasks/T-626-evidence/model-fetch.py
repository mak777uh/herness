"""Download only public HQQ/SmolLM2 files to this temporary evaluation directory; no auth/credentials.
Pin exact snapshot commit; verify required file sizes against that revision's API metadata.
"""
from pathlib import Path
import concurrent.futures,json,sys,time,urllib.request
root=Path(r'C:\111\herness\lab\tasks\T-626-evidence\model-snapshot');root.mkdir(parents=True,exist_ok=True)
repo='HuggingFaceTB/SmolLM2-360M-Instruct';revision='a6330c3d6a58f2b30b7746421783a1a7d19d0565'
api=f'https://huggingface.co/api/models/{repo}/revision/{revision}'
meta=json.load(urllib.request.urlopen(api,timeout=15));assert meta['sha']==revision
want={'config.json','generation_config.json','model.safetensors','model.safetensors.index.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','vocab.json','merges.txt'}
sizes={x['rfilename']:x['size'] for x in meta['siblings'] if x['rfilename'] in want};print('task snapshot',revision,'selected',sizes,flush=True)
assert {'config.json','model.safetensors','tokenizer.json'}<=set(sizes)
def get(name):
    p=root/name
    if p.is_file() and p.stat().st_size==sizes[name]:return name,p.stat().st_size,'cached'
    url=f'https://huggingface.co/{repo}/resolve/{revision}/{name}';t=time.monotonic();n=0
    with urllib.request.urlopen(url,timeout=30) as r,p.open('wb') as f:
        while True:
            b=r.read(1024*1024)
            if not b:break
            n+=len(b);f.write(b)
            if n>sizes[name]:raise ValueError('wrong size: publicly listed size mismatch')
    if n!=sizes[name]:raise RuntimeError(f'{name}: expected {sizes[name]} got {n}')
    return name,n,round(time.monotonic()-t,3)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for future in concurrent.futures.as_completed([pool.submit(get,n) for n in sorted(sizes)]):
        try:print(future.result(),flush=True)
        except Exception as exc:print(type(exc).__name__,str(exc),flush=True);sys.exit(1)
(root/'revision.json').write_text(json.dumps({'repo':repo,'revision':revision,'sizes':sizes},indent=2)+'\n',encoding='utf8')
