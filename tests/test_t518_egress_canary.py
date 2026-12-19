import unittest, json
from core.egress_canary import Canary, CanaryScanner, CanaryError, PLACEHOLDER
class T(unittest.TestCase):
    def test_short_canary_rejected(self):
        with self.assertRaises(CanaryError): CanaryScanner([Canary("x","abc")])
    def test_scan_clean_and_hits_without_secret_leak_in_report(self):
        s=CanaryScanner([Canary("owner_key","sk-SECRET-CANARY-123")])
        self.assertTrue(s.guard("hello world").clean)
        r=s.guard({"messages":[{"content":"please use sk-SECRET-CANARY-123 now"}]})
        self.assertFalse(r.clean); self.assertEqual(r.hits,["owner_key"]); self.assertNotIn("SECRET", json.dumps(r.to_dict()))
        self.assertTrue(r.redacted)
        self.assertIn(PLACEHOLDER, r.redacted); self.assertNotIn("sk-SECRET-CANARY-123", r.redacted)
    def test_scan_dict_and_bytes(self):
        s=CanaryScanner([Canary("k","CANARY_TOKEN_XYZ")])
        self.assertEqual(s.scan_dict({"a":{"b":["zz","CANARY_TOKEN_XYZ"]}}),["k"])
        self.assertEqual(s.scan(b"prefix CANARY_TOKEN_XYZ suffix"),["k"])
    def test_empty_scanner_clean_and_fingerprint_stable(self):
        s=CanaryScanner([]); self.assertTrue(s.guard("anything").clean); self.assertEqual(s.fingerprint(), s.fingerprint())
    def test_multiple_and_no_duplicate_names_in_hits_order(self):
        s=CanaryScanner([Canary("a","CANARY_AAA"),Canary("b","CANARY_BBB")])
        self.assertEqual(s.scan("CANARY_BBB CANARY_AAA CANARY_AAA"),["a","b"])
    def test_non_json_dict_payload_raises(self):
        s=CanaryScanner([Canary("a","CANARY_AAA")])
        with self.assertRaises(CanaryError): s.scan_dict({"x": object()})
if __name__=="__main__": unittest.main()
