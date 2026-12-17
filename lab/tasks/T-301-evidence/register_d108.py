from pathlib import Path
import json
LAB=Path(r'C:\111\herness-lab')
# GOAL / ROADMAP / STATE / STATUS
p=LAB/'GOAL.md'; s=p.read_text(encoding='utf-8')
add="""
### D-108 candidate external audit (17.12.2026 ~21:55; claims-to-verify, NOT facts)

`reports/AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md` preserved. H1–H10: instrument measures itself/no weekly behavioural metric; meta cost quadratic; C-0358 persistent red; owner-key #32 blocked; owner decisions bottleneck; transport eats failure budget; TASKS.md split-brain; research/product queue imbalance/tool branch missing; admission ladder heavier than purpose; Lean core vs periphery. Eight moves: admission sprint; series-100+weekly metric; meta quota 30%+sunset; owner decision inventory EVSI; queue in git; generate showcases; right-size math/EN1; agent tools branch. **All numbers/claims are claims-to-verify — Audit 2/T-302 by live tree; architecture/order Audit 3/T-303; integration T-304.** Candidate's 0/8 is stale vs Audit 1 confirmed current 3/8 (read/list/search); no claims accepted/discarded; no implementation; write/shell/network off.
"""
if "### D-108 candidate external audit" not in s:
    marker="## Owner redirect 17.12.2026 — D-103…D-107"
    if marker in s: s=s.replace(marker, add+"\n"+marker,1)
    else:
        first,sep,rest=s.partition('\n'); s=first+'\n'+add+'\n'+rest
    p.write_text(s,encoding='utf-8')

p=LAB/'ROADMAP.md'; s=p.read_text(encoding='utf-8')
add="""
### D-108 owner-supplied candidate audit (claims-to-verify)

`reports/AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md` registered for Audit 2/T-302 (H1–H10 numbers and code claims, 0/8 vs current 3/8, 44 gates, 173 experiments, 4:1, C-0358, #32, E-0175), Audit 3/T-303 (architecture/queue/order), T-304 integration. Eight moves recorded in plan: admission sprint; series-100+weekly behavioural metric; meta quota 30%+sunset; owner decision inventory EVSI; queue in git; generated showcases; math right-sizing/EN1 anchor; agent tools branch. Nothing discarded without rationale; no claim accepted before live verification; no implementation/write/shell/network.
"""
if "### D-108 owner-supplied candidate audit" not in s:
    marker="## Owner redirect 17.12.2026 — D-103/D-104/D-105/D-106/D-107"
    if marker in s: s=s.replace(marker, add+"\n"+marker,1)
    else: p.write_text(s.rstrip()+'\n'+add,encoding='utf-8'); s=p.read_text(encoding='utf-8')
    p.write_text(s,encoding='utf-8')

for fn,head in [('STATE.md','## T-301 — PLAN-AUDIT'),('STATUS.md','## T-301 audit-first')]:
    p=LAB/fn; s=p.read_text(encoding='utf-8')
    add="\n- **D-108 candidate audit registered (claims-to-verify):** H1–H10 + 8 moves from reports/AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md; all numbers (0/8 vs current 3/8, 44 gates, 173 experiments, 4:1, C-0358, #32, E-0175) -> T-302 Audit 2 live-tree; architecture/order -> T-303; integration -> T-304; nothing discarded without rationale; no implementation.\n"
    if 'D-108 candidate audit registered' not in s:
        if head in s:
            idx=s.index(head); end=s.find('\n',idx)
            if end!=-1: s=s[:end+1]+add+s[end+1:]
            else: s=s+add
        else: s=s.rstrip()+add
        p.write_text(s,encoding='utf-8')

# PROBLEMS HP-31, QUESTIONS Q-10
p=LAB/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-31 |' not in s:
    s=s.rstrip()+"\n| HP-31 | D-108 candidate external audit claims (H1–H10, 8 moves, numbers 0/8/44 gates/173 experiments/4:1/C-0358/#32/E-0175) unverified | owner-supplied candidate; T-302 Audit 2 live-tree check, T-303 architecture/order, T-304 integration; 0/8 is stale vs current confirmed 3/8 | **open — candidate, claims-to-verify; nothing accepted/discarded without rationale; no implementation** |\n"
    p.write_text(s,encoding='utf-8')
p=LAB/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-10 |' not in s:
    s=s.rstrip()+"\n| Q-10 | 17.12.2026 ~21:58 МСК | D-108 owner decision inventory: какие из 8 ходов владелец одобряет (admission sprint, series-100, meta quota 30%+sunset, owner decision inventory, queue in git, generated showcases, math trim, tools branch)? | owner-gated/ресурсы; H4 owner-key #32 blocked; EVSI choices | — |\n"
    p.write_text(s,encoding='utf-8')

p=LAB/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'D-108 candidate external audit' not in s:
    s=s.rstrip()+f"\n| 17.12.2026 ~21:58 | D-108 candidate audit trace (Audit 1) | owner-supplied AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md: H1–H10, 8 moves, numeric claims (0/8, 44 gates, 173 experiments, 4:1, C-0358, #32, E-0175) | **registered as claims-to-verify, not facts:** H1–H10 + 8 moves in plan/trace; audit 2/T-302 live-tree numbers, Audit 3/T-303 architecture/order, T-304 integration; 0/8 stale vs current 3/8; nothing discarded; no implementation | `PLAN-AUDIT-20261217-T301.md`; `AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md` |\n"
    p.write_text(s,encoding='utf-8')

# queue task-105/106
p=LAB/'queue.json'; q=json.loads(p.read_text(encoding='utf-8'))
for it in [
 {"id":"task-105","title":"D-108 candidate audit H1–H10/numeric claims live-tree verification (Audit 2/T-302)","impact":5,"cost":"M","status":"pending","owner":"herness-dev","why":"D-108/D-107; candidate audit numbers/claims (0/8 vs current 3/8, 44 gates, 173 experiments, 4:1, C-0358, #32, E-0175) to verify against live tree; nothing accepted/discarded without rationale; no implementation","tie":0},
 {"id":"task-106","title":"D-108 eight structural moves → architecture/order (T-303) + plan integration (T-304)","impact":5,"cost":"M","status":"pending","owner":"lead + room-ui","why":"D-108; admission sprint, series-100+weekly metric, meta quota 30%+sunset, owner decision inventory EVSI, queue in git, generated showcases, math right-sizing, agent tools branch; all claims-to-verify; owner-gated; no implementation","tie":0},
]:
    if not any(x.get('id')==it['id'] for x in q['items']): q['items'].append(it)
q['updated']='2026-12-17T22:00:00+03:00'
p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('D-108 registered; queue items', [x['id'] for x in q['items'][-2:]])
