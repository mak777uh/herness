import hashlib, json, shutil, subprocess
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-325-evidence'; LAB=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=EV/'policy-diff-self-test.log'; new=EV/'policy-diff-self-test-windows-stub.log'
if old.exists(): old.rename(new)
# refresh copies of reports into lab (record already did; keep in sync)
for n in ('T-325-POLICY-VECTORS.md','T-325-POLICY-VECTORS.json'):
    shutil.copy2(R/'lab/reports'/n,LAB/'reports'/n)
summary={
 'task':'T-325 D-121 C1 P0 shared Rust-mirror<->Lean policy vector corpus',
 'verdict':'PASS bounded implementation/evidence; real Lean differential NOT_RUN/N/A (toolchain absent); stub self-test clean+planted pass; no new powers/active/network; QF-hold unchanged',
 'corpus':{'path':'tests/vectors/policy_evaluate_vectors.json','schema':'herness.policy-evaluate-vectors.v1','version':'T-325-1','cases':49,'policy_sha256':'2f135171a355fbd7cffdafbf179013556682e5756c4bde3dc3d1a64ce0539802','corpus_sha256':'a51f058f47c03d24ad0383dc3f23962ea5c7bc412dc269d2e5c92ca1f2871c1f','file_sha256':h(R/'tests/vectors/policy_evaluate_vectors.json'),'generator':'bin/make_policy_vectors.py'},
 'runner':{'file':'bin/policy_diff.py','modes':['--vectors [ROOT]','--vectors --self-test'],'artifact':'research/outputs/policy-diff-vectors.txt','existing_templates_self_test_unchanged':True},
 'coverage':{'live_rules_total':23,'live_rules_exercised':21,'live_rules_not_exercised':['netprobe-allow','net-allow-bridge'],'star_fixture':'single-* branch covered via inline rules','declared_not_covered':['exhaustive/fuzz/unbounded inputs','live bridge allow endpoint','universal Rust=Lean proof','compiled Rust binary differential; Python literal mirror is existing seam']},
 'planted':{'class':'skip_by_two','case':'V-SKIP-BY-TWO','input':{'tool':'search','action':'read','resource':'file:/mnt/a/b/c'},'clean_result':'rc0; 49/49 expected==python==lean(stub)','planted_result':'rc1; FOUND-ERROR class=skip_by_two named with exact input','hash_tamper':'rc1 CORPUS-ERROR'},
 'checks':{'vectors_self_test':'4/4 rc0','e2e_subprocess_stub':'clean rc0, planted rc1 named (WSL)','actual_vectors':'rc2 N/A: Lean toolchain missing','existing_self_test_wsl':'5/5 rc0','existing_templates_test_wsl':'6/6 rc0','check_policy_parity':'rc0','build_lab_run_lab':'rc0; check_plan 0 errors/21 warnings','pointers':'0'},
 'lean':{'status':'NOT_RUN/N/A','reason':'resolve_lean() path C:\\Users\\Admin\\.elan\\toolchains\\leanprover--lean4---v4.36.0-rc2\\bin lacks lean.exe; no toolchain install/network used'},
 'not_claimed':['real Lean execution','Rust=Lean equality proof','exhaustive coverage','compiled Rust binary differential','bridge allow endpoint coverage','new powers/active/network/audit'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=['REPORT.md','summary.json','generator.log','vectors-self-test.log','vectors-real.log','e2e-stub-vectors.log','e2e_stub_vectors.py','test-policy-diff-templates.log','policy-diff-self-test-wsl.log','policy-diff-self-test-windows-stub.log','parity-check.log','build-lab.log','run-lab.log','record_t325.py','finalize_t325.py']
evidence=[{'kind':'test','ref':'T-325 PASS bounded: shared 49-vector corpus + --vectors/--vectors --self-test; clean stub rc0, planted skip_by_two rc1 named; actual Lean N/A (toolchain missing), no new powers/active; QF-hold unchanged','rc':0}]
for f in ['lab/reports/T-325-POLICY-VECTORS.md','lab/reports/T-325-POLICY-VECTORS.json','tests/vectors/policy_evaluate_vectors.json','bin/make_policy_vectors.py','bin/policy_diff.py','research/outputs/policy-diff-vectors.txt']:
    p=R/f; evidence.append({'kind':'file','ref':f,'sha256':h(p)})
for n in files:
    p=EV/n
    if p.exists(): evidence.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-325-result.json').write_text(json.dumps({'verdict':'PASS','evidence':evidence,'limitations':'Bounded slice: actual Lean differential NOT_RUN/N/A because toolchain absent; clean corpus and planted skip_by_two detection verified with in-process/subprocess stub oracle; existing --templates/--self-test semantics unchanged; no compiled Rust binary differential, no exhaustive/universal proof, bridge allow endpoint omitted from new corpus; no new powers/active/network; QF-hold T-317 NO-GO; T-318 blocked.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-325 finalized; files',len(files),'head',subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip())
