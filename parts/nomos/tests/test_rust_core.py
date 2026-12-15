"""The Rust core is a second implementation, not a rewrite: it must agree."""

from __future__ import annotations

import json
import pathlib
import subprocess
import unittest

from helpers import ROOT

from nomos.canonical import digest

CANDIDATES = (
    ROOT / "core" / "target" / "release" / "nomos-core",
    ROOT / "core" / "target" / "debug" / "nomos-core",
)


def binary() -> pathlib.Path | None:
    for candidate in CANDIDATES:
        if candidate.exists():
            return candidate
        if candidate.with_suffix(".exe").exists():
            return candidate.with_suffix(".exe")
    return None


@unittest.skipUnless(binary(), "Rust core is not built")
class ParityTests(unittest.TestCase):
    def setUp(self):
        self.binary = binary()

    def test_every_corpus_digest_matches(self):
        files = [p for p in (ROOT / "corpus").rglob("*.json") if not p.name.startswith("_")]
        files += sorted((ROOT / "stacks").glob("*.json"))
        for path in files:
            value = json.loads(path.read_text(encoding="utf-8"))
            expected = digest(value)
            observed = subprocess.run([str(self.binary), "digest", str(path)],
                                      capture_output=True, text=True).stdout.strip()
            self.assertEqual(expected, observed, str(path))

    def test_the_canonical_form_is_identical(self):
        path = next((ROOT / "corpus").rglob("*.json"))
        value = json.loads(path.read_text(encoding="utf-8"))
        from nomos.canonical import canonical_bytes
        observed = subprocess.run([str(self.binary), "canon", str(path)],
                                  capture_output=True, text=True).stdout
        self.assertEqual(canonical_bytes(value).decode("utf-8"), observed)

    def test_the_tool_rejects_bad_usage(self):
        result = subprocess.run([str(self.binary), "digest"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
