#!/usr/bin/env python3
"""T-299: assemble final UI-VISUAL report/index/summary from the captured temp-home set."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-299-evidence"
EXP = EV / "explore"
STAMP = "20261217T1739Z"
REP = ROOT / "lab" / "reports"
OUT = REP / f"UI-VISUAL-{STAMP}"
SCREENS = OUT / "screens"
SCREENS.mkdir(parents=True, exist_ok=True)

manifest = json.loads((EXP / "manifest.json").read_text(encoding="utf-8"))
capture = manifest["scenarios"]

index = {
    "schema": "herness.ui-visual.index.v1", "id": f"UI-VISUAL-{STAMP}", "task": "T-299",
    "captured_at_utc": manifest["captured_at_utc"], "width_policy": "logical px; raw DPI capture retained in evidence",
    "exe": manifest["exe"], "exe_sha256": manifest["exe_sha256"],
    "screens": [],
}
for s in capture:
    src = EXP / s["file"]
    dst = SCREENS / s["file"]
    shutil.copyfile(src, dst)
    index["screens"].append({
        "name": s["name"], "file": f"screens/{s['file']}", "width": s["width"], "height": s["height"],
        "bytes": dst.stat().st_size, "sha256": hashlib.sha256(dst.read_bytes()).hexdigest(),
        "raw_size": s.get("raw_size"), "env": s.get("env", {}),
        "exit": s.get("exit"), "note": s.get("note", ""),
    })
(OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

reviewed = [
    "feed-1280x720.png", "feed-1536x864.png", "feed-narrow-960x720.png",
    "composer-single-1280x720.png", "composer-long-1280x720.png",
    "composer-long-1536x864.png", "composer-long-narrow-960x720.png",
    "pending-1280x720.png", "live-1280x720.png", "error-demo-1280x720.png",
    "archive-collapsed-1280x720.png", "archive-expanded-1280x720.png",
    "board-1280x720.png", "board-1536x864.png", "board-narrow-960x720.png",
    "settings-1280x720.png", "settings-1536x864.png", "settings-narrow-960x720.png",
    "usage-1280x720.png", "usage-1536x864.png", "usage-narrow-960x720.png",
    "plus-menu-1280x720.png", "plus-menu-model-1536x864.png",
    "sessions-1280x720.png", "sessions-1536x864.png", "shortcuts-focus-trap-1280x720.png",
]

findings = [
    {
        "id": "VF-299-1", "severity": "P2", "status": "OPEN", "confidence": "confirmed in screenshot",
        "state": "plus-menu at 1280x720", "evidence": "screens/plus-menu-1280x720.png",
        "what": "Plus-menu is anchored near the composer and extends past the bottom of the 1280x720 viewport; lower menu rows (including lower modes/controls) are cut off by the window edge. It is inside a scroll area, but the visible bottom is clipped.",
        "fix": "Anchor popup upward when near bottom / clamp ScrollArea max_height to available rect above composer; verify 1280x720, 960x720, 1536x864.",
        "owner": "room-ui", "follow_up": "separate fix task; not changed in T-299",
    },
    {
        "id": "VF-299-2", "severity": "P2", "status": "UNCONFIRMED / POSSIBLE DEFECT", "confidence": "not reproduced reliably",
        "state": "row Details", "evidence": "click-details-test5.png; click-details-test5-client.log",
        "what": "In temp screenshot-mode runs, background clicks (PostMessage and one real-pointer temp probe) did not expand the row 'Детали' collapsing header. Last captured image still shows Details collapsed. Could be the screenshot-mode window being inactive/nonfocusable or click harness, not proven to be a product click bug.",
        "fix": "Verify with a real focused temp GUI / CUA or unit interaction; if click is genuinely ignored, fix hit target/collapsing header. No further click cycles in T-299 (lead stop).",
        "owner": "room-ui", "follow_up": "unresolved; needs interactive retest",
    },
    {
        "id": "VF-299-3", "severity": "P3", "status": "UNCONFIRMED", "confidence": "observation",
        "state": "sessions sidebar", "evidence": "screens/sessions-1280x720.png; explore/logs/sessions-1280x720/state-after.json",
        "what": "Sidebar history mode rendered only the default 'Главная' session; state-after.json still lists s2 ('Сверка STATUS и README') and s3 ('Проверка ссылок') as non-archived main sessions. Fixture interpretation vs UI list refresh/filter not determined.",
        "fix": "Check sessions_for/order/filter against fixture; capture again after real session switch. Not a confirmed product defect.",
        "owner": "room-ui", "follow_up": "follow-up",
    },
    {
        "id": "VF-299-4", "severity": "P3", "status": "UNCONFIRMED", "confidence": "observation",
        "state": "board in 720px sidebar", "evidence": "screens/board-1280x720.png; screens/board-narrow-960x720.png",
        "what": "Board sidebar shows task counts and the 'В работе: 1' card clipped at the sidebar bottom; the completed group (enabled via HERNESS_UI_BOARD_OPEN=completed) is not visible without scrolling the sidebar. May be normal scrollable board content rather than a layout bug.",
        "fix": "Capture scrolled board state / compact fixture; verify 720px sidebar height and completed section visibility.",
        "owner": "room-ui", "follow_up": "unverified",
    },
    {
        "id": "VF-299-5", "severity": "P3", "status": "UNVERIFIED", "confidence": "observation",
        "state": "archive expanded", "evidence": "screens/archive-collapsed-1280x720.png; screens/archive-expanded-1280x720.png",
        "what": "Expanded state changes the button to 'Скрыть архив', but old archived rows remain above the viewport (feed scroll stays at bottom), so archived-row rendering is not visually confirmed in this set.",
        "fix": "Scripted feed scroll-to-top or compact history fixture; inspect archived rows and untruncated labels.",
        "owner": "room-ui", "follow_up": "unverified",
    },
    {
        "id": "VF-299-6", "severity": "P3", "status": "UNVERIFIED", "confidence": "coverage gap",
        "state": "attachments / composer chips", "evidence": "screens/plus-menu-1280x720.png; screens/feed-1280x720.png; screens/plus-menu-model-1536x864.png",
        "what": "Plus-menu file/attachment entries and feed attachment labels are visible. Actual composer attachment chips (after selecting a file/image) were not captured: no file-picker automation in T-299.",
        "fix": "Use temp fixture/demo hook or controlled native file-picker flow on temp-home, no active root; capture chip state and remove action.",
        "owner": "room-ui", "follow_up": "unverified",
    },
    {
        "id": "VF-299-7", "severity": "P3", "status": "UNVERIFIED", "confidence": "known UX class / observation",
        "state": "composer long input / focus", "evidence": "screens/composer-long-1280x720.png; screens/composer-long-1536x864.png; screens/composer-long-narrow-960x720.png; screens/composer-single-1280x720.png",
        "what": "Long input auto-grows with internal scroll but shows only ~3 lines at 960x720/1280x720 (last visible line partially clipped); focus ring/caret was not conclusively captured in these screenshot-mode runs. Similar to known old VF-5; no regression verdict.",
        "fix": "Confirm caret/focus with interactive temp retest; consider slightly taller visible text area for >4 lines (subjective/owner-gated).",
        "owner": "room-ui", "follow_up": "subjective A/B / follow-up",
    },
]

report = {
    "id": f"UI-VISUAL-{STAMP}", "kind": "UI-VISUAL-AUDIT",
    "at": manifest["captured_at_utc"],
    "local": (datetime.fromisoformat(manifest["captured_at_utc"].replace("Z", "+00:00")) + timedelta(hours=3)).isoformat(),
    "task": "T-299",
    "ui_commit": "a40930bc", "ui_exe": manifest["exe"], "ui_exe_sha256": manifest["exe_sha256"],
    "result": "CAPTURED_WITH_FINDINGS",
    "scope": "Scheduled fresh UI-VISUAL after 17.12 UI changes: 26 temp-home in-app screenshots covering feed/composer/pending/live/error/archive/board/settings/usage/plus-menu/sessions/shortcuts; no /ask; active GUI/root/history not used as data.",
    "fixture": {
        "kind": "synthetic temp-home + minimal temp root, cache-ready room-ready; fake placeholder env (no real keys)",
        "base": "C:/111/herness-lab/temp-ui-t299 (temp only)",
        "readiness": "ok (matching synthetic fingerprint cache); bridge health read-only localhost 8790",
        "data": "7 synthetic history rows, 4 board tasks, 5 metrics rows, 3 main sessions (state) + project-2; no active data copied",
        "no_ask": True, "no_real_keys": True,
    },
    "screenshots_reviewed": reviewed,
    "screenshots_count": len(reviewed),
    "coverage": [
        "feed/chat: 1280x720, 1536x864, narrow 960x720",
        "composer: single line, 8-line long input at 1280/1536/960; focus/caret not conclusively proven",
        "pending: HERNESS_UI_DEMO_PENDING=1",
        "live/stream: HERNESS_UI_DEMO_LIVE=1 (existing demo hook; no real room /ask)",
        "error/retry: HERNESS_UI_DEMO_ERROR=1 banner + retry; feed has FAIL row with retry button",
        "details: attempt only; not opened; see VF-299-2",
        "archive: collapsed (button 'Показать архив'); expanded button text 'Скрыть архив' but archived rows not visible in viewport",
        "board: HERNESS_UI_BOARD_OPEN=completed; 1280/1536/960 sidebar view; see VF-299-4",
        "settings: 1280/1536/960 right panel",
        "usage: 1280/1536/960 right panel with synthetic metrics",
        "plus-menu: 1280 top + 1536 model-focused; attachments items visible, composer chips unverified",
        "sessions: history sidebar; only default session visible (VF-299-3)",
        "shortcuts focus-trap overlay: 1280x720",
    ],
    "findings": findings,
    "n_a": [
        "real live stream/TTFT from an actual room run (no /ask; demo hook only)",
        "native file picker / composer attachment chips",
        "real focused interactive clicks/CUA (temp screenshots inactive); Details click inconclusive",
        "real active GUI screenshot (not used); full WCAG/reader not claimed",
    ],
    "notes": "Created fresh temp-home screenshots after T-260/T-274 and focus-trap-related changes. Lead should inspect actual images; automated capture + room-ui spot review only. No active root/GUI/intake/history/keys writes by capture. One temp real-pointer probe for Details was attempted and active GUI PID 31092 was restored to normal (non-iconic) afterward; no process restart, history hash e5c10f37 unchanged. Temp fixture contains no real keys (dummy placeholders).",
    "limits": [
        "Synthetic fixture, not active owner data; readiness cache synthetic ok; bridge health is localhost read-only.",
        "No /ask and no LLM call; live/pending/error are existing demo hooks where used.",
        "Some interaction states (Details/attachments/focus/archive scroll/session list) unverified; findings marked unconfirmed where appropriate.",
        "No code fix performed; VF-299-1 needs separate room-ui fix task; subjective items for owner/A-B.",
    ],
}
(REP / f"UI-VISUAL-{STAMP}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

summary = f"""# UI-VISUAL-{STAMP} — summary (T-299)

**Result: CAPTURED_WITH_FINDINGS.** 26 fresh temp-home screenshots at 1280x720, 1536x864 and narrow 960x720; no `/ask`; no active GUI/root/history/keys used. UI exe sha256 `{manifest['exe_sha256']}` from current HEAD UI build (`a40930bc`). Temp fixture: synthetic history (7 rows), board (4 tasks), metrics (5 rows), sessions; matching readiness cache; no real keys.

**Coverage:** feed/chat ×3 sizes, composer single & long input ×3, pending, live (demo hook), error banner + retry, archive collapsed/expanded (button state only), board ×3, settings ×3, usage ×3, plus-menu ×2, sessions ×2, shortcuts/focus-trap overlay. **Not confirmed:** row Details opening by click, actual composer attachment chips, focus/caret, archived rows while expanded, additional sessions in list.

**Findings to triage**
- **VF-299-1 (P2, confirmed):** plus-menu at 1280×720 extends past the bottom edge; lower items clipped. Needs anchor-upward / max-height clamp follow-up.
- **VF-299-2 (P2, unconfirmed/possible):** temp screenshot-mode clicks did not expand row «Детали»; last image click-details-test5.png (see evidence lab/tasks/T-299-evidence). Could be inactive-window/harness focus, not confirmed product defect; needs real focused temp retest.
- **VF-299-3 (P3, unconfirmed):** sessions sidebar showed only default «Главная» although state had s2/s3; follow-up.
- **VF-299-4 (P3, observation):** board completed group not visible in 720px sidebar without scrolling; in-work card clipped at sidebar bottom.
- **VF-299-5 (P3, unverified):** archive expanded button changes to «Скрыть архив», but archived rows stay above bottom scroll viewport.
- **VF-299-6 (P3, unverified):** plus-menu attachment entries and feed file labels visible; composer attachment chips not captured.
- **VF-299-7 (P3, known class):** long composer shows ~3 lines with internal scroll; focus ring not conclusively captured; subjective/A-B.

**Artifacts:** lab/reports/UI-VISUAL-{STAMP}/screens/ (26 PNG), index.json, UI-VISUAL-{STAMP}.json, this summary; evidence lab/tasks/T-299-evidence/ (capture manifest, logs, fixture, click evidence). Lead visual review pending.
"""
(REP / f"UI-VISUAL-{STAMP}-summary.md").write_text(summary, encoding="utf-8")
(OUT / "README.md").write_text(summary, encoding="utf-8")
(EV / "capture-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "REPORT.md").write_text(summary, encoding="utf-8")
print(json.dumps({"stamp": STAMP, "out": str(OUT), "screens": len(index["screens"]),
                  "report": str(REP / f"UI-VISUAL-{STAMP}.json")}, ensure_ascii=False))
