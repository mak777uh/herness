import sys, unittest, json
sys.path.insert(0, r'C:\111\herness')
from core.canonical_bytes import canonical_bytes, seal_digest, digest_transport_bytes, normalize_lf, canonical_text

class T406(unittest.TestCase):
    def test_jcs_sorted_compact_utf8_lf(self):
        v = {"b": 1, "a": "я", "c": [1, {"z": 2, "y": 3}]}
        b = canonical_bytes(v)
        self.assertEqual(b, '{"a":"я","b":1,"c":[1,{"y":3,"z":2}]}'.encode("utf-8"))
        self.assertNotIn(b"\r", b)

    def test_crlf_transport_does_not_break_digest(self):
        v = {"schema": "x", "items": ["a", "b"]}
        lf = canonical_text(v).encode("utf-8")
        crlf_line = lf + b"\r\n"
        multiline_lf = lf.replace(b",", b",\n")
        multiline_crlf = multiline_lf.replace(b"\n", b"\r\n")
        self.assertEqual(seal_digest(v), digest_transport_bytes(lf))
        self.assertEqual(seal_digest(v), digest_transport_bytes(crlf_line))
        self.assertEqual(seal_digest(v), digest_transport_bytes(multiline_crlf))
        self.assertNotEqual(seal_digest(v), digest_transport_bytes(crlf_line.replace(b'"b"', b'"c"')))

    def test_lone_cr_normalized(self):
        self.assertEqual(normalize_lf("a\rb\r\nc\nd"), "a\nb\nc\nd")

    def test_empty_and_order_independence(self):
        self.assertEqual(canonical_text({}), "{}")
        self.assertEqual(seal_digest({"a": 1, "b": 2}), seal_digest({"b": 2, "a": 1}))

if __name__ == '__main__':
    unittest.main(verbosity=2)
