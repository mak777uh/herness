# ADR-0002: Formats

**Status:** accepted, 2026-11-02

## Forces

* A legal artefact is read by humans — lawyers, auditors, courts — and by machines. Auditability beats
  compactness.
* The artefact must have a stable identity: the same norm, re-signed or re-stored, must hash the same.
* The service evolves: fields are added, services are upgraded independently, old clients keep working.
* Signatures must be verifiable offline, without the service that produced them.

## Decisions

### Legal artefacts: canonical JSON

UTF-8, keys sorted by code point at every depth, no insignificant whitespace, no NaN/Infinity, no ASCII
escaping. SHA-256 over those bytes is the identity. JSON Schema is the contract.

Why not CBOR/Protobuf for artefacts: a binary blob cannot be diffed in a pull request, read in a terminal,
or checked by a lawyer without tooling. Why not YAML: implicit typing, anchors and multiple representations
of the same value make "the same document" ambiguous — fatal when identity is a hash.

The cost is size and parse speed. Both are acceptable: artefacts are small, and parsing happens at the
edge, not in the hot loop.

### Signatures: Ed25519 over canonical bytes

Detached signature next to the artefact, key id in the manifest, rotation recorded in the registry.
Verification is offline and deterministic. ECDSA is acceptable where an organisation mandates it, but the
default is Ed25519 for size and simplicity.

### Wire: Protobuf, JSON at the public edge

Internal service contracts use Protobuf with reserved field numbers and explicit `optional`; unknown
fields are preserved. The public API speaks JSON, because the first consumers are people with `curl`.

Why not JSON everywhere internally: schema evolution in JSON is a convention, in Protobuf it is a
checked contract. Why not Protobuf at the edge: debuggability matters more than bytes for the first
integrations.

### Storage: Postgres plus a content-addressed object store

Metadata, versions and the append-only audit log live in Postgres with row-level versioning. Artefact
bodies live in an object store keyed by their digest. SQLite is the single-node and offline-verification
format: a signed bundle that can be checked on a laptop without the service.

Why not a document database: the queries that matter are relational (which modules, which editions, which
verdicts, which signatures), and transactional guarantees are not optional for an audit log.

## Consequences

* Canonicalisation is security-critical. It gets property tests, fuzzing, and a second implementation
  checked byte-for-byte (`core/`, `tools/parity.py`).
* Schema changes are versioned artefacts: a new field is additive, a semantic change is a new schema
  version, and the old validator keeps working on old documents.
* Two encodings exist (JSON at the edge, Protobuf inside). That is a deliberate duplication in exchange
  for debuggability and evolution.
* The audit log is append-only; corrections are new entries, never edits.
