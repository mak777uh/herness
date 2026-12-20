"""T-628 local-only resume of pinned SmolLM2 weights. Preserve existing partial prefix.
Do not touch venv except interpreter execution. No private tokens; no system changes.
"""
from pathlib import Path
import hashlib,json,time,urllib.request,urllib.error,datetime
repo='HuggingFaceTB/SmolLM2-360M-Instruct';revision='a10cc1512eabd3dde888204e902eca88bddb4951';root=Path(r'C:\111\herness\lab\tasks\T-626-evidence\model-snapshot');p=root/'model.safetensors.partial';fin=root/'model.safetensors';out=Path(r'C:\111\herness\lab\tasks\T-628-evidence');out.mkdir(parents=True,exist_ok=True)
assert p.is_file() and p.stat().st_size==504365056;assert 0<=p.stat().st_size<723674912
expected=723674912;url=f'https://huggingface.co/{repo}/resolve/{revision}/model.safetensors';t0=time.monotonic();limit=390;attempts=0
while p.stat().st_size<expected and time.monotonic()-t0<limit:
    got=p.stat().st_size;attempts+=1;rem=expected-got;req=urllib.request.Request(url,headers={'Range':f'bytes={got}-','Accept-Encoding':'identity'});status=None;chunk=0
    try:
        with urllib.request.urlopen(req,timeout=12) as resp,p.open('ab') as w:
            status=resp.status
            if status==206:
                cr=resp.headers.get('Content-Range','');assert cr.startswith(f'bytes {got}-{expected-1}/'),cr
            elif status==200:
                assert got==0,'origin ignored resume range; reject overwrite of prior prefix'
            else:raise ValueError(f'unexpected status {status}')
            while time.monotonic()-t0<limit:
                b=resp.read(262144)
                if not b:break
                assert w.tell()+len(b)<=expected,'oversize weight stream';w.write(b);chunk+=len(b)
                if int(time.monotonic()-t0)%10==0:print('progress',w.tell(),'delta_chunk',chunk,'status',status,flush=True)
    except Exception as exc:
        print('retry',attempts,status,type(exc).__name__,str(exc)[:180],'at',p.stat().st_size,'new',chunk,flush=True)
        if time.monotonic()-t0>=limit:break
        time.sleep(min(2,limit-(time.monotonic()-t0)));continue
    if status!=206 and p.stat().st_size<expected:print('early eof',status,p.stat().st_size,'new',chunk,flush=True)
(size,) = p.stat().st_size,;summary={'resumed_from':504365056,'expected':expected,'now':size,'status_attempts':attempts,'range_resume_verified':attempts>0,'elapsed_seconds':round(time.monotonic()-t0,3),'completed':size==expected}
if size==expected:p.replace(fin);summary['complete_path_exists']=(root/'model.safetensors').is_file()
(out/'resume-fetch-observation.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8');print(summary,flush=True)
if not size==expected:raise SystemExit(2)
