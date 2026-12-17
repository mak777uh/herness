#!/usr/bin/env python3
"""T-321 UI v2 evidence builder: contact sheet + report JSON + questions (static prototype only)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-321-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-321-UI-V2-SIMPLIFIED.md"
shots = [
    ("01-my-tasks.png", "Экран 1 — Мои задачи", "ждёт меня / у агента / на приёмке · ссылка на результат"),
    ("02-task-result.png", "Экран 2 — Задача → результат", "условие · критерий · результат · доказательства · Принять / Нужна правка · следующий шаг"),
    ("03-goal.png", "Экран 3 — Цель", "этапы · что дальше у владельца · что дальше даёт агент · где затык"),
]
for f, _, _ in shots:
    p = EV / f
    if not p.exists():
        raise SystemExit(f"missing {p}")

# Contact sheet: 3 screens stacked, clearly labelled, readable at 1200px width.
W = 1200
img_w = W
scale = img_w / 1600
img_h = int(1000 * scale)
label_h = 54
gap = 18
margin = 24
total_h = margin + sum(label_h + img_h + (gap if i < 2 else 0) for i in range(3)) + margin
sheet = Image.new("RGB", (W, total_h), "#f6f2e8")
d = ImageDraw.Draw(sheet)
font_b = ImageFont.truetype(r"C:\Windows\Fonts\seguisb.ttf", 23)
font_s = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 15)
y = margin
for i, (f, title, sub) in enumerate(shots):
    d.rectangle([margin, y, W - margin, y + label_h - 8], fill="#eef2eb")
    d.text((margin + 12, y + 7), title, fill="#1e2b25", font=font_b)
    tw = d.textlength(title, font=font_b)
    d.text((margin + 28 + tw, y + 17), sub, fill="#64716a", font=font_s)
    y += label_h
    im = Image.open(EV / f).convert("RGB").resize((img_w - 2 * margin, img_h), Image.LANCZOS)
    sheet.paste(im, (margin, y))
    d.rectangle([margin, y, W - margin - 1, y + img_h - 1], outline="#ded9cc", width=1)
    y += img_h + gap
sheet.save(EV / "contact-sheet-v2.png", "PNG")

questions = {
    "schema": "herness.t321-feedback.v1", "task": "T-321", "at": now, "status": "static mock v2 for owner feedback; buttons/links demo only; synthetic data",
    "how": "show three PNGs in order (or contact sheet); after each screen read only its 1-3 printed questions; record short answers; do not ask architecture questions",
    "screens": [
        {"screen": 1, "title": "Мои задачи", "png": "01-my-tasks.png", "caption": "Что сейчас ждёт вашего решения, что делает агент и что уже готово к вашей проверке.",
         "questions": ["Понятно ли, что значит каждый статус?", "Хотите видеть здесь свои задачи или только результаты агента?", "Чего не хватает, чтобы быстро понять, чей сейчас ход?"]},
        {"screen": 2, "title": "Задача → результат", "png": "02-task-result.png", "caption": "Что нужно было сделать, что получилось и что решить вам.",
         "questions": ["Достаточно ли этого, чтобы принять решение?", "Понятен ли критерий приёмки?", "Чего не хватает, чтобы нажать «Принять»?"]},
        {"screen": 3, "title": "Цель", "png": "03-goal.png", "caption": "Куда мы движемся вместе и кто делает следующий шаг.",
         "questions": ["Понятно, где сейчас затык?", "Понятно, что дальше делаете вы, а что — агент?", "Эти этапы и сроки похожи на правду?"]},
    ],
    "synthetic_data": "all names/tasks/dates/numbers/evidence are invented example; badge «ПРИМЕР · синтетические данные» on each screen; not owner/room real data",
    "demo_only": "buttons Принять/Нужна правка show toast not sent; evidence link expands/collapses a synthetic example in HTML; PNG is static",
}
(EV / "feedback-questions-v2.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-321-UI-V2-SIMPLIFIED", "task": "T-321", "status": "DESIGN / STATIC SCREENS v2 for owner feedback; not implementation/deploy/new powers", "verdict": "PASS",
    "at": now,
    "authority": "D-124 owner feedback on T-320: remove agent-world primary view; focus on junction of owner tasks and agent results + shared movement to goal; D-122/D-123; QF hold T-317 NO-GO/BLOCKED and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-321-UI-V2-SIMPLIFIED.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "screens": [
        {"ref": "lab/tasks/T-321-evidence/01-my-tasks.png", "sha256": sha(EV / "01-my-tasks.png"), "dimensions": "1600x1000", "title": "Мои задачи", "caption": "Что сейчас ждёт вашего решения, что делает агент и что уже готово к вашей проверке.", "questions": questions["screens"][0]["questions"], "contents": "status columns Ждёт меня / У агента / На приёмке; 3 synthetic owner tasks with status, short context, link «Открыть результат →»"},
        {"ref": "lab/tasks/T-321-evidence/02-task-result.png", "sha256": sha(EV / "02-task-result.png"), "dimensions": "1600x1000", "title": "Задача → результат", "caption": "Что нужно было сделать, что получилось и что решить вам.", "questions": questions["screens"][1]["questions"], "contents": "task statement, 3 acceptance criteria, concise agent result, evidence link (3 sources/1 file), Принять / Нужна правка buttons, next step"},
        {"ref": "lab/tasks/T-321-evidence/03-goal.png", "sha256": sha(EV / "03-goal.png"), "dimensions": "1600x1000", "title": "Цель", "caption": "Куда мы движемся вместе и кто делает следующий шаг.", "questions": questions["screens"][2]["questions"], "contents": "goal «Запустить обновлённый продукт к 15 января», 4 stages, bottleneck «Дата старта», owner next step, agent next delivery"},
    ],
    "contact_sheet": {"ref": "lab/tasks/T-321-evidence/contact-sheet-v2.png", "sha256": sha(EV / "contact-sheet-v2.png"), "note": "optional 3-screen stacked contact sheet, labelled"},
    "removed_from_primary": ["agent-environment/agent-mediator column", "agent workbench/run screen", "room/bridge/technical/diagnostic noise", "archive/settings", "long metrics/time/cost blocks", "five abstract questions", "side rail with 6 zones"],
    "synthetic_data": True, "demo_buttons": "Принять/Нужна правка only show demo toast; evidence link expands synthetic example; no real state",
    "feedback_guide": {"order": ["01-my-tasks.png", "02-task-result.png", "03-goal.png"], "per_screen_questions": 3, "questions_source": "printed in footer of each PNG; feedback-questions-v2.json", "how": "show PNGs, ask only 1-3 printed questions, record answers, iterate; owner approval not claimed"},
    "constraints": {"no_implementation": True, "no_deploy": True, "no_restart": True, "no_ui_code_changes": True, "no_network_llm_keys": True, "no_write_shell_active_new_powers": True, "qf_hold": "T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged"},
    "not_claimed": ["not implementation", "not active deploy/restart", "no current UI/runtime/state changes", "no owner approval", "no real tasks/results/goals/costs", "no impact/life/QF proof", "no new capabilities/tools/network/keys/LLM/write/shell/agents/cells/active"],
    "limitations": "T-321 PASS for simplified v2 static screens only. Three 1600x1000 PNGs + optional contact sheet + 1-3 simple questions per screen printed on PNG; no agent-world primary view, no agent environment/technical noise. Synthetic data explicitly marked (badge on each screen); buttons/demo link in HTML not real. No implementation/deploy/restart/UI/runtime changes/network/LLM/keys/active/new powers; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked remain. Current herness-ui/herness-ui-rs not modified. T-320 stays history; no owner approval yet; feedback loop ready.",
}
(REP / "T-321-UI-V2-SIMPLIFIED.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = f"""# T-321 — v2: три простых экрана для фидбека

**Смотреть по порядку (1600×1000 PNG):**
1. [01-my-tasks.png](01-my-tasks.png) — «Мои задачи»: Ждёт меня / У агента / На приёмке, у каждой задачи ссылка «Открыть результат →».
2. [02-task-result.png](02-task-result.png) — «Задача → результат»: задача, критерий приёмки, краткий результат, доказательства, Принять / Нужна правка, следующий шаг.
3. [03-goal.png](03-goal.png) — «Цель»: этапы, что дальше делает владелец, что дальше даёт агент, где сейчас затык.

Общий контакт-лист (опционально): [contact-sheet-v2.png](contact-sheet-v2.png). Исходники HTML: screen-01-my-tasks.html, screen-02-task-result.html, screen-03-goal.html (+ v2.css) — локальные, без сети.

**Вопросы — на самом низу каждого PNG**, по 3 простых вопроса на экран; также [feedback-questions-v2.json](feedback-questions-v2.json). Показывать владельцу по одному экрану, читать только его вопросы, записывать ответы. Не спрашивать про архитектуру/код/инфраструктуру.

**Синтетика:** все имена, задачи, сроки, цифры и доказательства — вымышленный пример; бейдж «ПРИМЕР · синтетические данные» на каждом экране. Кнопки в HTML только показывают демо-тост; ссылка «Доказательства» раскрывает пример. Реальных данных/отправки/приёмки нет.

**Ограничения:** только статические экраны для фидбека; не реализация, не deploy/restart, не изменение herness-ui/его кода/runtime, не новые полномочия/сеть/ключи/LLM. QF hold (T-317 NO-GO/BLOCKED 0/4) и T-318 blocked сохраняются. T-320 остаётся историей.

Главный документ: [T-321-UI-V2-SIMPLIFIED.md](../../reports/T-321-UI-V2-SIMPLIFIED.md) · [JSON](../../reports/T-321-UI-V2-SIMPLIFIED.json).
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-321 simplified v2 static screens for feedback only: 3 PNG + contact sheet + report/evidence; synthetic data explicitly marked; no implementation/deploy/restart/UI/runtime/code/state/network/LLM/keys/active/new powers; no agent-world primary view; QF hold T-317 NO-GO/T-318 blocked unchanged.\n", encoding="utf-8")
print(json.dumps({"at": now, "md_sha256": sha(doc), "report_json_sha256": sha(REP / "T-321-UI-V2-SIMPLIFIED.json"), "contact_sheet_sha256": sha(EV / "contact-sheet-v2.png"), "screens": {f: sha(EV / f) for f, _, _ in shots}}, ensure_ascii=False))
