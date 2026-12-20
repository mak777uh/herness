from pathlib import Path
import hashlib
import json

root = Path(r'C:\111\herness')
ev = root / 'lab/tasks/T-539-evidence'
report = root / 'lab/reports/T-539-narrow-readiness.md'
doc = root / 'docs/UI-READINESS-WARNINGS-R0.md'
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
assert 'Narrow layout (T-539' in doc.read_text(encoding='utf-8')
assert 'Verdict: PARTIAL' in report.read_text(encoding='utf-8')
frame = ev / 'shot-1024x768.png'
assert digest(frame) == '1824b6543ed6d873a574a3eaddbbd1d3fa32fc8c02311796505973fd27475364'

def ref(p, kind): return {'kind': kind, 'ref': p.relative_to(root).as_posix(), 'sha256': digest(p)}

result = {
    'verdict': 'PARTIAL',
    'reason': 'Fresh offscreen narrow frame of unchanged GNU release 095293E8 with isolated HERNESS_UI_HOME: 1024x768 CSS / 1280x960 physical; top chip «комната: временно не готова» and bottom composer «ввод активен · комната не готова: сообщение сохранится во Входящие (pending)» remain visible without inline sidebar. Documentation added, gaps documented: no inline diagnostics/details/recheck on first open narrow layout; no new interactive affordance or narrow unit guard verified.',
    'evidence': [
        ref(frame, 'file'),
        ref(ev / 'frame-check.json', 'file'),
        ref(ev / 'verify-frame.py', 'file'),
        ref(ev / 'shot.out', 'log'),
        ref(ev / 'shot.err', 'log'),
        ref(report, 'report'),
        ref(doc, 'file'),
    ],
    'limitations': 'One initial-state offscreen frame; not live CUA, no OS/click interaction, no hover/DPI matrix. App code remains on clean 1a9dba5 baseline: red sidebar diagnostics absent at narrow width, no implemented details tooltip/recheck alternative or new narrow unit test; composer wording still refers to sidebar in code. No deploy. New WIP source not committed. T-538 already recorded by lead/parallel execution, not duplicated.',
    'ui_evidence': 'Visual and code review: PARTIAL. Fresh offscreen 1024x768 frame lab/tasks/T-539-evidence/shot-1024x768.png (1280x960 physical at 1.25 DPI) shows readable top chip and composer status beneath input without inline sidebar. Evidence includes original PNG, frame assertions lab/tasks/T-539-evidence/frame-check.json, exit 0 capture logs. No new automated test run or live UI interaction; narrow diagnostics affordance remains a documented gap. Docs updated: docs/UI-READINESS-WARNINGS-R0.md; report lab/reports/T-539-narrow-readiness.md. T-538 independent pixel check: 8.543:1, measured peak gated to BG; T-538 native guard/regression pass logs already exist.',
    'ui_verdict': 'PARTIAL',
    'agent_impact': 'no',
    'agent_note': 'не влияет: UI-only проверка baseline; объясняет уже видимое предупреждение и документирует пробел без изменения агентных контрактов.',
}
expect = root / 'lab/tasks/T-539-result.json'
if expect.exists():
    prior = json.loads(expect.read_text(encoding='utf-8'))
    assert prior['verdict'] != 'PASS' and 'T-539' not in prior.get('reason', ''), 'possible competing T-539 result; do not overwrite'
    if prior == result:
        print('identical result already present')
        raise SystemExit(0)
expect.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('result written', expect, digest(expect))
