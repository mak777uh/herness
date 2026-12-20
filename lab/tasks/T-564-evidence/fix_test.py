p=r'C:\111\herness\lab\tasks\T-564-evidence\test_t564.py'
s=open(p,encoding='utf-8').read()
s=s.replace('"не подключено"','"Не подключено"').replace('"не live-бенчмарк"','"Не live-бенчмарк"')
open(p,'w',encoding='utf-8',newline='\n').write(s)
