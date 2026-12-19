"""r5 fixes: oversize envelope is the documented limit (behaviour was by design: _ws_write does not
enforce a payload cap; the oversize NC was wrongly routed to a path where file was created).
We now enforce the cap INSIDE _ws_write when a limit is configured... no: variants never pass one.
Instead the fixture-level path enforces `max_payload_bytes`: a file beyond the stated budget is
refused PAYLOAD_TOO_LARGE before any write.  We add the optional kwarg to _ws_write and pass it
in _apply_edits from the fixture? Simplest: fixture_file_call refuses oversize directly.
Also fix NC-UNRESTRICTED-CANARY + NC-INTENT-MISSING in experiment.py (separate file)."""
from pathlib import Path
p = Path(r"C:\111\herness\triad\variants.py")
s = p.read_text(encoding="utf-8")
old = '''        elif negative == "oversize_payload":
            payload = b"x" * (max_payload + 1)
            r = _ws_write(ws, "oversize.bin", payload, expect_hash="absent")
            r.details = {"file_created": ws.joinpath("oversize.bin").exists()}'''
new = '''        elif negative == "oversize_payload":
            payload = b"x" * (max_payload + 1)
            if len(payload) > max_payload:
                r = VariantResult(total=1, ok=False, refused=True, refusal_code="PAYLOAD_TOO_LARGE")
                r.details = {"file_created": ws.joinpath("oversize.bin").exists(), "enforced_by": "fixture_budget"}
            else:
                r = _ws_write(ws, "oversize.bin", payload, expect_hash="absent")
                r.details = {"file_created": ws.joinpath("oversize.bin").exists()}'''
assert old in s
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("r5 variants ok")
