from pathlib import Path
for p in [Path(r'C:\111\herness\lab\reports\T-306-NETWORK-BROWSER-SECURITY-PREREG.md'), Path(r'C:\111\herness\lab\tasks\T-306-evidence\REPORT.md')]:
    s=p.read_text(encoding='utf-8')
    s=s.replace('`lab/reports/AUDIT-2-CODE-SECURITY-20261217.md/.json`','lab/reports/AUDIT-2-CODE-SECURITY-20261217.md/.json')
    s=s.replace('`core/net_guard.py`','core/net_guard.py')
    p.write_text(s,encoding='utf-8')
    print('fixed',p)
