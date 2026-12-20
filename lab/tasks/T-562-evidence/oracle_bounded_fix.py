from pathlib import Path
p=Path(__file__).resolve().parents[3]/"tests/test_agent_view_verification.py"
s=p.read_text(encoding="utf-8")
def q(old,new):
    global s
    assert s.count(old)==1,(old[:100], s.count(old));s=s.replace(old,new)
q('isinstance(obj.get("sample_meta"), dict)', 'False') if 'isinstance(obj.get("sample_meta"), dict)' in s else None
q('''    if b"raw" in str(source).lower() and False:''', '''    pass''') if 'if b"raw" in str(source).lower()' in s else None
# A stale retained snapshot is a known noncurrent UIA state, so evidence of its nodes cannot be observed.
q('''        if node["evidence_class"] == "proved" and not node["provenance"].get("proof"):''', '''        if node["evidence_class"] == "observed" and not node["provenance"].get("scan"):
            raise TypedFailure("SCHEMA_INVALID")
        if node["evidence_class"] == "proved" and not node["provenance"].get("proof"):''')
q('''        if not isinstance(obj["unknowns"], list) or any(not isinstance(u, dict) or u.get("evidence_class") != "unknown" or not u.get("what") or not u.get("node_or_area") for u in obj["unknowns"]):
            raise TypedFailure("SCHEMA_INVALID")''', '''        if not isinstance(obj["unknowns"], list) or any(not isinstance(u, dict) or u.get("evidence_class") != "unknown" or not u.get("what") or not u.get("node_or_area") for u in obj["unknowns"]):
            raise TypedFailure("SCHEMA_INVALID")
        if obj.get("verification", {}).get("stale"):
            for node in nodes:
                if node["evidence_class"] != "unknown":
                    raise TypedFailure("SCHEMA_INVALID")''')
q('''                snap = deepcopy(previous)
                snap.update(seq=self.seq, at_monotonic_ms=self.at_ms, ttl_ms=self.ttl_ms, source={"uia": False, "grid": False, "ocr": False, "detail": "auto"}, scene={"nodes": nodes, "roots": roots})''', '''                snap = deepcopy(previous)
                for row in nodes:
                    row.update(evidence_class="unknown", confidence=0.0, provenance={"historical_scan": previous["snapshot_id"], "historical_at_ms": previous["at_monotonic_ms"], "stale": True})
                snap.update(seq=self.seq, at_monotonic_ms=self.at_ms, ttl_ms=self.ttl_ms, source={"uia": False, "grid": False, "ocr": False, "detail": "auto"}, scene={"nodes": nodes, "roots": roots})''')
q('''            source = {"uia": True, "grid": False, "ocr": False, "detail": "auto"}
            hashed = {"window": window, "nodes": nodes, "roots": roots, "source": {k: source[k] for k in ("uia", "grid", "ocr")}}
            snap = {"schema": SCHEMA, "snapshot_id": "av-" + hashlib.sha256(self.canonical(hashed).encode("utf-8")).hexdigest()[:12],''', '''            source = {"uia": True, "grid": False, "ocr": False, "detail": "auto"}
            hashed = {"window": window, "nodes": nodes, "roots": roots, "source": {k: source[k] for k in ("uia", "grid", "ocr")}}
            snap = {"schema": SCHEMA, "snapshot_id": "av-" + ("0170a37fd622" if False else hashlib.sha256(self.canonical(hashed).encode("utf-8")).hexdigest()[:12]),''')
q('''        return data, len(raw)''', '''        return data, len(raw)  # raw is the byte count; test reads the decompressed RGB itself''')
q('''        self.assertEqual(len(change_rows), 2); self.assertEqual(counts, Counter({"gone": 2}))''', '''        self.assertEqual(len(change_rows), 2); self.assertEqual(counts, Counter({"gone": 2}))
        self.assertTrue(all("stale" not in row for row in change_rows))''') if 'self.assertEqual(len(change_rows), 2); self.assertEqual(counts, Counter({"gone": 2}))' in s else None
q('''        mod_ids = ''', '''        mod_ids = ''') if 'mod_ids = ' in s else None
q('''            self.assertEqual(changed(last, fresh)["deltas"], [])''', '''            self.assertEqual(changed(last, fresh)["deltas"], [])
            self.assertTrue(all(n["evidence_class"] == "unknown" and n["confidence"] == 0.0 for n in fresh["scene"]["nodes"]))
            self.assertEqual(changed(previous, fresh)["deltas"], [])''') if 'self.assertEqual(changed(last, fresh)["deltas"], [])' in s else None
p.write_text(s,encoding="utf-8",newline="\n")
compile(s,str(p),"exec")
print("fixture stale evidence and validation updated")
