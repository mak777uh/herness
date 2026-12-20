# T-559 — UI readiness warnings plain-Russian convention note (docs-only slice)

**Verdict: PASS (docs-only; no code/room.rs touched, no deploy).** herness commit `038285c6`, `docs/UI-READINESS-WARNINGS-R0.md` updated with «Текущее состояние простыми словами (обновлено T-559)».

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
