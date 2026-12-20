from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tools/av_event_invalidation_demo.py'; s=p.read_text(encoding='utf-8')
def r(a,b):
    global s
    assert s.count(a)==1,(a[:80],s.count(a));s=s.replace(a,b)
# No-op marker: reviewed fact retains evidence class unless independently observed.
old='''            elif typ in {"invalidate_fact","fact_reviewed"}:
                fid=event.get("fact_id");prev=oldledger._facts.get(fid)
                if prev is None:raise ProjectionError("FACT_UNKNOWN")
                if typ=="fact_reviewed":
                    fact=Fact.from_dict(event["fact"])
                    if fact.valid_until<=ts or fact.subject!=prev.subject or fact.predicate!=prev.predicate or fact.value!=prev.value:
                        raise ProjectionError("FRESH_COMPATIBLE_OBSERVATION_REQUIRED")
                    if fact.observed_at<=prev.observed_at:raise ProjectionError("EVIDENCE_NOT_REFRESHED")
                    if fact.evidence_ref==prev.evidence_ref and fact.evidence_class!=prev.evidence_class:raise ProjectionError("EVIDENCE_PROMOTION_FORBIDDEN")
                    # Re-observation must be independent of the stale record, and no earlier anonymous same-source attempt revives.
                    if self.ledger.is_expired(prev,ts) and (fact.evidence_class!=prev.evidence_class or fact.value!=prev.value):raise ProjectionError("SOURCE_CONTRADICTION_REQUIRES_RECHECK")
                    self.ledger.append(fact);self.ledger.latest(prev.subject,prev.predicate)
                    raise ProjectionError("T566_APPEND_APPENDS_HISTORY", "use fact_observed for fresh direct evidence; review receipt does not extend TTL by itself")
                else:
                    self.ledger.invalidate(fid,now=ts,reason=event.get("reason","external_change"))'''
new='''            elif typ in {"invalidate_fact","fact_reviewed"}:
                fid=event.get("fact_id");prev=oldledger._facts.get(fid)
                if prev is None:raise ProjectionError("FACT_UNKNOWN")
                if typ=="fact_reviewed":
                    fact=Fact.from_dict(event["fact"])
                    if fact.valid_until<=ts or fact.subject!=prev.subject or fact.predicate!=prev.predicate or fact.value!=prev.value:
                        raise ProjectionError("FRESH_COMPATIBLE_OBSERVATION_REQUIRED")
                    if fact.observed_at<=prev.observed_at:raise ProjectionError("EVIDENCE_NOT_REFRESHED")
                    if fact.evidence_ref==prev.evidence_ref and fact.evidence_class!=prev.evidence_class:raise ProjectionError("EVIDENCE_PROMOTION_FORBIDDEN")
                    self.ledger.append(fact)
                    fact_review_done=self.ledger.latest(prev.subject,prev.predicate)
                else:
                    self.ledger.invalidate(fid,now=ts,reason=event.get("reason","external_change"))'''
r(old,new)
r('''                if changed or conflict:
                    for n in self.downstream(fk):
                        nd=self.nodes[n]
                        if nd["status"] in {"verified","ready"}:
                            nd["status"]="planned";reopen.append(n);
                            if n=="plan.export":invalid.append(n)
                        elif nd["status"]=="planned" and n=="plan.export":invalid.append(n)
                        nd["reason"]="source_changed_requires_dependent_projection";nd["last_event"]=fk''','''                if changed or conflict:
                    seeds=self.downstream(fk)
                    for n in seeds:
                        nd=self.nodes[n]
                        if nd["status"] in {"verified","ready"}:
                            nd["status"]="invalidated" if nddependencies else "planned"
                            if nd["status"]=="invalidated":invalid.append(n)
                            else:reopen.append(n)
                            nd["last_event"]=key
                        elif nd["status"]=="planned":invalid.append(n);nd["last_event"]=key
                        nd["reason"]="source_changed_requires_fresh_recheck_or_recovery"''')
# fix nddependencies placeholder with direct conditional while keeping avoid double-loop.
s=s.replace('"invalidated" if nddependencies else "planned"', '"invalidated" if n in {d["to"] for d in self.dependencies} else "planned"')
p.write_text(s,encoding='utf-8',newline='\n')
compile(s,str(p),'exec'); print('demo invalidation and reviewed receipt semantics updated')
