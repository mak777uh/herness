# T-338 — D-132 non-currency blockchain audit R0 (PASS, research-only)

**Date:** 18.12.2026 ~08:45 MSK. **Status:** PASS (audit/research only). **Owner directive:** D-132. **Full synthesis:** `docs/BLOCKCHAIN-HERNESS-R0.md` (repo; plan v22 §34).

## What was done

- Asked three external models the same first-principles question (≤900 words, 5–7 prioritized ideas with task/mechanism/cheap experiment/harm; anti-ideas): **Qwen4-Max** (chat.qwen.ai), **GLM 5.3 High** (Mistral Work/Vibe), **DeepSeek DeepThink** (chat.deepseek.com). Raw answers and screenshots saved under `C:\111\herness-lab\external-chats\BLOCKCHAIN-R0\` (qwen.*, mistral.*, deepseek.*).
- Two independent internal research subagents: evidence review of primary sources (RFC 9162, SCITT/RFC 9943, OpenTimestamps, W3C DID/VC, in-toto, C2PA, NISTIR 8202) and red-team critique. Same-model subagents are not independent witnesses, only independent analysis.
- External prompt was sent in our own agent tabs; no user data published. Note: GLM prompt got duplicated in one UI message (input artifact), Qwen extraction contained homoglyph/zero-width characters (cleaned copy + raw tree saved).
- No runtime code, no network for agents, no wallets, no new powers; QF-hold/T-318 untouched.

## Synthesis (short)

All three models converged: one owner + one machine lacks Byzantine writers; a chain/smart-contract/token adds cost and no local trust. Useful primitives: signed Merkle checkpoints, owner witness signatures, content-addressed evidence, provenance receipts; transparency log for prereg chronology and goal-map decisions; optional external OpenTimestamps anchor only for a named external verifier; DID/VC only across trust domains. Reject tokens/staking/DAO/on-chain board or goal map/smart-contract policy/public anchor of private logs.

Priority hypotheses for future (preregistered in docs; NOT RUN): H-BC-01 prereg chronology transparency log (first — relates to real 12 retro seals NC-020); H-BC-02 one signed Merkle checkpoint across evidence surfaces; H-BC-03 CAS manifest; H-BC-04 OTS shadow anchor (only external verifier); H-BC-05 goal-map commitment. Open owner decisions: external addressee and offline witness key.

## Evidence

- `docs/BLOCKCHAIN-HERNESS-R0.md` — full answer and caveats/sources.
- `C:\111\herness-lab\external-chats\BLOCKCHAIN-R0\` — raw answers/screenshots/tree dumps/manifest.
- `OWNER-DIRECTIVES.md` D-132; plan v22 §34; board T-338.
