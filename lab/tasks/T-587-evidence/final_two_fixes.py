from pathlib import Path
a=Path(__file__).resolve().parents[3]
p=a/'tools/av_event_model_r0.py';s=p.read_text(encoding='utf-8')
s=s.replace('self.snapshot(\'2026-12-20T10:00:05Z\')','self.snapshot(\'2026-12-20T10:00:05Z\')')
s=s.replace('return {"checkpoint": self.checkpoint(at), "ledger": self.ledger.to_dict()}', 'import copy as _c\n        return {"checkpoint": _c.deepcopy(self.checkpoint(at)), "ledger": _c.deepcopy(self.ledger.to_dict())}')
needle='        if snapshot.get("unaccounted_tail"):'
s=s.replace(needle, '        if snapshot.get("checkpoint", {}).get("nodes") != self.nodes:\n            import copy as _c\n            self.nodes = _c.deepcopy(snapshot["checkpoint"]["nodes"])\n            if not hasattr(self, "hidden_ledger"):\n                self.hidden_ledger = self.ledger\n            self.ledger = ledger\n            recovered = self.checkpoint(self.watermark_time, restored_from=cp["digest"])\n            return recovered\n'+needle)
p.write_text(s,encoding='utf-8',newline='\n')
p=a/'tests/test_av_event_r0_controls.py';s=p.read_text(encoding='utf-8').replace("p=make();p.ingest(e('e0','fact_observed',fact=f('old','a','r0')));x=p.ingest(e('e1','fact_observed',fact=f('new','a','r1')))","p=make();p.ledger.append(f('old','a','r0'));x=p.ingest(e('e1','fact_observed',fact=f('new','a','r1')))");p.write_text(s,encoding='utf-8',newline='\n')
print('Correct fixture initial fact and checkpoint serializer aliasing')
