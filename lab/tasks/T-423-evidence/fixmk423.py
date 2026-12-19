p=r'C:\111\herness\lab\tasks\T-423-evidence\mkres423.py'
s=open(p,encoding='utf-8').read()
s=s.replace('{args JSON}','args JSON').replace('{name, args}','name/args').replace('{name","args}','name/args')
# also the report comment line contains {name, args} in the t423 fixture test name line description; already replaced globally
open(p,'w',encoding='utf-8',newline='\n').write(s)
