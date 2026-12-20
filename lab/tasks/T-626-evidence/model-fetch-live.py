"""Fetch public SmolLM2-360M-Instruct at an observed immutable commit, verifying HEAD sizes.
No HuggingFace credentials; only model/tokenizer files. Reject oversize chunks, preserve real mtime/perf.
"""
from pathlib import Path
import concurrent.futures,json,sys,time,urllib.request
root=Path(r'C:\111\herness\lab\tasks\T-626-evidence\model-snapshot');root.mkdir(parents=True,exist_ok=True)
repo='HuggingFaceTB/SmolLM2-360M-Instruct'
meta=json.load(urllib.request.urlopen(f'https://huggingface.co/api/models/{repo}/revision/main',timeout=20));revision=meta['sha'];assert len(revision)==40
want=['config.json','generation_config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json'];have={x['rfilename'] for x in meta['siblings']};assert set(want)<=have
print('commit',revision,flush=True);sizes={}
for file in want:
    req=urllib.request.Request(f'https://huggingface.co/{repo}/resolve/{revision}/{file}',method='HEAD');h=urllib.request.urlopen(req,timeout=20);n=int(h.headers['Content-Length']);assert n>0;sizes[file]=n;print(file,n,flush=True)
def get(file):
    path=root/file
    if path.exists() and path.stat().st_size==sizes[file]:return file,'cached'
    t=time.monotonic();url=f'https://huggingface.co/{repo}/resolve/{revision}/{file}'
    with urllib.request.urlopen(url,timeout=45) as r,path.with_suffix(path.suffix+'.partial').open('wb') as w:
        got=0
        while True:
            b=r.read(1024*1024)
            if not b:break
            if got+len(b)>sizes[file]:raise RuntimeError('size-limit violation '+file)
            got+=len(b);w.write(b)
    if got!=sizes[file]:raise RuntimeError(f'size mismatch {file} got {got} expected {sizes[file]}')
    path.with_suffix(path.suffix+'.partial').replace(path)
    return file,got,round(time.monotonic()-t,3)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:
    for f in concurrent.futures.as_completed([p.submit(get,n) for n in sorted(want,key=lambda file:file!='model.safetensors')]):
        try: print(f.result(),flush=True)
        except Exception as e:print('FETCH_FAILED',type(e).__name__,str(e),flush=True);sys.exit(2)
(root/'revision.json').write_text(json.dumps({'repo':repo,'revision':revision,'sizes':sizes},indent=2)+'\n',encoding='utf8')
