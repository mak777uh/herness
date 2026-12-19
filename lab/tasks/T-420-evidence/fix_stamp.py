p=r'C:\111\herness\bin\build_room.py'
s=open(p,encoding='utf-8').read()
old='''        sources.update((manifest.get("copy") or {}).keys())
        sources.update(manifest.get("verify") or [])'''
assert s.count(old)==1
new='''        sources.update((manifest.get("copy") or {}).keys())
        # `verify` items are image-side paths (e.g. "failures"), not host paths; only add them if they
        # actually exist as host sources (legacy manifests listed host-relative names).
        sources.update(v for v in (manifest.get("verify") or []) if (ROOT / v).exists())'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
