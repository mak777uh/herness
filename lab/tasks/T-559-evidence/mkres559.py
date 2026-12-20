import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-559-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-559 — UI readiness warnings plain-Russian convention note (docs-only slice)

**Verdict: PASS (docs-only; no code/room.rs touched, no deploy).** herness commit `{commit}`, `docs/UI-READINESS-WARNINGS-R0.md` updated with «Текущее состояние простыми словами (обновлено T-559)».

## Content
- Wide window: sidebar compact red «Комната не готова» + «Подробности» + «Проверить снова»; warning not hidden.
- Narrow window (sidebar hidden): top chip «комната: временно не готова» is clickable → window «Подробности готовности комнаты» (red заголовок «Комната не готова», problems/hints, buttons «Проверить снова»/«Закрыть», Esc closes).
- Composer: short cue «ввод активен · комната не готова: сообщение сохранится во Входящие (pending)» / «ввод недоступен» for busy/checking.
- Placeholder contrast: measured 2.65:1 → fixed TEXT3 opaque 8.54:1 (AA 4.5:1); palette unchanged.
- Honest open issue: WSL details error sometimes mixed UTF-8 prefix + UTF-16LE tail (mojibake); no verified fix.
- Evidence framing: static offscreen frames + headless tests, not live-CUA certification.
- Links: T-524-VISUAL-R2.md, T-539-FIX.md, T-539-VISUAL-FINAL.md, T-548-MOJIBAKE-FIX.md, T-549-ENCODING-DIAGNOSIS.md (all exist; README not touched → no readme_check needed).

## Evidence
- `unittest-t559.log` — doc plain-language terms + link resolution test 1/1 rc0.

## Limitations
- Docs-only note; UI code and room.rs untouched; live CUA not run; open mojibake defect still unfixed.
'''
rep=r'C:\111\herness\lab\reports\T-559-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-559-evidence/unittest-t559.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t559.log'))},{"kind":"file","ref":repo+"\\docs\\UI-READINESS-WARNINGS-R0.md","sha256":sha(repo+"\\docs\\UI-READINESS-WARNINGS-R0.md")},{"kind":"report","ref":"lab/reports/T-559-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PASS","reason":"Docs-only plain-Russian summary appended to docs/UI-READINESS-WARNINGS-R0.md covering wide sidebar red notice, narrow clickable chip + details window, composer cue, placeholder contrast 2.65→8.54:1, honest open UTF-8/UTF-16LE mojibake issue, links to cited reports; link test 1/1 rc0. No code/room.rs/deploy changes.","evidence":evid,"limitations":"Docs-only; mojibake still open; no live CUA re-run.","ui_evidence":"docs-only (no UI code change): unittest-t559.log 1/1 rc0; docs/UI-READINESS-WARNINGS-R0.md; report lab/reports/T-559-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: только документация UI-конвенции и ссылки на отчёты"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-559-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',commit)
