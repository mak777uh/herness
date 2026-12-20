"""T-424 additive negative controls; repo board is never modified."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bin import evidence_truth as et
from bin import verification_record as vr
from bin import verify_journal as vj
from bin import verify_claims as vc


def chain(events):
    prev = "genesis"
    out = []
    for i, payload in enumerate(events, 1):
        ev = dict(payload, seq=i, prev=prev)
        ev["hash"] = et.digest(json.dumps(ev, ensure_ascii=False, sort_keys=True).encode("utf-8"))
        out.append(ev); prev = ev["hash"]
    return out, prev


class EvidenceTruthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "art.txt").write_bytes(b"observable bytes\n")
        self.h = et.digest(b"observable bytes\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_asserted_not_storage_not_reproduction(self):
        r = et.inspect_evidence(self.root, {"kind": "test", "ref": "python -m unittest ... rc=0", "rc": 0, "sha256": self.h})
        self.assertEqual(r["state"], "asserted")

    def test_missing_absolute_traversal_refused(self):
        for ref in ("absent.txt", str(self.root / "art.txt"), "../art.txt", "https://example.test/x", ""):
            with self.subTest(ref=ref):
                self.assertEqual(et.inspect_evidence(self.root, {"kind": "file", "ref": ref, "sha256": self.h})["state"], "asserted")

    def test_stored_and_hash_verified(self):
        for claimed, state in ((None, "stored"), (self.h, "hash-verified"), ("0" * 64, "stored")):
            r = et.inspect_evidence(self.root, {"kind": "file", "ref": "art.txt", "sha256": claimed})
            self.assertEqual(r["state"], state)
        (self.root / "empty").write_bytes(b"")
        self.assertEqual(et.inspect_evidence(self.root, {"kind": "file", "ref": "empty", "sha256": et.digest(b"")})["state"], "stored")

    def test_correction_requires_link_author_reason_evidence_verdict(self):
        old = {"verdict": "PASS", "sha256": self.h}
        new = {"verdict": "PARTIAL", "supersedes": self.h, "supersedes_verdict": "PASS", "author": "lead", "reason": "narrative contradiction", "evidence": [{"ref": "art.txt"}]}
        self.assertEqual(et.correction_check(old, new), [])
        for k in ("supersedes", "author", "reason", "evidence", "verdict", "supersedes_verdict"):
            bad = dict(new); bad.pop(k)
            self.assertTrue(et.correction_check(old, bad), k)
        self.assertEqual(old["verdict"], "PASS")

    def test_claims_status(self):
        self.assertEqual([et.claims_exit(x) for x in ("OK", "UNKNOWN", "MISSING", "FAIL")], [0, 2, 2, 1])
        for code in ("not-runnable", "fail"):
            with mock.patch.object(vc, "parse", return_value=[{"id": "C-1", "text": "claim", "cmd": "description", "expect": ""}]), mock.patch("sys.stdout"):
                self.assertNotEqual(vc.main([]), 0)

    def test_journal_strict_and_external_head(self):
        events, head = chain([{"event": "a"}, {"event": "b"}])
        p = self.root / "events.jsonl"
        def check(data, n=2, hd=head):
            p.write_bytes(data)
            return et.verify_journal(p, expected_count=n, external_head=hd)["state"]
        self.assertEqual(check(b""), "EMPTY")
        data = "".join(json.dumps(e) + "\n" for e in events).encode()
        self.assertEqual(check(data), "HASH-VERIFIED")
        self.assertEqual(check(data, hd="0" * 64), "INVALID")
        self.assertEqual(check(data, n=1), "INVALID")
        self.assertEqual(check(data[:-1]), "INVALID")
        self.assertEqual(check(data.replace(b'"a"', b'"c"', 1)), "INVALID")
        legacy = (json.dumps({"event": "a"}) + "\n").encode()
        self.assertEqual(check(legacy), "INVALID")
        self.assertEqual(check(legacy + data), "INVALID")
        p.unlink(); self.assertEqual(et.verify_journal(p, expected_count=2, external_head=head)["state"], "UNKNOWN")
        p.write_bytes(data); self.assertEqual(et.verify_journal(p)["state"], "UNKNOWN")

    def test_record_binds_content_and_controls(self):
        at = self.root / "art.txt"
        with mock.patch.object(vr, "ROOT", self.root), mock.patch.object(vr, "head_commit", return_value="a" * 40), mock.patch.object(vr, "git_output", return_value="git version 2"), mock.patch.object(vr, "collect_controls", return_value={"cases": 1, "rc0": 1}):
            record = vr.build("art.txt", "C-1", "E-1")
            self.assertEqual(vr.validate(record), [])
            self.assertEqual(record["artifact_sha256"], self.h)
            at.write_bytes(b"changed after build\n")
            self.assertIn("artifact_sha256", " ".join(vr.validate(record)))
        self.assertIn("artifact_sha256 отсутствует", " ".join(vr.validate({"control_status": "UNKNOWN"})))

    def test_missing_crypto_is_unverified_not_zero(self):
        with self.assertRaises(ImportError):
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: F401
        main = Path(__file__).resolve().parents[1] / "bin" / "host_anchor_verify.py"
        script = [
            "import importlib.abc, importlib.util, sys",
            "class Block(importlib.abc.MetaPathFinder):",
            "    def find_spec(self, name, path, target=None):",
            "        if name in ('nacl', 'cryptography'): raise ModuleNotFoundError(name)",
            "sys.meta_path.insert(0, Block())",
            "spec=importlib.util.spec_from_file_location('ha', r'" + str(main) + "')",
            "m=importlib.util.module_from_spec(spec); sys.modules['ha']=m; spec.loader.exec_module(m)",
        ]
        import subprocess, sys
        proc = subprocess.run([sys.executable, "-c", "\n".join(script)], capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("requires PyNaCl or cryptography", proc.stderr)

    def test_board_audit_readonly_denominators(self):
        board = self.root / "board.json"
        board.write_text(json.dumps({"tasks": [{"id": "T-1", "status": "done", "verdict": "PASS", "evidence": [{"kind": "file", "ref": "art.txt", "sha256": self.h}, {"kind": "test", "ref": "unittest", "rc": 0}]}]}))
        before = board.read_bytes()
        a = et.audit_board(board, self.root)
        self.assertEqual(a["denominator"], 2)
        self.assertEqual({k: v for k, v in a["states"].items() if v}, {"hash-verified": 1, "asserted": 1})
        self.assertEqual(board.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
