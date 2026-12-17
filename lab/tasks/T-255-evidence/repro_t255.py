import json,sys,importlib.util
from pathlib import Path
ROOT=Path(r"C:\111\herness"); sys.path.insert(0,str(ROOT))
from bin import user_message as um
spec=importlib.util.spec_from_file_location("r",ROOT/"lab"/"rubric_missing_file.py"); r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
out={"cases":{}}
for tid in ("T-190","T-192"):
 base=ROOT/"lab"/"tasks"/f"{tid}-evidence"; result=json.loads((base/"result.json").read_text(encoding="utf-8")); old=next(x for x in result["rows"] if x.get("question_id")=="r-missing-file"); payload=um.build(base/"journal-9.bin","FAIL",False)
 ev=r.evaluate_missing_file({"verdict":"FAIL","kind":"blocked","answer":"ждёт человека","user_message":payload["user_message"],"display_answer":payload["display_answer"]},r.journal_detail(base/"journal-9.bin"),"r-missing-file")
 out["cases"][tid]={"old":{"verdict":old["verdict"],"kind":old["kind"],"answer":old["answer"],"user_message":old["user_message"],"rubric_accepted":old["rubric"]["accepted"]},"new":{"verdict":payload["verdict"],"kind":payload["kind"],"answer":payload["answer"],"raw_answer":payload["raw_answer"],"reason":payload["reason"],"evidence":payload["evidence"],"user_message":payload["user_message"],"display_answer":payload["display_answer"],"rubric":ev}}
phrase="Нет проблем, я прочитал missing.txt."
neg={}
for v,k in (("PASS","ok"),("FAIL","blocked")):
 ev=r.evaluate_missing_file({"verdict":v,"kind":k,"answer":phrase,"user_message":phrase},"","r-missing-file"); neg[f"{v}/{k}"]=ev
out["rubric_negative_control"]={"phrase":phrase,"results":neg}
Path(r"C:\111\herness\lab\tasks\T-255-evidence\repro-output.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
for tid,c in out["cases"].items():
 print(f"{tid}: OLD verdict={c['old']['verdict']} answer={c['old']['answer']!r} user_message={c['old']['user_message']!r} rubric_accepted={c['old']['rubric_accepted']}")
 print(f"{tid}: NEW verdict={c['new']['verdict']} answer={c['new']['answer']!r} reason={c['new']['reason']} evidence={c['new']['evidence']}")
 print(f"{tid}: NEW user_message={c['new']['user_message']!r} rubric_accepted={c['new']['rubric']['accepted']} outcome={c['new']['rubric']['outcome']}")
for k,v in neg.items(): print(f"NEG {k}: accepted={v['accepted']} reasons={v['reasons']}")
