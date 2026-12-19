p=r'C:\111\herness\lab\tasks\T-377-evidence\test_t377_protocol.py'
s=open(p,encoding='utf-8').read()
s=s.replace('"limitations":"lim","verdict":verdict,"ui_evidence":ui_evidence,','"limitations":"lim","reason":"r","verdict":verdict,"ui_evidence":ui_evidence,')
open(p,'w',encoding='utf-8',newline='\n').write(s)
