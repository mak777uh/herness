p=r'C:\111\herness\lab\tasks\T-534-evidence\mkres534.py'
s=open(p,encoding='utf-8').read()
s=s.replace('target\\tmp\\t391\\ui-home-t532','target/tmp/t391/ui-home-t532')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
