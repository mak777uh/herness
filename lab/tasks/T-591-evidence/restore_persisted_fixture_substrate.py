from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tools/av_event_model_r0.py';s=p.read_text(encoding='utf-8')
def change(old,new):
    global s
    assert s.count(old)==1,(old[:75],s.count(old));s=s.replace(old,new)
change('''    def snapshot(self, at):
        return {"checkpoint": self.checkpoint(at), "ledger": copy.deepcopy(self.ledger.to_dict())}''','''    def snapshot(self, at):
        return {"checkpoint": self.checkpoint(at), "ledger": copy.deepcopy(self.ledger.to_dict())}

    @classmethod
    def from_snapshot(cls, snapshot, *, restore=False):
        """Create a fresh synthetic projection from the persisted fixture substrate. No OS state restoration."""
        cp=copy.deepcopy(snapshot["checkpoint"])
        rows=[{"id":k,"action":n["action"],"dependencies":n["dependencies"],"requires":n["requires"],"initial":n["state"]} for k,n in cp["nodes"].items()]
        fresh=cls(rows, ledger_id=cp["ledger"]["ledger_id"])
        for key,value in cp["nodes"].items():
            fresh.nodes[key]["last_event"]=value["last_event"];fresh.nodes[key]["reason"]=value["reason"]
        fresh.watermark=cp["watermark"];fresh.watermark_time=cp["watermark_time"]
        fresh.journal_revision=cp["journal_revision"]
        fresh.journal=[]
        fresh.last_checkpoint_digest=cp["digest"]
        if restore:
            fresh.restore(snapshot)
        return fresh''')
change('''    def restore(self, snapshot):
        """Research recovery preconditions, not real rollback. Caller-built substrate can be checked independently."""
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("checkpoint"), dict):
            raise ProjectionError("CHECKPOINT_SCHEMA")
        cp = snapshot["checkpoint"]''','''    def restore(self, snapshot):
        """Recover only from a validated matching prebuilt fixture substrate; no real rollback or effect reconciliation."""
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("checkpoint"), dict):
            raise ProjectionError("CHECKPOINT_SCHEMA")
        cp = snapshot["checkpoint"]''')
change('''        if not yes:
            raise ProjectionError("CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH")
        if snapshot.get("unaccounted_tail"):
            raise ProjectionError("RECOVERY_UNKNOWN_TAIL")
        if snapshot.get("uncertain_dispatch") and snapshot.get("reconciled") is not True:
            raise ProjectionError("RECOVERY_RECHECK_REQUIRED")
        self.ledger = ledger''','''        if not yes:
            raise ProjectionError("CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH")
        if snapshot.get("unaccounted_tail"):
            raise ProjectionError("RECOVERY_UNKNOWN_TAIL")
        if snapshot.get("uncertain_dispatch") and snapshot.get("reconciled") is not True:
            raise ProjectionError("RECOVERY_RECHECK_REQUIRED")
        if snapshot.get("unaccounted_tail") or (snapshot.get("uncertain_dispatch") and snapshot.get("reconciled") is not True):
            raise ProjectionError("RECOVERY_GATE_UNEXPECTED")
        if cp.get("journal_revision") is not None and self.journal_revision != 0 and cp["journal_revision"] != self.journal_revision:
            raise ProjectionError("CHECKPOINT_SUBSTRATE_HISTORY_MISMATCH")
        self.watermark = cp["watermark"]
        self.ledger = ledger''')
p.write_text(s,encoding='utf-8',newline='\n')
# Tests instantiate matching restored substrate explicitly, not a wrong initial-state object.
p=Path(__file__).resolve().parents[3]/'tests/test_av_event_invalidation.py';s=p.read_text(encoding='utf-8')
old='''    s=json.loads(d.canon(p.snapshot(stamp)))
    q=make();q.last_checkpoint_digest=s['checkpoint']['digest']
    return s,q'''
new='''    s=json.loads(d.canon(p.snapshot(stamp)))
    q=d.Projection.from_snapshot(s)
    return s,q'''
assert s.count(old)==1;s=s.replace(old,new)
# Timeout is after checkpoint; pause journal revision order should not prevent new event rejection next.
p.write_text(s,encoding='utf-8',newline='\n')
print('Recover only into matching canonical versioned substrate, not arbitrary object with no nodes')
