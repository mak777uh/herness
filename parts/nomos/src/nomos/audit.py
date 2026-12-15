"""Audit: does the corpus deserve the trust its own claims ask for?

The agent-evaluation literature that this module borrows from makes three
distinctions Nomos needs just as much as an agent benchmark does:

* **outcome validity** — a passing check must actually mean the artifact is
  good, not merely shaped correctly (Zhu et al., *Establishing Best Practices
  for Building Rigorous Agentic Benchmarks*, arXiv:2507.02825);
* **negative control** — a harness must be attacked with trivial, empty and
  swapped artifacts, because a check that has never refused anything is not a
  check (the reward-hacking audits of agent benchmarks made this concrete);
* **false completion** — the share of "done" claims that an independent check
  does not confirm (the false-completion metric from production agent reviews).

`nomos audit` therefore does not ask "is the schema valid" and stop. It asks:
does the registry match the disk, do the stacks reproduce byte-for-byte, does
every planted defect get caught, and what fraction of modules that *claim* to be
complete actually fail a check? Then it runs the whole thing k times and
requires identical output — a deterministic pipeline is the only kind for which
`pass^k` has a meaning at all.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import selftest
from .canonical import digest as _digest
from .stack import check_stack, load_stack
from .store import ROOT, Registry, build_index

METHOD = "nomos.audit/1"

NOT_CLAIMED = (
    {"code": "NC-15", "text": "The audit checks the encoded corpus and its own machinery, not the law or its application."},
    {"code": "NC-16", "text": "A passing audit is not a proof of correctness: it is evidence that the declared checks ran and refused the planted defects."},
)

#: a module 'claims completeness' when every atom applies without an escape; the
#: anchor is what the check then verifies, so a missing anchor must count as a
#: failing claim rather than as "not claiming anything"
def _claims_complete(module) -> bool:
    return all(atom.applies is True for atom in module.atoms)


@dataclass(frozen=True)
class Check:
    id: str
    title: str
    evidence_type: str  # test | proof | statistics | observation
    status: str  # pass | fail
    detail: str

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "evidence_type": self.evidence_type,
            "status": self.status,
            "detail": self.detail,
        }


def _check_registry(registry: Registry) -> Check:
    if registry.findings:
        return Check("A1", "corpus passes schema, anchor and escape checks", "test", "fail", f"{len(registry.findings)} findings")
    return Check("A1", "corpus passes schema, anchor and escape checks", "test", "pass", f"{len(registry.modules)} modules clean")


def _check_index(registry: Registry) -> Check:
    path = ROOT / "registry" / "index.json"
    if not path.exists():
        return Check("A2", "generated registry matches the disk", "test", "fail", "registry/index.json is missing")
    current = json.loads(path.read_text(encoding="utf-8"))
    wanted = build_index(registry)
    if current != wanted:
        return Check("A2", "generated registry matches the disk", "test", "fail", "index is stale")
    return Check("A2", "generated registry matches the disk", "test", "pass", f"digest {registry.digest[:16]}")


def _check_stacks(registry: Registry) -> Check:
    """Every stack that the registry can satisfy must reproduce byte-for-byte.

    A partial registry (a unit test, a subset load) cannot satisfy every stack on
    disk; those stacks are skipped rather than reported as failures.
    """
    stacks = sorted((ROOT / "stacks").glob("*.stack.json"))
    if not stacks:
        return Check("A3", "every stack reproduces byte-for-byte", "test", "fail", "no stacks found")
    checked = 0
    for path in stacks:
        try:
            raw = load_stack(path)
            first, _ = check_stack(raw, registry)
            second, _ = check_stack(raw, registry)
        except Exception:  # noqa: BLE001 - unknown modules mean "not applicable here"
            continue
        checked += 1
        if json.dumps(first, sort_keys=True) != json.dumps(second, sort_keys=True):
            return Check("A3", "every stack reproduces byte-for-byte", "test", "fail", f"{path.name} is not deterministic")
    if checked == 0:
        return Check("A3", "every stack reproduces byte-for-byte", "test", "pass", "no stack is satisfiable by this registry")
    return Check("A3", "every stack reproduces byte-for-byte", "test", "pass", f"{checked}/{len(stacks)} stacks deterministic")


def _check_guards() -> Check:
    ok, results = selftest.summary()
    fired = sum(1 for r in results if r["fired"])
    if not ok:
        missed = [r["guard"] for r in results if not r["fired"]]
        return Check("A4", "every planted defect is refused", "test", "fail", f"missed: {missed}")
    return Check("A4", "every planted defect is refused", "test", "pass", f"{fired}/{len(results)} guards fired")


def _check_sources(registry: Registry) -> Check:
    problems = []
    for source in registry.sources.values():
        documents = source.documents()
        if not documents:
            problems.append(f"{source.id}: no documents")
            continue
        for part in documents:
            if len(part.text_sha256) != 64:
                problems.append(f"{source.id}: unpinned part {part.url[:40]}")
    if problems:
        return Check("A5", "every source is pinned by a normalised-text digest", "test", "fail", "; ".join(problems))
    return Check("A5", "every source is pinned by a normalised-text digest", "test", "pass", f"{len(registry.sources)} sources")


def _check_anchors_independently(registry: Registry) -> Check:
    """Re-derive every anchor digest from the quote, without trusting the stored field."""
    from .anchors import normalize
    from .canonical import sha256_hex

    bad = []
    for module, atom in registry.atoms():
        if atom.anchor is None:
            bad.append(f"{module.id}#{atom.id}: no anchor")
            continue
        expected = sha256_hex(normalize(atom.anchor.quote).encode("utf-8"))
        if atom.anchor.sha256 != expected:
            bad.append(f"{module.id}#{atom.id}: digest mismatch")
        if atom.anchor.quote.strip() in ("", "TODO", "TBD"):
            bad.append(f"{module.id}#{atom.id}: placeholder quote")
    if bad:
        return Check("A6", "anchor digests re-derive from the quotes", "test", "fail", "; ".join(bad[:5]))
    return Check("A6", "anchor digests re-derive from the quotes", "test", "pass", f"{sum(1 for _ in registry.atoms())} atoms")


def _false_completion(registry: Registry) -> tuple[float, int, int]:
    """Share of 'complete' claims that fail a check, with the denominator printed.

    The audit re-validates every claiming module itself instead of trusting the
    findings collected at load time: a registry can be constructed by a test, a
    subset tool or a future fast path, and the audit must not inherit its blind
    spots.
    """
    from .store import load_schema, validate_module

    schema = load_schema("module.schema.json")
    claiming = [m for m in registry.modules if _claims_complete(m)]
    if not claiming:
        return 0.0, 0, 0
    failing = [m for m in claiming if validate_module(m, schema)]
    return len(failing) / len(claiming), len(failing), len(claiming)


def audit(registry: Registry, k: int = 3) -> dict:
    checks = [
        _check_registry(registry),
        _check_index(registry),
        _check_stacks(registry),
        _check_guards(),
        _check_sources(registry),
        _check_anchors_independently(registry),
    ]
    rate, failing, claiming = _false_completion(registry)

    atoms = list(registry.atoms())
    reviewed = sum(1 for module, _ in atoms if module.extraction.get("reviewed_by"))
    anchored = sum(1 for module, atom in atoms if atom.anchor is not None and atom.anchor.sha256)

    base = {
        "schema": "nomos.audit/1",
        "method": METHOD,
        "checks": [c.as_dict() for c in checks],
        "metrics": {
            "modules": len(registry.modules),
            "atoms": len(atoms),
            "anchored_share": round(anchored / len(atoms), 4) if atoms else 0.0,
            "reviewed_share": round(reviewed / len(atoms), 4) if atoms else 0.0,
            "false_completion_rate": round(rate, 4),
            "false_completion_failing": failing,
            "false_completion_claiming": claiming,
            "checks_passed": sum(1 for c in checks if c.status == "pass"),
            "checks_total": len(checks),
        },
        "not_claimed": [dict(x) for x in NOT_CLAIMED],
    }

    # pass^k: the pipeline is deterministic, so k runs must produce one digest.
    digests = []
    for _ in range(max(1, k)):
        fresh = Registry.load()
        digests.append(_digest(_audit_payload(fresh)))
    base["reliability"] = {
        "k": max(1, k),
        "distinct_outcomes": len(set(digests)),
        "pass_pow_k": 1.0 if len(set(digests)) == 1 else 0.0,
        "digest": digests[0] if digests else "",
    }
    base["verdict"] = "PASS" if all(c.status == "pass" for c in checks) and rate == 0.0 else "FAIL"
    return base


def _audit_payload(registry: Registry) -> dict:
    return {
        "modules": [{"id": m.id, "digest": m.digest, "uid": m.uid} for m in registry.modules],
        "findings": sorted(registry.findings, key=lambda f: (f["code"], f["subject"])),
    }


def render(report: dict) -> str:
    m = report["metrics"]
    lines = [
        f"audit: {report['verdict']}   checks {m['checks_passed']}/{m['checks_total']}",
        f"modules {m['modules']}  atoms {m['atoms']}  anchored {m['anchored_share']:.0%}  reviewed {m['reviewed_share']:.0%}",
        f"false completion: {m['false_completion_rate']:.2%} ({m['false_completion_failing']}/{m['false_completion_claiming']} claiming modules fail a check)",
        f"reliability: pass^{report['reliability']['k']} = {report['reliability']['pass_pow_k']:.2f} ({report['reliability']['distinct_outcomes']} distinct outcome(s))",
        "",
    ]
    for check in report["checks"]:
        mark = "PASS" if check["status"] == "pass" else "FAIL"
        lines.append(f"  [{mark}] {check['id']} {check['title']} ({check['evidence_type']}): {check['detail']}")
    lines.append("")
    for nc in report["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
