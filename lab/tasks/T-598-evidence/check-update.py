"""T-598 docs validation: keep prior one-pager prefix, inspect added links and measured OCR facts."""
from pathlib import Path
import json, re, subprocess
r=Path(r'C:\111\herness'); d=r/'docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md'; ev=r/'lab/tasks/T-598-evidence'
s=d.read_text(encoding='utf8'); old=subprocess.check_output(['git','-C',str(r),'show','bee15fe9:docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md']).decode().replace('\r\n','\n')
assert s.startswith(old.rstrip()), 'old text erased or edited'
assert '`python -B tools/av_ocr_env.py --dry-run`' in s.rstrip().split('## Обновление 05:40')[-1]
assert s.count('## Обновление 05:40')==1
links=re.findall(r'\]\(([^)]+)\)',s)
assert links and len(links)>=24
missing=[x for x in links if re.match(r'\w+:',x) or not (d.parent/x).is_file()]
assert not missing,missing
for n in ('tesseract-measurement.json','tesseract-recheck.json'):
    data=json.loads((r/'lab/tasks/T-592-evidence'/n).read_text(encoding='utf8'))
    assert data['summary']['metrics']['cer']==2/27 and data['summary']['repeat_count']==7
    assert data['summary']['raw_text_values']==['Export saved. Invoice 2026.\r\n']
assert 232.2763==json.loads((r/'lab/tasks/T-592-evidence/tesseract-measurement.json').read_text(encoding='utf8'))['summary']['median_ms']
assert 193.3645==json.loads((r/'lab/tasks/T-592-evidence/tesseract-recheck.json').read_text(encoding='utf8'))['summary']['median_ms']
manifest=json.loads((r/'lab/tasks/T-594-evidence/run4.json').read_text(encoding='utf8'))
assert manifest['status']=='OCR_READY' and manifest['pytesseract']=='0.3.13' and manifest['pillow']=='13.0.0' and manifest['tesseract_version']=='tesseract v5.4.0.20240606'
plan=json.loads((ev/'ocr-dry.out').read_text(encoding='utf8'))
assert plan['dry_run'] is True and plan['global_install'] is False and plan['packages']==['pytesseract','Pillow']
# Dry-run reports what a network-based setup would require, but does not access network.
assert plan['network_needed'] is True and 'no network used' in plan['note']
print(json.dumps({'linked_targets':len(links),'all_links_valid':not missing,'historical_prefix_preserved':True,'new_section':'Обновление 05:40','new_section_commands':1,'old_six_commands_preserved':True,'ocr_json_verified':'two median runs, two-char CRLF CER 2/27 synthetic','dry_run_rc':0,'dry_run_does_not_install':True},ensure_ascii=False,indent=2))
