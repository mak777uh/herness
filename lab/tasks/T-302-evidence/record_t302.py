from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab')
for name in ('AUDIT-2-CODE-SECURITY-20261217.md','AUDIT-2-CODE-SECURITY-20261217.json'):
    shutil.copy2(R/'lab/reports'/name, L/'reports'/name)

# ISSUES: append dated audit section (preserve everything)
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-302 Audit 2 code/security' not in s:
    s=s.rstrip()+"""

## T-302 Audit 2 code/security findings (17.12.2026 ~22:10)

- **CONFIRMED current:** active registry 3/8 = read/list/search; head candidate; write/seal/netprobe quarantined; net absent from active registry; 4 cards head/list/read/search; list template dir_list_stream v1; host ShellTool not room; policy 23 rules/parity; E-0175; E-013 local-only (146.2 vs 38.8 µs); HSJ3 CRC chain current but docs/ARCHITECTURE.md still says HSJ2; enforcement head ER2/EC5/D4, list ER1/EC6/D5, matrix head/list, no setrlimit/RLIMIT.
- **CONFIRMED gaps (open, not fixed):** N-01 bin/net.py check_url→_OPENER.open no peer-IP verify (K-03/SSRF-HARDEN-R1 open); N-02 fixed runs/net/session.json shared; N-03 browser_search copies Chrome Cookies/Login Data/Web Data + CDP 9222 (host-only privileged); N-04 webfetch lacks net_policy/IP/DNS/redirect checks (host CLI only); core-rs/src/loopmod.rs run_tool_g has no "head" match arm despite KNOWN_TOOLS includes head (activation gap); HSJ3 has no generic pre/post state hashes (D-106 A3 proposal only); docs/STATUS 29.10.2026, WHERE 26.11/06.12, PLAN-AUTONOMY 04.12 stale; repo lab/GOAL/ROADMAP absent.
- **Counts live HEAD ec360dad (time-sensitive):** claims 469 (candidate 463 stale); experiments 213 (173 stale); prereg JSON 202 (~160 stale); tests .py 192 (~151 definition unverified); Lean 22/225616 bytes (candidate 29/352KB refuted); gates 44/probes 35/controls 32 (audit-report; gate-probes header 37 set), strict 0.472 (0.48 stale); bin 337/core-rs 36 .rs/675134 bytes/loopmod 304894 (305/15/639KB/299KB claims refuted current); repo .sha256 355, prereg sidecars 202, no passport* files; 4:1 unverified; C-0358 residual unverified clean-tree; #32 OWNER-KEY not found/unverified; TASKS.md root/lab absent (coordination/external/TASKS.md exists); board 199/142 done/54 blocked/126 PASS/16 PARTIAL/54 questions (candidate 193/139/123/53 at 17:08 UTC); active T-302,T-303.
- **E-0126:** CLAIMS C-0391 claim exists; local tests/test_claims_replay.py 4/6 rc1 (full lib/integration rc101 failed9) — not green locally, investigate; E-0003 revival unverified; D-109 conceptual preserved unverified; D-110/D-111 other claims in AUDIT-2 report/JSON.
- **Disposition:** fix/test N-01/N-02/N-03/N-04/head dispatcher/HSJ3 pre/post/matrix/stale docs; research T-303/T-304; defer net.send/browser/setrlimit/head activation/S1–S5; reject only as current facts (0/8 now, webfetch safe, K9 proven, HSJ3 pre/post exists, current seal/passport counts, 4:1, C-0358 closed, #32 confirmed). No code/active/GUI/LLM/network changes; report `reports/AUDIT-2-CODE-SECURITY-20261217.md` + JSON.
"""
    p.write_text(s,encoding='utf-8')

# AUDIT-LOG
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'AUDIT-2-CODE-SECURITY-20261217.md' not in s:
    s=s.rstrip()+"\n| 17.12.2026 ~22:10 | AUDIT 2 code/security facts (T-302) | tools/registry/cards/dispatch, webfetch/net N-01..N-04, browser cookies, cell_forge/sandbox/loopmod, HSJ3/HSJ2, K9, NC-017/018, E-013/E-0126/E-0175, matrix/E-0095, D-108/109/110/111 counts/stale surfaces | **PASS as evidence (open gaps remain):** active 3/8; head dispatcher gap; N-01 DNS pin, N-02 session, N-03 cookies, N-04 webfetch; HSJ3 no pre/post; HSJ2 docs drift; counts: claims469/exp213/prereg202/Lean22/gates44 probes35 controls32 strict.472; candidate 463/173/160/29/etc stale/refuted current; C-0358/#32/E-0003 unverified; D-109 conceptual preserved; no implementation/active/network/LLM | `AUDIT-2-CODE-SECURITY-20261217.md` + JSON; T-302 evidence |\n"
    p.write_text(s,encoding='utf-8')

# STATE / STATUS brief T-302 entry
for fn, marker in [('STATE.md','## T-301 — PLAN-AUDIT'),('STATUS.md','## T-301 audit-first')]:
    p=L/fn; s=p.read_text(encoding='utf-8')
    add="\n- **T-302 Audit 2 code/security (17.12 ~22:10):** read-only facts verified; active 3/8 read/list/search, head candidate, write/seal/netprobe quarantined; **head dispatcher gap**; N-01 DNS rebinding / N-02 shared net session / N-03 Chrome cookies / N-04 webfetch-net split open; HSJ3 CRC current but HSJ2 docs drift and no pre/post hashes; matrix head 2/4/5, list 1/5/6, no setrlimit; counts live: claims469/exp213/prereg202/tests192/Lean22/gates44/probes35/controls32/strict.472; candidate 463/173/~160/29/305bin/15rs etc stale/refuted current; C-0358/#32/E-0003/E-0126 local 4/6 unverified; stale docs STATUS29.10/WHERE26.11/PLAN04.12; report `AUDIT-2-CODE-SECURITY-20261217.md`+JSON; T-304 integration.\n"
    if 'T-302 Audit 2 code/security' not in s:
        if marker in s:
            idx=s.index(marker); end=s.find('\n',idx)
            s=s[:end+1]+add+s[end+1:]
        else: s=s.rstrip()+add
        p.write_text(s,encoding='utf-8')

# PROBLEMS add one row if absent
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-32 |' not in s:
    s=s.rstrip()+"\n| HP-32 | T-302 Audit 2 confirmed open gaps: head dispatcher missing; N-01 DNS/SSRF pin; N-02 shared net session; N-03 browser cookies; N-04 webfetch/net split; HSJ3 pre/post absent; HSJ2 stale docs; matrix only head/list/no setrlimit; counts/stale surfaces | read-only Audit 2 evidence | **open — recorded, not fixed**; fix/test before any activation/network; report AUDIT-2-CODE-SECURITY-20261217.md |\n"
    p.write_text(s,encoding='utf-8')

# queue task-105 now in_progress (Audit 2 active; T-304 later)
p=L/'queue.json'; q=json.loads(p.read_text(encoding='utf-8'))
for it in q.get('items',[]):
    if it.get('id')=='task-105' and it.get('status')=='pending': it['status']='in_progress'
q['updated']='2026-12-17T22:12:00+03:00'
p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-302 records updated')
