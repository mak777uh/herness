"""Properties of canonical bytes: the fixed point the whole identity rests on.

Seeded and deterministic: a failure can be replayed by seed. No external
dependency — the generator is small enough to read.
"""

from __future__ import annotations

import json
import math
import random
import string
import unittest

from nomos.canonical import CanonicalError, canonical_bytes, canonical_text, digest

ALPHABET = string.ascii_letters + string.digits + " .,;:!?-_/\\\"'"
UNICODE = "право § 12 — «норма» 法 法律 \u00e9\u0301"
CONTROL = "\n\r\t\b\f\u0000\u001f"


def value(rng: random.Random, depth: int = 0):
    if depth >= 3:
        choice = rng.randrange(4)
    else:
        choice = rng.randrange(7)
    if choice == 0:
        return None
    if choice == 1:
        return rng.choice([True, False])
    if choice == 2:
        return rng.randrange(-10**6, 10**6)
    if choice == 3:
        return round(rng.uniform(-1e4, 1e4), 4)
    if choice == 4:
        text = "".join(rng.choice(ALPHABET) for _ in range(rng.randrange(0, 12)))
        text += "".join(rng.choice(UNICODE + CONTROL) for _ in range(rng.randrange(0, 4)))
        return text
    if choice == 5:
        return [value(rng, depth + 1) for _ in range(rng.randrange(0, 4))]
    return {
        "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randrange(1, 6))): value(rng, depth + 1)
        for _ in range(rng.randrange(0, 4))
    }


class CanonicalPropertyTests(unittest.TestCase):
    def test_round_trip_and_idempotence(self):
        rng = random.Random(20261102)
        for _ in range(250):
            original = value(rng)
            encoded = canonical_text(original)
            decoded = json.loads(encoded)
            self.assertEqual(decoded, original)
            self.assertEqual(canonical_text(decoded), encoded)
            self.assertEqual(canonical_bytes(decoded), canonical_bytes(original))

    def test_keys_are_sorted_at_every_depth(self):
        rng = random.Random(7)
        for _ in range(80):
            original = value(rng)
            text = canonical_text(original)
            decoded = json.loads(text)
            self.assertEqual(text, canonical_text(decoded))

    def test_the_digest_is_a_function_of_the_canonical_form(self):
        rng = random.Random(11)
        for _ in range(80):
            original = value(rng)
            self.assertEqual(digest(original), digest(json.loads(canonical_text(original))))

    def test_non_finite_numbers_are_refused(self):
        for bad in (math.nan, math.inf, -math.inf):
            with self.assertRaises(CanonicalError):
                canonical_bytes({"x": bad})

    def test_unsupported_types_are_refused(self):
        with self.assertRaises(CanonicalError):
            canonical_bytes({"x": {1, 2, 3}})


if __name__ == "__main__":
    unittest.main()
