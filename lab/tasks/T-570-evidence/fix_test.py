p=r'C:\111\herness\lab\tasks\T-570-evidence\test_t570.py'
s=open(p,encoding='utf-8').read()
old='for lm in re.finditer(r"\\]\\(([^)]+)\\)", s):'
assert old in s, 'anchor missing'
s=s.replace(old,'for lm in re.finditer(r"(?<!\\\\)\\]\\(([^)\\n]+)\\)", s):')
open(p,'w',encoding='utf-8',newline='\n').write(s)
