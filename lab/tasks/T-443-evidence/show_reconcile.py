l=open(r'C:\111\herness\core\reconcile.py',encoding='utf-8').read().split('\n')
for i,x in enumerate(l):
    if 'fullmatch' in x or 'legacy_items' in x or 'alias_entries' in x: print(i+1, x[:140])
