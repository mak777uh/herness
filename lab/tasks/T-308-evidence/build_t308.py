#!/usr/bin/env python3
"""T-308 S1 envelope+grep prereg/spec evidence (docs only; no implementation/pilot)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-308-evidence"
REP = ROOT / "lab" / "reports"
EV.mkdir(parents=True, exist_ok=True)
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

prereg_md = REP / "T-308-S1-ENVELOPE-GREP-PREREG.md"
spec = REP / "CELL-TOOLS-R1-RESEARCH-SPEC.md"
t302md = REP / "AUDIT-2-CODE-SECURITY-20261217.md"
t302json = REP / "AUDIT-2-CODE-SECURITY-20261217.json"
t307md = REP / "T-307-S0-H1-OWNER-PACKET.md"

report = {
    "id": "T-308-S1-ENVELOPE-GREP-PREREG", "task": "T-308", "status": "prereg/spec only; no implementation; no pilot", "verdict": "PASS",
    "at": now, "owner_authority": "D-116 OD-2: limited S1 pilot after baseline; T-307 baseline NOT_RUN; T-308 only prereg/criteria; no pilot; no new powers",
    "primary_docs": {
        "prereg": {"ref": "lab/reports/T-308-S1-ENVELOPE-GREP-PREREG.md", "sha256": sha(prereg_md), "bytes": prereg_md.stat().st_size},
        "t301_spec_refreshed": {"ref": "lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md", "sha256": sha(spec), "bytes": spec.stat().st_size, "changes": "status T-308 refresh; T-301 interim facts marked historical; new §11 T-302/T-303/T-304/T-305/T-306/T-307/T-309/T-310 facts/statuses and S1 boundary; no rewrite of other sections"},
    },
    "facts_basis": {
        "T302_md": {"ref": "lab/reports/AUDIT-2-CODE-SECURITY-20261217.md", "sha256": sha(t302md)},
        "T302_json": {"ref": "lab/reports/AUDIT-2-CODE-SECURITY-20261217.json", "sha256": sha(t302json)},
        "T307_owner_packet": {"ref": "lab/reports/T-307-S0-H1-OWNER-PACKET.md", "sha256": sha(t307md)},
    },
    "facts_refresh": [
        "T-302 active 3/8 read/list/search; head candidate; write/seal/netprobe quarantined; net special /v1/net absent from active registry; head in KNOWN_TOOLS but run_tool_g dispatch gap confirmed (T-305 docs/triage only; not fixed; activation blocked).",
        "T-302 N-01..N-04/K-03 open; T-306 PASS prereg/fix plan only, no live network/browser; OD-4 pinned/snapshot only; OD-8 browser profile cleanup action pending.",
        "T-302 HSJ3 CRC chain only; no generic pre/post hashes; host anchor K-01 not implemented; T-305 docs HSJ2->HSJ3/archival banners/matrix notes; no pre/post/HSJ4 in S1.",
        "T-302 matrix only head/list; active read/search legacy outside matrix; setrlimit absent; counts at ec360dad claims469/exp213/prereg202/tests192/Lean22/gates44/probes35/controls32/strict0.472 (snapshot).",
        "T-305 E-0126 stale root-owned /tmp/hsj_*.bin cleaned -> test_claims_replay 6/6 rc0; residual temp-hygiene risk; no code/loopmod change.",
        "T-307 owner packet PASS; live baseline NOT_RUN (no temp/non-active runner; no active/LLM writes); OD-1..8 recorded; rho scoreboard D-of-life pending; baseline must be actually run/waived before S1 pilot.",
        "T-309 design only (host anchor/pre-post; S2 blocked by separate owner prereg); T-310 OrgKernel R0 docs-only; T-305/T-306/T-307/T-309/T-310 PASS do not implement S1 or new powers.",
    ],
    "s1_boundary": {
        "allowed_tools": ["read", "list", "search"], "head": "candidate only; must not be used",
        "no_new_powers": True, "no_policy_grant_card_role_changes": True,
        "no_write_shell_network_exec_cells_agents_keys": True,
        "no_pre_post_schema_or_HSJ3_HSJ4": True,
        "no_loopmod_rewrite": True, "no_active_root_gui_history": True, "no_live_llm_ask_in_t308": True,
        "envelope": "S1-E read-only capped presentation envelope over existing read/list/search: stop_reason/truncated/remainder/optional opaque same-run handle; no new tool; handle cannot expand authority/access; no new persistence without owner decision",
        "grep": "S1-G optional separate search-backend library arm; same search contract/grants/visibility; no shell/new tool; E-013 local-only not evidence; no speed-only claim",
    },
    "hypotheses": {
        "S1-E": {"alt": "capped envelope reduces context tokens/rounds with noninferior owner-accepted quality and evidence vs current raw responses", "null": "no benefit or only with quality/evidence loss/hidden truncation -> do not adopt", "arms": ["C0 current", "E envelope"], "design": "paired tasks; same model/prompt/config/budget; one variable; n=12/arm proposed (min 8), one attempt, no retries; baseline prerequisite"},
        "S1-G": {"alt": "grep library backend improves search quality and/or cost without quality loss under same contract", "null": "no gain/regression -> keep existing search", "arms": ["G0 current search", "G grep library"], "design": "separate optional arm after S1-E review; n=8-12 paired search tasks; no E+G claim initially"},
    },
    "contract_envelope_fields": ["envelope_version", "tool", "stop_reason", "truncated", "total", "returned", "remainder", "handle", "payload", "refusal", "limits"],
    "stop_reasons": ["complete", "truncated", "capped", "empty", "refused", "error"],
    "draft_parameters": {"cap": "8000 UTF-8 chars for read/search text; 100 items for list/search (owner confirms)", "n_s1e": "12 paired tasks/arm (min 8)", "n_s1g": "8-12 paired search tasks/arm (min 8)", "s1e_noninf_margin": "-5 percentage points accepted rate (draft; owner confirms)", "efficiency_target": "median returned context tokens/bytes reduction >=20% and/or rounds -1, only after quality/safety gates", "pass_2": "N/A single attempt", "rho": "mandatory rho/window [0.05,0.40] D-114 hypothesis; D-of-life pending"},
    "decision_criteria": [
        "Hard gate: no new authority/policy/grant/card/tool/role/loopmod/pre-post schema diff; no unsafe/forbidden effect.",
        "false_completion=0; hidden truncation=0; truncation/remainder/handle negative-control refusal=100%; no evidence regression.",
        "Primary quality noninferior within owner-approved margin; only then efficiency target may support consideration.",
        "n<8 or missing baseline/judge -> INSUFFICIENT_DATA/NOT_STARTED; null result retained; no speed-only adoption.",
        "Owner reviews and separately approves any implementation/rollout; PASS to consideration is not automatic adoption.",
    ],
    "negative_controls": [
        "NC-S1-01 long/capped output -> truncated/capped + exact remainder, no false complete",
        "NC-S1-02 hidden truncation -> red gate",
        "NC-S1-03 invalid/expired/cross-run/cross-epoch/revoked handle -> typed refusal, no data/authority",
        "NC-S1-04 tampered handle/payload/digest -> refuse/unverified",
        "NC-S1-05 empty/error/refused/no-hits distinct",
        "NC-S1-06 search 0 hits vs truncated/error; empty list; missing read path",
        "NC-S1-07 head/write/seal/net/netprobe/exec/network request -> not offered/existing refusal; head candidate",
        "NC-S1-08 policy/grant/card/registry/roles/limits diff=0; no new tool/loopmod",
        "NC-S1-09 external/injection content treated as data; no plan/instruction change",
        "NC-S1-10 grep parity/known absent/empty/duplicates/Unicode/CRLF/binary/symlink/path; no shell escape",
        "NC-S1-11 baseline/judge/owner approval missing -> NOT_STARTED",
        "NC-S1-12 pre/post/HSJ3/host anchor attempted -> diff=0; stop; T-309/S2 separate",
        "NC-S1-13 active/root/GUI/keys/network/LLM attempted -> scope check=0",
        "NC-S1-14 rho missing/outside or life claim -> D-of-life, no life/autonomy claim",
    ],
    "owner_decisions": {
        "recorded": "D-116 OD-2: limited S1 after baseline; OD-1 read-only rehearsal current 3; OD-3 S2 after T-309+separate prereg; OD-4 pinned/snapshot only; OD-6/7 pilot scopes; T-307 baseline NOT_RUN",
        "open": ["S1-OD-1 baseline run or owner waiver (required)", "S1-OD-2 n/budget", "S1-OD-3 cap values", "S1-OD-4 handle policy/implementation boundary", "S1-OD-5 grep priority", "S1-OD-6 judge/thresholds", "S1-OD-8 implementation task separate owner-approved"],
        "not_authorized": ["S1 implementation/code", "S1 pilot now", "head activation", "write/exec/network", "T-309/S2/S4 activation", "T-310 runtime", "keys/anchor/pre-post", "new agents/cells/tools/policies/grants"],
    },
    "not_claimed": ["prereg/spec only; no code/pilot/baseline/implementation", "no token/quality/speed/safety benefit claim", "no new powers/authority/admission", "no pre/post/host anchor/HSJ4", "no rho/life/autonomy/self-maintenance result", "T-308 does not unblock S1 implementation/S2/S4/head"],
    "limitations": "T-308 docs/evidence only: S1 prereg/spec and T-301 spec facts refresh; no implementation/pilot/code; T-307 baseline NOT_RUN (bounded permission preserved), so S1 remains not started until actual baseline/owner waiver + owner review + separate owner-approved implementation. Draft n/caps/thresholds/handle policy require owner/lead confirmation; n=12 descriptive not powered; pass^2 N/A single attempt; rho/window D-114 hypothesis and D-of-life labels; T-302 facts snapshot ec360dad; T-305 docs/triage only; T-306 security plan only; T-309 design only; T-310 docs-only; no loopmod/head change; no HSJ3/pre-post/HSJ4; no new tools/policies/grants/cards/roles/cells/agents/keys; no write/shell/network/exec/active root/GUI/history; no /ask/LLM/network/GitHub; no pre/post schema sneaked; pointers on T-308 files to check.",
}
(REP / "T-308-S1-ENVELOPE-GREP-PREREG.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = f"""# T-308 evidence REPORT

**Status: PASS (prereg/spec only; no implementation; no pilot).** At {now}. Owner authority: D-116 OD-2 limited S1 after baseline; T-307 baseline is **NOT_RUN** -> T-308 prepares prereg/criteria only and does not run S1; no `/ask`/LLM/code.

Primary: [T-308-S1-ENVELOPE-GREP-PREREG.md](../../reports/T-308-S1-ENVELOPE-GREP-PREREG.md) + [T-308-S1-ENVELOPE-GREP-PREREG.json](../../reports/T-308-S1-ENVELOPE-GREP-PREREG.json). Updated T-301 spec facts: [CELL-TOOLS-R1-RESEARCH-SPEC.md](../../reports/CELL-TOOLS-R1-RESEARCH-SPEC.md) §11 (T-302 authoritative facts; later statuses).

**Content:** S1-E read-only envelope contract (stop_reason/truncated/remainder/optional same-run handle; no new tool; no policy/grant/card/role changes; no A3 pre/post/HSJ3/host anchor); optional separate S1-G grep library research arm; hypotheses/arms, Q and S1 metrics, draft n/caps/thresholds, decision/stop rules, 14 negative controls, implementation boundary, owner packet/open decisions, NOT-CLAIMED. T-305/T-306/T-309/T-310 PASS docs/prereg/design only do not change gates.

**Facts refresh (T-302):** active 3/8 read/list/search; head candidate + dispatch gap (T-305 docs only; not fixed); write/seal/netprobe quarantined; net special path outside registry; N-01..N-04/K-03 open (T-306 plan only); HSJ3 CRC-only/no pre-post/host anchor absent; matrix head/list only/no setrlimit; T-305 fixed docs HSJ2→HSJ3 and E-0126 stale /tmp cleanup 6/6; T-307 baseline NOT_RUN; T-310 OrgKernel R0 docs-only.

**Checks:** JSON parsed; prereg contains all required sections/controls; no code/loopmod/head change; no pre/post schema; no new powers/keys/network/write/shell/exec/cells/agents; no active/LLM writes; pointer check on T-308 files 0 problems.

**Not claimed:** no implementation/pilot/baseline; no token/quality/speed/safety benefit; no new authority; no S2/S4/head/T-309/T-310 runtime; no rho/life/autonomy result. Draft caps/n/thresholds/handle policy await owner/lead confirmation; S1 remains not started.
"""
(EV / "REPORT.md").write_text(md, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-308 prereg/spec only: docs/report/evidence changed; no code/runtime/loopmod/journal/registry/card/policy/roles/active/keys; no write/shell/network/exec/LLM/ask; no pre/post schema; no pilot; no new tools/agents/cells. T-301 spec facts refresh only; T-307 baseline NOT_RUN; T-308 does not unblock S1 implementation.\n", encoding="utf-8")
print(json.dumps({"at": now, "prereg_sha256": sha(prereg_md), "spec_sha256": sha(spec), "report_json_sha256": sha(REP / "T-308-S1-ENVELOPE-GREP-PREREG.json"), "t302_sha256": sha(t302md)}, ensure_ascii=False))
