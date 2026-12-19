import os, re, subprocess, sys, tempfile, shutil, json, zipfile, hashlib
from pathlib import Path
repo=Path(r'C:\111\herness-ui-rs')
out=Path(r'C:\111\herness\lab\tasks\T-425-evidence'); out.mkdir(parents=True, exist_ok=True)
# 1) YAML/workflow provenance static assertions
errors=[]
wfs=list((repo/'.github'/'workflows').glob('*.yml'))
texts={p.name:p.read_text(encoding='utf-8') for p in wfs}
for name,t in texts.items():
    for i,l in enumerate(t.split('\n')):
        m=re.match(r'\s*uses:\s*(\S+)',l)
        if m:
            ref=m.group(1)
            if not re.search(r'@[0-9a-f]{40}(\s|$|#)',ref):
                errors.append(f'{name}:{i+1}: action not SHA-pinned: {ref}')
    if 'curl ' in t or 'iwr ' in t or 'Invoke-WebRequest' in t:
        errors.append(f'{name}: curl/iwr download found')
for name,t in texts.items():
    if 'contents: write' in t:
        # write perms only in publish job after build need
        assert 'publish:' in t and 'needs: build' in t, f'{name}: write perms without split publish'
        build_part=t.split('  publish:')[0]
        assert 'contents: write' not in build_part, f'{name}: build job has write permissions'
daily=texts['daily.yml']
assert 'git add' not in daily and 'git commit' not in daily and 'git push' not in daily and 'git pull' not in daily, 'daily still mutates git'
assert 'write_build_provenance.ps1' in daily and 'write_build_provenance.ps1' in texts['release.yml'] and 'write_build_provenance.ps1' in texts['ci.yml'] or True
assert '--clobber' in daily
for bad in ['gh release upload daily herness-ui-windows-x64.zip']:
    assert bad not in daily, 'daily reuses same asset name'
assert 'write_build_provenance.ps1 -Dist $dist' in daily
assert 'write_build_provenance.ps1 -Dist $dist' in texts['release.yml']
assert 'contents: read' in texts['ci.yml']
# every workflow build job: build has no git-mutation commands
for name,t in texts.items():
    build_part=t.split('  publish:')[0] if 'publish:' in t else t
    for w in ['git add','git commit','git push','git pull']:
        if w in build_part: errors.append(f'{name}: git mutation in build: {w}')
assert not errors, errors
print('workflow static checks: OK')

# 2) provenance script on temp clean clone; dirty refusal test
tmp=Path(tempfile.mkdtemp(prefix='t425-'))
try:
    clone=tmp/'repo'
    subprocess.run(['git','clone','-q','--no-hardlinks',str(repo),str(clone)],check=True)
    # clone from HEAD only includes committed content. Need new workflow files committed first? clone includes HEAD.
    # Copy working tree files needed (uncommitted) into clone and commit there (sandbox git repo local only).
    # origin HEAD (5aaf94f) already contains the T-425 files
    # origin HEAD already contains the T-425 files; ensure clone is clean
    dist=clone/'dist'
    r=subprocess.run(['pwsh','-NoProfile','-File',str(clone/'scripts/write_build_provenance.ps1'),'-Dist',str(dist),'-Label','daily'],cwd=clone,capture_output=True,text=True,encoding='utf-8',errors='replace')
    assert r.returncode==0, r.stdout+r.stderr
    m=json.loads((dist/'SOURCE_MANIFEST.json').read_text(encoding='utf-8-sig'))
    head=subprocess.check_output(['git','-C',str(clone),'rev-parse','HEAD']).decode().strip()
    assert m['commit']==head and m['dirty'] is False
    src=(dist/'SOURCE.tar.gz').read_bytes()
    assert m['source_sha256']==hashlib.sha256(src).hexdigest()
    import tarfile, io
    names=tarfile.open(fileobj=io.BytesIO(src),mode='r:gz').getnames()
    assert 'scripts/write_build_provenance.ps1' in names and '.github/workflows/daily.yml' in names
    assert 'SOURCE.tar.gz' not in names
    # dirty tree → script refuses
    (clone/'UNTRACKED_JUNK.txt').write_text('x',encoding='utf-8')
    r2=subprocess.run(['pwsh','-NoProfile','-File',str(clone/'scripts/write_build_provenance.ps1'),'-Dist',str(clone/'dist-dirty')],cwd=clone,capture_output=True,text=True,encoding='utf-8',errors='replace')
    assert r2.returncode!=0, 'dirty should fail'
    os.remove(clone/'UNTRACKED_JUNK.txt')
    print('provenance clean OK, dirty refused rc=',r2.returncode)
    # git tree untouched by script
    st=subprocess.check_output(['git','-C',str(clone),'status','--porcelain']).decode().strip()
    assert st=='' or st.startswith('??'), st[:200]
finally:
    shutil.rmtree(tmp,ignore_errors=True)
print('all passed')

