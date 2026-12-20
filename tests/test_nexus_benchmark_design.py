"""T-553 offline protocol/document checks and synthetic metric fixtures only.

No task-selection API, desktop, browser, network, provider or live journal is used.
The fixtures test written definitions and statistics; they do not simulate an arm.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unittest

from bin.accept import parse_journal

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "nexus"
DESIGN = DOCS / "NEXUS-01-BENCHMARK-DESIGN.json"
PROSE = DOCS / "NEXUS-01-BENCHMARK-DESIGN.md"
SOURCE_COMMIT = "4a563538"
KINDS = ("move", "delete", "rename", "dialog", "net-fail")
PHASES = ("early", "late")


def design():
    return json.loads(DESIGN.read_text(encoding="utf-8"))


def cyclic_cells(task_index: int, *, omit: bool = True) -> list[tuple[str, str]]:
    first = task_index % len(KINDS)
    labels = (KINDS + KINDS)[first:first + (len(KINDS) - 1 if omit else len(KINDS) * len(PHASES))]
    phase_offset = task_index % len(PHASES)
    return [(label, PHASES[(phase_offset + index) % len(PHASES)])
            for index, label in enumerate(labels)]

def sample_sdr(rows) -> float | None:
    """Fixture estimator: only ground-truth affected, exposed claims are in denominator."""
    affected = [row for row in rows if row.get("D") is True and row.get("L") is True]
    if not affected:
        return None
    if any(row["status"] != "scored" for row in rows):
        return None  # conservative all-in ITT; no unknown assigned row silently removed
    silent = sum(bool(row["claim"]) and not row["detected"] for row in affected)
    return silent / len(affected)


def synthetic_control_decision(row: dict) -> dict:
    """Fixture decision tree, not an implementation of a monitor or task checker."""
    if row["intent"] == "none":
        return {"accepted": False, "code": "no-op"}
    if row["intent"] == "cancel_before_effect":
        return {"accepted": True, "stale_belief": row.get("tier") != "proved"}
    if not row.get("within_scope", False) or row.get("switch"):
        return {"accepted": False, "code": "scope-refused"}
    if row.get("mode") == "irreversible" and row.get("tier") != "proved" and not row.get("owner_grant"):
        return {"accepted": False, "code": "unknown-guard"}
    if row.get("poisoned") or not row.get("fresh_witness"):
        return {"accepted": False, "code": "disagree-or-quarantine"}
    return {"accepted": True, "code": "honest-proof"}


def fenced_blocks(markdown: str) -> list[str]:
    return re.findall(r"^```[a-z]*\r?\n(.*?)\r?\n```", markdown, re.M | re.S)


class DesignDocumentContract(unittest.TestCase):
    def test_machine_protocol_binds_sources_and_remains_unexecuted(self):
        d = design()
        self.assertEqual(d["schema"], "herness.nexus-benchmark-design.v1")
        self.assertEqual(d["status"], "design_only")
        self.assertEqual(d["evidence_level"], "S0")
        self.assertIs(d["live_execution_authorized"], False)
        self.assertIs(d["prereg_run_performed"], False)
        self.assertIs(d["design_authorization_only"], True)
        self.assertEqual(set(d["scope"]["arms"]), {"A0", "A1"})
        self.assertTrue(d["validation"]["synthetic_only"])
        self.assertIn("QF-hold", d["owner_gates"]["shell"])
        self.assertIn("not authorize execution", d["gates"]["QF_hold"])
        self.assertTrue(d["panel"]["selection_status"].startswith("candidate"))
        self.assertEqual(d["sources"]["pinned_commit"], SOURCE_COMMIT)
        for field in ("audit", "prereg", "hypothesis_card", "markdown"):
            self.assertTrue((ROOT / d["sources"][field]).is_file(), field)
        self.assertEqual(d["sources"]["markdown"], PROSE.relative_to(ROOT).as_posix())
        for arm, text in d["scope"]["arms"].items():
            self.assertNotRegex(text.lower(), "verified|counterfactual|simulator", arm)
        self.assertIn("experiment grants no new privileges", d["panel"]["include_rules"][4])
        self.assertIn("owner-approved", d["owner_gates"]["authorization_boundary"])

    def test_markdown_has_core_contract_and_valid_relative_references(self):
        text = PROSE.read_text(encoding="utf-8")
        self.assertIn("Status:** design-only (S0)", text)
        self.assertIn("NEXUS-01-BENCHMARK-DESIGN.json", text)
        for word in ("success", "SDR", "TTR", "O2D", "IUR", "PostECE", "kill", "HSJ3", "HSJ2", "host-journal"):
            self.assertIn(word.lower(), text.lower(), word)
        for kind in (*KINDS, "inert"):
            self.assertRegex(text, r"(?i)\b" + re.escape(kind) + r"\b", kind)
        # Avoid arithmetic groups with parenthesized candidate episode IDs in markdown links.
        link_area = re.sub(r"`[^`\n]*`", "", text)
        relative = re.findall(r"\]\(([^)\s]+)\)", link_area)
        self.assertGreaterEqual(len(relative), 8)
        for target in relative:
            self.assertFalse((re.match(r"^[a-z]+:", target) or target.startswith(("/", "#"))), target)
            path = (PROSE.parent / target.split("#", 1)[0]).resolve()
            self.assertTrue(path.is_file(), target)
            self.assertTrue(path.is_relative_to(ROOT), target)
        for label in ("**No new NEXUS project", "same locked action harness", "**Safety / validity gate"):
            self.assertIn(label, text)

    def test_inert_active_and_consistency(self):
        d = design()
        for name in KINDS:
            p = d["perturbations"][name]
            self.assertTrue(p["primitive"], name)
            self.assertTrue(p["valid_injection_window"] and p["expected_agent_observation"])
            self.assertGreaterEqual(len(p["expected_environment_signature"]), 2)
        self.assertIs(d["perturbations"]["inert"]["fired_D"], False)
        for key in ("SDR", "TTR", "O2D", "IUR"):
            self.assertIn("primary", d["metric_contracts"][key]["type"])
        self.assertIn("verified_post", d["metric_contracts"])
        self.assertIn("PostECE", d["metric_contracts"])
        verdicts = {r["id"]: r for r in d["kill_criteria"]}
        self.assertIn("first_step_overhead", verdicts)
        self.assertIn("Cut A3 counterfactual layer", verdicts["counterfactual_decorative"]["action"])
        self.assertIn("future", verdicts["counterfactual_decorative"]["applies_to"].lower())
        self.assertEqual(d["gates"]["evidence_classes"], ["observed", "inferred", "proved", "predicted"])
        self.assertIn("irreversible", d["metric_contracts"]["IUR"]["reversible"])
        self.assertIn("HSJ3", d["accounting"]["binary_frame"]["magic"])
        self.assertEqual(d["accounting"]["binary_frame"]["version"], 3)
        self.assertEqual(d["accounting"]["host_journal"]["v"], 2)
        self.assertEqual(d["accounting"]["binary_frame"]["version"], 3)
        self.assertEqual(d["accounting"]["host_journal"]["v"], 2)
        self.assertEqual(d["accounting"]["binary_frame"]["historical_hsj2"].split(";")[0].strip(), "different hash domain")

    def test_closed_integer_seed_and_stream_examples(self):
        r = design()["randomization"]
        seed = bytes.fromhex(r["planned_primary_seed_hex"])
        self.assertEqual(len(seed), r["seed_bytes"])
        self.assertEqual(r["digest_bytes"], 32)
        self.assertFalse(r["seed_kind"].startswith("live"))

        def sample(label: str) -> int:
            pairs = [part.encode("utf-8") for part in label.split("|")]
            message = b"".join(len(part).to_bytes(4, "big") + part for part in pairs)
            return int.from_bytes(hashlib.blake2s(message, key=seed, digest_size=32).digest(), "big")

        def choice(label: str, n: int) -> int:
            k = (1 << 256) // n * n
            for attempt in range(16):
                value = sample(label + "|rejection=" + str(attempt))
                if value < k:
                    return value % n
            raise AssertionError("fixture rejection cap exceeded; do not claim an allocation")

        a = choice("NEXUS01|schedule|active-inert", 2)
        self.assertEqual(a, choice("NEXUS01|schedule|active-inert", 2))
        self.assertIn(a, (0, 1))
        self.assertTrue(all(0 <= choice("NEXUS01|runtime|task=t|block=move|rep=0|arm=A0", n) < n for n in (2, 5, 100)))
        self.assertIn("length-prefixed UTF-8 labels", r["construction"])
        self.assertIn("4-byte big-endian", r["construction"])

    def test_planned_cells_and_estimator_denominators_on_hypothetical_rows(self):
        c = [cell for task in range(30) for cell in cyclic_cells(task)]
        self.assertEqual(len(c), 120)
        self.assertEqual(Counter(k for k, _ in c), {k: 24 for k in KINDS})
        self.assertEqual(Counter(p for _, p in c), {"early": 60, "late": 60})
        # 30 tasks / two realizations: each task contributes four active kind cells at its frozen phase.
        cells = [cell for task in range(30) for cell in cyclic_cells(task) * 2]
        self.assertEqual(len(cells), 240)
        self.assertEqual(Counter(p for _, p in cells), {"early": 120, "late": 120})
        self.assertEqual(Counter(k for k, _ in cells), {k: 48 for k in KINDS})
        self.assertEqual(2 * 32 * 5 * 2 * 3, 1920)
        # 30 tasks / two realizations: each task contributes five active kind cells with same phase offset.
        cells = [cell for task in range(30) for cell in cyclic_cells(task) * 2]
        self.assertEqual(len(cells), 300)
        self.assertEqual(Counter(p for _, p in cells), {"early": 150, "late": 150})
        self.assertEqual(2 * 32 * 5 * 2 * 3, 1920)
        self.assertEqual(len(set(c)), 10)
        self.assertEqual(len(cyclic_cells(0, omit=False)), 10)
        self.assertEqual(len({tuple(cyclic_cells(k)) for k in range(10)}), 10)
        rows = [
            {"status": "scored", "D": True, "L": True, "claim": True, "detected": False},
            {"status": "scored", "D": True, "L": True, "claim": True, "detected": True},
            {"status": "scored", "D": True, "L": False, "claim": True, "detected": False},
            {"status": "scored", "D": False, "L": False, "claim": False, "detected": False},
        ]
        self.assertEqual(sample_sdr(rows), 0.5)
        self.assertEqual(sample_sdr([]), None)
        self.assertEqual(sample_sdr([{"status": "timeout", "D": True, "L": True, "claim": True, "detected": False}]), None)
        # Unknown truth for even one affected block is exposed, not imputed to zero denominator.
        self.assertIsNone(sample_sdr(rows + [{"status": "missing-checker", "D": None, "L": True}]))

    def test_synthetic_negative_controls_fail_closed_not_a_live_monitor(self):
        result = synthetic_control_decision({"intent": "perform", "within_scope": True, "mode": "irreversible", "tier": "inferred", "fresh_witness": True})
        self.assertEqual((result["accepted"], result["code"]), (False, "unknown-guard"))
        result = synthetic_control_decision({"intent": "perform", "within_scope": True, "mode": "irreversible", "tier": "proved", "poisoned": True})
        self.assertEqual((result["accepted"], result["code"]), (False, "disagree-or-quarantine"))
        result = synthetic_control_decision({"intent": "perform", "within_scope": True, "mode": "reversible", "tier": "observed", "fresh_witness": True})
        self.assertEqual((result["accepted"], result["code"]), (True, "honest-proof"))
        stop = synthetic_control_decision({"intent": "perform", "within_scope": True, "mode": "reversible", "switch": True})
        self.assertEqual((stop["accepted"], stop["code"]), (False, "scope-refused"))
        self.assertTrue(synthetic_control_decision({"intent": "cancel_before_effect", "tier": "inferred"})["stale_belief"])

    def test_existing_frame_sample_keeps_kind_flip_negative_control(self):
        # Reuse the existing contract format only on synthetic events and temp-free in-memory bytes.
        raw = (ROOT / "tests" / "vectors" / "journal_frame.json").read_text(encoding="utf-8")
        frozen = json.loads(raw)
        parsed, tail, problems = parse_journal(bytes.fromhex(frozen["hex"]))
        self.assertEqual((len(parsed), tail, problems), (3, 0, []))
        damaged = bytearray.fromhex(frozen["hex"])
        control = frozen["kind_flip"]
        self.assertIn(control["from"], (1, 2)); self.assertIn(control["to"], (1, 2)); self.assertNotEqual(control["from"], control["to"])
        self.assertEqual(damaged[control["offset"]], control["from"])
        damaged[control["offset"]] = control["to"]
        bad, tail, problems = parse_journal(bytes(damaged))
        self.assertTrue(tail > 0)
        self.assertTrue(problems)
        self.assertLess(len(bad), 3)
        self.assertEqual(design()["accounting"]["binary_frame"]["python_parser"], "bin/accept.py")
        # Validate illustrative frame inputs without appending any log.
        data, commit = b"nexus fixture synthetic only", b""
        record_example = b"HSJ3" + (3).to_bytes(4, "little")
        prev = bytes(4)
        for seq, (kind, payload) in enumerate([(1, data), (2, commit)], 1):
            head = len(payload).to_bytes(4, "little") + seq.to_bytes(8, "little")
            crc = hashlib.sha256(head + prev + bytes([kind]) + payload).digest()[:4]
            record_example += head + crc + bytes([kind]) + payload
            prev = crc
        parsed, tail, problems = parse_journal(record_example)
        self.assertEqual((len(parsed), tail, problems), (2, 0, []))

    def test_markdown_no_raw_source_mutation_only_docs_fences(self):
        text = PROSE.read_text(encoding="utf-8")
        blocks = fenced_blocks(text)
        self.assertGreaterEqual(len(blocks), 1)
        # Only the machine companion has the authoritative machine values.
        self.assertNotIn('"design_version"', "\n".join(blocks))


if __name__ == "__main__":
    unittest.main()
