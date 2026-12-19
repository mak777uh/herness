# T-406 — P1 canonical byte boundary: JCS+LF on seal boundary replaces per-file CRLF pins; EOL transport does not break digest tests (slice 1)

**Verdict: PARTIAL** (herness commit `4a2e88e8`, `core/canonical_bytes.py`). Done: canonical byte boundary helper — JCS-like JSON (sorted keys, compact separators, UTF-8) + LF normalization; `seal_digest(value)`; `digest_transport_bytes(json_bytes)` normalizes CRLF/CR and re-serializes JSON canonically so transport EOL/whitespace does not change the digest; 4/4 tests incl. CRLF/whitespace transport stability and mutation detection. NOT done: integration into per-file CRLF pins/actual seal sites (.gitattributes 9KB cleanup, cell_forge/admission/bridge seals rewired), telepresence of all historical digests.

## Implemented (core/canonical_bytes.py)
- `normalize_lf(text)` / `normalize_lf_bytes(data)` — CRLF and lone CR → LF.
- `canonical_bytes(value)` / `canonical_text(value)` — `json.dumps(ensure_ascii=False, sort_keys=True, separators=(",", ":"))` with LF.
- `seal_digest(value)` — `sha256:` over canonical bytes.
- `digest_transport_bytes(data)` — normalize LF, `json.loads`, re-serialize canonical via `seal_digest`; fallback to LF-normalized raw bytes for non-JSON; CRLF file and whitespace-varied multiline CRLF yield identical digest; mutated content differs.

## Evidence (lab/tasks/T-406-evidence)
- `unittest-t406.log` — `test_t406_canonical_bytes.py`: **4 passed** rc0 (sorted compact UTF-8 LF canonical bytes; CRLF/whitespace transport digest stable; lone CR normalized; empty/order-independence; mutation detected).
- `py_compile core/canonical_bytes.py` rc0.

## Limitations
- Only the boundary helper module + tests; existing seal sites (cell_forge spec_digest, admission/bridge seals, per-file CRLF pins, .gitattributes) not rewired — explicit per-file CRLF pins remain elsewhere.
- No migration of existing digests; no UI.
