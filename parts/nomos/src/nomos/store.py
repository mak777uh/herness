"""Loading, validating and hashing the corpus.

The registry is *generated* from the files on disk and is never hand-edited
(the LexSpec/`cases` lesson: a hand-maintained index drifts silently). It is
reproducible: ``nomos registry build --check`` fails if the committed index
differs from a fresh build.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import refusals
from .anchors import normalize
from .canonical import digest as _digest
from .canonical import sha256_hex
from .jsonschema_lite import validate as js_validate
from .model import (
    INSTRUMENTS,
    RELATIONS,
    STATUSES,
    Module,
    Source,
    module_from_dict,
    source_from_dict,
)

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "schema"
CORPUS_DIR = ROOT / "corpus"


class RegistryError(ValueError):
    pass


@dataclass
class ValidationReport:
    findings: list[dict]
    modules: int
    sources: int
    atoms: int

    @property
    def ok(self) -> bool:
        return not self.findings

    def codes(self) -> list[str]:
        return sorted({f["code"] for f in self.findings})


def load_schema(name: str) -> dict:
    path = SCHEMA_DIR / name
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _iter_json(root: Path, exclude_names: tuple[str, ...] = ()) -> list[Path]:
    return sorted(
        p
        for p in root.rglob("*.json")
        if p.name not in exclude_names and not p.name.startswith("_") and "_sources" not in p.parts
    )


def load_crosswalk(corpus_dir: Path | None = None) -> dict:
    corpus_dir = CORPUS_DIR if corpus_dir is None else corpus_dir
    path = corpus_dir / "_crosswalk.json"
    if not path.exists():
        return {"schema": "nomos.crosswalk/1", "actors": {}, "institutions": {}}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_sources(corpus_dir: Path | None = None, findings: list[dict] | None = None) -> dict[str, Source]:
    corpus_dir = CORPUS_DIR if corpus_dir is None else corpus_dir
    sources: dict[str, Source] = {}
    schema = load_schema("source.schema.json")
    for path in sorted(corpus_dir.rglob("_source.json")):
        with path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        if findings is not None:
            for err in js_validate(raw, schema):
                findings.append(
                    refusals.finding("C1_SCHEMA_INVALID", f"{path.parent.name}{err['path']}", err["keyword"], err["message"])
                )
        source = source_from_dict(raw)
        if source.kind == "authored" and not source.author:
            if findings is not None:
                findings.append(refusals.finding("C4_SOURCE_AUTHOR_MISSING", source.id, "an author", "anonymous"))
        if path.parent.name != source.id:
            if findings is not None:
                findings.append(
                    refusals.finding("C1_SCHEMA_INVALID", source.id, f"directory name {path.parent.name!r}", source.id)
                )
        sources[source.id] = source
    return sources


def load_modules(corpus_dir: Path | None = None) -> list[Module]:
    corpus_dir = CORPUS_DIR if corpus_dir is None else corpus_dir
    modules: list[Module] = []
    for path in _iter_json(corpus_dir, exclude_names=("_source.json",)):
        with path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        modules.append(module_from_dict(raw, path=str(path.relative_to(corpus_dir))))
    return modules


def validate_module(module: Module, schema: dict) -> list[dict]:
    """Schema + semantic checks for one module. Returns findings."""
    findings: list[dict] = []
    raw = module.normative_core()
    for err in js_validate(raw, schema):
        findings.append(refusals.finding("C1_SCHEMA_INVALID", f"{module.id}{err['path']}", err["keyword"], err["message"]))

    for atom in module.atoms:
        if atom.relation not in RELATIONS:
            findings.append(refusals.finding("C1_RELATION_INVALID", f"{module.id}#{atom.id}", "one of eight Hohfeld relations", atom.relation))
        if atom.relation in ("right", "duty", "privilege", "no_right", "liability") and not atom.counterparty:
            findings.append(refusals.finding("C1_COUNTERPARTY_MISSING", f"{module.id}#{atom.id}", "a counterparty", "none"))
        if atom.applies is None:
            findings.append(refusals.finding("C3_APPLIES_UNSTATED", f"{module.id}#{atom.id}", "applies: true|false", "unstated"))
        if atom.strength not in ("strong", "weak"):
            findings.append(refusals.finding("C1_SCHEMA_INVALID", f"{module.id}#{atom.id}", "strength strong|weak", atom.strength))
        if atom.strength == "weak" and atom.relation != "privilege":
            findings.append(refusals.finding("C1_SCHEMA_INVALID", f"{module.id}#{atom.id}",
                                             "strength only on a privilege", atom.relation))
        if atom.anchor is None:
            findings.append(refusals.finding("C2_ANCHOR_MISSING", f"{module.id}#{atom.id}", "an anchor with quote and sha256", "none"))
        else:
            expected = sha256_hex(normalize(atom.anchor.quote).encode("utf-8"))
            if atom.anchor.sha256 != expected:
                findings.append(
                    refusals.finding("C2_ANCHOR_HASH_MISMATCH", f"{module.id}#{atom.id}", expected, atom.anchor.sha256)
                )

    if module.instrument not in INSTRUMENTS:
        findings.append(refusals.finding("C1_SCHEMA_INVALID", module.id, f"instrument in {INSTRUMENTS}", module.instrument))
    if module.status not in STATUSES:
        findings.append(refusals.finding("C1_SCHEMA_INVALID", module.id, f"status in {STATUSES}", module.status))

    # law smell: a definition nobody uses inflates coverage (Coupette et al., Law Smells)
    haystack = " ".join(
        f"{a.action.verb} {a.action.object} {a.action.action_class} "
        + " ".join(a.conditions)
        + " "
        + str(a.note)
        for a in module.atoms
    )
    for term in module.terms:
        if term.name not in haystack:
            findings.append(refusals.finding("C6_ORPHAN_TERM", f"{module.id} term {term.name}",
                                             "an atom that uses the term", "unused"))

    # escapes must name an existing, still-open atom; both directions are checked
    atom_ids = {a.id for a in module.atoms}
    escaped = {e.get("atom") for e in module.escapes}
    for escape in module.escapes:
        atom_id = escape.get("atom")
        if atom_id not in atom_ids:
            findings.append(refusals.finding("C3_ESCAPE_STALE", f"{module.id}#{atom_id}", "an atom of this module", "absent"))
        elif module.atom(str(atom_id)) is not None and module.atom(str(atom_id)).applies is True:
            findings.append(refusals.finding("C3_ESCAPE_STALE", f"{module.id}#{atom_id}", "an open atom", "closed"))
    for atom in module.atoms:
        if atom.applies is not True and atom.id not in escaped:
            findings.append(refusals.finding("C3_ESCAPE_UNDECLARED", f"{module.id}#{atom.id}", "a declared escape", "undeclared"))

    return findings


def _overlaps(first: Module, second: Module) -> bool:
    """Half-open intervals: a replacement on the same date is not an overlap."""
    start_a, end_a = first.valid_from or "0000-00-00", first.valid_to or "9999-99-99"
    start_b, end_b = second.valid_from or "0000-00-00", second.valid_to or "9999-99-99"
    return start_a < end_b and start_b < end_a


def validate_editions(modules: list[Module]) -> list[dict]:
    findings: list[dict] = []
    by_work: dict[str, list[Module]] = {}
    for module in modules:
        by_work.setdefault(module.work_id, []).append(module)
    for work_id, editions in by_work.items():
        if len(editions) < 2:
            continue
        for i in range(len(editions)):
            for j in range(i + 1, len(editions)):
                if _overlaps(editions[i], editions[j]):
                    findings.append(refusals.finding(
                        "C1_EDITION_OVERLAP", f"{work_id}: {editions[i].id} / {editions[j].id}",
                        "at most one edition in force on a date", "intervals intersect"))
    return findings


class Registry:
    def __init__(self, modules: list[Module], sources: dict[str, Source], findings: list[dict] | None = None, crosswalk: dict | None = None):
        self.modules = sorted(modules, key=lambda m: m.id)
        self.sources = sources
        self.crosswalk = crosswalk or {"schema": "nomos.crosswalk/1", "actors": {}, "institutions": {}}
        self._by_id = {m.id: m for m in self.modules}
        self._by_action: dict[str, list[Module]] = {}
        self._by_work: dict[str, list[Module]] = {}
        for m in self.modules:
            self._by_work.setdefault(m.work_id, []).append(m)
            for a in m.atoms:
                self._by_action.setdefault(a.action.action_class, []).append(m)

        # Identity checks live in the constructor so that *any* construction path
        # (loader, tests, downstream tools) sees the same refusals.
        structural: list[dict] = []
        seen: dict[str, str] = {}
        for module in self.modules:
            if module.id in seen:
                structural.append(
                    refusals.finding("C1_ID_DUPLICATE", module.id, "a unique id", f"also used by {seen[module.id]}")
                )
            seen[module.id] = module.digest
            if sources and module.source not in sources:
                structural.append(
                    refusals.finding("C4_SOURCE_WEAK", module.id, f"source {module.source!r} in the corpus", "absent")
                )
        self.findings = list(findings or []) + structural

    @classmethod
    def load(cls, corpus_dir: Path | None = None, validate: bool = True) -> "Registry":
        findings: list[dict] = []
        sources = load_sources(corpus_dir, findings)
        modules = load_modules(corpus_dir)
        schema = load_schema("module.schema.json")
        if validate:
            for module in modules:
                findings.extend(validate_module(module, schema))
            findings.extend(validate_editions(modules))
        return cls(modules, sources, findings, load_crosswalk(corpus_dir))

    @property
    def digest(self) -> str:
        return _digest([{"id": m.id, "digest": m.digest} for m in self.modules])

    def __len__(self) -> int:
        return len(self.modules)

    def get(self, module_id: str) -> Module | None:
        return self._by_id.get(module_id)

    def for_work(self, work_id: str) -> list[Module]:
        return sorted(self._by_work.get(work_id, []), key=lambda m: (m.valid_from or "", m.id))

    def for_action(self, action_class: str) -> list[Module]:
        return list(self._by_action.get(action_class, []))

    def action_classes(self) -> list[str]:
        return sorted(self._by_action)

    def atoms(self):
        for m in self.modules:
            for a in m.atoms:
                yield m, a


def build_index(registry: Registry) -> dict:
    return {
        "schema": "nomos.registry/1",
        "registry_digest": registry.digest,
        "modules": [
            {
                "id": m.id,
                "uid": m.uid,
                "digest": m.digest,
                "jurisdiction": m.jurisdiction,
                "source": m.source,
                "locator": m.locator,
                "instrument": m.instrument,
                "status": m.status,
                "valid_from": m.valid_from,
                "atoms": len(m.atoms),
                "duties": len(m.obligations()),
                "open_atoms": len(m.open_atoms()),
                "tags": list(m.tags),
            }
            for m in registry.modules
        ],
        "sources": [
            {
                "id": s.id,
                "title": s.title,
                "url": s.url,
                "kind": s.kind,
                "retrieved_at": s.retrieved_at,
                "text_sha256": s.text_sha256,
            }
            for s in sorted(registry.sources.values(), key=lambda s: s.id)
        ],
    }
