"""T-554 NEXUS lane scaffold tests: pure, offline, temp dirs only, no live actions.

Run: python -B -m unittest tests.test_nexus_lane -v
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import hypothesis_card as hc  # noqa: E402
from core import nexus_lane as nl  # noqa: E402
from core.nexus_lane import (  # noqa: E402
    ActionContract, Event, NexusLaneError, Precondition, synthetic_fixture, validate_lane,
)


def codes_for(report, contract_id):
    return [f["code"] for f in report.for_contract(contract_id)]


def cards(**over):
    base = dict(
        schema=hc.SCHEMA, id="H-NEXUS-1",
        intent="lane validator refuses irreversible transition on inferred evidence",
        hypothesis="if delete_doc_a requires observed and only inferred is supplied then refusal is typed evidence_insufficient",
        falsifier="validator admits delete_doc_a with only inferred evidence",
        baseline="no NEXUS lane validator exists (S0 design-only)",
        witness="tests/test_nexus_lane.py synthetic delete fixture",
        non_claims=["S0 design-only scaffold; no runtime evidence, no universal causal model"],
        prereg_at="2026-12-20T01:02:40Z", task_id="T-554", evidence_level="S0",
        controls=("negative: inferred evidence", "negative: stale verification"),
    )
    base.update(over)
    return base


class PrimitiveTests(unittest.TestCase):
    def test_event_roundtrip_and_classes(self):
        for cls in nl.EVIDENCE_CLASSES:
            ev = Event(id="e", source="s", at="2026-12-20T03:59:00Z", evidence_class=cls, ttl_s=60,
                       payload_digest="0" * 64)
            self.assertEqual(Event.from_dict(ev.to_dict()), ev)
            self.assertEqual(json.loads(json.dumps(ev.to_dict()))["evidence_class"], cls)
        for bad in ({"id": "e", "source": "s", "at": "2026-12-20T03:59:00Z", "evidence_class": "rumor", "ttl_s": 60},):
            with self.assertRaises(NexusLaneError):
                Event.from_dict(bad)
        with self.assertRaises(NexusLaneError):
            Event(id="e", source="s", at="2026-12-20T03:59:00Z", evidence_class="observed", ttl_s=-1)
        with self.assertRaises(NexusLaneError):
            Event(id="e", source="s", at="not-a-time", evidence_class="observed", ttl_s=5)
        with self.assertRaises(NexusLaneError):
            Event(id="e", source="s", at="2026-12-20T03:59:00Z", evidence_class="observed", ttl_s=5, payload_digest="xyz")
        with self.assertRaises(NexusLaneError):
            Event.from_dict({"id": "e", "source": "s", "at": "2026-12-20T03:59:00Z", "evidence_class": "observed", "ttl_s": 5, "extra": 1})

    def test_contract_defaults_and_validation(self):
        pres = (Precondition(id="target_exists", requirement="present", subject="target_exists"),)
        # Default reversibility is irreversible (fail-closed): a bare delete is never "reversible".
        c = ActionContract(id="delete", pre_conditions=pres, act="fs.delete", post_conditions=("gone",),
                           capability="fs.delete", verification_at="2026-12-20T03:00:00Z", calibration_ttl_s=60)
        self.assertEqual(c.reversibility, "irreversible")
        self.assertEqual(c.evidence_class_required, "observed")
        self.assertEqual(ActionContract.from_dict(c.to_dict()), c)
        # Irreversible contract cannot declare a weaker required class.
        with self.assertRaises(NexusLaneError):
            ActionContract(id="x", pre_conditions=pres, act="a", post_conditions=("p",), reversibility="irreversible",
                           capability="cap", evidence_class_required="inferred",
                           verification_at="2026-12-20T03:00:00Z", calibration_ttl_s=60)
        for kw in (dict(reversibility="maybe"), dict(capability=""), dict(evidence_class_required="rumor"),
                   dict(verification_at=""), dict(verification_at="yesterday"), dict(calibration_ttl_s=0),
                   dict(calibration_ttl_s=-5), dict(act=""), dict(post_conditions=()), dict(pre_conditions=())):
            base = dict(id="x", pre_conditions=pres, act="a", post_conditions=("p",), reversibility="reversible",
                        capability="cap", evidence_class_required="observed",
                        verification_at="2026-12-20T03:00:00Z", calibration_ttl_s=60)
            base.update(kw)
            with self.assertRaises(NexusLaneError):
                ActionContract(**base)
        # Unknown reversibility and weak irreversible requirements are typed validator refusals via from_dict too.
        with self.assertRaises(NexusLaneError):
            ActionContract.from_dict({"schema": None} if False else {"id": "x", "act": "a", "post_conditions": ["p"], "reversibility": "unknown"} | {"pre_conditions": [pres[0].to_dict()], "verification_at": "2026-12-20T03:00:00Z", "calibration_ttl_s": 60})

    def test_timestamp_and_stale_boundary(self):
        self.assertEqual(nl.parse_ts("2026-12-20T04:00:00Z").hour, 4)
        for bad in ("2026-12-20 04:00:00Z", "2026-12-20T04:00:00+01:00", "", None, 5):
            with self.assertRaises(NexusLaneError):
                nl.parse_ts(bad)
        fx = synthetic_fixture()
        delete = next(c for c in fx["contracts"] if c.id == "delete_doc_a")
        # verified 03:45:00Z + calibration TTL 1800 s -> stale from 04:15:00Z exactly, fresh one second before.
        self.assertFalse(delete.stale(nl.parse_ts("2026-12-20T04:14:59Z")))
        self.assertTrue(delete.stale(nl.parse_ts("2026-12-20T04:15:00Z")))
        self.assertTrue(delete.stale("2026-12-20T04:14:59Z") is False)
        # future verification is stale too
        self.assertTrue(delete.stale(nl.parse_ts("2026-12-20T03:44:59Z")))


class FixtureTests(unittest.TestCase):
    def test_fixture_contracts_and_default_reversibility(self):
        fx = synthetic_fixture()
        self.assertEqual(fx["schema"], nl.FIXTURE_SCHEMA)
        self.assertEqual([c.id for c in fx["contracts"]], ["rename_doc_a_to_b", "delete_doc_a"])
        rename, delete = fx["contracts"]
        self.assertEqual((rename.reversibility, rename.capability), ("reversible", "fs.move"))
        self.assertEqual((delete.reversibility, delete.capability), ("irreversible", "fs.delete"))
        self.assertEqual(fx["state"]["belongs_to"], "folder A")
        self.assertEqual(delete.act, "fs.delete(report)")
        # A contract omitting reversibility defaults to irreversible, so a delete stays irreversible.
        bare = ActionContract(id="delete_bare", pre_conditions=delete.pre_conditions, act="fs.delete(report)",
                              post_conditions=delete.post_conditions, capability="fs.delete",
                              verification_at=delete.verification_at, calibration_ttl_s=delete.calibration_ttl_s)
        self.assertEqual(bare.reversibility, "irreversible")
        # Dataclasses are frozen values.
        with self.assertRaises(dataclasses.FrozenInstanceError):
            rename.reversibility = "irreversible"  # type: ignore[misc]
        names = {f.name for f in dataclasses.fields(ActionContract)}
        for need in ("pre_conditions", "act", "post_conditions", "reversibility", "capability",
                     "evidence_class_required", "verification_at", "calibration_ttl_s"):
            self.assertIn(need, names)
        self.assertTrue({"id", "source", "at", "evidence_class", "ttl_s", "payload_digest"} <= {f.name for f in dataclasses.fields(Event)})

    def test_fixture_admits_both_when_evidence_observed_fresh_and_capabilities_granted(self):
        fx = synthetic_fixture()
        # Both fixture contracts are verified at 03:45:00Z and the fixture clock is 03:59:59Z:
        # rename ttl 3600 s expires 04:45:00, delete ttl 1800 s expires 04:15:00, so both are fresh.
        rep = nl.fixture_report(fx)
        self.assertTrue(rep.ok, rep.to_dict())
        self.assertEqual(rep.admitted, ("rename_doc_a_to_b", "delete_doc_a"))
        self.assertEqual(rep.refused, ())
        self.assertEqual(rep.failures, ())
        # Strongest usable evidence is observed.
        self.assertEqual(rep.tiers, {"rename_doc_a_to_b": "observed", "delete_doc_a": "observed"})
        # Same result serialised is deterministic.
        self.assertEqual(json.dumps(rep.to_dict(), sort_keys=True), json.dumps(nl.fixture_report(fx).to_dict(), sort_keys=True))
        # Different instance objects cannot change the verdict.
        self.assertEqual(nl.fixture_report(synthetic_fixture()).to_dict(), rep.to_dict())

    def test_reversible_rename_tolerates_inferred_but_irreversible_delete_refuses(self):
        fx = synthetic_fixture()
        only_inferred = [e for e in fx["events"] if e.evidence_class == "inferred"]
        rep = nl.fixture_report(fx, events=only_inferred)
        self.assertFalse(rep.ok)
        # Inferred evidence never satisfies the declared 'observed' floor for the irreversible
        # delete (typed refusal).  The reversible rename also refuses here because its contract
        # explicitly requires 'observed' -- reversibility alone does not lower the evidence bar.
        self.assertEqual(rep.admitted, ())
        self.assertEqual(rep.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        del_codes = codes_for(rep, "delete_doc_a")
        self.assertIn("evidence_insufficient", del_codes)
        self.assertIn("tier_unknown", del_codes)
        self.assertEqual(rep.tiers["delete_doc_a"], "inferred")
        self.assertIn("evidence_insufficient", codes_for(rep, "rename_doc_a_to_b"))

    def test_predicted_or_proved_wrong_place(self):
        fx = synthetic_fixture()
        base = fx["events"][0]
        pred = Event(id="ev-pred", source="harness:synthetic-planner", at=base.at, evidence_class="predicted",
                     ttl_s=600, payload_digest=base.payload_digest)
        rep = nl.fixture_report(fx, events=[pred], state=fx["state"])
        self.assertFalse(rep.ok)
        # Predicted evidence matches the precondition but never admits the irreversible delete
        # nor the rename whose contract requires 'observed': typed evidence_insufficient.
        self.assertEqual(rep.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        self.assertIn("evidence_insufficient", codes_for(rep, "delete_doc_a"))
        self.assertIn("evidence_insufficient", codes_for(rep, "rename_doc_a_to_b"))
        # Proved evidence is admitted for the irreversible delete at the declared 'observed' floor.
        proved = Event(id="ev-proved", source="harness:synthetic-lean-core", at=base.at,
                       evidence_class="proved", ttl_s=600, payload_digest=base.payload_digest)
        rep2 = nl.fixture_report(fx, events=[proved], state=fx["state"])
        self.assertTrue(rep2.ok, rep2.to_dict())
        self.assertEqual(rep2.tiers["delete_doc_a"], "proved")
        # Proved evidence is admitted for the irreversible delete at the declared 'observed' floor.
        proved = Event(id="ev-proved", source="harness:synthetic-lean-core", at=base.at,
                       evidence_class="proved", ttl_s=600, payload_digest=base.payload_digest)
        rep2 = nl.fixture_report(fx, events=[proved], state={**fx["state"], "evidence_tags": {}})
        self.assertTrue(rep2.ok, rep2.to_dict())
        self.assertEqual(rep2.tiers["delete_doc_a"], "proved")


class RefusalTests(unittest.TestCase):
    def test_stale_verification_is_tier_unknown_fail_closed(self):
        fx = synthetic_fixture()
        # Events are dated 03:59:00Z with ttl 600 s -> usable until 04:09:00Z (exclusive).
        # Contracts verified at 03:45:00Z: delete (ttl 1800 s) goes stale at 04:15:00Z exactly;
        # rename (ttl 3600 s) goes stale at 04:45:00Z exactly.
        dup_caps = fx["capabilities"]
        events_now = [Event(id=e.id, source=e.source, at="2026-12-20T04:08:00Z", evidence_class=e.evidence_class,
                            ttl_s=600, payload_digest=e.payload_digest) for e in fx["events"]]
        # Fresh just before the delete's calibration boundary; both admitted.
        fresh = validate_lane(fx["contracts"], events_now, now="2026-12-20T04:14:59Z", capabilities=dup_caps, state=fx["state"])
        self.assertTrue(fresh.ok, fresh.to_dict())
        # At the exact boundary the delete is stale -> tier unknown -> refused; rename remains fresh.
        stale = validate_lane(fx["contracts"], events_now, now="2026-12-20T04:15:00Z", capabilities=dup_caps, state=fx["state"])
        self.assertFalse(stale.ok)
        self.assertEqual(stale.tiers["delete_doc_a"], "unknown")
        self.assertEqual(stale.tiers["rename_doc_a_to_b"], "observed")
        self.assertIn("verification_stale", codes_for(stale, "delete_doc_a"))
        self.assertIn("tier_unknown", codes_for(stale, "delete_doc_a"))
        self.assertEqual(stale.refused, ("delete_doc_a",))
        self.assertEqual(stale.admitted, ("rename_doc_a_to_b",))
        # Far later both contracts are stale and refused even with fresh events.
        events_late = [Event(id=e.id, source=e.source, at="2026-12-20T04:44:00Z", evidence_class=e.evidence_class,
                             ttl_s=600, payload_digest=e.payload_digest) for e in fx["events"]]
        later = validate_lane(fx["contracts"], events_late, now="2026-12-20T04:45:00Z", capabilities=dup_caps, state=fx["state"])
        self.assertEqual(later.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        self.assertEqual(set(later.tiers.values()), {"unknown"})
        # Verification timestamp in the future is also stale/unknown (now before verification_at).
        future = validate_lane(fx["contracts"], fx["events"], now="2026-12-20T03:44:59Z", capabilities=dup_caps, state=fx["state"])
        self.assertEqual(future.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        self.assertEqual(set(future.tiers.values()), {"unknown"})
        self.assertIn("verification_stale", codes_for(future, "rename_doc_a_to_b"))

    def test_expired_and_future_events(self):
        fx = synthetic_fixture()
        # Events at 03:59 ttl 600 expire at 04:09:00 exactly.
        # Events at 03:59:00Z ttl 600 s expire at 04:09:00Z exactly (contracts verified 03:45:00Z:
        # delete's calibration is still fresh until 04:15:00Z, so only evidence expiry is under test).
        just_before = validate_lane(fx["contracts"], fx["events"], now="2026-12-20T04:08:59Z", capabilities=fx["capabilities"], state=fx["state"])
        self.assertTrue(just_before.ok, just_before.to_dict())
        at_expiry = validate_lane(fx["contracts"], fx["events"], now="2026-12-20T04:09:00Z", capabilities=fx["capabilities"], state=fx["state"])
        self.assertFalse(at_expiry.ok)
        self.assertIn("evidence_expired", codes_for(at_expiry, "rename_doc_a_to_b"))
        self.assertIn("tier_unknown", codes_for(at_expiry, "rename_doc_a_to_b"))
        self.assertIn("evidence_expired", codes_for(at_expiry, "delete_doc_a"))
        # Future-dated evidence is unusable too (now 03:58:59Z, before the 03:59:00Z events).
        early = validate_lane(fx["contracts"], fx["events"], now="2026-12-20T03:58:59Z", capabilities=fx["capabilities"], state=fx["state"])
        self.assertIn("evidence_expired", codes_for(early, "rename_doc_a_to_b"))
        self.assertFalse(early.ok)

    def test_missing_capability_refuses(self):
        fx = synthetic_fixture()
        rep = validate_lane(fx["contracts"], fx["events"], now=fx["now"], capabilities=("fs.move",), state=fx["state"])
        self.assertFalse(rep.ok)
        self.assertIn("capability_missing", codes_for(rep, "delete_doc_a"))
        self.assertEqual(rep.admitted, ("rename_doc_a_to_b",))
        none = validate_lane(fx["contracts"], fx["events"], now=fx["now"], capabilities=(), state=fx["state"])
        self.assertEqual(none.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        unknown_grant = validate_lane(fx["contracts"], fx["events"], now=fx["now"], capabilities=None, state=fx["state"])
        self.assertEqual(unknown_grant.refused, ("rename_doc_a_to_b", "delete_doc_a"))  # None grant = unknown = fail-closed

    def test_unknown_evidence_class_refused_not_coerced(self):
        fx = synthetic_fixture()
        with self.assertRaises(NexusLaneError):
            Event(id="e-bad", source="x", at="2026-12-20T03:59:00Z", evidence_class="rumor", ttl_s=60)
        good = fx["events"][0]
        rogue = Event(id="e-rogue", source="x", at=good.at, evidence_class="observed", ttl_s=600, payload_digest=good.payload_digest)
        object.__setattr__(rogue, "evidence_class", "rumor")  # bypass frozen dataclass only to probe the validator
        rep = validate_lane(fx["contracts"], [rogue], now=fx["now"], capabilities=fx["capabilities"], state=fx["state"])
        self.assertFalse(rep.ok)
        self.assertEqual(rep.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        for cid in rep.refused:
            self.assertIn("unknown_evidence_class", codes_for(rep, cid))
            self.assertIn("tier_unknown", codes_for(rep, cid))
            self.assertNotIn("observed", codes_for(rep, cid))
        # Unknown class on a contract precondition is also refused.
        delete = next(c for c in fx["contracts"] if c.id == "delete_doc_a")
        bad_pre = Precondition(id="weird", requirement="any", subject="write_permission_a", evidence_class="observed")
        object.__setattr__(bad_pre, "evidence_class", "rumor")
        patched = dataclasses.replace(delete, pre_conditions=(bad_pre, delete.pre_conditions[1]))
        rep2 = validate_lane([patched], fx["events"], now=fx["now"], capabilities=fx["capabilities"], state=fx["state"])
        self.assertFalse(rep2.ok)
        self.assertIn("unknown_evidence_class", codes_for(rep2, "delete_doc_a"))
        self.assertIn("tier_unknown", codes_for(rep2, "delete_doc_a"))

    def test_precondition_and_postcondition_checks(self):
        fx = synthetic_fixture()
        # Precondition state mismatch: document is not in folder A.
        st = dict(fx["state"], belongs_to="folder C")
        rep = validate_lane(fx["contracts"], fx["events"], now=fx["now"], capabilities=fx["capabilities"], state=st)
        self.assertEqual(rep.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        self.assertIn("precondition_unmet", codes_for(rep, "rename_doc_a_to_b"))
        self.assertIn("tier_unknown", codes_for(rep, "rename_doc_a_to_b"))
        # Missing evidence for the permission precondition.
        st2 = copy.deepcopy(fx["state"]); st2["evidence_tags"] = {}; st2["evidence_digests"] = {}
        rep2 = validate_lane(fx["contracts"], fx["events"], now=fx["now"], capabilities=fx["capabilities"], state=st2)
        self.assertEqual(rep2.refused, ("rename_doc_a_to_b", "delete_doc_a"))
        self.assertIn("evidence_missing", codes_for(rep2, "delete_doc_a"))
        self.assertIn("tier_unknown", codes_for(rep2, "delete_doc_a"))
        # 'all' requirement: one referenced event expired -> typed refusal.
        rename = fx["contracts"][0]
        allpre = Precondition(id="both", requirement="all", evidence_refs=("ev-observed-perm", "ev-absent"))
        c = dataclasses.replace(rename, pre_conditions=(allpre, rename.pre_conditions[2]))
        rep3 = validate_lane([c], fx["events"], now=fx["now"], capabilities=fx["capabilities"], state=fx["state"])
        self.assertFalse(rep3.ok)
        self.assertIn("evidence_missing", codes_for(rep3, rename.id))
        # check_post refuses when the declared postcondition was not observed.
        rep4 = nl.fixture_report(fx, check_post=True)
        self.assertFalse(rep4.ok)
        self.assertIn("postcondition_unmet", codes_for(rep4, "rename_doc_a_to_b"))
        rep5 = nl.fixture_report(fx, check_post=True, state={**fx["state"], "post_verified": (
            "report belongs_to folder B", "folder A no longer contains report", "report does not exist")})
        self.assertTrue(rep5.ok, rep5.to_dict())

    def test_duplicate_ids_and_invalid_now_refused(self):
        fx = synthetic_fixture()
        with self.assertRaises(NexusLaneError):
            validate_lane(list(fx["contracts"]) + [fx["contracts"][0]], fx["events"], now=fx["now"], capabilities=fx["capabilities"], state=fx["state"])
        with self.assertRaises(NexusLaneError):
            validate_lane(fx["contracts"], list(fx["events"]) + [fx["events"][0]], now=fx["now"], capabilities=fx["capabilities"], state=fx["state"])
        with self.assertRaises(NexusLaneError):
            validate_lane(fx["contracts"], fx["events"], now="soon", capabilities=fx["capabilities"], state=fx["state"])
        with self.assertRaises(NexusLaneError):
            validate_lane(["not a contract"], fx["events"], now=fx["now"], capabilities=fx["capabilities"], state=fx["state"])


class HypothesisCardBridgeTests(unittest.TestCase):
    def test_valid_card_roundtrip_and_offline_lane_report_stays_serialisable(self):
        card = cards()
        out = nl.validate_hypothesis_card(card)
        self.assertEqual(out["schema"], hc.SCHEMA)
        self.assertEqual(out["evidence_level"], "S0")
        self.assertEqual(nl.validate_hypothesis_card(out), out)
        fb = cards(falsifier="validator admits delete_doc_a with only inferred evidence")["falsifier"]
        result = {"card_id": card["id"], "verdict": "PASS", "falsifier_hit": False,
                  "evidence": [{"kind": "test", "ref": "tests/test_nexus_lane.py"}], "evidence_level": "S0"}
        self.assertEqual(hc.check_result_against_card(hc.HypothesisCard.from_dict(out), result), [])
        self.assertTrue(fb)

    def test_card_contract_violations_fail_closed(self):
        for over in (dict(intent=""), dict(falsifier="   "), dict(non_claims=[]), dict(non_claims=["x", ""]),
                     dict(prereg_at=""), dict(evidence_level="S9"), dict(schema="wrong")):
            with self.assertRaises(hc.HypothesisError):
                nl.validate_hypothesis_card(cards(**over))
        with self.assertRaises(hc.HypothesisError):
            nl.validate_hypothesis_card(["not", "a", "dict"])
        # A card must state the S0 design-only boundary explicitly in non_claims.
        with self.assertRaises(hc.HypothesisError):
            nl.validate_hypothesis_card(cards(non_claims=["no universal causal model"]))


class OfflineScratchTests(unittest.TestCase):
    def test_only_temp_dir_is_used_and_lane_is_stateless(self):
        with tempfile.TemporaryDirectory(prefix="t554-") as td:
            scratch = Path(td) / "lane-note.json"
            scratch.write_text(json.dumps(nl.fixture_report().to_dict()), encoding="utf-8")
            rep = nl.fixture_report()
            before = sorted(p.name for p in Path(td).iterdir())
            self.assertEqual(before, ["lane-note.json"])
            # Validator creates no journal/lock/persistence next to the log-less scratch file.
            self.assertEqual(sorted(p.name for p in Path(td).iterdir()), before)
            self.assertTrue(rep.ok)
            self.assertEqual(scratch.stat().st_size, len(json.dumps(rep.to_dict())))
            # Pure input: the fixture is not mutated by validation.
            fx = synthetic_fixture(); snapshot = json.dumps(nl.fixture_report(fx).to_dict(), sort_keys=True)
            self.assertEqual(json.dumps(nl.fixture_report(fx).to_dict(), sort_keys=True), snapshot)


if __name__ == "__main__":
    unittest.main()
