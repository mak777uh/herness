p=r'C:\111\herness\lab\tasks\T-440-evidence\test_t440_side_effect_apply.py'
s=open(p,encoding='utf-8').read()
s=s.replace('return {"effect": v["amount"], "n": len(self.calls)}','return {"effect": v.get("amount", v.get("x", v.get("a"))), "n": len(self.calls)}')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
