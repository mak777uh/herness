#!/usr/bin/env python3
"""T-323 UI v3 evidence/report builder (static only; no implementation/network)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-323-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-323-UI-V3-DENSE.md"
screens = [
    {"screen": 1, "title": "Мои задачи — плотный список 100 задач", "png": "01-dense-tasks.png", "html": "screen-01-dense-tasks.html", "dimensions": "1600x3050",
     "caption": "100 задач · сначала то, что требует вашего решения. В строке — название, короткий результат и статус.",
     "questions": ["Удобно ли, что задач 100, а каждая — одна строка?", "Понятны ли статусы по цвету и короткой метке?", "Что должно быть первым в списке: решение или срок?"],
     "contents": "100 compact 26px rows; statuses ждёт вас/на приёмке/выполняется/выполнена by color+dot+short label; filter/sort Требует решения first: 15 (7 ждёт вас + 8 на приёмке), then 5 выполняется, 80 выполнена; each row title + one-line result summary; filters Требует решения 15/Все 100/Выполняется 5/На приёмке 8/Выполнено 80; sort требует решения → срок; light pulse for выполняется in HTML source (static frame in PNG)"},
    {"screen": 2, "title": "Результат — коротко, подробности свёрнуты", "png": "02-result-short.png", "html": "screen-02-result-short.html", "dimensions": "1600x820",
     "caption": "Коротко — что сделано. Подробности и доказательства — ниже, по клику.",
     "questions": ["Понятно ли за несколько секунд, что сделано?", "Достаточно ли короткого описания или что-то важное потерялось?", "Удобно ли, что подробности и доказательства свёрнуты?"],
     "contents": "plain-language result in 2-3 lines; details <details> (task, criteria, what's inside) and evidence <details> (3 sources · 1 file) collapsed by default, expandable on click in HTML; one-click actions Принять / Нужна правка; next-step line"},
    {"screen": 3, "title": "Очередь решений — one-click/свой вариант/пакетно", "png": "03-decision-queue.png", "html": "screen-03-decision-queue.html", "dimensions": "1600x940",
     "caption": "Сначала то, где решение ждёт дольше и срок горит. Можно ответить сразу на все.",
     "questions": ["Понятно ли, почему задачи именно в таком порядке?", "Удобны ли готовые ответы в один клик и поле «свой вариант»?", "Хотите ли отвечать пакетно — раз в день или два?"],
     "contents": "«Пока вас не было» 8h summary: 23 done, 2 ready for acceptance, 4 decisions waiting; 4 decision items sorted by urgency with wait time: Срочно 9h / Сегодня 5h / До четверга 3h / Обычное 1h; each 2-3 one-click options + custom field «свой вариант»; bottom batch bar «Ответить разом · 4» with best-options checkbox; agent works 24/7; HTML options/batch buttons demo only"},
]
for s in screens:
    for k in ("png", "html"):
        p = EV / s[k]
        if not p.exists():
            raise SystemExit(f"missing {p}")
    s["png_sha256"] = sha(EV / s["png"])
    s["html_sha256"] = sha(EV / s["html"])

questions = {
    "schema": "herness.t323-feedback.v1", "task": "T-323", "at": now,
    "status": "static v3 screens for owner feedback; synthetic data; buttons/inputs demo only",
    "how": "show three PNGs; after each screen read only its 3 questions printed on PNG; record answers; do not ask architecture questions",
    "screens": [{"screen": s["screen"], "title": s["title"], "png": s["png"], "caption": s["caption"], "questions": s["questions"]} for s in screens],
    "synthetic_data": "all tasks/numbers/times/statuses/comments/while-away counts are invented example; badge «ПРИМЕР · синтетические данные» on every screen",
    "demo_only": "HTML buttons/options/custom fields are mock; no acceptance/sending/saving; PNG static",
}
(EV / "feedback-questions-v3.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "id": "T-323-UI-V3-DENSE", "task": "T-323", "status": "STATIC SCREENS v3 for owner feedback; not implementation/deploy/new powers", "verdict": "PASS",
    "at": now,
    "authority": "D-126 owner feedback on T-321/T-322: dense 100-task list with compact rows/status colors; short plain result with collapsed details; one-click/custom/batch decision queue sorted by urgency; agent 24/7 + what happened while away; D-124 focus tasks↔result↔goal; QF hold T-317 NO-GO/BLOCKED and T-318 blocked unchanged",
    "primary_doc": {"ref": "lab/reports/T-323-UI-V3-DENSE.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
    "screens": screens,
    "dense_list": {"rows": 100, "row_height_px": 26, "status_counts": {"ждёт вас": 7, "на приёмке": 8, "выполняется": 5, "выполнена": 80}, "requires_decision_first": 15, "sort": "требует решения → срок", "filters": ["Требует решения · 15", "Все · 100", "Выполняется · 5", "На приёмке · 8", "Выполнено · 80"], "tall_png_reason": "all 100 rows visible for audit; 1600x3050; not giant cards", "animation_note": "выполняется dot has subtle pulse via CSS in HTML source; PNG is a static frame"},
    "result_screen": {"short_plain_lines": "2-3 lines; no wall of text", "details_evidence_collapsed_by_default": True, "html_details_expand_on_click": True, "actions": ["Принять", "Нужна правка"], "buttons_demo_only": True},
    "decision_queue": {"sorted_by": "urgency/waiting time", "count": 4, "items": [{"title": "Выбрать дату старта", "urgency": "Срочно", "waited": "9 ч", "options": ["12 января", "19 января"]}, {"title": "Подтвердить письмо клиенту", "urgency": "Сегодня", "waited": "5 ч", "options": ["Отправить", "Доработать", "Показать ещё раз"]}, {"title": "Что сделать с риском в договоре", "urgency": "До четверга", "waited": "3 ч", "options": ["Принять риск", "Исключить пункт", "Спросить клиента"]}, {"title": "Опубликовать сводку по договору?", "urgency": "Обычное", "waited": "1 ч", "options": ["Опубликовать", "Не публиковать", "Позже"]}], "each_has_custom_field": True, "batch_panel": "Пакетный ответ · раз в день утром или вечером; checkbox подставить лучшие варианты; button Ответить разом · 4", "while_away": "Пока вас не было: 8 часов; 23 задачи выполнены; 2 результата готовы к приёмке; 4 решения ждут вас; агент работал 24/7", "buttons_demo_only": True},
    "constraints": {"synthetic_data": True, "static_only": True, "no_implementation": True, "no_deploy": True, "no_restart": True, "no_ui_runtime_state_changes": True, "no_network_llm_keys": True, "no_new_powers": True, "qf_hold": "T-317 NO-GO/BLOCKED 0/4; T-318 blocked unchanged", "agent_world_primary": False},
    "not_claimed": ["not implementation", "not active deploy/restart", "no owner approval", "no real tasks/results/goals/costs", "no impact/life/QF proof", "no new capabilities/tools/network/keys/LLM/write/shell/agents/cells/active"],
    "limitations": "T-323 PASS for static UI v3 screens only: 3 PNGs (1600x3050 dense 100-row task list; 1600x820 short result; 1600x940 decision queue) + captions + 3 short questions per screen printed in footer + HTML/CSS sources. Dense list: 100 compact 26px rows, statuses by dot/color/label (ждёт вас/на приёмке/выполняется/выполнена), one-line title+result, Требует решения first (15 rows: 7 ждёт вас + 8 на приёмке; then 5 выполняется, 80 выполнена), filters/sort. Result screen: plain 2-3 line summary, details/evidence <details> collapsed by default and expandable in HTML, one-click Accept/Needs fix; buttons demo only. Decision queue: 4 items sorted by urgency, 2-3 one-click options each + custom field, while-away block (8h, 23 done, 2 ready, 4 decisions), batch bar for twice-a-day review, agent 24/7 framing. No agent-world/tech noise primary. All synthetic data marked; no implementation/deploy/restart/UI/runtime/state changes/network/LLM/keys/write/shell/active/new powers/cells; QF hold T-317 NO-GO/BLOCKED 0/4 and T-318 blocked unchanged; owner approval not claimed. Pointer gate 0.",
}
(REP / "T-323-UI-V3-DENSE.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-323 — v3: плотный список, короткий результат, очередь решений

**3 PNG (synthetic data):**
1. [01-dense-tasks.png](01-dense-tasks.png) — 1600×3050, **100 задач** компактными строками: статус цветом/точкой/меткой, название + одна строка результата; «Требует решения · 15» первыми (7 ждёт вас + 8 на приёмке), затем 5 выполняется и 80 выполнена.
2. [02-result-short.png](02-result-short.png) — 1600×820: результат простым языком в 2–3 строки; «Подробности» и «Доказательства» свёрнуты по умолчанию (в HTML раскрываются по клику); Принять / Нужна правка в один клик.
3. [03-decision-queue.png](03-decision-queue.png) — 1600×940: «Пока вас не было» (8 ч, 23 задачи, 2 результата, 4 решения), очередь по срочности, у каждого 2–3 варианта в один клик + «свой вариант», пакетный ответ раз в день/два.

**Вопросы к вам** — по 3 на каждом PNG (в нижней плашке), также [feedback-questions-v3.json](feedback-questions-v3.json). Смотреть PNG по порядку, читать только вопросы под экраном, записывать ответы.

Исходники HTML/CSS: screen-01-dense-tasks.html, screen-02-result-short.html, screen-03-decision-queue.html, v3.css — локальные, без сети. `screen-01` сгенерирован make_dense_screen.py.

**Синтетика/статика:** все данные вымышленные, бейдж «ПРИМЕР · синтетические данные» на каждом экране; кнопки/поля в HTML — демо-заглушки, ничего не отправляют; PNG — изображения. Никакой реализации/деплоя/рестарта/изменений UI/runtime/сети/LLM/ключей/новых полномочий; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются. Без agent-world/технического шума.

Главный документ: [T-323-UI-V3-DENSE.md](../../reports/T-323-UI-V3-DENSE.md) · [JSON](../../reports/T-323-UI-V3-DENSE.json).
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-323 static UI v3 screens only: 3 PNG + HTML/CSS sources/report/evidence; synthetic data marked; no implementation/deploy/restart/UI/runtime/state/network/LLM/keys/active/write/shell/new powers; no agent-world primary; QF hold T-317 NO-GO/T-318 blocked unchanged.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-323-UI-V3-DENSE.json"), "png_sha256": {s["png"]: s["png_sha256"] for s in screens}}, ensure_ascii=False))
