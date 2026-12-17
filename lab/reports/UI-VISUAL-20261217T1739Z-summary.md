# UI-VISUAL-20261217T1739Z — summary (T-299)

**Result: CAPTURED_WITH_FINDINGS.** 26 fresh temp-home screenshots at 1280x720, 1536x864 and narrow 960x720; no `/ask`; no active GUI/root/history/keys used. UI exe sha256 `6f83145bbf7483f6559d688a8e8454f1f39bf9867aec567fafd92e24fd6449e3` from current HEAD UI build (`a40930bc`). Temp fixture: synthetic history (7 rows), board (4 tasks), metrics (5 rows), sessions; matching readiness cache; no real keys.

**Coverage:** feed/chat ×3 sizes, composer single & long input ×3, pending, live (demo hook), error banner + retry, archive collapsed/expanded (button state only), board ×3, settings ×3, usage ×3, plus-menu ×2, sessions ×2, shortcuts/focus-trap overlay. **Not confirmed:** row Details opening by click, actual composer attachment chips, focus/caret, archived rows while expanded, additional sessions in list.

**Findings to triage**
- **VF-299-1 (P2, confirmed):** plus-menu at 1280×720 extends past the bottom edge; lower items clipped. Needs anchor-upward / max-height clamp follow-up.
- **VF-299-2 (P2, unconfirmed/possible):** temp screenshot-mode clicks did not expand row «Детали»; last image click-details-test5.png (see evidence lab/tasks/T-299-evidence). Could be inactive-window/harness focus, not confirmed product defect; needs real focused temp retest.
- **VF-299-3 (P3, unconfirmed):** sessions sidebar showed only default «Главная» although state had s2/s3; follow-up.
- **VF-299-4 (P3, observation):** board completed group not visible in 720px sidebar without scrolling; in-work card clipped at sidebar bottom.
- **VF-299-5 (P3, unverified):** archive expanded button changes to «Скрыть архив», but archived rows stay above bottom scroll viewport.
- **VF-299-6 (P3, unverified):** plus-menu attachment entries and feed file labels visible; composer attachment chips not captured.
- **VF-299-7 (P3, known class):** long composer shows ~3 lines with internal scroll; focus ring not conclusively captured; subjective/A-B.

**Artifacts:** lab/reports/UI-VISUAL-20261217T1739Z/screens/ (26 PNG), index.json, UI-VISUAL-20261217T1739Z.json, this summary; evidence lab/tasks/T-299-evidence/ (capture manifest, logs, fixture, click evidence). Lead visual review pending.


**Update T-300 / BUG-027:** VF-299-1 (plus-menu clipping) FIXED_VERIFIED — see UI-VISUAL-20261217T1838Z.json and UI-VISUAL-20261217T1838Z/screens (1280x720/1536x864/960x720); rebuild/test evidence lab/tasks/T-300-evidence. VF-299-2 remains unconfirmed; VF-299-3..7 notes.
