import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path('/mnt/c/111/herness')
sys.path.insert(0, str(ROOT))
from bin import policy_diff
src_corpus = ROOT / 'tests/vectors/policy_evaluate_vectors.json'
src_policy = ROOT / 'lab/tools/policy.json'
with tempfile.TemporaryDirectory(prefix='policy-vectors-e2e-') as td:
    root = Path(td) / 'tree'
    (root/'lab/tools').mkdir(parents=True); (root/'tests/vectors').mkdir(parents=True)
    (root/'proofs').mkdir(); (root/'research/outputs').mkdir(parents=True)
    shutil.copy2(src_policy, root/'lab/tools/policy.json')
    shutil.copy2(src_corpus, root/'tests/vectors/policy_evaluate_vectors.json')
    data = json.loads(src_corpus.read_text(encoding='utf-8'))
    values = [c['expected'] for c in data['cases']]
    stub = Path(td)/'stub'; stub.mkdir()
    policy_diff._stub_lean(stub, values)
    env = dict(os.environ); env['HERNESS_LEAN_BIN'] = str(stub)
    r = subprocess.run([sys.executable, str(ROOT/'bin/policy_diff.py'), '--vectors', str(root)], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    out = (root/'research/outputs/policy-diff-vectors.txt').read_text(encoding='utf-8')
    print('clean_rc', r.returncode, 'ok', 'совпало:' in out and 'FOUND-ERROR class=' not in out)
    i = next(i for i,c in enumerate(data['cases']) if c['id']=='V-SKIP-BY-TWO')
    bad = list(values); bad[i] = not bad[i]
    policy_diff._stub_lean(stub, bad)
    r2 = subprocess.run([sys.executable, str(ROOT/'bin/policy_diff.py'), '--vectors', str(root)], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    out2 = (root/'research/outputs/policy-diff-vectors.txt').read_text(encoding='utf-8')
    print('planted_rc', r2.returncode, 'named', 'class=skip_by_two' in out2 and 'V-SKIP-BY-TWO' in out2 and 'FOUND-ERROR' in out2)
    sys.exit(0 if r.returncode==0 and 'совпало:' in out and r2.returncode==1 and 'class=skip_by_two' in out2 else 1)
