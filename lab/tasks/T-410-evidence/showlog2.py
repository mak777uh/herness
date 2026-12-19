t=open(r'C:\111\herness\lab\tasks\T-410-evidence\unittest-t410.log',encoding='utf-8').read()
i=t.find('FAIL:')
print(t[i:i+700])
