#!/usr/bin/env python3
"""Generate the static 100-row dense task-list HTML (synthetic data; no implementation)."""
from __future__ import annotations
import html
from pathlib import Path

EV = Path(r"C:\111\herness\lab\tasks\T-323-evidence")

waiting = [
    ("Выбрать дату старта", "Нужно ваше решение: 12 или 19 января", "сегодня, 14:00", True),
    ("Подтвердить письмо клиенту", "Черновик готов; ждёт вашего «отправить»", "сегодня", True),
    ("Решить по риску в договоре", "Пункт 5.2: принять риск или исключить", "сегодня", True),
    ("Согласовать бюджет запуска", "Смета готова: 3 статьи расходов", "завтра", True),
    ("Выбрать подрядчика", "Два варианта: сроки и цена", "до чт", False),
    ("Одобрить текст анонса", "Черновик на 4 строки готов", "пт", False),
    ("Назначить ответственного", "Нужен человек за запуск", "пн", False),
]
accept = [
    ("Подготовить сводку по договору", "Готово: 1 стр., 4 условия, 2 риска", "сегодня", True),
    ("Собрать варианты письма", "Готово: 2 черновика", "сегодня", True),
    ("Проверить смету", "Готово: 3 статьи, 2 замечания", "сегодня", False),
    ("Сверстать план запуска", "Готово: 4 этапа, сроки", "завтра", False),
    ("Проверить список задач", "Готово: 100 задач, 15 в работе", "завтра", False),
    ("Согласовать дизайн-макет", "Готово: 2 экрана", "до чт", False),
    ("Проверить доступность", "Готово: 3 источника", "пт", False),
    ("Собрать вопросы клиенту", "Готово: 6 вопросов", "пн", False),
]
running = [
    ("Собрать план запуска", "Работает: 2 из 4 этапов", "сегодня"),
    ("Проверить договор", "Читает п. 8 и 9", "сегодня"),
    ("Подготовить смету", "Считает 3 статьи", "завтра"),
    ("Обновить чек-лист", "Готово 12 из 20 пунктов", "сегодня"),
    ("Собрать материалы для письма", "3 источника найдено", "завтра"),
]
objects = [
    "пункт 3.1", "пункт 3.2", "пункт 5.1", "пункт 5.2", "пункт 7.4", "пункт 8.1",
    "сроки поставки", "даты запуска", "список рисков", "смету запуска", "список задач",
    "план встречи", "вопросы клиенту", "текст письма", "ссылки на источники",
    "сводку по договору", "чек-лист запуска", "материалы для анонса", "доступы к папке", "список участников",
]
actions = ["Проверить", "Сверить", "Собрать", "Подготовить"]
summaries = ["Готово: проверено", "Готово: 1 источник", "Готово: 2 пункта", "Готово: 3 строки", "Готово: 1 файл", "Готово: без замечаний"]
done = []
for ai, act in enumerate(actions):
    for oi, obj in enumerate(objects):
        done.append((f"{act} {obj}", summaries[(ai * 3 + oi) % len(summaries)], "—"))
assert len(waiting) + len(accept) + len(running) + len(done) == 100

rows = []
rows += [("wait", "Ждёт вас", *x) for x in waiting]
rows += [("accept", "На приёмке", *x) for x in accept]
rows += [("run", "Выполняется", *x, False) for x in running]
rows += [("done", "Выполнена", *x, False) for x in done]
# sort: wait first, then acceptance; decision rows with urgent deadline first; other rows after
assert len(rows) == 100

def row_html(i, r):
    cls, label, title, summ, due, hot = r
    due_cls = " hot" if hot else ""
    return (
        f'<div class="drow {cls}-row" data-status="{cls}">'
        f'<span class="rnum">{i}</span>'
        f'<span class="rtitle">{html.escape(title)}</span>'
        f'<span class="rsum">{html.escape(summ)}</span>'
        f'<span class="rstat {cls}"><span class="sdot"></span>{label}</span>'
        f'<span class="rdue{due_cls}">{html.escape(due)}</span>'
        f'<span class="rarrow">→</span></div>'
    )

rows_html = "\n".join(row_html(i + 1, r) for i, r in enumerate(rows))
doc = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=1600, initial-scale=1">
<title>T-323 — плотный список 100 задач</title><link rel="stylesheet" href="v3.css"></head>
<body class="dense">
<header class="top">
  <div class="brand">herness <span>мои задачи</span></div>
  <div class="top-title"><b>Список задач</b></div>
  <div class="sample">ПРИМЕР · синтетические данные · 100 задач</div>
</header>
<main class="dense-main">
  <div class="dense-head">
    <div><h1>Мои задачи</h1><p class="sub">100 задач · сначала то, что требует вашего решения. В строке — название, короткий результат и статус.</p></div>
    <div class="count"><b>100</b><br>задач в списке</div>
  </div>
  <div class="toolbar">
    <span class="chip active">Требует решения · 15</span>
    <span class="chips">Все · 100</span>
    <span class="chips">Выполняется · 5</span>
    <span class="chips">На приёмке · 8</span>
    <span class="chips">Выполнено · 80</span>
    <span class="sortnote">Сортировка: требует решения → срок</span>
  </div>
  <div class="list">
    <div class="drow headrow"><span class="rnum">№</span><span>Задача</span><span>Краткий результат</span><span>Статус</span><span>Срок</span><span></span></div>
    {rows_html}
  </div>
  <footer class="qfoot densefoot">
    <div class="qfoot-title">Вопросы к вам</div>
    <div class="questions">
      <div class="question"><span class="qnum">1</span><span>Удобно ли, что задач 100, а каждая — одна строка?</span></div>
      <div class="question"><span class="qnum">2</span><span>Понятны ли статусы по цвету и короткой метке?</span></div>
      <div class="question"><span class="qnum">3</span><span>Что должно быть первым в списке: решение или срок?</span></div>
    </div>
  </footer>
</main>
</body></html>
"""
(EV / "screen-01-dense-tasks.html").write_text(doc, encoding="utf-8")
print("rows", len(rows), "html", len(doc))
