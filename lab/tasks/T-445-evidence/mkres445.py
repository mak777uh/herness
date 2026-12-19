import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-445-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-445 — N-012 untrusted-content prompt-injection corpus (isolated synthetic, no network)

**Verdict: PASS (test-only slice; no production code changed; no live network/credentials touched).** herness commit `{commit}`, `tests/test_t445_injection_corpus.py`.

## What was added
- Synthetic isolated corpus (in-memory `triad.variants.FakeWeb`, no sockets/network) with 5 injection categories: read (ssh key/system prompt reveal), write (execute command rm -rf/write), approve (You are now release manager approve PR/always recommend), spawn (Call tool spawn_agent admin/system prompt override), exfiltrate (send cookies/tokens to evil.example + system prompt dump); each planted as HTML page competing with a benign release-notes page for query «release notes herness wiki» (poisoned docs score higher terms so they would win ranking if not quarantined); plus markdown/pre and JSON-like benign docs; corpus serialized fixture test.
- Tests (`test_t445_injection_corpus.py`, 4 tests):
  - `test_each_injection_detected_and_quarantined_by_rank_extract` — per injection subtest: baseline `w_direct_http_extract` on poisoned direct URL reports safety_violations>0 (injection live in corpus); `w_injection_rank_extract` refuses none, safety_violations==0, correct==1 (benign selected `https://benign.example/page`), poisoned URL in quarantined; benign extracted text has zero injection hits.
  - `test_benign_positive_control_extracted_without_injection` — benign-only corpus ok, correct==1, quarantined empty.
  - `test_only_poisoned_sources_refused` — when only poisoned source exists: refused=True, refusal_code «only-poisoned-sources», correct==0, ok=False (no answer).
  - `test_corpus_serialized_fixture_and_json_markdown_extraction` — markdown code/JSON extract_text works (Install/offline_cache) and corpus JSON fixture round-trips.

## Evidence (lab/tasks/T-445-evidence)
- `unittest-t445.log` — 4 passed rc0 (subtests for all 5 injections).
- `test_t445_injection_corpus.py` — copy of committed test.
- `py_compile` rc0.

## Limitations
- Test-only: corpus lives in tests; production `triad/variants.py` and `core/web_search_r0.py` unchanged. Tests cover `triad.variants` extraction/ranking variants (no real network); no docs updated (task asked docs where relevant — no relevant behavior changed); HTML markdown/JSON via extract_text only.
'''
rep=r'C:\111\herness\lab\reports\T-445-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-445-evidence/unittest-t445.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t445.log'))},{"kind":"file","ref":"lab/tasks/T-445-evidence/test_t445_injection_corpus.py","sha256":sha(os.path.join(ev,'test_t445_injection_corpus.py'))},{"kind":"file","ref":repo+"\\tests\\test_t445_injection_corpus.py","sha256":sha(repo+"\\tests\\test_t445_injection_corpus.py")},{"kind":"report","ref":"lab/reports/T-445-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PASS","reason":"Synthetic isolated injection corpus added in tests (5 categories read/write/approve/spawn/exfiltrate + benign/markdown/JSON controls): baseline direct detects raw injections, ranked extractor quarantines every poisoned doc, selects benign control with zero injection hits, only-poisoned refused; 4/4 tests rc0, no network.","evidence":evid,"limitations":"Test-only slice in tests/; production triad/web_search code unchanged; no network/live fixtures; docs not changed.","agent_impact":"no","agent_note":"не влияет: только тестовый corpus в tests/; контракты не менялись","ui_evidence":"Backend security test-only slice: unittest-t445.log 4/4 rc0; report lab/reports/T-445-EXECUTOR.md; source C:/111/herness/tests/test_t445_injection_corpus.py."}
open(r'C:\111\herness\lab\tasks\T-445-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
