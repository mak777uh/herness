from pathlib import Path
p=Path(r'C:\111\herness\lab\reports\T-319-ENFORCEMENT-REMEDIATION.md'); s=p.read_text(encoding='utf-8')
s=s.replace('`lab/tasks/T-319-evidence/attempt-registry-fail.log`','lab/tasks/T-319-evidence/build-registry-check.log')
s=s.replace('`lab/tasks/T-319-evidence/after-revert.log`','lab/tasks/T-319-evidence/build-registry-check-after-revert.log')
p.write_text(s,encoding='utf-8')
p=Path(r'C:\111\herness\lab\tasks\T-319-evidence\REPORT.md'); s=p.read_text(encoding='utf-8')
s=s.replace('`research/outputs/enforcement-active-remediation-t319.json`','research/outputs/enforcement-active-remediation-t319.json')
p.write_text(s,encoding='utf-8')
print('fixed')
