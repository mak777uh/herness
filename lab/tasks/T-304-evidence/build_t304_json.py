import json
from pathlib import Path
from collections import Counter
R=Path(r'C:\111\herness')
a3=json.loads((R/'lab/reports/AUDIT-3-ARCHITECTURE-20261217.json').read_text(encoding='utf-8'))
groups=['ideas_register','h_register','prescriptions','d109_ideas','d109_prescriptions','d110_ideas','d111_ideas','d112_ideas','d113_ideas']
reg={}
for g in groups:
    reg[g]=[{'id':x.get('id') or x.get('h'), 'disposition':x.get('disposition'), 'idea':(x.get('idea') or x.get('title') or '')[:400], 'rationale':(x.get('rationale') or x.get('assessment') or '')[:400]} for x in a3.get(g,[])]
    print(g,len(reg[g]),Counter(x['disposition'] for x in reg[g]))
out={
 'schema':'herness.audit-integration.t304.v1','task':'T-304','when':'2026-12-17T22:30:00+03:00',
 'status':'PASS integration only; no implementation',
 'inputs':{'t301':['lab/reports/PLAN-AUDIT-20261217-T301.md','lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md'],'t302':['lab/reports/AUDIT-2-CODE-SECURITY-20261217.md','lab/reports/AUDIT-2-CODE-SECURITY-20261217.json'],'t303':['lab/reports/AUDIT-3-ARCHITECTURE-20261217.md','lab/reports/AUDIT-3-ARCHITECTURE-20261217.json']},
 't302_authoritative_facts':{'active_registry':'3/8 read/list/search','head':'candidate; missing run_tool_g dispatch','quarantined':['write','seal','netprobe'],'net':'not active registry; /v1/net special path','cards':'4 head/list/read/search; list dir_list_stream v1','n01':'net.py check_url -> _OPENER.open no peer-IP pin; K-03 open','n02':'runs/net/session.json shared','n03':'browser_search copies Chrome cookies/Login Data/Web Data + CDP 9222 host-only','n04':'webfetch lacks net_policy/IP/DNS/redirect checks host CLI only','hsj3':'CRC current; docs ARCHITECTURE HSJ2 drift; no pre/post state hashes','matrix':'head 2 ER/5 EC/4 D; list 1/6/5; only head/list; no setrlimit','e0126_local':'claims replay test 4/6 rc1','counts':{'claims':469,'experiments':213,'prereg_json':202,'tests_py':192,'lean':22,'lean_bytes':225616,'gates':44,'probes':35,'controls':32,'strict':0.472,'bin':337,'core_rs':36,'core_rs_bytes':675134,'loopmod_bytes':304894,'sha256':355,'prereg_sidecars':202}},
 't303_carried_counts':{g:{'n':len(reg[g]),'dispositions':dict(Counter(x['disposition'] for x in reg[g]))} for g in groups},
 'carried_register':reg,
 'contradictions':a3.get('contradictions',[]),
 'claimed_to_verify':a3.get('claims_to_verify',[]),
 'recommended_order':a3.get('recommended_order',[]),
 'preregs':a3.get('preregs',[]),
 'owner_decisions':a3.get('owner_decisions',[]),
 'integration_conflicts':[
   {'id':'I-01','issue':'D-104 parallel network+code vs D-105 edit-first/net.sync first write vs D-106/lead S1->S2->S3->S4->S5','resolution':'adopt T-303 order S0 owner-gated parallel -> S1 envelope+grep -> S2 apply+verify scratch -> S3 pinned corpus -> S4 snapshots/host fetch -> S5 composition/A-B; net.send deferred; D-105 edit-first is S2 content'},
   {'id':'I-02','issue':'D-113 OrgKernel R0->Recovery->Network->Code->Cells->Organization vs T-303 S1/S2 before S3/S4','resolution':'R0=S0/S1 contracts; Recovery R1=T-286/S0 owner-approved parallel (not deployed); Network R1=S4 after T-302/S3/security; Code R1 after S2+exec/matrix prereq; Cells/Organization R1 deferred post-R1/E; OrgKernel umbrella research not slice order override'},
   {'id':'I-03','issue':'D-110 A-E vs S1-S5','resolution':'A=preconditions/T-302 facts; B=S0/H1 product evidence parallel; C=NIG/code split S1-S4; D/E organization/OrgKernel research deferred (T-303 C-12)'},
   {'id':'I-04','issue':'D-108 H1-H10/8 moves vs T-303 P1-P8; numbers','resolution':'all accepted as hypotheses; H1->S0 measurement, H2->meta quota/sunset, H3->C-0358 unverified, H4->OD-5 owner key, H5->owner inventory, H6->transport, H7->queue-in-git, H8->tool branch, H9->S0 admission (T-302 3/8 not 0/8), H10->math spine/EN1; T-302 numbers authoritative'},
   {'id':'I-05','issue':'D-112 organization/boundary vs S13/owner gates','resolution':'accepted for research only; no weakening S13/mediator/Apply owner-only; T-286 first slice not deployed; org/autonomy unverified'},
   {'id':'I-06','issue':'D-113 OrgKernel vs D-104/D-110 Cell/Operation','resolution':'compatible layers; OrgKernel interfaces are proposals not APIs; research/after audit/owner; no implementation'},
   {'id':'I-07','issue':'T-302 facts vs candidate snapshots (0/8 vs 3/8; counts; C-0358/#32)','resolution':'T-302 authoritative: active 3/8; 0/8 historical; counts 469/213/202/22 Lean/44 gates/35 probes/32 controls/strict0.472; candidates kept as time-bound/refuted-current; C-0358/#32/E-0003/4:1 remain unverified'},
   {'id':'I-08','issue':'S1 no new powers vs HSJ3 pre/post A3','resolution':'S1 envelope/grep only; pre/post hash schema separate verification/fix; do not sneak schema or claim A3'},
   {'id':'I-09','issue':'open P0 security/code gaps vs coding slice','resolution':'T-305/T-306 planned/fix before activation; no S2/S4/head activation/write/shell/network before separate prereg/owner approval'}
 ],
 'planned_tasks':[
   {'board_id':'T-305','title':'Audit 2 P0 fixes: head dispatch + HSJ3 docs drift + stale surfaces + matrix/guard docs + E-0126 local 4/6 triage','disposition':'planned/fix'},
   {'board_id':'T-306','title':'Audit 2 P0 security prereg: N-01 peer pin/K-03, N-02 per-run session, N-03 remove cookie copy, N-04 unify webfetch/net','disposition':'planned/fix'},
   {'board_id':'T-307','title':'S0/H1/H9 measurement + owner decision inventory OD-1..8 (owner-gated; no new powers)','disposition':'planned/research process'},
   {'board_id':'T-308','title':'S1 envelope+grep prereg (no new powers; blocked_by T-307)','disposition':'planned/research'}
 ],
 'deferred':['net.send/N4/POST/spend after crypto','browser/CDP/cookies separate owner-approved cell only','N3 typed adapters','Wasm plugin implementation','OrgKernel Cells/Organization R1 post-R1/E','OS setrlimit prereg','exec profiles after S2 + matrix','head activation until dispatcher fixed','S1-S5 implementation until owner approval'],
 'rejected_as_current_fact_or_R1_interface':['0/8 active now','webfetch safe/room capability','browser/CDP/cookies ordinary cell capability','shell/eval/curl/rg/jq wrappers or black-box web_search answer','live network default or parallel network+coding before controls','K9 proven/general taint','HSJ3 pre/post already exists','current seal/passport counts','4:1 current ratio','44 gates=full safety','C-0358 closed','#32 confirmed from live tree'],
 'next_tasks':['T-305','T-306','T-307','T-308'],
 'evidence':['lab/reports/AUDIT-INTEGRATION-T304-20261217.md','lab/tasks/T-304-evidence/t303-probe.txt','lab/tasks/T-304-evidence/audit-integration-register.json','lab/tasks/T-304-evidence/run-lab.log']
}
(R/'lab/reports/AUDIT-INTEGRATION-T304-20261217.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(R/'lab/tasks/T-304-evidence/audit-integration-register.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('wrote T304 json; ideas',sum(len(v) for v in reg.values()))
