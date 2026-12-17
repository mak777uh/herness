from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-306-evidence'
for n in ('T-306-NETWORK-BROWSER-SECURITY-PREREG.md','T-306-NETWORK-BROWSER-SECURITY-PREREG.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    block="""
## T-306 network/browser security prereg (17.12.2026 ~23:35)

**PASS as prereg/fix plan ONLY — not implemented; no live network/browser/cookies, no capability enable/active/keys.** T-302 facts: N-01 net.py check_url→_OPENER.open no peer-IP pin/K-03; N-02 fixed runs/net/session.json shared; N-03 browser_search copies Chrome profile/cookies/Login Data/Web Data + CDP 9222 (host only); N-04 webfetch lacks net_policy/IP/DNS/redirect; NC-017/018 not K9/safety proof. Plan: one host-only guard for net+webfetch (http/https, block private/link-local/metadata/IPv4-mapped/proxy env, pin IP + getpeername verify, manual redirect revalidation, same limits/taint, /v1/net blocked); per-Run session paths/context; remove profile-copy block (OD-8), host browser fail closed, separate owner-approved browser cell later; owner cleanup/quarantine existing `C:\111\\chrome-cdp` + rotate cookies (directory exists, T-306 did not read it). NC-S1..NC-S12 offline/mocked controls; OD-4 pinned/snapshot only, live later. No code/active/network/LLM.
"""
    if '## T-306 network/browser security prereg' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-306 network/browser security prereg' not in s:
    s=s.rstrip()+"\n| 17.12.2026 ~23:35 | T-306 network/browser security prereg/fix plan | T-302 N-01..N-04/K-03, NC-017/018, OD-4/OD-8, net.py/webfetch/browser code | **PASS plan only:** common host guard (IP pin/peer verify/redirect/proxy/private blocking), per-Run session, remove Chrome profile copy/cleanup, unify net/webfetch; NC-S1..S12; no implementation/live network/browser/cookies/keys/active | T-306-NETWORK-BROWSER-SECURITY-PREREG.md/.json; T-306 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-306 network/browser security plan' not in s:
    s=s.rstrip()+"\n\n## T-306 network/browser security plan (17.12.2026 ~23:35)\n- Prereg/fix plan only; N-01..N-04/K-03 remain open. Common host guard + IP pin/peer verify + redirect revalidation; per-Run net session; remove Chrome profile/cookie copy (OD-8); unify webfetch/net. Existing `C:\\111\\chrome-cdp` copied-profile dir exists (24.11.2026); T-306 did not read it; owner cleanup/quarantine + cookie/session rotation needed. No live network/browser/cookies; no capability enable. NC-S1..NC-S12 offline plan.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-36 |' not in s:
    s=s.rstrip()+"\n| HP-36 | Existing `C:/111/chrome-cdp` copied Chrome profile dir exists (24.11.2026) from prior browser_search copy; may contain Cookies/Login Data/Web Data; T-306 did not read it | T-306 existence check only; browser_search.py:71-77 copies profile | **open sensitive-artifact/governance risk**; owner cleanup/quarantine + rotate cookies/sessions; remove copy code in separate prereg; no contents read/printed |\n"; p.write_text(s,encoding='utf-8')
p=L/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-13 |' not in s:
    s=s.rstrip()+"\n| Q-13 | 17.12.2026 ~23:35 МСК | Owner cleanup of existing `C:/111/chrome-cdp` copied Chrome profile + rotation of exposed cookies/sessions; approve browser separate cell timing and network egress/allowlist/proxy/CA decisions? | OD-8 says remove copying; T-306 did not read/delete directory; no browser/network enabled | — |\n"; p.write_text(s,encoding='utf-8')
p=L/'queue.json'; q=json.loads(p.read_text(encoding='utf-8'))
for it in q.get('items',[]):
    if it.get('id')=='task-108': it['status']='completed'
q['updated']='2026-12-17T23:36:00+03:00'; p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T306 records updated')
