import json
p=r'C:\111\herness\lab\tasks\T-559-result.json'
r=json.load(open(p,encoding='utf-8'))
r['verdict']='PARTIAL'
r['reason']='Docs-only slice accepted as PARTIAL (no live CUA): plain-Russian summary appended to docs/UI-READINESS-WARNINGS-R0.md covering wide sidebar red notice, narrow clickable chip + details window, composer cue, placeholder contrast 2.65→8.54:1, honest open UTF-8/UTF-16LE mojibake issue, links to cited reports; link test 1/1 rc0. No code/room.rs/deploy changes.'
r['ui_evidence']='Docs-only convention note (no UI rendering change in this slice): Visual: not re-evaluated live — relies on prior offscreen frames in T-524-VISUAL-R2/T-539-VISUAL-FINAL (not new); Interaction: not run; Usability: not run; live CUA not run — limitation. unittest-t559.log 1/1 rc0; docs/UI-READINESS-WARNINGS-R0.md; report lab/reports/T-559-EXECUTOR.md.'
json.dump(r,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
