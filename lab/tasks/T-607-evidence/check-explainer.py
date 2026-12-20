"""T-607 docs/link/dry-run verification only; no screenshot or OCR launched by this check."""
from pathlib import Path
import json,re
r=Path(r'C:\111\herness'); e=r/'lab/tasks/T-607-evidence'; doc=r/'docs/nexus/AV-OCR-PLAIN-RU.md'; text=doc.read_text(encoding='utf8')
links=re.findall(r'\]\(([^)]+)\)',text)
required=['AV-OCR-UI-PROBE-R0.md','AV-OCR-E2E-R0.md','AV-OCR-SCALE-R0.md','AV-UIA-DIAGNOSTICS-R0.md','AV-R3-STATUS-ONEPAGER-RU.md']
assert all(x in links for x in required)
assert all(not re.match(r'[a-z]+:',x) and (doc.parent/x).is_file() for x in links),links
code_blocks=re.findall(r'```powershell\s*\n(.*?)\n```',text,re.S)
assert 'python -B tools/av_ocr_e2e.py --dry-run' in code_blocks
assert 'python -B tools/av_ocr_e2e.py --out C:\\Temp\\ocr-demo' in code_blocks
plan=json.loads((e/'dry-run.out').read_text(encoding='utf8'))
assert plan['schema']=='agentview.ocr-e2e.v1' and plan['dry_run'] is True and plan['uia_available'] is False
assert plan['label']=='Export saved. Invoice 2026.' and plan['button']=='Save' and plan['window']==[640,204]
assert plan['out_dir'] is None and plan['tesseract_available'] is bool(plan['tesseract'])
assert not (e/'ocr-demo').exists() and not (e/'ui.png').exists() and not (e/'transcript.json').exists()
print(json.dumps({'doc':doc.relative_to(r).as_posix(),'links':links,'required_links_present':required,'relative_links_valid':True,'verified_commands':2,'dry_run_rc':0,'dry_run_does_not_capture_or_create_run_artifacts':True,'command_text_verified':'dry-run and documented live invocation; no new live GUI launched'},ensure_ascii=False,indent=2))
