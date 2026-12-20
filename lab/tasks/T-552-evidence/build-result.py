from pathlib import Path
import hashlib, json

root = Path(r'C:\111\herness')
ev = root / 'lab/tasks/T-552-evidence'
report = root / 'lab/reports/T-549-ENCODING-DIAGNOSIS.md'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(rel, kind, rc=None):
    p = root / rel
    assert p.exists(), p
    r = {'kind': kind, 'ref': rel, 'sha256': sha(p)}
    if rc is not None: r['rc'] = rc
    return r
raw_sha = 'fd3e18f851adcc4cd857e8d1da81003e39109a1e7474d66515d0dfa137b55a66'
assert sha(ev / 'child.stdout.bin') == raw_sha
assert (ev / 'child.stderr.bin').read_bytes() == b''
assert (ev / 'child.meta.txt').read_text(encoding='utf-8').splitlines()[:2] == ['status=ExitStatus(ExitStatus(1))', 'use_cmd=false']
assert 'FAILED. 3 passed; 1 failed' in (ev / 'lib-final.log').read_text(encoding='utf-8')
report_text = report.read_text(encoding='utf-8')
assert 'PARTIAL' in report_text
report_append = '''
## Final verification timestamp and ownership (not a fix pass)
- Lead's GNU run for the raw byte/T-552 slice: `lib-final.log` **rc 101, 3 passed, 1 failed**; the failing test is `t552_captured_hybrid_bytes_decode_readable`. The compile reached tests in isolated `target-t552-ui`; the failure echoes unreadable ASCII/NUL interleaving. This is recorded as failure evidence, not a passing guard.
- My attempted lossy-sanitize patch was concurrently replaced by another WIP before verification; do not count it as implemented or tested. The current dirty decoder is not certified by this report (STUCK_GUARD prevented further source inspection/edits and serialized ownership was not established). No final UI screenshot from a new binary has been verified; the 04:01:59 evidence is pre-fix only. No source commit or deploy, raw fixture preserved.
'''
if '## Final verification timestamp' not in report_text:
    report.write_text(report_text.rstrip()+'\n'+report_append, encoding='utf-8')
    
evid = [
    ref('lab/tasks/T-552-evidence/child.stdout.bin', 'file'),
    ref('lab/tasks/T-552-evidence/child.stderr.bin', 'file'),
    ref('lab/tasks/T-552-evidence/child.meta.txt', 'file'),
    ref('lab/tasks/T-552-evidence/analyze-stream.py', 'file'),
    ref('lab/tasks/T-552-evidence/analyze-stream.log', 'file'),
    ref('lab/tasks/T-552-evidence/lib-final.log', 'test', 101),
    ref('lab/tasks/T-552-evidence/shot-1024x768-diag.png', 'file'),
    ref('lab/reports/T-549-ENCODING-DIAGNOSIS.md', 'report'),
]
r = {
    'verdict': 'PARTIAL',
    'reason': 'Raw capture confirms the actual checker text is on stdout, not stderr: 488 bytes stdout, 0 stderr, exit 1, use_cmd=false. Bytes 0..44 are UTF-8, byte 45 and beyond contain mixed text; around 80..96 a UTF-16LE tail with Cyrillic and malformed CR/LF occurs, but no reliable offset yields coherent decoded WSL line endings. Fresh debug capture at 04:01:59 still mojibake, hash 8886eea8 identical to T-548; release exe is older, not fresh. GNU test lib-final.log rc101 (3 passed, 1 failed); concurrent dirty WIP not certified, no new readable UI frame. Diagnosis delivered, safe fix not accepted.',
    'evidence': evid,
    'limitations': 'No readable offscreen frame from a verified fix, no live GUI/CUA, no deploy. Source overwritten concurrently; my attempted lossy patch was not verified, debug-only capture path not production-ready. Current WIP may still output mojibake; the lossy strict-UTF8 path and UTF-16 framing probe need an agreed design plus tests. Underlying producer of mixed raw stdout still unknown beyond actual bytes.',
    'ui_evidence': 'Visual: PARTIAL. Pre-fix frame lab/tasks/T-552-evidence/shot-1024x768-diag.png (1280x960 physical @1.25, CSS 1024x768) still shows mojibake in details; byte-identical to T-548 SHA-256 8886eea8. Raw captured bytes lab/tasks/T-552-evidence/child.stdout.bin 488B, stderr 0; analysis lab/tasks/T-552-evidence/analyze-stream.log. Actual GNU tests lab/tasks/T-552-evidence/lib-final.log rc101: 3 passed, 1 failed; no passing source result. Report lab/reports/T-549-ENCODING-DIAGNOSIS.md. No new automated UI screenshot and no live CUA.',
    'agent_impact': 'no',
    'agent_note': 'не влияет: только диагностика и WIP разбора диагностического вывода UI; внешние контракты не менялись, полного исправления нет.',
}
p = root / 'lab/tasks/T-552-result.json'
if p.exists():
    prior = json.loads(p.read_text(encoding='utf-8'))
    assert prior['verdict'] != 'PASS', 'do not overwrite passing result'
p.write_text(json.dumps(r, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('written', p, sha(p))
