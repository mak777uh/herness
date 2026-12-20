# T-643 — fix target_score punctuation/case/whitespace normalization (executor-research)

Дата: 2026-12-20. Verdict: **PASS** — pure helper only, offline tests **11/11 OK** (10 прежних + 1 новый регресс), live/DXGI/Tk не запускались.

## Что исправлено (`tools/av_shell_attention.py`)
- Добавлен `_vocab_key(s)`: `normalize_text` (collapse whitespace) → `casefold()` → `strip('.,:;!?|')`.
- `target_score(s, own_allowed_vocab)`: `ok = _vocab_key(s) in {_vocab_key(v) for v in own_allowed_vocab}` — нормализация **ОБЕИХ сторон**; `raw` по-прежнему `normalize_text(s)` (оригинальный регистр/пунктуация после сжатия пробелов, для ревью); пустой/None vocab → False; `None` в тексте трактуется как пустая строка.
- Поведение: «Export saved.» ↔ «export saved» ↔ «  export   saved..,» → True; «Waiting for export...» ↔ «waiting FOR export» → True; «Готово!» ↔ «готово!!!» → True; «Export failed.» / «Waiting for import...» → False.
- Прежние ожидания в `test_target_score_and_normalize_text` обновлены под исправленный контракт (ранее фиксировали quirk); добавлен `test_target_score_regression_trailing_punctuation_vocab` (словарные записи с хвостовой пунктуацией, case-fold, whitespace, кириллица, негативы).

## Сопутствующее наблюдение (важно, честно)
- Во время этой задачи `tools/av_shell_attention.py` был параллельно изменён другим процессом (lead/round): `policy_B`/`policy_C` начали валидировать выровненные неотрицательные тайлы и классифицировать пересечение target∩tick как `unknown`. Мои прежние ожидания в `test_policy_B_filters_to_target_only` и `test_policy_C_classifies_target_background_unknown_overlap` перестали соответствовать — тесты обновлены под фактическую новую семантику (policy_B: невыровненные/отрицательные → ValueError; policy_C: клетка, пересекающая и target, и tick → unknown; (704,0) → background). Я **не** менял policy_B/C — это чужие правки.

## Evidence
- `python tests/test_t636_attention_policy.py` → `lab/tasks/T-636-evidence/unittest-t636-policy.log` (копия `lab/tasks/T-643-evidence/unittest-t643-policy.log`): **Ran 11 tests — OK**.
- Док-заметка добавлена в `docs/nexus/AV-SHELL-PILOT-R0.md` (раздел T-643 fix).

## Границы
- Pure helper; live capture/desktop/OCR/сеть не запускались. Изменены только `tools/av_shell_attention.py` (target_score/_vocab_key), `tests/test_t636_attention_policy.py` (ожидания + регресс) и док-заметка. Параллельные изменения policy_B/C не мои; их семантика зафиксирована в обновлённых тестах. `tools/av_shell_attention.py` остаётся неотслеживаемым в git (как и был) — не коммитил.
