p=r'C:\111\herness\core\reconcile.py'
s=open(p,encoding='utf-8').read()
a=s.index('    raw_legacy = legacy if isinstance(legacy, dict) else {}')
b=s.index('    alias_targets: dict[str, list[str]] = defaultdict(list)',a)
new='''    raw_legacy = legacy if isinstance(legacy, dict) else {}
    legacy_items = raw_legacy.get("items") if isinstance(raw_legacy.get("items"), dict) else {}
    alias_entries = {}
    for k, v in legacy_items.items():
        canon = v.get("task_id") if isinstance(v, dict) else v
        if isinstance(canon, str) and __import__("re").fullmatch(r"T-\\\\d+", canon):
            alias_entries[k] = canon
'''
s=s[:a]+new+s[b:]
# fix count of legacy_aliases
s=s.replace('''"legacy_aliases": sum(1 for k, v in (alias_entries.items() if isinstance(alias_entries, dict) else []) if isinstance(k, str))''','''"legacy_aliases": len(alias_entries)''')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
