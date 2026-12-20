import json
d=json.load(open(r'C:\111\herness\lab\tasks\legacy-map.json',encoding='utf-8'))
print(type(d), list(d.keys())[:12] if isinstance(d,dict) else len(d))
for k,v in (d.items() if isinstance(d,dict) else []):
    print(k, type(v).__name__, str(v)[:120]); 
