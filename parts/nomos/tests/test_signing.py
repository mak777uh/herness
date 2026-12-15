"""Signed manifests verify offline, and stop verifying when the content changes."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from nomos import signing


def core_available() -> bool:
    try:
        signing.core_binary()
        return True
    except signing.SigningError:
        return False


@unittest.skipUnless(core_available(), "Rust core is not built")
class SigningTests(unittest.TestCase):
    def setUp(self):
        self.pair = signing.keygen()

    def test_a_key_pair_is_hex(self):
        self.assertEqual(len(self.pair["private"]), 64)
        self.assertEqual(len(self.pair["public"]), 64)
        int(self.pair["private"], 16)

    def test_a_signature_verifies_over_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.json"
            path.write_text(json.dumps({"b": 1, "a": 2}), encoding="utf-8")
            signature = signing.sign_file(path, self.pair["private"])
            self.assertTrue(signing.verify_file(path, self.pair["public"], signature))

    def test_a_changed_file_does_not_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.json"
            path.write_text(json.dumps({"a": 1}), encoding="utf-8")
            signature = signing.sign_file(path, self.pair["private"])
            path.write_text(json.dumps({"a": 2}), encoding="utf-8")
            self.assertFalse(signing.verify_file(path, self.pair["public"], signature))

    def test_whitespace_does_not_break_the_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.json"
            path.write_text(json.dumps({"a": 1, "b": 2}), encoding="utf-8")
            signature = signing.sign_file(path, self.pair["private"])
            path.write_text(json.dumps({"a": 1, "b": 2}, indent=4), encoding="utf-8")
            self.assertTrue(signing.verify_file(path, self.pair["public"], signature))

    def test_a_manifest_verifies_against_the_current_registry(self):
        manifest = signing.build_manifest(self.pair["private"], self.pair["public"])
        result = signing.verify_manifest(manifest)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["modules"], manifest["payload"]["modules"])

    def test_a_manifest_with_another_digest_fails(self):
        manifest = signing.build_manifest(self.pair["private"], self.pair["public"])
        manifest["payload"]["digest"] = "0" * 64
        result = signing.verify_manifest(manifest)
        self.assertFalse(result["ok"])
        self.assertIn("current registry", result["reason"])

    def test_a_manifest_with_a_broken_signature_fails(self):
        manifest = signing.build_manifest(self.pair["private"], self.pair["public"])
        manifest["signature"] = "0" * 128
        result = signing.verify_manifest(manifest)
        self.assertFalse(result["ok"])
        self.assertIn("signature", result["reason"])


class MissingCoreTests(unittest.TestCase):
    def test_a_missing_manifest_is_an_error(self):
        with self.assertRaises(signing.SigningError):
            signing.load_manifest(Path("/nonexistent/manifest.json"))


if __name__ == "__main__":
    unittest.main()
