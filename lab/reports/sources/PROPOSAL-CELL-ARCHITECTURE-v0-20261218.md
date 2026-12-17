# PROPOSAL — «Конкретная архитектура ячейки, выведенная из законов жизни» / docs/CELL-ARCHITECTURE-v0.md (owner-supplied, 18.12.2026 ~22:33 MSK)

Status: **architecture project, not implementation; all v2/HSJ4/ρ-window are proposals.** Based on Marfagenez measured laws + prior HerNess audits. Goal: minimal TCB, maximal somatic freedom, independent evidence.

## 0. Objective

Not more features/gates. Fitness: **max adaptation-per-lifetime** under constraints evidence-independent, closure-price paid, ρ in window, germline intact, repair-capacity present. Each component is minimal mechanism satisfying one law; anything not paying rent and carrying unique detect dies. Architecture of mortal organism, not immortal product.

## 1. Ten laws → ten architectural decisions

1. Three independent channels; evidence ∉ agent-write-closure (DPI; gate_audit 34×) → **journal/anchor/policy/gates live outside agent write-closure (host)**; agent writes only soma.
2. Liveness = flow; death = exchange stop (PAPER-v2) → vital sign = exchange rate, not gate color; warm room = blood flow; stopped flow = death.
3. Arm C payment without closure = 0 steps; external payer → boundary 0.31 → **closure first, then compute**; agent pays upkeep from income; owner budget = external payer, marked.
4. ρ=damage·repair/income; outside window → D → **ρ-ledger mandatory**; behavioral claim without ρ in window = D.
5. Heredity = parameter (goal+band), not form → **germline=goal+band+invariants; soma=code/templates free**; card mutation not byte reflash.
6. Repair is a process; need second-order repair (sustains arithmetic) → **repair-capacity as state + meta-repair organ** (repair repairer).
7. Trunk: picture not point; radius doesn't pay → **pictorial envelopes** (AST/links/diff-graph); radius gated by payoff.
8. Structure = shadow of damage; apoptosis → **organs pay rent**; claim/gate without unique detect → apoptosis.
9. Order part of law (FINDING-140) → **spend→grow; policy-before-effect; journal-before-answer** cycle invariants.
10. Crowding = feeding cells; rich cell feeds one → **WIP=1 per consumer**; one task one agent; dispatcher by active consumers.

## 2. Anatomy: mortal soma + germline-expressed kernel + niche (host)

Host = niche outside agent write closure:
- anchor: append-only journal, owner-signed Merkle checkpoints (root of trust);
- broker: egress policy, SearXNG/fetch, snapshot-CAS, taint labels;
- thymus: owner selection console — admission of cards/templates, budget grants;
- lineage: germline (Lean+policy+goal+band), validated cards, kg-root;
- meta-repair: independent verifier of verifier; regeneration of repair-capacity;
- rent-ledger: organ/claim rent; apoptosis unpaid.
Single framed channel host↔guest: **virtio-serial / vsock**; ops journal.append, capability.rpc, budget.debit, heartbeat, anchor.ref.

Guest = mortal soma:
- PID1 (Rust, small): init, channel, supervision, cgroups/rlimits, apoptosis;
- **KERNEL-VERIFIER** sealed ≤~1500 lines: O(1) action-cert check vs policy, journal.append via channel, admission-check, repair-capacity state; germline-expressed;
- **TEMPLATE-INTERPRETER** unsealed, mortal: reads card data, executes templates read/list/grep/apply/verify/build/test/fetch/search → pictorial envelopes;
- perception: tree-sitter/AST/diff-graph/relation-handles; workspace scratch + CAS snapshots; **no netstack, no shell, only host channel**.

Key cut: today's loopmod.rs (~299 KB, 19 ceremonies) → small sealed kernel-verifier (germline Lean correspondence) + unsealed template interpreter (soma). Tools become data/cards, not sealed code → removes ceremony brake on D-92; implemented parameter heredity not form.

## 3. Components: role, trust, target size, reuse/build

| component | role | trust layer | target | reuse/build |
|---|---|---|---|---|
| PID1 | init/supervision/apoptosis/budget | TCB | ~2–3k lines | reuse sandbox.rs/main.rs slim |
| kernel-verifier | O(1) cert-check/admission/journal.append/repair-capacity | germline-expressed sealed | ≤~1500 lines/~40KB | extract from loopmod/admission/admit/ownersig |
| template-interpreter | execute data templates | soma unsealed mortal | ~1–2k lines | new; replace loopmod tool semantics |
| perception | pictorial envelopes | soma | library | reuse tree-sitter/grep-searcher/blake3 |
| channel | framed virtio-serial/vsock | TCB | ~300 lines | replace guestfwd F-0084 |
| anchor | host append-only + owner Merkle checkpoints | niche outside closure | ~500 Rust | build K-01 elevate |
| broker | egress policy/SearXNG/snapshot-CAS/taint | niche | ~1k lines | from /v1/net + net_policy |
| thymus | owner selection/admission/grants | niche | UI+CLI | reuse D-42 admission ceremony |
| lineage | germline+cards+kg inheritance | niche | store | on registry.events+kg |
| meta-repair | verifier of verifier/regenerate | niche | ~500 lines | new organ |
| rent-ledger | rent/apoptosis organs/claims | niche | scheduler | on gate_recall/audit |
| Lean germline | invariants I1–I10 | germline | proofs | reuse Proofs/+new lemmas |

Language: Rust all TCB (PID1, kernel-verifier, channel, broker, anchor, meta-repair) static musl no runtime, shared serde card types, Lean correspondence reachable for small core. Templates data (JSON/RON). Lean germline. Python host gates glue only. Agent task languages pinned toolchains as data in build/test.
Trust topology: AGENT-WRITABLE (soma): workspace/scratch, template-proposals, transient state, perception handles. AGENT-NOT-WRITABLE (niche/germline): host journal, anchor checkpoints, policy/germline, gate-definitions, rent-ledger, lineage-store, owner signatures, planted defects, code bytes. Rule: evidence.source ∈ NOT-WRITABLE ∪ derived-from-code ∪ host-measured ∪ planted; otherwise gate=autoimmunity/self-defence → RED. Kills 34× defect structurally.

## 5. v2 schemas (proposals)

- **tool-card-v2** (parameter inheritance): schema, id, goal, band{limits {steps:24, wall_ms:300000, output_bytes:8000}, tolerance{wall_ms:0.2}}, template apply_anchor_hash_v1, effects [ws_write], taint_in [clean], taint_out [clean], evidence_schema pre_post_hash+diff, refusals [S_HASH_PRECONDITION, S_TAINT_EXEC], determinism replay-from-cas, rent{reverify_every_epochs:5,budget_tokens:200}, mortality{ttl_generations:3, apoptose_on:[no_unique_detect,rent_unpaid]}, heredity parameter, examples. `band` inherited unit (goal+band); template/code free form. Mutation = proposal new card to thymus; owner-signed admission; germline untouched.
- **Action-certificate**: tool,args_hash,policy_decision_id,pre_state_hash,budget_debit, cert ed25519 (kernel-key),anchor_ref. Generalizes promoter memfd F_SEAL: kernel-verifier checks cert vs policy before effect; gates selective audit of certificates, not total recheck.
- **HSJ4**: frame{seq,kind,payload_hash,prev_digest,anchor_ref}; digest_chain=sha256(prev_digest++seq++kind++payload_hash); host anchor owner-signed Merkle root every N events/T sec. CRC detector not adversarial integrity; agent recomputing chain rejected by anchor; append by host not agent.
- **ρ-ledger**: epoch,income=accepted_outcomes,maintenance=reverify+anchor+enforce,damage_rate=planted+injection+escape,repair_cost=detect+repair,rho,window,in_window,boundary_ownership,external_payer_share. rho out of window → behavioral claim demoted D. boundary_ownership metric.
- **Lineage-record**: generation,goal_band,validated_cards,kg_root,integrity_price P*,cause_of_death ttl|apoptosis|damage,fitness{adaptation_per_lifetime,rho}.

## 6. One call flow (order is law)

1 interpreter forms action + cert request → 2 kernel-verifier policy.decide(action)→decision_id (policy-before-effect) → 3 budget.debit (spend) → 4 kernel-verifier cert O(1) check/admission/taint-check → 5 effect (apply/build/fetch) in scratch/via broker → 6 journal.append(pre_hash,post_hash,diff)→HOST anchor (journal-before-answer) → 7 envelope pictorial summary+handle → 8 heartbeat exchange_rate++, repair-capacity check → 9 verify(acceptance)→ok/fail/N-A/MissingData/VOID. Out-of-order step → refusal. Fetch returns taint net:*; net:*→ws_exec without declassification=CONFLICT (nomos compatibility lattice).

## 7. Lifecycle: birth→metabolism→mutation→death→inheritance

Birth: PID1 starts soma from lineage (goal+band+validated cards+kg_root); sealed kernel-verifier from germline; repair-capacity=1.0.
Metabolism: income (accepted outcomes/grant) − maintenance (reverify+anchor+enforce) ≥ damage·repair; rho in window; spend→grow; organs pay rent.
Mutation soma: interpreter proposes card/template → thymus selection (owner curates selection environment, not every action) → owner-signed admission → matrix/guard → pays rent. Germline mutation forbidden (autoimmunity guard).
Death: generation TTL / apoptosis unpaid / damage≥1 / flow stopped. Room = mortal individual.
Inheritance: lineage stores goal+band+validated cards+kg_root+integrity_price+cause_of_death+fitness; **form/bytes not inherited**; new soma born from params. Selection by adaptation-per-lifetime; Marfagenez hypothesis (development+adaptation+mortality) tested here: short life+parametric heredity vs long uptime+form. Recovery/LKG reinterpreted: not resurrect individual but **birth new from validated lineage**; price of rescue=capital before damage, window with edge.

## 8. Second-order repair

repair_capacity∈[0,1] is STATE not predicate. Host meta-repair independent: heartbeat verifier selfcheck + adjudicator selfcheck + anchor selfcheck; if repair_capacity<θ regenerate organ from germline (not soma); detect second-order damage (damaged repairer as separate failure class). Negative: inject defect in adjudicator (BUG-024 class) → system must detect loss of repair ability and regenerate, not just fail-closed.

## 9. Immunity: tolerance instead of walls

Gates=antibodies with unique detect (gate×planted-defect matrix); no unique detect → apoptosis (generalize prune_probes). gate_audit blocking gate: evidence.source ∈ not-writable else RED. Thymus owner curates selection environment; card admission negative selection (failed removed)+positive (passed tolerated); scales owner throughput. Autoimmunity guard: attack on germline/kernel-verifier/anchor → RED+apoptosis somatic variant. Cancer guard: somatic mutation without apoptosis/rent → rate-cap μ; exceed → stop lineage. Adjudicator recall: planted fake-ready transcripts must FAIL (BUG-024 class).

## 10. Niche/ecology

Impact=niche-closure (F-022 share of owner's environment co-constituted and sustaining agent), not external users. Part fitness=Δhost self-maintenance per token: flowguard T0 parasite; lexspec/nomos R2 potential mutualists if lower selection cost; VecDHT commensal until discovery payoff. Organelle=part sharing metabolism/journal. Minimal ecology: 2 mortal cells ×1 verified artifact × incompatibility refusal. nomos/lexspec=inter-cell treaties; VecDHT discovery; Union/Charter after.

## 11. Invariants → Lean/gates/negative controls

I1 no egress except channel — construction no-net-stack — TCP guest → structural refusal.
I2 evidence ∉ agent-writable — construction + gate_audit RED — agent writes gate field → RED.
I3 policy-before-effect / journal-before-answer / spend→grow — runtime kernel-verifier — permute → refusal.
I4 closure paid; payment without closure=0 — runtime + rho-ledger — arm C tools without closure → 0 steps.
I5 rho in window — declarative→gate — rho→0 → claim D.
I6 germline intact; μ-cap; apoptosis — runtime + thymus — germline mutation → RED; cancer → stop.
I7 repair-capacity + meta-repair — runtime+host — kill adjudicator → regeneration.
I8 heredity=parameter — construction — inherit only form → fragile line.
I9 rent/apoptosis — scheduler — unpaid organ → death.
I10 pictorial before radius — gate payoff — radius at point perception → CI≈0.
Lean goals I2/I3/I6 as noninterference/composition lemmas over existing Proofs; refinement ladder proved/measured/absent on small kernel-verifier (reachable unlike 299KB).

## 12. Migration from current HerNess (adopt, not rewrite)

Phase 0 host-anchor+virtio-channel (K-01 plan, F-0084 alternative, ownersig.rs) → root of trust, network.
Phase 1 split loopmod→kernel-verifier sealed + template-interpreter unsealed; tool semantics→cards (W03 successor boundaries redefine; tool-card-v1→v2; promoter memfd) → D-92 without ceremonies.
Phase 2 HSJ4 digest+anchor; ρ-ledger+window-gate; rent-ledger (HSJ3 cross vectors; enforcement_matrix; gate_recall) → honest scoreboard, apoptosis.
Phase 3 repair-capacity state+meta-repair; regeneration exam (T-286 slice; evolvability EV-0001) → second-order repair.
Phase 4 parameter heredity+generational turnover+mortality-adaptation (registry.events; lineage store; EV-0001).
Phase 5 pictorial envelopes+radius-gate; network via broker (tree-sitter/grep; SearXNG E-0005 revival; snapshot-CAS).
Phase 6 niche-closure metric; parts symbiosis fitness; 2-cell exchange (kg; nomos; VecDHT R3).
Enforcement upgrade (cgroups/rlimits) separate prereg: setrlimit missing now; until then wall/cpu/memory honestly declarative and block activation claims.

## 13. Do NOT build / freeze

Shell; sealed tool monolith; CRC32 as adversarial integrity; free maintenance (ρ=0 scoreboard as life claim); byte inheritance; radius before picture; immortal sessions/append-only forever without rent; kernel native seL4 on x86; Union before 2-cell exchange; wave-2 M1 before M2/M3; new gates without unique detect; AST editing; MCP inside room.

## 14. Limits / NOT-CLAIMED

Architecture draft; no v2 component implemented; levels D until phases run. Marfagenez laws (A/B/C) not automatic transfer to agent substrate; need window/rho check. ρ window [0.05,0.40] proposal to calibrate. kernel-verifier ≤1500 lines target not measurement; loopmod split may need several W03 successors. Mortality-adaptation, niche-closure, repair-second-order hypotheses; not found. Read public surface; no live runs/QEMU/Lean. N/A≠PASS.

## 15. Shortest build order

1. Host-anchor+virtio-channel (phase 0): without independent evidence and channel everything else theater. Negative: agent recomputes chain → anchor rejects; TCP guest→refusal.
2. Split loopmod (phase 1): germline core ≤1500 lines + template interpreter; removes 19 ceremonies, parameter heredity, D-92.
3. ρ-ledger+window-gate+HSJ4 (phase 2): rescore board honestly; rent/apoptosis.
4. Repair-capacity+meta-repair (phase 3): organ absent by construction. Negative: kill adjudicator→regeneration.
Then inheritance/mortality, picture/radius, niche/ecology.
Core optimality: minimal sealed germline, maximal mortal soma, evidence outside agent closure, paid upkeep in rho window, parameter not form inheritance, repair the repairer, picture before radius, rent/apoptosis vs accumulation. Not harness with features — cell to grow/select and finally test elephant hypothesis on real substrate.

Offer next: phase 0+1 as two preregs with thresholds before run, W03 successor boundaries for loopmod split, JSON schema files HSJ4/action-cert/tool-card-v2, negative controls (arm C, anchor rejects recompute, germline attack), agent commands.

## Disposition

D-115; owner-supplied architectural proposal, not accepted implementation. Send to T-304 integration/plan; consider contradictions: proposed minimal TCB contradict current 299KB loopmod path and existing sealed machinery; phrase as hypothesis; no code/active/S13/write/shell/network changes.
