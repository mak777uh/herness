#!/usr/bin/env python3
"""T-322 UI variant boards: index/report/evidence builder (static only)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-322-evidence"
REP = ROOT / "lab" / "reports"
now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

doc = REP / "T-322-UI-VARIANT-BOARDS.md"

boards = [
    {"letter": "A", "title": "Задачи и статусы", "png": "A-tasks-statuses.png", "html": "board-A-tasks.html", "question": "В каком виде вам удобнее видеть очередь задач: A1 / A2 / A3 / A4?",
     "variants": [
        {"code": "A1", "name": "Канбан-колонки", "diff": "Три колонки по статусам — видно всю очередь целиком."},
        {"code": "A2", "name": "Фокус-инбокс", "diff": "Один список по приоритету: сверху — что требует вас, остальное ниже."},
        {"code": "A3", "name": "Лента по времени", "diff": "Задачи на оси сроков — видно, что и когда наступит."},
        {"code": "A4", "name": "Компактный список", "diff": "Строки-таблица: больше задач на экране, статус и переход рядом."},
     ]},
    {"letter": "B", "title": "Задача → результат", "png": "B-task-result.png", "html": "board-B-task-result.html", "question": "Какая подача «задача → результат» понятнее: B1 / B2 / B3 / B4?",
     "variants": [
        {"code": "B1", "name": "Две колонки", "diff": "Слева условие и критерий, справа результат, доказательства и кнопки."},
        {"code": "B2", "name": "Сначала результат", "diff": "Одна страница: результат крупно сверху, условие и критерии — под ним."},
        {"code": "B3", "name": "Сравнение по критериям", "diff": "Строка = критерий; рядом — что именно дал агент и зачёт/вопрос."},
        {"code": "B4", "name": "Коротко + доказательства", "diff": "Результат, доказательства и следующий шаг; условие — свёрнуто."},
     ]},
    {"letter": "C", "title": "Приёмка и решение", "png": "C-acceptance-decision.png", "html": "board-C-decision.html", "question": "Как вы хотите принимать результат: C1 / C2 / C3 / C4?",
     "variants": [
        {"code": "C1", "name": "Два больших действия", "diff": "Результат и две крупные кнопки: всё внимание на «Принять / Нужна правка»."},
        {"code": "C2", "name": "Чек-лист перед решением", "diff": "Сначала отметки по каждому критерию, потом — кнопки решения."},
        {"code": "C3", "name": "Переключатель решения", "diff": "Один сегментированный выбор: принять / правка / позже — плюс причина."},
        {"code": "C4", "name": "Обратная связь — главное поле", "diff": "Большое поле «что изменить» и понятная отправка; принять — рядом."},
     ]},
    {"letter": "D", "title": "Общее движение к цели", "png": "D-goal-movement.png", "html": "board-D-goal.html", "question": "Как удобнее видеть путь к цели: D1 / D2 / D3 / D4?",
     "variants": [
        {"code": "D1", "name": "Карточки этапов", "diff": "Путь как ряд вех: что готово, что сейчас, что дальше."},
        {"code": "D2", "name": "Вертикальная дорога", "diff": "Последовательность сверху вниз: где мы и что уже позади."},
        {"code": "D3", "name": "Шаги: вы → агент", "diff": "Две роли и передача: что делает владелец, что отдаёт агент."},
        {"code": "D4", "name": "Фокус: только следующий шаг", "diff": "Максимально коротко: затык, действие владельца, что даст агент."},
     ]},
    {"letter": "E", "title": "Доказательства и следующий шаг", "png": "E-evidence-nextstep.png", "html": "board-E-evidence.html", "question": "Сколько доказательств держать на виду: E1 / E2 / E3 / E4?",
     "variants": [
        {"code": "E1", "name": "Компактный чип", "diff": "Доказательства — маленький чип-ссылка; следующий шаг — одной строкой."},
        {"code": "E2", "name": "Раскрываемая панель", "diff": "Доказательства открываются по ссылке, когда владелец хочет проверить."},
        {"code": "E3", "name": "Утверждение → источник", "diff": "Каждое ключевое утверждение стоит рядом со своим источником."},
        {"code": "E4", "name": "Чек-лист доказательств", "diff": "Список «что должно быть подтверждено» + ссылка и следующий шаг."},
     ]},
    {"letter": "F", "title": "Чат и комментарии", "png": "F-chat-comments.png", "html": "board-F-chat.html", "question": "Где должно жить обсуждение: F1 / F2 / F3 / F4?",
     "variants": [
        {"code": "F1", "name": "Отдельная вкладка", "diff": "«Обсуждение» — одна из вкладок результата; не отвлекает, пока не нужна."},
        {"code": "F2", "name": "Комментарии под результатом", "diff": "Ветка обсуждения прямо под карточкой: видно, к чему относится."},
        {"code": "F3", "name": "Строка вопроса", "diff": "Минимум места: тонкая строка «спросить / уточнить» под результатом."},
        {"code": "F4", "name": "Боковая панель", "diff": "Результат слева, комментарии — в выезжающей панели справа."},
     ]},
]

for b in boards:
    for key in ("png", "html"):
        p = EV / b[key]
        if not p.exists():
            raise SystemExit(f"missing {p}")
    b["png_sha256"] = sha(EV / b["png"])
    b["html_sha256"] = sha(EV / b["html"])

index = {"schema": "herness.t322-variant-boards.index.v1", "task": "T-322", "at": now,
         "status": "static option boards for owner selection; synthetic data; not implementation/deploy/new powers",
         "authority": "D-125 owner request: many UI functional-chunk variants on boards, owner picks; D-124 focus owner tasks↔agent result↔goal; no agent-world primary view; QF hold T-317/T-318 blocked unchanged",
         "dimensions": "1600x1320", "boards": 6, "variants_per_board": 4, "total_variants": 24,
         "how_to_choose": "owner names codes, e.g. A2, B1, C1, D4, E1, F3; may choose several or none per board; then assemble selected chunks into next full mock (separate iteration)",
         "scenario": {"task": "Подготовить сводку по договору", "result": "1 страница, 4 условия, 2 риска, ссылки на п. 3.1, 5.2, 7.4", "goal": "Запустить обновлённый продукт к 15 января", "bottleneck": "Дата старта"},
         "boards": boards}
(EV / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {"id": "T-322-UI-VARIANT-BOARDS", "task": "T-322", "status": "STATIC OPTION BOARDS for owner selection; not implementation/deploy/new powers", "verdict": "PASS",
          "at": now, "authority": index["authority"],
          "primary_doc": {"ref": "lab/reports/T-322-UI-VARIANT-BOARDS.md", "sha256": sha(doc), "bytes": doc.stat().st_size},
          "index": {"ref": "lab/tasks/T-322-evidence/index.json", "sha256": sha(EV / "index.json")},
          "boards": [{"letter": b["letter"], "title": b["title"], "png": "lab/tasks/T-322-evidence/" + b["png"], "png_sha256": b["png_sha256"], "html": "lab/tasks/T-322-evidence/" + b["html"], "html_sha256": b["html_sha256"], "question": b["question"], "variants": b["variants"]} for b in boards],
          "constraints": {"synthetic_data": True, "static_only": True, "no_implementation": True, "no_deploy": True, "no_restart": True, "no_network_llm_keys": True, "no_new_powers": True, "qf_hold": "T-317 NO-GO/BLOCKED 0/4; T-318 blocked unchanged", "agent_world_primary": False},
          "not_claimed": ["not final design or owner approval", "not implemented/active deploy", "no real tasks/results/goals/costs", "no impact/life/QF proof", "no new capabilities/network/keys/LLM/write/shell/active/agents/cells"],
          "limitations": "T-322 PASS: 6 static PNG boards (1600x1320 each), 4 labelled variants per board (A1–A4, B1–B4, C1–C4, D1–D4, E1–E4, F1–F4 = 24), short caption/difference per variant, optional one question per board. Focus owner tasks↔agent result↔goal; no agent-world/environment/technical primary view. All synthetic data explicitly marked; static HTML sources/PNG only; no implementation/deploy/restart/UI/runtime/state/network/LLM/keys/write/shell/active/new powers; QF hold T-317 and T-318 blocked unchanged. Owner chooses by codes; next full mock/iteration separate. No real acceptance/clicks."}
(REP / "T-322-UI-VARIANT-BOARDS.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

readme = """# T-322 — 6 полотен вариантов интерфейса

Открывайте PNG по одному; на каждом полотне 4 пронумерованных варианта (A1–A4, B1–B4, …) с короткой подписью, чем отличаются. Владелец выбирает коды (можно несколько или «ни один»). Все данные синтетические; это не реализация и не deploy.

| Код | Полотно | PNG | Вопрос по полотну |
|---|---|---|---|
| A | Задачи и статусы | [A-tasks-statuses.png](A-tasks-statuses.png) | В каком виде удобнее видеть очередь задач? |
| B | Задача → результат | [B-task-result.png](B-task-result.png) | Какая подача «задача → результат» понятнее? |
| C | Приёмка и решение | [C-acceptance-decision.png](C-acceptance-decision.png) | Как вы хотите принимать результат? |
| D | Общее движение к цели | [D-goal-movement.png](D-goal-movement.png) | Как удобнее видеть путь к цели? |
| E | Доказательства и следующий шаг | [E-evidence-nextstep.png](E-evidence-nextstep.png) | Сколько доказательств держать на виду? |
| F | Чат и комментарии | [F-chat-comments.png](F-chat-comments.png) | Где должно жить обсуждение? |

Машиночитаемый индекс всех 24 вариантов: [index.json](index.json). Исходники HTML/CSS: board-*.html, boards-v1.css (локально, без сети). Главный документ: [T-322-UI-VARIANT-BOARDS.md](../../reports/T-322-UI-VARIANT-BOARDS.md) · [JSON](../../reports/T-322-UI-VARIANT-BOARDS.json).

Синтетика: пример задачи «Подготовить сводку по договору», цель «Запустить обновлённый продукт к 15 января», затык «Дата старта». Бейдж «ПРИМЕР · синтетические данные» на каждом полотне. Никаких новых полномочий/сети/LLM/ключей/деплоя/рестарта/изменений UI или runtime; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются.
"""
(EV / "README.md").write_text(readme, encoding="utf-8")
(EV / "scope-check.txt").write_text("T-322 static option boards only: 6 PNG + HTML sources/index/report/evidence; synthetic data marked; no implementation/deploy/restart/UI/runtime/state/network/LLM/keys/active/write/shell/new powers; no agent-world primary view; QF hold T-317 NO-GO/T-318 blocked unchanged.\n", encoding="utf-8")
print(json.dumps({"at": now, "doc_sha256": sha(doc), "report_json_sha256": sha(REP / "T-322-UI-VARIANT-BOARDS.json"), "index_sha256": sha(EV / "index.json"), "png_sha256": {b["png"]: b["png_sha256"] for b in boards}}, ensure_ascii=False))
