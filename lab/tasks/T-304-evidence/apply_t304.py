from pathlib import Path
import json, sys
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-304-evidence'
# Add D-114 register to T-304 JSON + evidence register
d114={
 'source':'C:/111/herness-lab/reports/PROPOSAL-LIFE-LENS-20261218.md',
 'status':'research hypothesis/lens; not measured results; no implementation; every number/ρ/external law claims-to-verify',
 'ideas':[
  {'id':'D114-I1','idea':'heredity=parameters (goal+band), not form/sealed bytes','disposition':'accepted-for-research; needs-verification'},
  {'id':'D114-I2','idea':'rho=damage*repair/income; rho≈0 behavioural claims are D-of-life; declare rho/window','disposition':'needs-verification; planned T-307 owner inventory / E1'},
  {'id':'D114-I3','idea':'payment without closure buys zero steps','disposition':'needs-verification external law'},
  {'id':'D114-I4','idea':'external payer boundary 0.31 vs 1.0','disposition':'needs-verification external law'},
  {'id':'D114-I5','idea':'boundary is reproduced process, not static wall','disposition':'accepted-for-research'},
  {'id':'D114-I6','idea':'second-order repair / repair-ability state + meta-repair','disposition':'accepted-for-research; needs-verification; E3 planned'},
  {'id':'D114-I7','idea':'picture perception before radius; structure not line numbers','disposition':'accepted-for-research; E6 planned'},
  {'id':'D114-I8','idea':'memory is choice/reconsolidation, not storage; read-before-act','disposition':'accepted-for-research'},
  {'id':'D114-I9','idea':'crowding is not power; one rich task feeds one cell','disposition':'accepted-for-research'},
  {'id':'D114-I10','idea':'progress as attractor not blueprint; upkeep before growth','disposition':'accepted-for-research'},
  {'id':'D114-I11','idea':'immortality/persistence tension; mortality=adaptation hypothesis','disposition':'accepted-for-research; tension recorded; implementation deferred'},
  {'id':'D114-I12','idea':'rescue=capital not restoring same individual; lineage inherits params','disposition':'accepted-for-research; research only'},
  {'id':'D114-I13','idea':'parts fitness=delta self-maintenance per token','disposition':'accepted-for-research'}
 ],
 'missing_organs':['repair-ability state + meta-repair','claim rent/apoptosis','picture perception','niche-closure','immune tolerance vs walls'],
 'experiments_E1_E7':['E1 rho-window','E2 closure price P*=I/w','E3 second-order repair','E4 regeneration exam','E5 parameter heredity A/B','E6 trunk picture vs point/radius','E7 mortality-adaptation'],
 'disposition':'accepted-for-research as lens; needs-verification all numbers/rho/external Marfagenez laws; E1–E7 research/prereg only, no live run; tension with persistence/recovery recorded, not discarded; link D-108/D-109/D-112/D-113; task-111 planned; no implementation; S13/owner-gated unchanged.'
}
d115={
 'source':'C:/111/herness-lab/reports/PROPOSAL-CELL-ARCHITECTURE-v0-20261218.md',
 'status':'architecture proposal, not implementation/result; all v2/HSJ4/rho-window/1.5k-line claims-to-verify',
 'ideas':['10 laws→decisions (evidence outside agent write closure; vital sign=exchange rate; closure before compute; rho-ledger; parameter heredity not form; repair-capacity+meta-repair; pictorial envelopes; rent/apoptosis; spend→grow/policy-before-effect/journal-before-answer; WIP=1)','host niche anchor/broker/thymus/lineage/meta-repair/rent','mortal soma PID1 + sealed kernel-verifier <=~1500 lines + unsealed template interpreter','HSJ4 digest + owner Merkle anchor','action-cert','tool-card-v2 goal+band/rent/mortality/heredity','rho-ledger + lineage-record','birth→metabolism→mutation→death→inheritance','repair_capacity state + meta-repair','immunity/thymus/autoimmunity/cancer guards','niche ecology/ISF; parts Δself-maintenance per token','invariants I1–I10','migration phases 0–6; freeze list'],
 'disposition':'accepted-for-research as architecture hypotheses; needs-verification all sizes/rho window [0.05,0.40]/external laws; deferred implementation/phases/HSJ4/action-cert/kernel split; queue task-112; no code/active/S13/write/shell/network changes.',
 'contradictions':['proposed <=1500-line sealed kernel-verifier/minimal TCB vs current ~299KB/304894-byte loopmod and 19 sealed ceremonies','HSJ4 vs current HSJ3','parameter heredity vs current sealed-byte loopmod path','mortality/rent vs current persistence/recovery direction'],
 'links':['D-114','D-112','D-113','T-303','T-305/T-306/T-303-tier preregs']
}
for p in [R/'lab/reports/AUDIT-INTEGRATION-T304-20261217.json', EV/'audit-integration-register.json']:
    d=json.loads(p.read_text(encoding='utf-8')); d['d114']=d114; d['d115']=d115; d.setdefault('next_tasks',[]);
    for tid in ('task-111','task-112'):
        if tid not in d['next_tasks']: d['next_tasks'].append(tid)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# add board tasks T-305..T-308
if str(R) not in sys.path: sys.path.insert(0,str(R))
from core.task_protocol import Task, TaskBoard
bp=R/'lab/tasks/board.json'; b=TaskBoard.load(bp); ids={t.id for t in b.tasks}
news=[
 Task(id='T-305', title='Audit 2 P0 fixes: head run_tool_g dispatch + HSJ3/HSJ2 docs + stale surfaces + matrix/guard notes + E-0126 local 4/6 triage', kind='fix', goal='From T-304 integration: remediate open Audit 2 P0 code/doc gaps with no new capability: add/test head dispatch (candidate only, no activation), fix docs/ARCHITECTURE HSJ2->HSJ3 and stale STATUS/WHERE/PLAN-AUTONOMY surfaces, record matrix coverage/guard limitations, investigate local E-0126 claims replay 4/6 rc1. No write/shell/network enable, no active/GUI/LLM, no raw/bank/sealed changes without separate prereg; owner-gated for loopmod/sealed changes.', acceptance='Fix/prereg/evidence recorded; head dispatch tested or blocker documented; stale docs corrected or explicitly deferred; E-0126 failure triaged; no activation/new powers; tests/evidence/CI.', impact=5, cost='M', tie=60),
 Task(id='T-306', title='Audit 2 P0 security prereg: N-01 DNS pin/K-03, N-02 per-run net session, N-03 browser cookie copy removal, N-04 unify webfetch/net', kind='fix', goal='From T-304: produce owner-gated security prereg/fix plan for N-01 peer-IP pin + redirect revalidation, N-02 per-cell/run session isolation, N-03 stop Chrome profile/cookie copy or isolate separate browser cell, N-04 one shared network enforcement contour for webfetch/net; include NC-017/018/K-03, no live network/browser/cookies, no capability enable.', acceptance='Prereg/threat model/negative controls and fix plan/evidence; no live calls or network/write/shell activation; review/CI.', impact=5, cost='M', tie=60),
 Task(id='T-307', title='S0/H1/H9 owner-gated measurement + owner decision inventory (weekly behavioural metric, OC-1..8, meta quota/sunset; no new powers)', kind='review', goal='From T-303/T-304: prepare owner decision inventory OD-1..OD-8 (EVSI), weekly behavioural metric baseline, rho-window/D-114 scoreboard re-sort, meta quota/sunset pilot scope, queue-in-git/generated numeric showcases; no new tools/write/shell/network/new agents/cells/LLM; owner-gated.', acceptance='Owner decision packet + metric baseline plan/prereg; no new powers or implementation; evidence.', impact=5, cost='S', tie=60),
 Task(id='T-308', title='S1 envelope+grep prereg (no new powers; blocked_by T-307): spec update from T-302 facts', kind='review', goal='From T-303/T-304: prepare S1 envelope+grep prereg (capped handles/stop_reason/remainder, current read/search/list only; optional grep-library research; no policy/grant/card/secrets; no A3 pre/post schema sneak-in); refresh T-301 spec facts with T-302/T-303; no code until owner approval.', acceptance='Prereg/spec/negative controls and owner packet; no implementation/new powers; evidence.', impact=4, cost='M', tie=50, blocked_by=('T-307',)),
]
for t in news:
    if t.id not in ids:
        t.validate(); b.tasks.append(t)
b.validate(); b.save(bp)
print('added board tasks', [t.id for t in news if t.id not in ids])
# QUEUE add task-107..111
qp=L/'queue.json'; q=json.loads(qp.read_text(encoding='utf-8'))
for it in [
 {'id':'task-107','title':'T-305 Audit 2 P0 fixes: head dispatch + HSJ3/stale docs + matrix/guard + E-0126 local triage','impact':5,'cost':'M','status':'pending','owner':'herness-dev','why':'T-304 integration; open Audit 2 P0 gaps; no new powers/activation; board T-305','tie':60},
 {'id':'task-108','title':'T-306 Audit 2 P0 security prereg: N-01 DNS pin, N-02 session, N-03 cookies, N-04 webfetch-net unify','impact':5,'cost':'M','status':'pending','owner':'herness-dev','why':'T-304 integration; K-03/NC-017/018; no live network/browser; board T-306','tie':60},
 {'id':'task-109','title':'T-307 S0/H1/H9 measurement + owner decision inventory (OD-1..8, D-114 rho scoreboard; no new powers)','impact':5,'cost':'S','status':'pending','owner':'lead + herness-dev','why':'T-304/T-303 S0; owner-gated; no LLM/new powers; board T-307','tie':60},
 {'id':'task-110','title':'T-308 S1 envelope+grep prereg (no new powers; after T-307)','impact':4,'cost':'M','status':'pending','owner':'herness-dev','why':'T-304/T-303 S1; blocked by T-307; no implementation until owner approval; board T-308','tie':50},
 {'id':'task-111','title':'D-114 Life Lens research: rho-window scoreboard + E1–E7 prereg sketches + meta-repair/picture/niche/tolerance hypotheses','impact':5,'cost':'L','status':'pending','owner':'lead + herness-dev','why':'D-114 (18.12 22:30); hypotheses D, not measured; tension with persistence recorded; link D-112/D-113; no implementation; owner-gated; queue only','tie':45},
 {'id':'task-112','title':'D-115 Cell Architecture v0 research: HSJ4/anchor/action-cert/kernel-verifier<=1500 lines/tool-card-v2/rho-ledger/meta-repair/heredity hypotheses','impact':5,'cost':'L','status':'pending','owner':'lead + herness-dev','why':'D-115 (18.12 22:33); architecture proposal, not implementation; contradictions with 299KB loopmod/HSJ3/sealed bytes/persistence recorded; link D-114/D-112/D-113; queue only','tie':45},
]:
    if not any(x.get('id')==it['id'] for x in q['items']): q['items'].append(it)
q['updated']='2026-12-17T22:35:00+03:00'; qp.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# docs sections
for fn in ['GOAL.md','ROADMAP.md','STATE.md','STATUS.md']:
    p=L/fn
    if not p.exists(): continue
    s=p.read_text(encoding='utf-8')
    block="""
## T-304 audit integration (D-103…D-114) — 17.12.2026 ~22:35

All three audits integrated with no silent discard: T-301 plan/trace/spec; **T-302 facts authoritative** (active 3/8 read/list/search; head candidate/missing dispatch; N-01..N-04 open; HSJ3 pre/post absent; matrix head2/4/5 list1/6/5; counts claims469/exp213/prereg202/Lean22/gates44/probes35/controls32/strict.472; candidate 0/8,463,173,29 etc time-bound/refuted-current); **T-303 114 ideas/20 contradictions/29 claims-to-verify/11 negative controls** with dispositions (accept-for-research mostly; deferred net.send/browser/N3/N4/OrgKernel cells; reject-as-current-interface browser/shell/wrappers/live-network-default/silent-setrlimit). D-110 architecture (Cell/Operation/Capability/Operation Engine); D-111 channels/anchors/transport; D-112 self-maintaining organization; D-113 OrgKernel (R0→Recovery→Network→Code→Cells→Organization); D-114 Life Lens hypotheses (parameter heredity, rho-window, meta-repair, picture, niche, tolerance; E1–E7 research only; tension with persistence recorded). **D-115 Cell Architecture v0:** host niche/anchor/broker/thymus/lineage/meta-repair/rent, mortal soma PID1 + sealed kernel-verifier ≤1500 lines + template interpreter, HSJ4/action-cert/tool-card-v2/rho-ledger/lineage-record, invariants I1–I10, phases 0–6; hypotheses only; contradictions with 299KB loopmod/HSJ3/sealed bytes/persistence recorded, not discarded. **Order:** S0 owner-gated parallel → S1 envelope+grep (no new powers) → S2 apply+verify scratch → S3 pinned corpus → S4 snapshots+host fetch/broker → S5 composition/injection recall+A/B; net.send last; D-113 OrgKernel nested in umbrella order; no implementation. **Next tasks:** T-305 P0 fixes (head dispatch/docs/matrix/E-0126), T-306 N-01..N-04 security prereg, T-307 S0/owner decisions/rᵨ scoreboard, T-308 S1 prereg; queue task-107..112. No code/active/GUI/LLM/network/write/shell/sec changes.
"""
    if '## T-304 audit integration' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
# PROBLEMS / QUESTIONS / AUDIT-LOG / ISSUES
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-33 |' not in s:
    s=s.rstrip()+"\n| HP-33 | T-304 integration: T-302 facts vs candidate snapshots, D-114 rho/heredity/meta-repair hypotheses not measured, T-303 20 contradictions resolved but open security gaps T-305/T-306; no silent discard | T-302/T-303/T-304 evidence | **recorded/integrated**; follow-up T-305/T-306/T-307/T-308 + queue task-107..111; no implementation |\n"; p.write_text(s,encoding='utf-8')
p=L/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-11 |' not in s:
    s=s.rstrip()+"\n| Q-11 | 17.12.2026 ~22:35 МСК | T-304 owner decisions: одобрить S0/H1/H9 measurement + OD-1..OD-8, T-305 P0 fixes, T-306 security prereg, T-307 owner inventory/rᵨ scoreboard, T-308 S1 prereg? | owner-gated; no implementation/write/shell/network without decision; D-114 hypotheses need owner research choice | — |\n"; p.write_text(s,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'AUDIT-INTEGRATION-T304' not in s:
    s=s.rstrip()+"\n| 17.12.2026 ~22:35 | T-304 audit integration | T-301/T-302/T-303 registers, D-103..D-114 (D-110 architecture, D-111 channels, D-112 org, D-113 OrgKernel, D-114 Life Lens) | **PASS integration only:** all dispositions carried (114 T-303 ideas + H/P + 29 claims + 20 contradictions); T-302 facts authoritative; conflicts resolved; D-114 hypotheses/tension recorded; next board T-305..T-308 + queue task-107..111; no implementation/active/network | AUDIT-INTEGRATION-T304-20261217.md/.json; T-304 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-304 audit integration' not in s:
    s=s.rstrip()+"\n\n## T-304 audit integration (17.12.2026 ~22:35)\n- All T-301/T-302/T-303 findings integrated with dispositions: T-302 facts authoritative; T-303 architecture dispositions; D-108/D-110/D-111 claims-to-verify; D-112 organization; D-113 OrgKernel; D-114 Life Lens (hypotheses only, tension with persistence recorded, not discarded). Open P0: N-01..N-04, head dispatch, HSJ3 pre/post, matrix/stale docs, E-0126 local 4/6 → T-305/T-306; S0/S1 → T-307/T-308. No code/active/network/LLM.\n"; p.write_text(s,encoding='utf-8')
print('docs updated')
