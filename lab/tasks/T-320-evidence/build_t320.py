#!/usr/bin/env python3
"""T-320 coordination-surface concept evidence builder (static prototype; no deploy/network)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-320-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-320-COORDINATION-SURFACE-V1.md"
html = EV / "coordination-surface-v1.html"
png = EV / "prototype-v1.png"

questions = {
    "schema": "herness.t320-feedback.v1", "task": "T-320", "at": now, "status": "for owner feedback; prototype dialog does not save/send",
    "core": [
        {"id": "fb1", "question": "Какой экран вы бы открыли первым?", "options": ["Общий контур (три зоны)", "Моя работа", "Работа агента", "Диалог, как сейчас", "Затрудняюсь"]},
        {"id": "fb2", "question": "Что должно быть в центре?", "options": ["Общий результат и договорённость", "Мои задачи/решения", "Работа агента", "Лента диалога", "Другое / скажу в комментарии"]},
        {"id": "fb3", "question": "Где должен жить чат?", "options": ["Отдельная вкладка «Диалог»", "Боковая панель как сейчас", "Нижняя шторка на «Контуре»", "Не знаю"]},
        {"id": "fb4", "question": "Что убрать из первого экрана?", "options": ["Ничего, только перенести вглубь", "Ленту чата из центра", "Статусы комнаты/моста из шапки", "Датчики расхода/модель", "Несколько из этого (в комментарии)"]},
        {"id": "fb5", "question": "Что проверять первым в следующем макете?", "options": ["Приёмка результата и доказательства", "Моя работа и решения", "Работа агента и среда", "Переезд чата", "Другое / скажу в комментарии"]},
    ],
    "optional": [
        {"id": "fb6", "question": "Терминология «Ваша работа / Общий результат / Работа агента-посредника» понятна? Заменить «агент-посредник» на «herness» или другое слово?"},
        {"id": "fb7", "question": "Глубина среды агента: достаточно «что сделано/что дальше» или нужны живые действия/журнал прямо в «Работе агента»? Что никогда не должно попадать на первый экран?"},
    ],
    "how": "open HTML → «Фидбек v1 · 5 вопросов» or answer in chat/list; prototype does not save/send; answers become input to next iteration",
}
(EV / "feedback-questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-320-COORDINATION-SURFACE-V1", "task": "T-320", "status": "DESIGN / STATIC PROTOTYPE v1 for owner feedback; not implementation/deploy/new powers", "verdict": "PASS",
    "at": now,
    "authority": "D-122 plan §18 (living organism = owner↔agent-mediator collaboration; shared impact coordination); D-123 plan §19 (owner authorizes radical UI changes, will give feedback); T-320 board acceptance; herness-ui-rs README/DESIGN and current UI inspected read-only",
    "primary_doc": {"ref": "lab/reports/T-320-COORDINATION-SURFACE-V1.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "prototype": {"ref": "lab/tasks/T-320-evidence/coordination-surface-v1.html", "sha256": sha(html), "bytes": html.stat().st_size, "kind": "self-contained static HTML/CSS/JS; no network/backend/LLM/keys; synthetic data; tab switching; feedback dialog (demo only)"},
    "screenshot": {"ref": "lab/tasks/T-320-evidence/prototype-v1.png", "sha256": sha(png), "dimensions": "1440x900", "note": "first screen rendered headlessly from HTML; synthetic data"},
    "concept": {
        "idea": "three works — one agreement", "not_one_column_chat": True,
        "first_screen": "Общий контур: left Ваша работа (owner), center Общий результат (shared agreement/outcome/acceptance/evidence/handoff/cost/next), right Работа агента-посредника (environment/run/artifacts/boundary), bottom dock Диалог, feedback CTA",
        "screens": ["Общий контур (default)", "Моя работа (owner)", "Работа агента (mediator environment)", "Доказательства (requirements/evidence/cost)", "Диалог (chat as one channel)", "Архив/Диагностика/Настройки (subordinate)"],
        "zones": ["Ваша работа", "Общий результат", "Работа агента-посредника"],
        "owner_work": ["нужно ваше решение", "ваши обязательства", "ваша среда/личные заметки", "ваше время (факт для координации)"],
        "shared_outcome": ["один общий результат", "критерий приёмки/договорённость", "источники/артефакты", "handoff агент→владелец", "цена: владелец/агент/внешние", "что дальше", "QF hold/T-318 blocked reminder"],
        "agent_work": ["своя среда", "текущий прогон", "что сделано", "артефакты", "границы/наблюдение не пульт"],
        "chat": "one channel (tab), not default; messages/composer/attachments/model remain accessible; action details/usage/model/continuous demoted to agent/evidence/archive",
        "diagnostics": "Архив subordinate: settings/usage/schedule/modules/archive sessions/room/bridge/journal/errors",
    },
    "keep_move_drop": {
        "keep": ["chat capability/history/attachments/send", "action details/retry/errors", "tasks/board as commitments", "attachments/sessions/settings", "dark palette/reduced motion/accessibility"],
        "move": ["chat to Диалог tab", "action details to agent workbench/archive", "tasks/schedule to shared outcomes/owner work", "usage/cost to evidence + archive", "room/bridge status to header indicator + archive", "model/effort/continuous to dialog settings/agent mode/archive", "sessions/archive to archive"],
        "drop_from_primary": ["one-column chat as default", "inline details under every message", "always-visible token meters/model under composer", "duplicated status in header/feed", "sidebar tasks/history as primary navigation", "auto-minimize as primary mode"],
        "note": "drop = demote/remove from first layer, not delete capability; no code removed; UI untouched",
    },
    "smallest_prototype_now": {
        "built": "one self-contained HTML file + PNG screenshot; 6 switchable views; synthetic data; no network/backend/LLM/keys; no Rust/egui build; no active deploy/restart; current herness-ui / herness-ui-rs unchanged",
        "next_after_feedback": ["v2 static mock based on owner answers / 2-3 first-screen variants", "read-only map of existing state/tasks/journal/usage/health to cards; no new fields/powers; no data -> НЕТ ДАННЫХ/НЕ ИЗМЕРЕНО", "separate UI implementation slice in branch, read-only projection; active deploy only with active-guard + approval", "check screenshots/a11y/contrast/reduced motion/no network; QF hold/T-318 blocked stay"],
        "not_now": "no UI rewrite, no GUI/room/archive/active/root/history/keys, no deploy/restart, no new capabilities/powers, no real data connection",
    },
    "feedback_questions": {"core_count": 5, "optional_count": 2, "ref": "lab/tasks/T-320-evidence/feedback-questions.json", "core": ["which screen first", "what in center", "where chat lives", "what to remove from first screen", "what to validate first in next mock"], "optional": ["terminology/agent-mediator naming", "depth of agent workbench/what never on first screen"], "answers_via": "open HTML feedback dialog (demo only) or reply in chat/list; not saved/sent by prototype"},
    "owner_decisions": ["approve direction of three works + shared outcome + chat as channel, or request changes", "default landing screen", "chat placement", "what to drop from first screen", "priority for next static mock", "whether to authorize separate read-only UI implementation task later (active-guard for deploy)"],
    "risks": ["three columns density at 1280-1440; alternative B two zones, C full-width outcome + drawers", "owner work vs shared duplicates", "accept buttons are stubs/owner-only", "synthetic time/cost marked estimate/approx; no impact claims", "room/bridge status must stay visible enough if broken", "chat familiarity may matter", "no implementation/data mapping in T-320", "QF/D-122 no life/autonomy proof"],
    "not_claimed": ["not implementation", "not active deploy/restart", "no UI/runtime/code/state changes", "no new capabilities/powers/tools/network/keys/LLM/write/shell/agents/cells", "no active root/GUI/history", "no QF change/T-318 unlock", "no owner approval yet; proposal for feedback", "no measured impact; synthetic time/cost not evidence"],
    "limitations": "T-320 PASS for first concept/static prototype for owner feedback ONLY: concrete zones/screens, keep/move/drop, smallest feasible prototype now (static HTML+PNG), 5 core + 2 optional feedback questions, owner decisions/open tradeoffs. No implementation in herness-ui-rs or herness-ui, no active deploy/restart, no network/LLM/keys/active/root/GUI/history/new powers; QF hold T-317 NO-GO/BLOCKED and T-318 blocked unchanged. Prototype uses synthetic data (35 min/1h20/$0.42 estimated, not measured); no real data connection; accept buttons/demo only. herness-ui-rs README/DESIGN snapshot 15.12; current UI inspected read-only; no UI code changed. Next iteration only after owner feedback.",
}
(REP / "T-320-COORDINATION-SURFACE.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = f"""# T-320 — как смотреть прототип

Откройте [coordination-surface-v1.html](coordination-surface-v1.html) в браузере (локальный файл; сеть не нужна). Это статический макет v1 для фидбека владельца, синтетические данные, не реализация и не подключение к herness-ui/комнате.

- Первый экран — «Общий контур»: слева ваша работа, в центре общий результат/договорённость/handoff/цена, справа работа агента-посредника; чат — вкладка «Диалог» и нижний док.
- Вкладки слева: Контур · Моя работа · Агент · Доказательства · Диалог · Архив.
- Кнопка «Фидбек v1 · 5 вопросов» открывает вопросы; ответы НЕ сохраняются и НЕ отправляются (демо). Ответы можно дать в чате/списком.
- [prototype-v1.png](prototype-v1.png) — скриншот 1440×900.
- [feedback-questions.json](feedback-questions.json) — 5 основных + 2 дополнительных вопроса.
- Главный документ: [T-320-COORDINATION-SURFACE-V1.md](../../reports/T-320-COORDINATION-SURFACE-V1.md); машинное описание: [T-320-COORDINATION-SURFACE.json](../../reports/T-320-COORDINATION-SURFACE.json).

**Что можно менять радикально:** это только предложение; владелец решает зоны, первый экран, место чата и что убрать. QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются; никаких новых полномочий/деплоя/рестарта/сети/ключей/LLM.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-320 concept/static prototype for owner feedback only: report+evidence/PNG changed; no implementation/UI/runtime/code/state; no deploy/restart/GUI/active/root/history/keys/network/LLM/write/shell/new powers; QF hold/T-318 blocked unchanged; synthetic data only.\n", encoding="utf-8")
print(json.dumps({"at": now, "md_sha256": sha(doc), "html_sha256": sha(html), "png_sha256": sha(png), "report_json_sha256": sha(REP / "T-320-COORDINATION-SURFACE.json")}, ensure_ascii=False))
