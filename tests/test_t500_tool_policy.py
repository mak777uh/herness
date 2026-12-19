"""T-500 tests: typed tool-error classification and pure conditional tool visibility."""
from __future__ import annotations
import sys, unittest
from dataclasses import dataclass
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from core import tool_policy as tp


@dataclass
class Out:
    stdout: bytes
    stderr: bytes
    exit_code: int


TOOLS = [tp.ToolDescriptor("read_file"), tp.ToolDescriptor("fetch", requires=("web",)), tp.ToolDescriptor("web_search", requires=("web", "search"))]


class T500(unittest.TestCase):
    def test_classify_text_codes(self):
        self.assertEqual(tp.classify_text("").code, "ok")
        for text, code in (("UNKNOWN_TOOL: foo", "not_found"), ("request timed out", "timeout"), ("permission denied", "denied"),
                           ("not-allowed by policy", "policy"), ("invalid args: path", "invalid_args"), ("no such file", "not_found"),
                           ("tool unavailable now", "unavailable"), ("operation cancelled", "cancelled"), ("weird failure", "unknown")):
            self.assertEqual(tp.classify_text(text).code, code, text)

    def test_classify_tool_output(self):
        self.assertEqual(tp.classify_tool_output(Out(b"ok", b"", 0)).code, "ok")
        self.assertEqual(tp.classify_tool_output(Out(b"", b"UNKNOWN_TOOL: x", 2)).code, "not_found")
        self.assertEqual(tp.classify_tool_output(Out(b"", b"TIMEOUT: slow", 1)).code, "timeout")
        self.assertEqual(tp.classify_tool_output(Out(b"", b"DENIED: outside", 2)).code, "denied")
        self.assertEqual(tp.classify_tool_output(Out(b"", b"REFUSED: not allowed", 2)).code, "policy")
        self.assertEqual(tp.classify_tool_output(Out(b"", b"INVALID_ARGS: bad", 2)).code, "invalid_args")

    def test_conditional_visibility(self):
        p0 = tp.ToolPolicy(())
        self.assertEqual(p0.visible_names(TOOLS), ["read_file"])
        p1 = tp.ToolPolicy(("web",))
        self.assertEqual(p1.visible_names(TOOLS), ["read_file", "fetch"])
        p2 = tp.ToolPolicy(("web", "search"))
        self.assertEqual(p2.visible_names(TOOLS), ["read_file", "fetch", "web_search"])

    def test_conditional_dispatch_does_not_invoke_hidden(self):
        called = []
        def runner(name, args): called.append(name); return Out(b"done", b"", 0)
        ran, res = tp.conditional_dispatch("web_search", {}, tools=TOOLS, policy=tp.ToolPolicy(("web",)), runner=runner)
        self.assertFalse(ran); self.assertIsInstance(res, tp.TypedToolError); self.assertEqual(res.code, "denied")
        self.assertEqual(called, [])
        ran, res = tp.conditional_dispatch("nope", {}, tools=TOOLS, policy=tp.ToolPolicy(("web",)), runner=runner)
        self.assertFalse(ran); self.assertEqual(res.code, "not_found")
        ran, res = tp.conditional_dispatch("web_search", {"q": "x"}, tools=TOOLS, policy=tp.ToolPolicy(("web", "search")), runner=runner)
        self.assertTrue(ran); self.assertEqual(res.exit_code, 0); self.assertEqual(called, ["web_search"])

    def test_error_for_unavailable_and_as_dict(self):
        e = tp.error_for_unavailable("fetch", "capability off")
        self.assertEqual(e.code, "unavailable"); self.assertIn("fetch", e.message); self.assertEqual(e.as_dict()["code"], "unavailable")


if __name__ == "__main__":
    unittest.main(verbosity=2)
