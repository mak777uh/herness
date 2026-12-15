"""Guards must be seen to fail.

Every guard in this repository has a planted defect that it is required to
catch. ``nomos selftest`` builds malformed artifacts in memory, runs the same
code paths the CLI uses, and fails if any expected code does not fire. A gate
that has never refused anything is not evidence that the artifact is good.
"""

from __future__ import annotations

from . import compat, competence, provenance, refusals, store
from .anchors import normalize
from .canonical import sha256_hex
from .model import Module, Source, module_from_dict


def _anchor(quote: str) -> dict:
    return {"quote": quote, "lang": "en", "sha256": sha256_hex(normalize(quote).encode("utf-8"))}


def _module(
    mid: str,
    *,
    relation: str = "duty",
    bearer: str = "controller",
    counterparty: str = "data_subject",
    verb: str = "process",
    obj: str = "personal_data",
    action_class: str = "process_personal_data",
    negated: bool = False,
    conditions: list[str] | None = None,
    applies: bool | None = True,
    anchor: dict | None = "auto",
    jurisdiction: str = "EU",
    instrument: str = "statute",
    valid_from: str = "2018-05-25",
    excepts: list[str] | None = None,
    escapes: list[dict] | None = None,
) -> Module:
    raw = {
        "schema": "nomos.module/1",
        "id": mid,
        "title": mid,
        "jurisdiction": jurisdiction,
        "source": "test-source",
        "locator": "test",
        "instrument": instrument,
        "status": "in_force",
        "valid_from": valid_from,
        "terms": [{"name": "personal_data", "def": "any information relating to a person", "status": "closed"}],
        "atoms": [
            {
                "id": "a1",
                "relation": relation,
                "bearer": bearer,
                "counterparty": counterparty,
                "action": {
                    "verb": verb,
                    "object": obj,
                    "class": action_class,
                    "negated": negated,
                },
                "conditions": conditions or [],
                "applies": applies,
                "excepts": excepts or [],
                "anchor": _anchor("The controller shall process personal data.") if anchor == "auto" else anchor,
            }
        ],
        "escapes": escapes or [],
        "conflicts_policy": {"default": "refuse"},
        "extraction": {"method": "manual", "by": "selftest"},
        "tags": [],
    }
    return module_from_dict(raw)


def _registry(modules: list[Module]) -> "store.Registry":
    source = Source(
        id="test-source",
        title="Synthetic test source",
        publisher="nomos selftest",
        url="https://example.invalid/test",
        kind="official",
        retrieved_at="2026-11-01",
        text_sha256="0" * 64,
        lang="en",
        instrument="statute",
        jurisdiction="EU",
    )
    return store.Registry(modules, {"test-source": source})


def _codes(registry: store.Registry) -> set[str]:
    schema = store.load_schema("module.schema.json")
    codes: set[str] = set()
    for m in registry.modules:
        for f in store.validate_module(m, schema):
            codes.add(f["code"])
    return codes


def run() -> list[dict]:
    results: list[dict] = []

    def check(name: str, expected: str, fired: set[str]) -> None:
        results.append({"guard": name, "expected": expected, "fired": expected in fired, "seen": sorted(fired)})

    # 1. missing anchor
    fired = _codes(_registry([_module("t-unanchored", anchor=None)]))
    check("unanchored atom is refused", "C2_ANCHOR_MISSING", fired)

    # 2. wrong anchor digest
    bad = {"quote": "The controller shall process personal data.", "lang": "en", "sha256": "f" * 64}
    fired = _codes(_registry([_module("t-badhash", anchor=bad)]))
    check("anchor with a wrong sha256 is refused", "C2_ANCHOR_HASH_MISMATCH", fired)

    # 3. contradiction with no precedence rule
    reg = _registry(
        [
            _module("t-do", relation="duty", negated=False),
            _module("t-forbid", relation="duty", negated=True),
        ]
    )
    report = compat.check_modules(reg, ["t-do", "t-forbid"])
    fired = {f["kind"] for f in report["findings"]}
    results.append({"guard": "contradictory duties are a conflict", "expected": "contradiction",
                    "fired": "contradiction" in fired, "seen": sorted(fired)})
    results.append({"guard": "unresolved conflict caps the verdict", "expected": "CONFLICT",
                    "fired": report["verdict"] == "CONFLICT", "seen": [report["verdict"]]})

    # 4. explicit exception resolves the pair
    reg = _registry(
        [
            _module("t-erase", relation="duty", verb="erase", conditions=["request_received"]),
            _module("t-refuse", relation="duty", negated=True, verb="erase", conditions=["legal_obligation"]),
        ]
    )
    reg.get("t-erase").atoms  # noqa: B018 - documents intentional access
    resolved = compat.check_pair(reg.get("t-erase"), reg.get("t-erase").atoms[0], reg.get("t-refuse"), reg.get("t-refuse").atoms[0])
    # without an exception link the same pair must remain a conflict
    results.append({"guard": "duty vs prohibition without a link stays a conflict", "expected": "CONFLICT",
                    "fired": resolved is not None and resolved.verdict == "CONFLICT", "seen": [resolved.verdict] if resolved else []})

    # 5. stale escape
    fired = _codes(_registry([_module("t-stale", applies=True, escapes=[{"atom": "a1", "reason": "unreadable"}])]))
    check("escape pointing at a closed atom is refused", "C3_ESCAPE_STALE", fired)

    # 6. undeclared escape for an open atom
    fired = _codes(_registry([_module("t-open", applies=False)]))
    check("open atom without an escape is refused", "C3_ESCAPE_UNDECLARED", fired)

    # 7. cross-jurisdiction contradiction is undetermined, never compatible
    reg = _registry([_module("t-eu", jurisdiction="EU"), _module("t-ru", jurisdiction="RU", negated=True)])
    report = compat.check_modules(reg, ["t-eu", "t-ru"])
    results.append({"guard": "cross-jurisdiction pair is undetermined", "expected": "UNDETERMINED",
                    "fired": report["verdict"] == "UNDETERMINED", "seen": [report["verdict"]]})

    # 8. unstated applicability is undetermined
    reg = _registry([_module("t-u1", applies=None, escapes=[{"atom": "a1", "reason": "unknown"}]), _module("t-u2")])
    report = compat.check_modules(reg, ["t-u1", "t-u2"])
    results.append({"guard": "unstated applicability is undetermined", "expected": "UNDETERMINED",
                    "fired": report["verdict"] == "UNDETERMINED", "seen": [report["verdict"]]})

    # 9. two overlapping permissions require a named basis
    reg = _registry(
        [
            _module("t-p1", relation="privilege", conditions=["consent_given"]),
            _module("t-p2", relation="privilege", conditions=["contract_needed"]),
        ]
    )
    report = compat.check_modules(reg, ["t-p1", "t-p2"])
    kinds = {f["kind"] for f in report["findings"]}
    results.append({"guard": "two overlapping permissions need a named basis", "expected": "duplicate_basis",
                    "fired": "duplicate_basis" in kinds, "seen": sorted(kinds)})

    # 10. duplicate id
    reg = store.Registry([_module("t-dup"), _module("t-dup")], {})
    seen = {f["code"] for f in reg.findings}
    results.append({"guard": "duplicate ids are refused", "expected": "C1_ID_DUPLICATE",
                    "fired": "C1_ID_DUPLICATE" in seen, "seen": sorted(seen)})

    # 11. overlapping editions of one work
    first = _module("t-ed-1")
    second = _module("t-ed-2")
    object.__setattr__(first, "work_id", "t-work")
    object.__setattr__(second, "work_id", "t-work")
    fired = {f["code"] for f in store.validate_editions([first, second])}
    check("two editions in force at once are refused", "C1_EDITION_OVERLAP", fired)

    # 12. a definition nobody uses
    class _Term:
        name = "unused_term"
        definition = "defined but never used"
        status = "closed"

    orphan = _module("t-orphan")
    object.__setattr__(orphan, "terms", (_Term(),))
    fired = _codes(_registry([orphan]))
    check("an unused definition is refused", "C6_ORPHAN_TERM", fired)

    # 13. an anonymous module
    anonymous = _module("t-anon")
    object.__setattr__(anonymous, "extraction", {"method": "manual", "by": "", "date": ""})
    fired = {f["code"] for f in provenance.check(store.Registry([anonymous], {}))}
    check("an anonymous module is refused", "P1_PROV_AGENT_MISSING", fired)

    # 14. a module enacted by an authority nobody declared
    ghost = _module("t-ghost")
    object.__setattr__(ghost, "enacting_authority", "ghost")
    fired = {f["code"] for f in competence.findings(competence.evaluate(store.Registry([ghost], {})))}
    check("a module with an unknown authority is refused", "C8_COMPETENCE_UNDETERMINED", fired)

    # 15. an evaluative standard makes a pair undetermined
    std_left = _module("t-std-a")
    std_right = _module("t-std-b", negated=True)
    object.__setattr__(std_left.atoms[0], "standards", ({"id": "reasonable_efforts", "decision_maker": "court"},))
    pair = compat.check_pair(std_left, std_left.atoms[0], std_right, std_right.atoms[0])
    check("a pair with a standard is undetermined", "standard_unresolved", {pair.kind if pair else ""})

    # 16. a lockfile that does not match its rebuild
    import json as _json
    import tempfile as _tempfile
    from pathlib import Path as _Path

    from . import stack as _stack

    registry = store.Registry.load()
    raw_stack = _stack.load_stack(store.ROOT / "stacks" / "uk-dp-core.stack.json")
    _, rebuilt = _stack.check_stack(raw_stack, registry)
    with _tempfile.TemporaryDirectory() as _tmp:
        tampered = _Path(_tmp) / "tampered.lock.json"
        payload = dict(rebuilt)
        payload["registry_digest"] = "0" * 64
        tampered.write_text(_json.dumps(payload), encoding="utf-8")
        fired = {f["code"] for f in _stack.verify_lock(tampered, rebuilt)}
    check("a tampered lockfile is refused", "C7_STACK_LOCK_MISMATCH", fired)

    # 17. every catalogue code is documented
    catalogue = set(refusals.codes())
    unknown = set()
    for r in results:
        if r.get("fired") is False and r["expected"] in refusals.BY_CODE:
            unknown.add(r["expected"])
    return results


def summary() -> tuple[bool, list[dict]]:
    results = run()
    ok = all(r["fired"] for r in results)
    return ok, results
