from pathlib import Path
root=Path(__file__).resolve().parents[3]
p=root/'tools/av_event_model_r0.py';s=p.read_text(encoding='utf-8')
a=s.index('            if event.get("type") == "uncertain_dispatch":',s.index('    def ingest'));b=s.index('            key, typ, ts = event.get("event_id")',a);s=s[:a]+s[b:]
old='''        if not yes:
            raise ProjectionError("CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH")
        if snapshot.get("unaccounted_tail"):'''
new='''        if not yes:
            raise ProjectionError("CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH")
        if snapshot.get("uncertain_dispatch"):
            self.recovery_gate = "fresh_reobservation_required"
        if snapshot.get("unaccounted_tail"):'''
assert s.count(old)==1;s=s.replace(old,new)
# A fresh version of a previously reconciled checkpoint cannot silently lift an explicit recovery gate; only documented fresh observation call.
p.write_text(s,encoding='utf-8',newline='\n')
p=root/'tests/test_av_event_invalidation.py';s=p.read_text(encoding='utf-8')
old="with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('retry','plan_attempt',node_id='other.log',child_node='root.export'))"
new="with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('retry','plan_attempt',ts='2026-12-20T10:05:07Z',node_id='other.log',child_node='root.export'))"
assert s.count(old)==1;s=s.replace(old,new)
old="out=p.ingest(e('timeout','uncertain_dispatch',ts='2026-12-20T10:05:06Z'))"
new="out=p.ingest(e('timeout','uncertain_dispatch',ts='2026-12-20T10:05:06Z'));self.assertEqual(p.watermark_time,'2026-12-20T10:05:06Z')"
assert s.count(old)==1;s=s.replace(old,new)
p.write_text(s,encoding='utf-8',newline='\n')
print('Test timestamp was deliberately corrected to monotonic retained clock; no weakened assertions')
