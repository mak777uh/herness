for p in [r'C:\111\herness\triad\variants.py', r'C:\111\herness\triad\experiment.py', r'C:\111\herness\triad\__init__.py']:
    try:
        s=open(p,encoding='utf-8').read()
    except Exception as e:
        print(p,'ERR',e); continue
    print('===',p,len(s))
    import re
    for m in re.finditer(r'^(def |class )([a-zA-Z_][a-zA-Z0-9_]*)',s,re.M):
        n=m.group(2)
        if 'inject' in n.lower() or 'extract' in n.lower() or 'baseline' in n.lower() or 'direct' in n.lower() or 'reinject' in n.lower(): print(' ', n)
    i=s.find('injection_rank_extract'); print(s[max(0,i-300):i+900] if i>=0 else 'no name')
