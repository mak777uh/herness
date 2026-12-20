# Guarded own-window sequence R0 — progress, UNKNOWN stop, verified recovery (T-648)

**Bounded result:** on one self-owned Tk fixture, a deterministic policy observed progress `Idle → Step 1 → Step 2 → Step 3 → Done` with **fresh DXGI screenshots and native OCR of the large status label**. Injected temporary non-response caused **UNKNOWN with no additional click**; later independent state change and a new observation allowed a guarded next action. Two independently observed **Done** states confirmed the goal, with **no further button actions**. **16 stdlib policy/evidence tests pass.** [Audited numeric result](<../../lab/tasks/T-648-evidence/sequence-result.json>) · [pure policy](<../../tools/av_shell_sequence.py>) · [final own fixture](<../../tools/av_sequence_final.py>) · [tests](<../../tests/test_av_shell_sequence_r0.py>) · [test log](<../../lab/tasks/T-648-evidence/tests.log>).

**Scope and limitations:** this is a controlled simulation on our own screen widget, not a real user workflow or third-party app automation. Injected busy controls show gray/unavailable visuals and their **own Tk command handler records the attempt without changing state**; they are not a real OS-level disabled-button or network-latency experiment. The native button *label* text was not OCR'd: **large status text plus fixture-known title/geometry** supplied the semantic bindings. No system mouse pointer movement, physical keyboard input or foreign pixels were serialized. Small fonts and arbitrary apps remain untested.

## Measured guarded decisions and receipts

Own target client rectangle **`[33,62,683,212]`**, background light gray. A large status label shows `Idle`, `Step 1`, `Step 2`, `Step 3`, or `Done`. Two own buttons: **Next** relative box `[30,122,190,58]` and **Finish** `[250,122,190,58]`. Goal: reach Step 3 and then finish; **Done is the only success**. Policy maps Idle/Step1/Step2 → Next, Step3 → Finish, Done → no action. An action must come from a fresh observation object with a new token; one token cannot be consumed twice. After a click, a still unchanged state returns UNKNOWN without authorizing another action. Unknown/unrecognized observations also cannot authorize an action. No fixed retry count or blind repetition is used.

| Round / fresh token | Own displayed status OCR | Verdict → action | Actual effect / next verification |
|---:|---|---|---|
|1|Idle|ACT → Next|Own click callback injected **busy/no state change**.|
|2|Idle|**UNKNOWN** → none|Fresh readback still Idle; **no click authorized** or attempted. Independent scenario then showed Step 1.|
|3|Step 1|ACT → Next|Second injected busy/no change; records a distinct authorized attempt from the new token.|
|4|Step 1|**UNKNOWN** → none|Fresh readback stops again. Independent scenario then showed Step 2.|
|5|Step 2|ACT → Next|Own Next accepted; UI showed **Step 3**.|
|6|Step 3|ACT → Finish|Finish precondition met in observation; first injected finish is busy/no state change.|
|7|Step 3|**UNKNOWN** → none|Fresh verify shows no Finish progress; **no blind automatic resend**. Independent scenario then showed Done.|
|8|Done|**SUCCESS** → none|First fresh postcondition read proves own displayed Done.|
|9|Done|**SUCCESS** → none|Second independent fresh postcheck also reads Done; no button action.|

**Totals:**9 observations, **4 ACT**, **3 UNKNOWN**, **2 SUCCESS**; **4 actual own native button-command invocations**: Next→busy, Next→busy, Next→accepted Step3, Finish→busy. All three temporary no-progress phases stopped; **UNKNOWN caused zero retries**. Successful Finish effect was **not** delivered by an actual button handler in this final run: after busy Finish the independent simulated worker paints Done, and the policy verifies that state from two fresh observations. Recovery event detection was not a second hidden click. Earlier drafts that directly invoked callbacks or incorrectly recorded payloads were excluded as evidence; their failed diagnostics are not called system failures.

**Token semantics precisely:** a newly observed, legitimately changed state may allow another action. That is a decision on new evidence, not blind replay of an unconfirmed click. `Guard.decide` does not reissue old observations; `authorize(obs)` requires the original immutable observation object, last token, and permits once. Attempting to use a ticket before a decision, reuse after authorization, substitute an equal-valued copy, duplicate/NaN/nonmonotonic tokens, or pass stale/unusable provenance never authorizes an action. Second noisy/unexpected status after completed goal is treated conservatively `UNKNOWN` by the pure guard, but the raw own status is still visibly **Done**. `SUCCESS` is set only on exact recognized Done with successful OCR/fresh capture; generic/OCR/capture failures cannot inherit previous success. **This is policy evidence, not a general formal proof or a guarantee for arbitrary UI.**

## Timing actual for this one run (milliseconds)

Read the timing columns with their different scopes. `median` here is conventional median for a tiny sample; no meaningful general p95 or confidence interval from nine warm own fixtures. Raw each-measurement JSON includes full recordings and independent per-round elapsed times. [Result schema](<../../lab/tasks/T-648-evidence/sequence-result.json>).

| Actual recorded scope | n | median ms | notes |
|---|---:|---:|---|
| One-shot DXGI RGB retrieval, in-memory primary array |9|**3.955**|Fresh public grab; no full desktop frame written. First sample8.41 includes initial backend/readiness; later3.63–4.15.|
| Native OCR from already captured large-status crop |9|**168.151**|Fresh portable Tesseract process for this own label, includes startup/CLI output. Crop/disk preparation outside OCR timer. |
| **capture + own RGB copy + status crop + OCR**, until OCR receipt returned |9|**176.928**|From timer immediately before grab through save/PIL/OCR/postprocessing; `observe_end_ms`, no deliberate pre-capture pause. First197.82, others171.53–184.48. This is not entire model/render pipeline. |
| **deliberate settle wait + observe + decision + actual button command**, only rounds with an ACT click attempt |4|**341.926**|Full per-round elapsed from before wait through own command completion; the requested waits before capture are e.g150–170ms, actual `observe_ms` is the OCR-inclusive column above. Actual native invocation itself is not separately recorded, so elapsed is **not just click latency**. |
| UNKNOWN fresh-read rounds (no action) |3|**176.928**|178.79 /176.93 /171.53 for Idle, Step1, Step3. Each stopped without an extra own command invocation; independent state provider had no hidden click. |

**All-duration sequencing:**10 separate own button attempts across runs are not pooled as a robust benchmark. Only this final recorded run supports the defined outcome table. Last current final output states9 observations and2 goal checks; run only one final measured scenario. Deliberate waits are not omitted: they are outside raw capture/OCR but included when present in the total-to-action-end numbers. A real production p50/p95 needs more varied/tuned nonblocking capture+decoder work, correct background behavior, failure conditions and fresh authorized real-target trials; current median hundreds of ms dominated by OCR and test scheduling, not evidence of ideal agent latency.

## Next integration constraints

Use **re-observe before deciding, action receipts, and fresh postcondition verification** as a pattern. Guarded routes must account for transient/disabled controls, stale overlays/screens, changing window geometry, wrong layout, popups/consent, side effects after timeouts, and ambiguous duplicates. A state still unchanged should not be blindly retried; when an app offers a reliable request/idempotency/status API, prefer reading it instead of assuming clicks. No real external action in this work can simply be undone; screenshots alone are not authority to click. For broader native controls use a **large legible status/accessibility tree or controlled fixture labels** first, then explicitly add OCR button reliability measurements and click outcome attribution. Policy code is research-only, not integrated into DSH runtime.
