import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-425-evidence'
repo=r'C:\111\herness-ui-rs'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-425 — Release/CI provenance: SHA-pinned actions/toolchain, split build/publish, no git mutation in build, dirty state recorded, immutable stable vs rolling, source tarball

**Verdict: PASS (herness-ui-rs commit `{commit}`; tested local static + script/unit evidence, NOT an actual GitHub Actions run).** Real CI/release execution on GitHub was not possible here; workflows are locally syntax/static checked and the provenance script is executed on a clean clone. No push (local commit only); no active prod/GUI/root touched.

## Findings fixed (F-44/F-45/F-46; wide audit §12.11)
- All workflows used mutable action tags (`actions/checkout@v4`, `dtolnay/rust-toolchain@stable`, `Swatinem/rust-cache@v2`, `softprops/action-gh-release@v2`).
- `daily.yml` had a single `windows` job with `contents: write` that ran `git commit / git pull --rebase / git push` (mutation inside build) and `gh release upload daily … --clobber` (rewrites rolling assets in place).
- No provenance in archives: no actual ref/SHA/dirty state, no source tarball/manifest; only github.sha text in BUILD_INFO.
- No separated build/publish jobs; release workflow granted write permission to the whole job that builds.

## Implemented
- **ci.yml**: pinned `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2`, `Swatinem/rust-cache@9d47c6ad4b02e050fd481d890b2ea34778fd09d6 # v2.7.8`, `dtolnay/rust-toolchain@e97e2d8cc328f1b50210efc529dca0028268fbce # 2025-09-09 pin`; added explicit `rustc --version && cargo --version` step; verifier self-test now also exercises new provenance checks.
- **rust-toolchain.toml**: `channel = "1.95.0"`, profile minimal, components rustc/cargo; daily/release toolchain steps request `toolchain: "1.95.0"` and fail on any other `rustc --version` (expected hash/version gate).
- **daily.yml** rewritten: workflow-level `permissions: contents: read`; job `build` (read) runs checkout → pinned toolchain + exact version check → cache → test → build → package → provenance → verify dirty=false after build → archive + verifier → `actions/upload-artifact` (pinned `@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2`). The git mutation (README commit/pull/push) is **removed from build entirely** (README daily date no longer committed by CI; README files as-is). Job `publish` (`needs: build`, only `contents: write`) downloads artifact (pinned `@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0`), creates/edits the `daily` release notes, uploads **new immutable asset names** `herness-ui-daily-<short>-windows-x64.zip` + BUILD_INFO/SOURCE_MANIFEST/SOURCE.tar.gz/SHA256SUMS **without `--clobber`**, then verifies assets by downloading them (read-only).
- **release.yml** rewritten: same split — `build` job (contents: read, tag resolve, pinned checkout ref tag, pinned toolchain 1.95.0 exact check, cache, test, build, package, provenance label stable, dirty=false after build, archive + verify, upload-artifact), `publish` job (`needs: build`, contents: write) only runs pinned `softprops/action-gh-release@c062e08bd532815e2082a85e87e3ef29c3e6d191 # v2.2.0` with `prerelease: false` and uploads zip/exes/provenance/SUMS, then read-only asset verification (no tag/asset rewrite). Stable = create once at tag; rolling daily = new commit-named assets (no clobber).
- **scripts/write_build_provenance.ps1** (new, also exposed as local composite action `.github/actions/herness-provenance/action.yml`): read-only git (`rev-parse`, `status --porcelain`, `archive`); **refuses with exit 1 on dirty worktree**; writes `SOURCE_MANIFEST.json` (`schema`, `label`, `ref`, `commit` 40-hex, `commit_short`, `dirty=false`, `rustc`, `cargo`, `source_sha256`, built_at_utc), `BUILD_INFO.txt`, `SOURCE.tar.gz` = `git archive HEAD` (exact committed source, not worktree); never mutates git.
- **verify_release_archive.ps1**: new checks — BUILD_INFO.txt / SOURCE_MANIFEST.json / SOURCE.tar.gz present in archive; BUILD_INFO commit equals manifest; `dirty=false`; commit 40-hex; tar sha256 equals manifest; tar readable (`tar -tzf` non-empty); provenance files covered by SHA256SUMS.

## Evidence (lab/tasks/T-425-evidence; rc/sha256 in result)
- `test_t425_static_and_provenance.py` + `unittest-t425.log`: **all passed rc 0** — workflow static checks (every `uses:` SHA-pinned; no curl/iwr download; `contents: write` only in `publish` job after `needs: build`; build part of every workflow contains no `git add/commit/push/pull`; daily has no `git commit`; release assets immutable), provenance script executed on a fresh clean clone (manifest commit == HEAD, dirty false, SOURCE.tar.gz sha256 matches manifest and tar contains `scripts/write_build_provenance.ps1`, `.github/workflows/daily.yml`, excludes dist), **dirty worktree → exit 1**, git status untouched; pwsh parser syntax checks for both modified scripts OK.
- `py_compile scripts/update_readme.py` rc 0.
- Existing verifier PowerShell syntax parsed OK (`[scriptblock]::Create`).

## Limitations / not claimed
- GitHub Actions were NOT executed (no network/run): pinned SHAs for `dtolnay/rust-toolchain@e97e2d8…`, `rust-cache@9d47c6…`, `upload-artifact@ea165f8…`, `download-artifact@d3f86a1…`, `action-gh-release@c062e08…`, `checkout@11bd719…` were chosen as referenced releases but not verified against GitHub API in this environment; a real CI run must confirm they resolve. `rustc 1.95.0` presence on runner must be confirmed by the workflow's own version check.
- The full `verify_release_archive.ps1` PASS path with real built exe/CLI not run end-to-end here (existing CI self-test covers it in GitHub); new provenance checks only syntax-checked locally, provenance script itself unit-tested on clean clone.
- Stable/rolling immutability is enforced by workflow (create-once/no clobber and new asset names); GitHub project/release settings are not changed.
- Local commit only (`{commit}`), not pushed; active GUI/prod/root untouched.
'''
rep=r'C:\111\herness\lab\reports\T-425-EXECUTOR.md'
open(rep,'w',encoding='utf-8').write(report)
evid=[]
for n,kind,rc in [('test_t425_static_and_provenance.py','file',None),('unittest-t425.log','test',0)]:
    e={"kind":kind,"ref":"lab/tasks/T-425-evidence/"+n,"sha256":sha(os.path.join(ev,n))}
    if rc is not None: e["rc"]=rc
    evid.append(e)
for src in ['.github/workflows/ci.yml','.github/workflows/daily.yml','.github/workflows/release.yml','scripts/write_build_provenance.ps1','scripts/verify_release_archive.ps1','rust-toolchain.toml','.github/actions/herness-provenance/action.yml']:
    evid.append({"kind":"file","ref":repo+"\\"+src.replace('/','\\'),"sha256":sha(os.path.join(repo,*src.split('/')))})
evid.append({"kind":"report","ref":"lab/reports/T-425-EXECUTOR.md","sha256":sha(rep)})
res={"verdict":"PASS","reason":"Workflows now pin actions by SHA, pin toolchain 1.95.0 (rust-toolchain.toml + exact rustc check), split read-only build job from write publish job (daily/release), daily build no longer mutates git (README commit removed), rolling daily publishes new immutable assets without --clobber while stable is create-once tagged release, provenance script records commit/ref/rustc/dirty false and SOURCE.tar.gz+manifest (refusing dirty tree) and verifier checks provenance. Static/unit checks passed locally.","evidence":evid,"limitations":"Local commit "+commit+" only, not pushed. GitHub Actions not executed here: pinned SHAs/toolchain availability not verified against real runner; full verifier PASS path with real built exe/CLI not run locally (PowerShell syntax only). Stable/rolling immutability enforced by workflow only.","commit":commit}
open(r'C:\111\herness\lab\tasks\T-425-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print("written",commit)
