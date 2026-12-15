"""Domain model: a law module, its atoms, and its provenance.

The unit of the marketplace is a **module** — one provision (an article, a
paragraph, a section) encoded as a small set of Hohfeldian atoms, each atom
anchored to an exact span of an official text revision.

Why Hohfeld and not "obligation/prohibition/permission":

* a duty and a right are not two kinds of the same thing, they are correlatives
  (my duty is your right); encoding the relation keeps the pair recoverable;
* a privilege (liberty) is the *absence* of a duty, so "may" and "must not" are
  representable without inventing a negation field;
* powers (to amend, to consent, to withdraw) are what procedures and sanctions
  are made of, and they are invisible in a deontic-only model.

Deontic force is *derived*, never stored twice. See :func:`deontic`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

RELATIONS = (
    "right",
    "duty",
    "privilege",
    "no_right",
    "power",
    "liability",
    "immunity",
    "disability",
)

#: Relations whose atom must name a counterparty (a duty needs someone owed it).
NEEDS_COUNTERPARTY = ("right", "duty", "privilege", "no_right", "liability")
#: Relations that may stand alone (a power of the state has no named bearer-opposite).
MAYBE_ABSOLUTE = ("power", "immunity", "disability")

INSTRUMENTS = ("constitution", "treaty", "statute", "regulation", "model_law", "guidance", "case_law")
STATUSES = ("in_force", "amended", "repealed", "draft", "unknown")
SOURCE_KINDS = ("official", "official-mirror", "consolidated", "secondary", "authored")
PRIORITIES = ("default", "higher", "highest")

#: Deontic modalities derived from (relation, action.negated).
MODALITIES = ("O", "F", "P", "P_NOT", "NONE")


class ModuleError(ValueError):
    def __init__(self, message: str, code: str = "C1_SCHEMA_INVALID", path: str = "$"):
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(frozen=True)
class Action:
    verb: str
    object: str
    action_class: str
    negated: bool = False

    @property
    def key(self) -> str:
        return self.action_class


@dataclass(frozen=True)
class Anchor:
    quote: str
    lang: str
    sha256: str
    prefix: str = ""
    suffix: str = ""


@dataclass(frozen=True)
class Atom:
    id: str
    relation: str
    bearer: str
    counterparty: str | None
    action: Action
    conditions: tuple[str, ...] = ()
    constraints: tuple[str, ...] = ()
    standards: tuple[Mapping[str, Any], ...] = ()
    mandatory: bool = False
    public_policy: bool = False
    temporal_from: str | None = None
    temporal_until: str | None = None
    quantity: Mapping[str, Any] | None = None
    excepts: tuple[str, ...] = ()
    applies: bool | None = None
    priority: str = "default"
    strength: str = "strong"
    alternative: bool = False
    anchor: Anchor | None = None
    note: str = ""

    @property
    def deontic(self) -> str:
        """Derived deontic force: O (must), F (forbidden), P (may), P_NOT, NONE."""
        if self.relation == "duty":
            return "F" if self.action.negated else "O"
        if self.relation == "privilege":
            return "P_NOT" if self.action.negated else "P"
        if self.relation == "right":
            return "O"
        if self.relation == "no_right":
            return "P_NOT"
        return "NONE"

    @property
    def actor(self) -> str:
        """Who is bound by the derived deontic force."""
        if self.relation == "right":
            return self.counterparty or "any"
        if self.relation == "no_right":
            return self.counterparty or "any"
        return self.bearer

    @property
    def coverage_status(self) -> str:
        """closed | open | unstated — mirrors LexSpec's coverage accounting."""
        if self.applies is None:
            return "unstated"
        return "closed" if self.applies else "open"


@dataclass(frozen=True)
class Term:
    name: str
    definition: str
    status: str = "closed"  # closed | open


@dataclass(frozen=True)
class SourcePart:
    """One document that carries part of a source.

    A consolidated statute is often published article by article; a source then
    has several parts, each pinned by the digest of its normalised text.
    """

    url: str
    text_sha256: str
    note: str = ""


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    publisher: str
    url: str
    kind: str
    retrieved_at: str
    text_sha256: str
    lang: str
    instrument: str
    jurisdiction: str
    licence: str = ""
    notes: str = ""
    bytes_sha256: str = ""
    parts: tuple[SourcePart, ...] = ()
    author: str = ""

    def documents(self) -> tuple[SourcePart, ...]:
        """All documents to fetch and check, in a stable order."""
        if self.parts:
            return self.parts
        return (SourcePart(self.url, self.text_sha256),)


@dataclass(frozen=True)
class Module:
    id: str
    title: str
    jurisdiction: str
    source: str
    locator: str
    instrument: str
    status: str
    valid_from: str | None
    valid_to: str | None
    terms: tuple[Term, ...]
    atoms: tuple[Atom, ...]
    escapes: tuple[Mapping[str, str], ...]
    conflicts_policy: Mapping[str, str]
    extraction: Mapping[str, Any]
    tags: tuple[str, ...]
    implements: tuple[str, ...] = ()
    institutions: tuple[str, ...] = ()
    enacting_authority: str | None = None
    competence_basis: str | None = None
    work_id: str = ""
    edition: str | None = None
    eli: str | None = None
    digest: str = ""
    uid: str = ""

    # -- identity ---------------------------------------------------------
    def semantic_core(self) -> dict:
        """The part of a module that carries legal meaning across editions.

        Deliberately excludes title, tags, extraction metadata, anchors and
        assembly links: re-anchoring to a new official edition, translating, or
        adding review metadata must not create a new *norm*. It must, however,
        create a new artifact — which is what ``digest`` covers.
        """
        return {
            "schema": "nomos.module/1",
            "id": self.id,
            "jurisdiction": self.jurisdiction,
            "source": self.source,
            "work_id": self.work_id,
            "instrument": self.instrument,
            "status": self.status,
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
            "terms": [{"name": t.name, "def": t.definition, "status": t.status} for t in self.terms],
            "atoms": [_atom_core(a) for a in self.atoms],
            "escapes": list(self.escapes),
            "conflicts_policy": dict(self.conflicts_policy),
        }

    def normative_core(self) -> dict:
        """Everything the schema constrains: the file as written, minus extraction."""
        doc = _full_document(self)
        doc.pop("extraction", None)
        return doc

    def with_hashes(self) -> "Module":
        from .canonical import digest as _digest

        return Module(
            **{
                **self.__dict__,
                "digest": _digest(_full_document(self)),
                "uid": _digest(self.semantic_core()),
            }
        )

    # -- lookups ----------------------------------------------------------
    def atom(self, atom_id: str) -> Atom | None:
        for a in self.atoms:
            if a.id == atom_id:
                return a
        return None

    def obligations(self) -> list[Atom]:
        return [a for a in self.atoms if a.deontic in ("O", "F")]

    def open_atoms(self) -> list[Atom]:
        return [a for a in self.atoms if a.applies is not True]


def _atom_core(a: Atom) -> dict:
    return {
        "id": a.id,
        "relation": a.relation,
        "bearer": a.bearer,
        "counterparty": a.counterparty,
        "action": {
            "verb": a.action.verb,
            "object": a.action.object,
            "class": a.action.action_class,
            "negated": a.action.negated,
        },
        "conditions": list(a.conditions),
        "constraints": list(a.constraints),
        "standards": [dict(standard) for standard in a.standards],
        "mandatory": a.mandatory,
        "public_policy": a.public_policy,
        "temporal": {"from": a.temporal_from, "until": a.temporal_until},
        "quantity": a.quantity,
        "excepts": list(a.excepts),
        "applies": a.applies,
        "priority": a.priority,
        "strength": a.strength,
        "alternative": a.alternative,
    }


def _full_document(module: Module) -> dict:
    document = {
        "schema": "nomos.module/1",
        "id": module.id,
        "title": module.title,
        "jurisdiction": module.jurisdiction,
        "source": module.source,
        "locator": module.locator,
        "work_id": module.work_id,
        "instrument": module.instrument,
        "status": module.status,
        "valid_from": module.valid_from,
        "valid_to": module.valid_to,
        "terms": [{"name": t.name, "def": t.definition, "status": t.status} for t in module.terms],
        "atoms": [
            {
                **_atom_core(a),
                "note": a.note,
                "anchor": None
                if a.anchor is None
                else {
                    "quote": a.anchor.quote,
                    "lang": a.anchor.lang,
                    "sha256": a.anchor.sha256,
                    "prefix": a.anchor.prefix,
                    "suffix": a.anchor.suffix,
                },
            }
            for a in module.atoms
        ],
        "escapes": list(module.escapes),
        "conflicts_policy": dict(module.conflicts_policy),
        "extraction": dict(module.extraction),
        "tags": list(module.tags),
        "implements": list(module.implements),
        "institutions": list(module.institutions),
    }
    if module.enacting_authority:
        document["enacting_authority"] = module.enacting_authority
    if module.competence_basis:
        document["competence_basis"] = module.competence_basis
    if module.edition:
        document["edition"] = module.edition
    if module.eli:
        document["eli"] = module.eli
    return document


def atom_from_dict(raw: Mapping[str, Any], path: str = "$") -> Atom:
    try:
        action_raw = raw["action"]
        action = Action(
            verb=str(action_raw["verb"]),
            object=str(action_raw["object"]),
            action_class=str(action_raw["class"]),
            negated=bool(action_raw.get("negated", False)),
        )
        anchor_raw = raw.get("anchor")
        anchor = None
        if anchor_raw is not None:
            anchor = Anchor(
                quote=str(anchor_raw["quote"]),
                lang=str(anchor_raw.get("lang", "en")),
                sha256=str(anchor_raw["sha256"]),
                prefix=str(anchor_raw.get("prefix", "")),
                suffix=str(anchor_raw.get("suffix", "")),
            )
        temporal = raw.get("temporal") or {}
        return Atom(
            id=str(raw["id"]),
            relation=str(raw["relation"]),
            bearer=str(raw["bearer"]),
            counterparty=(None if raw.get("counterparty") is None else str(raw["counterparty"])),
            action=action,
            conditions=tuple(str(c) for c in raw.get("conditions", [])),
            constraints=tuple(str(c) for c in raw.get("constraints", [])),
            standards=tuple(dict(standard) for standard in raw.get("standards", [])),
            mandatory=bool(raw.get("mandatory", False)),
            public_policy=bool(raw.get("public_policy", False)),
            temporal_from=temporal.get("from"),
            temporal_until=temporal.get("until"),
            quantity=raw.get("quantity"),
            excepts=tuple(str(e) for e in raw.get("excepts", [])),
            applies=raw.get("applies", None),
            priority=str(raw.get("priority", "default")),
            strength=str(raw.get("strength", "strong")),
            alternative=bool(raw.get("alternative", False)),
            anchor=anchor,
            note=str(raw.get("note", "")),
        )
    except KeyError as exc:
        raise ModuleError(f"atom is missing {exc.args[0]!r}", path=path) from exc


def module_from_dict(raw: Mapping[str, Any], path: str = "$") -> Module:
    try:
        terms = tuple(
            Term(name=str(t["name"]), definition=str(t["def"]), status=str(t.get("status", "closed")))
            for t in raw.get("terms", [])
        )
        atoms = tuple(atom_from_dict(a, f"{path}.atoms[{i}]") for i, a in enumerate(raw.get("atoms", [])))
        module = Module(
            id=str(raw["id"]),
            title=str(raw.get("title", "")),
            jurisdiction=str(raw["jurisdiction"]),
            source=str(raw["source"]),
            locator=str(raw["locator"]),
            instrument=str(raw.get("instrument", "statute")),
            status=str(raw.get("status", "unknown")),
            valid_from=raw.get("valid_from"),
            valid_to=raw.get("valid_to"),
            terms=terms,
            atoms=atoms,
            escapes=tuple(raw.get("escapes", [])),
            conflicts_policy=dict(raw.get("conflicts_policy", {"default": "refuse"})),
            extraction=dict(raw.get("extraction", {})),
            tags=tuple(str(t) for t in raw.get("tags", [])),
            work_id=str(raw.get("work_id") or raw["id"]),
            edition=raw.get("edition"),
            eli=raw.get("eli"),
            implements=tuple(str(t) for t in raw.get("implements", [])),
            institutions=tuple(str(t) for t in raw.get("institutions", [])),
            enacting_authority=raw.get("enacting_authority"),
            competence_basis=raw.get("competence_basis"),
        )
    except KeyError as exc:
        raise ModuleError(f"module is missing {exc.args[0]!r}", path=path) from exc
    return module.with_hashes()


def source_from_dict(raw: Mapping[str, Any]) -> Source:
    parts = tuple(
        SourcePart(
            url=str(p["url"]),
            text_sha256=str(p["text_sha256"]),
            note=str(p.get("note", "")),
        )
        for p in raw.get("parts", [])
    )
    return Source(
        id=str(raw["id"]),
        title=str(raw["title"]),
        publisher=str(raw.get("publisher", "")),
        url=str(raw["url"]),
        kind=str(raw.get("kind", "official")),
        retrieved_at=str(raw["retrieved_at"]),
        text_sha256=str(raw.get("text_sha256", "")),
        lang=str(raw.get("lang", "en")),
        instrument=str(raw.get("instrument", "statute")),
        jurisdiction=str(raw["jurisdiction"]),
        licence=str(raw.get("licence", "")),
        notes=str(raw.get("notes", "")),
        bytes_sha256=str(raw.get("bytes_sha256", "")),
        parts=parts,
        author=str(raw.get("author", "")),
    )


def deontic(atom: Atom) -> str:
    return atom.deontic


def iter_atoms(modules: Iterable[Module]) -> Iterable[tuple[Module, Atom]]:
    for m in modules:
        for a in m.atoms:
            yield m, a
