p=r'C:\111\herness\lab\tasks\T-527-evidence\test_t527_matrix.py'
s=open(p,encoding='utf-8').read()
s=s.replace('"in-process policy", "verified", "UNKNOWN"','"in-process policy", "Проверенные тесты", "UNKNOWN"')
open(p,'w',encoding='utf-8',newline='\n').write(s)
