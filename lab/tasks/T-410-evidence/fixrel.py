p=r'C:\111\herness\core\ratchet_relevance.py'
s=open(p,encoding='utf-8').read()
old='''    if inv_has_model and mech_has_model:
        return {"relation": "model", "relevant": True, "why": "mechanic addresses model-level subject"}'''
new='''    if inv_has_model and mech_has_measure and mech_has_model:
        return {"relation": "model-measure", "relevant": True, "why": "mechanic directly measures model-level subject"}
    if inv_has_model and mech_has_measure:
        return {"relation": "measure-only", "relevant": False, "why": "invariant about model; mechanic only measures code/process — code vs model gap"}
    if inv_has_model and mech_has_model:
        return {"relation": "model", "relevant": True, "why": "mechanic addresses model-level subject"}'''
assert s.count(old)==1
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
q=r'C:\111\herness\lab\tasks\T-410-evidence\test_t410_ratchet_relevance.py'
t=open(q,encoding='utf-8').read()
t=t.replace('self.assertTrue(r3["relevant"]); self.assertEqual(r3["relation"], "model")','self.assertTrue(r3["relevant"]); self.assertEqual(r3["relation"], "model-measure")')
open(q,'w',encoding='utf-8',newline='\n').write(t)
print('ok')
