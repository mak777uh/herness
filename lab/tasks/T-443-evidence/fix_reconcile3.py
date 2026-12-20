p=r'C:\111\herness\core\reconcile.py'
s=open(p,encoding='utf-8').read()
s=s.replace('fullmatch(r"T-\\\\d+", canon)','fullmatch(r"T-\\d+", canon)')
open(p,'w',encoding='utf-8',newline='\n').write(s)
