import json,hashlib
from pathlib import Path
h=Path(r"C:\111\herness\intake\history.jsonl"); rows=[]
for l in h.read_text(encoding="utf-8").splitlines():
 try: rows.append(json.loads(l))
 except Exception: pass
for r in rows:
 t=str(r.get("task",""))+" "+str(r.get("display",""))
 if "привет" in t.lower() or "просто ответь" in t.lower() or "Да просто" in t:
  print({k:r.get(k) for k in ("id","task","display","answer","verdict","kind","pending","seconds","at","asked_at")})
print("last row keys",rows[-1].keys() if rows else None)
