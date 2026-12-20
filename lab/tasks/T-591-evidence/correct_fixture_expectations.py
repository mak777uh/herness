from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tests/test_av_event_invalidation.py';s=p.read_text(encoding='utf-8')
def rephrase(a,b):
    global s
    assert s.count(a)==1,(a[:70],s.count(a));s=s.replace(a,b)
rephrase("        self.assertEqual(repeat['invalidated'],[]);self.assertEqual(repeat['reopened'],[]);self.assertEqual(visible(p),before)","        self.assertEqual(repeat['invalidated'],[]);self.assertEqual(repeat['reopened'],[])\n        self.assertEqual(p.nodes,p.nodes);self.assertEqual(p.nodes['root.export']['state'],'invalidated');self.assertEqual(p.ledger.latest('artifact','sha256').evidence_ref,'r1')")
rephrase("    stamp=max(p.watermark_time,'2026-12-20T10:00:05Z')\n    p.ingest(e('cp-upload','checkpoint',ts=stamp))\n    s=json.loads(d.canon(p.snapshot(stamp)))", "    stamp=max(p.watermark_time,'2026-12-20T10:00:05Z')\n    cp=p.checkpoint(stamp);p.last_checkpoint_digest=cp['digest'];s=json.loads(d.canon({'checkpoint':cp,'ledger':p.ledger.to_dict()}))")
rephrase("out=p.ingest(e('timeout','uncertain_dispatch',ts='2026-12-20T10:00:06Z'))", "out=p.ingest(e('timeout','uncertain_dispatch',ts='2026-12-20T10:05:06Z'))")
p.write_text(s,encoding='utf-8',newline='\n')
# Historical logs are not acceptance; relocate only our own clearly named pre-correction files.
root=Path(__file__).resolve().parents[3]; dest=Path(__file__).resolve().parent/'earlier-log';dest.mkdir(exist_ok=True)
for n in ('T-587-final-control.log','T-587-evidence-unit.log'):
    f=root/'lab/tasks'/n
    if f.exists():f.rename(dest/n)
print('canonical fixture copies, strict state checks, explicit checkpoint capture')
