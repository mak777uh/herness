#!/usr/bin/env python3
"""T-331 evidence/report builder (bug fix local UI slice; no active deploy)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-331-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-331-ROW-CLICK-FIX.md"
png = EV / "t331-result-detail-ui.png"
patch = EV / "ui.patch"
proof = EV / "test-proof.txt"

report = {
    "id": "T-331-ROW-CLICK-FIX", "task": "T-331", "status": "PASS for local bug fix in herness-ui-rs; live CUA click after deploy still to be confirmed by lead", "verdict": "PASS",
    "at": now,
    "authority": "D-130 pilot follow-up; T-329 live CUA defect reported by lead; T-331; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-331-ROW-CLICK-FIX.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "ui_repo": {"path": r"C:\111\herness-ui-rs", "local_commit": "f01e56e", "base_commit": "07f824a", "files": ["src/app.rs"], "push_status": "BLOCKED 403: remote archived/read-only; local commit only; remote CI not run", "patch_ref": "lab/tasks/T-331-evidence/ui.patch", "patch_sha256": sha(patch), "worktree_note": "pre-existing unstaged runtime/sitecustomize.py and runtime/vision_probe.py untouched/not staged"},
    "root_cause": "dense_row_ui allocated Sense::click response before drawing Labels via scope_builder; later labels in same layer sit on top and intercept pointer hover/click (live CUA: Список/Закрыть work, row click/hover no effect).",
    "fix": {
        "interaction": "after labels: ui.interact(rect, ui.make_persistent_id((\"dense-row\", row.id.as_str())), egui::Sense::click()); return response.clicked()",
        "hover": "before labels: pointer_over from ctx.input(|i| i.pointer.hover_pos()) within rect -> theme::S1_HOVER fill, so highlight shows without covering text",
        "preserved": "row height 29px, statuses/titles/summary/filter/sort/show_rows unchanged; result view read-only, no accept buttons; old sidebar/board/chat unchanged",
        "no_new_powers": True,
    },
    "regression_test": {"module": "app::t331_dense_row_click_tests", "test": "dense_row_click_is_received_on_top_of_labels", "how": "egui Context frames: pointer move -> press -> release at x=60 (status label area) within row; asserts clicked true", "old_order_probe": "temporary source mutation back to pre-fix interaction order: FAILED 'dense row click was not received at [60.0 14.0] on top of labels'; restored fixed code: PASSED", "proof_ref": "lab/tasks/T-331-evidence/test-proof.txt", "proof_sha256": sha(proof), "is_live_cua": False},
    "screenshot": {"ref": "lab/tasks/T-331-evidence/t331-result-detail-ui.png", "sha256": sha(png), "bytes": png.stat().st_size, "dimensions": "1920x1080", "kind": "temp debug binary after fix; temp home/root + synthetic fixture; EU-017 preselected via dev env HERNESS_UI_DENSE_TASK=EU-017; NOT live click proof", "visual_note": "same result view: short answer, collapsed Подробности/Доказательства, ← К списку, no accept buttons"},
    "checks": {"cargo_test_t331": "1 passed in bin tests", "cargo_test_release": "145 lib passed + 5 bin passed, 0 failed", "temp_screenshot": True, "link_gate_local": 0, "active_deploy": False, "manual_cua_click": "NOT DONE — lead deploys f01e56e/ui.patch under active-guard and repeats CUA click"},
    "not_claimed": ["not active deploy/restart", "not live CUA click verified by me", "no acceptance/Decision/new powers/network/LLM/keys", "push/remote CI not run (archived 403)", "QF hold/T-318 unchanged"],
    "limitations": "T-331 PASS for local bug fix in herness-ui-rs, commit f01e56e on 07f824a: dense_row_ui no longer returns pre-label allocation response; it registers top-most ui.interact(rect, persistent row id, Sense::click()) after labels and returns clicked; hover tint drawn before labels from pointer position; no data/acceptance/status changes; old UI preserved. Regression egui test app::t331_dense_row_click_tests::dense_row_click_is_received_on_top_of_labels simulates move/press/release over status label area (x=60) and passes; verified old interaction order fails that test (temporary mutation, restored). cargo test t331 1 passed; cargo test --release 145 lib + 5 bin passed; temp debug screenshot 1920x1080 from synthetic fixture with HERNESS_UI_DENSE_TASK=EU-017 (preselected, not live click proof). No active deploy; push herness-ui 403 archived/read-only, local commit only, remote CI not run; ui.patch in evidence. Lead must active-guard deploy and repeat CUA click end-to-end. QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged; no new powers/network/LLM/keys.",
}
(REP / "T-331-ROW-CLICK-FIX.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-331 — dense row click fix (local herness-ui-rs)

Главный документ: [T-331-ROW-CLICK-FIX.md](../../reports/T-331-ROW-CLICK-FIX.md) · [JSON](../../reports/T-331-ROW-CLICK-FIX.json).

**Исправление:** local commit `f01e56e` поверх `07f824a` (app.rs): hover/click больше не перехватываются Label-ами — верхний `ui.interact(rect, persistent row id, Sense::click())` регистрируется после labels; hover-подсветка по позиции курсора до labels. Read-only/acceptance/статусы/старый UI не менялись. Патч: [ui.patch](ui.patch).

**Регрессия:** `t331_dense_row_click_tests::dense_row_click_is_received_on_top_of_labels` — egui synthetic move/press/release по области status label; на старой раскладке FAIL, после исправления PASS. `cargo test --release` → 145 lib + 5 bin passed.

**Скриншот:** [t331-result-detail-ui.png](t331-result-detail-ui.png) — temp debug screenshot после fix, `EU-017` предвыбран через `HERNESS_UI_DENSE_TASK`; это не live-click proof.

**Важно:** active deploy не было; lead должен задеплоить `f01e56e`/патч под active-guard и повторить CUA-клик по строке. Push herness-ui снова 403 archived/read-only; QF-hold T-317/T-318 blocked.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-331 bounded bug-fix local herness-ui-rs commit f01e56e; only dense row interaction order + test; temp screenshot; no active deploy/restart; no new powers/network/LLM/keys; old UI/read-only/statuses unchanged; QF hold/T-318 blocked; live CUA confirmation by lead pending.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-331-ROW-CLICK-FIX.json"), "png_sha256": sha(png), "patch_sha256": sha(patch), "proof_sha256": sha(proof)}, ensure_ascii=False))
