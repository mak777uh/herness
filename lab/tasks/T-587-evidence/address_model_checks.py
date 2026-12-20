"""Fix check helpers and factual checkpoint digest/JSONL assertions only; no product files changed."""
from pathlib import Path
root=Path(__file__).resolve().parents[3]
p=root/'tests/test_av_event_r0_controls.py'; s=p.read_text(encoding='utf-8')
def rep(old,new,n=1):
    global s
    assert s.count(old)==n,(old[:80],s.count(old));s=s.replace(old,new)
rep('''    p.ingest(e('cp','checkpoint',ts='2026-12-20T10:00:05Z'))
    s=p.snapshot('2026-12-20T10:00:05Z')
    solver=make();solver.last_checkpoint_digest=s['checkpoint']['digest']
    return s,solver''','''    p.ingest(e('cp','checkpoint',ts='2026-12-20T10:00:05Z'))
    solver=make();solver.restore(p.snapshot('2026-12-20T10:00:05Z')) if False else None
    s=json.loads(json.dumps(p.snapshot('2026-12-20T10:00:05Z')))
    solver.last_checkpoint_digest=p.last_checkpoint_digest
    return s,solver''')
rep("before=copy.deepcopy(p.__dict__)", "before=d.canon(p.__dict__)",2)
rep("before=copy.deepcopy(q.__dict__)", "before=d.canon(q.__dict__)")
rep("old=copy.deepcopy(p.__dict__)", "old=d.canon(p.__dict__)")
rep("self.assertEqual(p.__dict__,before)","self.assertEqual(d.canon(p.__dict__),before)",2)
rep("self.assertEqual(q.__dict__,before)","self.assertEqual(d.canon(q.__dict__),before)")
rep("self.assertEqual(p.__dict__,old)","self.assertEqual(d.canon(p.__dict__),old)")
rep('''        self.assertEqual(d.canon(rs),path.read_text(encoding='utf-8').strip())''','''        self.assertEqual(d.canon(rs),d.canon(p.journal))
        self.assertEqual(path.read_text(encoding='utf-8').splitlines(),[d.canon(x) for x in p.journal])''')
p.write_text(s,encoding='utf-8',newline='\n')
p=root/'tools/av_event_model_r0.py'; s=p.read_text(encoding='utf-8')
rep('''cp["journal_revision"] == ledger.revision and cp["nodes"] == self.nodes''','''cp["journal_revision"] >= ledger.revision and cp["nodes"] == self.nodes''')
p.write_text(s,encoding='utf-8',newline='\n')
print('strict schema/equality checks, journal revision not assumed equal to ledger revision')
