# Audit 2 P0 notes — T-305 (docs/triage; no activation)

Status: T-305 docs/triage only. Base facts from T-302 (lab/reports/AUDIT-2-CODE-SECURITY-20261217.md/.json); no new capability, no head activation, no write/shell/network, no active/GUI/LLM, no raw/bank/sealed changes.

## 1. Head dispatch gap — blocker recorded, not modified here

`core-rs/src/loopmod.rs` `KNOWN_TOOLS` includes `head`, but `run_tool_g` match has arms only `seal`, `netprobe`, `net`, `search`, `list`, `read`, `write`; `head` falls to `other => "неизвестный инструмент"`. `head` remains **candidate**, not active, and not granted in the active read-only set.

**T-305 decision:** no loopmod/sealed-core edit in this task. A head dispatch fix would change the sealed mediator (`loopmod.rs`) and requires a **proper W03 successor/prereg** and guard/test before code; activating head is a separate owner decision. T-305 records the gap and evidence; do not activate head. Test plan for the future W03 successor: candidate+ungranted head is still refused by `tool_authority`/`registry_allows` before dispatch; candidate+granted only after owner admission; dispatch returns exact typed result; no grant change in the fix; W03 pins updated with documented cause.

## 2. Matrix/guard coverage notes (recorded, not silently claimed)

- `research/outputs/enforcement-matrix.txt` (current) covers **head** and **list** only; `bin/activation_guard.py` `covered_tools=["head","list"]`.
- Head: **2 enforced_runtime** (`max_bytes_read`, `output_bytes`), **5 enforced_construction**, **4 declarative** (`wall_ms`, `cpu_ms`, `memory_bytes`, `max_open_fds`). List: **1 enforced_runtime** (`max_entries`), **6 enforced_construction**, **5 declarative**.
- Active owner-admitted read-only legacy `read`/`search` are **outside** the sealed matrix by D-42; their cards exist but no matrix sections. No claim that all 4 cards/3 active tools are covered by the matrix.
- No `setrlimit`/`RLIMIT_` in `core-rs`; no OS-level enforcement of declared limits; no silent rlimit/claim.
- `head` is in KNOWN_TOOLS/card but not routed; matrix coverage ≠ dispatch coverage ≠ admission/grant coverage. These are separate gates.

## 3. E-0126 local 4/6 triage — resolved as environment artifact, not waived

T-302 saw `tests/test_claims_replay.py` 4/6 rc1 (`lib`/`tests` cargo runs rc101, 9 failures). Specific failing Rust tests were all `journal::tests::*` (append_and_recover, append_rejects_invalid_utf8, append_to_existing_keeps_prefix, commit_boundary_counts, corrupted_record_stops_reading, file_starts_with_magic, kind_flip_is_detected, open_quarantines_torn_tail_without_losing_prefix, torn_tail_is_detected_not_repaired), all `PermissionDenied` at `Journal::open` (journal.rs:301 etc.).

Root cause: stale **root-owned** files `/tmp/hsj_commit.bin`, `/tmp/hsj_corrupt.bin`, `/tmp/hsj_kindflip.bin`, `/tmp/hsj_magic.bin`, `/tmp/hsj_ok.bin`, `/tmp/hsj_open_torn.bin`, `/tmp/hsj_reopen.bin`, `/tmp/hsj_torn.bin` (dated 16 Dec 20:20, mode 644) in WSL `/tmp`; tests run as `mak777uh`, `fs::remove_file` cannot unlink them in sticky `/tmp`, `Journal::open` then fails. Not a claims-replay logic failure.

Cleanup performed for triage only: `wsl -u root ... find /tmp -maxdepth 1 -type f -name 'hsj_*.bin' -user root -delete`. Re-run **`tests/test_claims_replay.py`: 6/6 rc0** (`lib` 0 failed, `tests` 0 failed, claims_replay 8/8; log lab/tasks/T-305-evidence/test-claims-replay-after.log).

**Residual risk (open, not fixed in T-305):** journal tests use fixed `/tmp/hsj_*.bin` names; cross-user stale files can poison runs. Recommend future test-hygiene fix (unique per-process temp dir/prefix, ownership-safe cleanup) under a separate test task; do not treat environment cleanup as a code fix. No root/temp deletion outside `hsj_*.bin` root-owned test files; no active files.

## 4. Stale surfaces corrected

- docs/ARCHITECTURE.md: HSJ2→HSJ3 current journal/CRC wording; historical HSJ2 acceptance kept labeled historical.
- docs/STATUS.md (29.10.2026), docs/WHERE-I-STOPPED.md (26.11/06.12), docs/PLAN-AUTONOMY.md (04.12.2026): added **ARCHIVAL/HISTORICAL — NOT CURRENT** banners pointing to docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md and current lab/Audit 2 evidence. Bodies preserved (no history rewritten).
- docs/AGENT-GUIDE.md remains a separate surface; not modified by T-305 (requires its own content audit).

## 5. Not claimed / next

Not claimed: head dispatch fixed; loopmod/sealed changes; active tools changed; full matrix coverage; OS rlimit; E-0126 code fixed; stale docs rewritten (banners only); full all-suite green (only E-0126 targeted run green after cleanup).
Next: **T-306** security prereg (N-01…N-04/K-03) as capacity allows; W03 successor/prereg for head dispatch before any code/activation; test-hygiene follow-up; owner decision on whether head should ever be activated.
