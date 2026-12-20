p=r'C:\111\herness\core\reconcile.py'
s=open(p,encoding='utf-8').read()
old='''    alias_entries = legacy.get("map") if isinstance(legacy, dict) and isinstance(legacy.get("map"), dict) else (legacy if isinstance(legacy, dict) else {})'''
assert s.count(old)==1
new='''    # legacy-map.json may hold metadata keys (schema/decision/...) alongside aliases; alias values are
    # canonical task-ID strings matching T-\\d+ (metadata prose is ignored).
    raw_legacy = legacy if isinstance(legacy, dict) else {}
    alias_entries = {}
    for k, v in raw_legacy.items():
        if not isinstance(k, str): continue
        canon = v if isinstance(v, str) else (v.get("canonical_id") if isinstance(v, dict) else None)
        if isinstance(canon, str) and __import__("re").fullmatch(r"T-\\d+", canon):
            alias_entries[k] = canon'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
