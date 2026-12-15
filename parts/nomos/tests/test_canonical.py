"""Canonical form and identity: a digest must mean one thing forever."""

from __future__ import annotations

import json
import unittest

from helpers import make_module

from nomos.canonical import canonical_bytes, canonical_text, digest, sha256_hex


class CanonicalTests(unittest.TestCase):
    def test_key_order_is_irrelevant(self):
        a = {"b": 1, "a": {"d": [1, 2], "c": None}}
        b = {"a": {"c": None, "d": [1, 2]}, "b": 1}
        self.assertEqual(canonical_bytes(a), canonical_bytes(b))

    def test_fixed_point(self):
        payload = {"z": [1, 2.5, "é"], "a": {"k": True}}
        once = canonical_bytes(payload)
        self.assertEqual(canonical_bytes(json.loads(once)), once)

    def test_no_whitespace(self):
        self.assertEqual(canonical_text({"a": 1, "b": [2]}), '{"a":1,"b":[2]}')

    def test_nan_is_refused(self):
        from nomos.canonical import CanonicalError

        with self.assertRaises(CanonicalError):
            canonical_bytes({"x": float("nan")})

    def test_digest_is_stable_across_processes(self):
        # Python's hash randomisation must not reach the digest.
        self.assertEqual(digest({"a": 1}), sha256_hex(b'{"a":1}'))


class ModuleIdentityTests(unittest.TestCase):
    def test_semantic_uid_survives_reanchoring(self):
        module = make_module("m1")
        variant = make_module("m1", anchor_value={"quote": "A different quote of the same norm.", "lang": "en",
                                                  "sha256": sha256_hex(b"x")})
        self.assertEqual(module.uid, variant.uid, "the same norm must keep one semantic identity")
        self.assertNotEqual(module.digest, variant.digest, "a different artifact must not keep one digest")

    def test_uid_changes_with_the_norm(self):
        a = make_module("m1", conditions=["consent_given"])
        b = make_module("m1", conditions=["contract_needed"])
        self.assertNotEqual(a.uid, b.uid)

    def test_translation_does_not_change_uid(self):
        a = make_module("m1")
        b = make_module("m1", anchor_value={"quote": "Контроллер обрабатывает персональные данные.", "lang": "ru",
                                            "sha256": sha256_hex(b"y")})
        self.assertEqual(a.uid, b.uid)


if __name__ == "__main__":
    unittest.main()
