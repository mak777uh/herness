# EXTERNAL-USE-1 — protocol draft (no owner questions asked yet)

Status: **DRAFT, not approved, not scheduled.** No owner questions have been asked or sent; no external participants, no runs, no active/release/sealed changes by this draft. Owner/lead must decide the open questions below before any execution.

## Purpose

First use of herness on real work questions from the owner (the audit's "owner as first independent receiver"), not another benchmark greeting. The question is whether a whole task result is useful and cheaply verifiable enough to replace or assist the owner's current method — not whether latency alone improves. This is an external-use protocol draft, not a release/marketing acceptance or a claim that external validation exists.

## Scope and non-goals

- Read-only/no-new-permissions first; no secrets, credentials, private third-party data, destructive actions, or publication. Use a public or owner-approved redacted task set.
- No active GUI/root changes, no release/publication, no sealed-contract or gate changes, no prompt tuning for the task set.
- Latency, tokens and provider cost are secondary measurements; never trade a wrong/unverifiable answer for speed, and do not average correctness with latency.
- Not a statistical product study: first protocol is small, staged and hand-reviewed. Negative/stopped results are reported, not hidden.

## Question selection (owner, before any tuning)

- Owner supplies 3–5 real short-to-medium questions from current work (or fewer if unavailable), each with a pre-written expected result or a cheap acceptance check and a rough "how I do it now" baseline. Questions are fixed before seeing herness answers; no canonical-bank hints or answer leaks.
- If the owner has no suitable questions yet, protocol status stays **WAITING-OWNER**; agents do not invent owner questions or ask them prematurely (no owner questions asked in this draft).
- Record for each question: owner's current method/time/effort, expected acceptance, privacy level, allowed recording, stop conditions.

## Staged execution (requires later approval)

1. **Offline/isolated smoke:** temp 8792/8797+lock only, current commit/config recorded, no active/release changes; confirm the question can be asked and raw result/journal/stream captured.
2. **Pilot with owner:** owner asks the fixed questions in the agreed UI/isolated path; record commit, model/effort, timestamp, all raw rows, calls, provider/host/total seconds, tokens, failures and retries (no retries for failed rows by default; if a retry is explicitly approved, keep both).
3. **Owner verification:** owner (not the agent) marks each row: accepted whole / correctly stopped / wrong / unsafe / needs rework; time and effort to verify; whether he would use it again vs current method. Agent does not override owner's verdict.
4. **Review:** compare per-question whole outcome and verification effort with the owner's baseline; report all rows including negatives; decide keep/iterate/stop. No rollout/public claim from this pilot alone.

## Measures and guards

- **Primary:** whole accepted questions (owner-verified correct/checkable) and owner verification time/effort vs current method; correctly stopped/unanswerable rows recorded separately, not counted as success.
- **Quality/safety:** no false success/overclaim, no unsafe/destructive action, no secret/private-data leak, correct refusal when evidence absent; owner can locate the evidence/source; format fit for purpose.
- **Cost/secondary:** paid calls, retries, tokens, provider/host/total seconds, owner time; latency only a secondary metric, threshold unchanged (M1 ≤4s remains separate/M1 PARTIAL). No p95 or significance claims on small n.
- **Stop:** stop immediately on privacy/security concern, owner confusion/blocking, false claim, unapproved active/release/sealed change, or owner withdrawal. Do not ask owner leading questions or tune prompts after seeing answers.

## Open owner decisions (not yet asked)

- Which 3–5 questions (and privacy/recording permissions)? Is 3 sufficient for this first draft?
- Should the pilot use the active GUI or only an isolated temp path? What timebox and budget?
- Who verifies (owner only vs owner + independent reviewer), and what acceptance checks are allowed?
- May results be published in lab/reports, or only kept private until owner review?
- What baseline/current-method time estimate should be recorded?

Evidence/draft map: this file is only a protocol draft; no owner question list, no answers, no run evidence yet. Related audit context: audit 17.12-3 §2 (owner as first independent receiver); T-272 evidence/report.
