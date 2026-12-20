from pathlib import Path
p=Path(__file__).resolve().parents[3]/"tests/test_agent_view_verification.py"
s=p.read_text(encoding="utf-8")
old="""        def visit(entry, chain, inherited_hidden=False, inherited_password=False):"""
new="""        def visit(entry, chain, parent, inherited_hidden=False, inherited_password=False):"""
assert old in s
s=s.replace(old,new)
old="""                item = self.node(entry, self.node_digest(chain), self.node_digest(chain[:-1]) if len(chain) > 1 else None)"""
new="""                item = self.node(entry, self.node_digest(chain), parent)"""
assert old in s
s=s.replace(old,new)
old="""            visit(top, ())"""
new="""            visit(top, (), None)"""
assert old in s
s=s.replace(old,new)
old="""            for child in entry.get("children", []):
                visit(child, (*chain, self.node_digest((self.uid, chain, self.node_key(child)))), hidden, password)"""
new="""            for child in entry.get("children", []):
                if not hidden and not password:
                    current = self.node_digest((self.uid, chain, self.node_key(child)))
                    child_parent = parent if parent is not None else node_id_for_parent
                else:
                    child_parent = parent
                visit(child, (*chain, self.node_digest((self.uid, chain, self.node_key(child)))), child_parent, hidden, password)"""
assert old in s
s=s.replace(old,new)
s=s.replace("""                item = self.node(entry, self.node_digest(chain), parent)
                selected.append((item, chain))""", """                item = self.node(entry, self.node_digest(chain), parent)
                node_id_for_parent = item["id"]
                selected.append((item, chain))""", 1)
# Root parent remains None for all hidden/visible siblings. Remove unused inferred-parent logic from output.
old="""        if any(n["parent"] is not None and n["parent"] not in ids for n, _ in selected):
            raise TypedFailure("SCHEMA_INVALID")"""
assert old in s
# Set explicit code hygiene: never use empty-parent branches. Validate at insertion instead.
oldblock="""    def node(self, entry: dict, nid: str, parent: str | None) -> dict:
        # No raw values are copied. Validate raw safety without re-checking unfiltered role/value keys as output fields.
        if not isinstance(self.clean_name(entry.get("name", "")), str) or not isinstance(entry.get("kind", entry.get("role", "")), str):
            raise TypedFailure("SCHEMA_INVALID")"""
assert oldblock in s
newblock=oldblock+"""
        if not isinstance(entry.get("bounds"), list) or len(entry["bounds"]) != 4 or any(type(x) is not int or x < 0 for x in entry["bounds"]):
            raise TypedFailure("SCHEMA_INVALID")"""
s=s.replace(oldblock,newblock)
# Semantic node path is constructed from neighbor-independent key (automation id/name/role/geometry key).
compile(s,str(p),"exec")
p.write_text(s,encoding="utf-8",newline="\n")
print("explicit parent threading and required geometry corrected in the fixture oracle")
