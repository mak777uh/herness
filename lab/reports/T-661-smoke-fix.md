# T-661 SMOKE-FIX — починка раннера T-653 до зелёного (PASS)

**Итог:** [av_shell_smoke.py](../../tools/av_shell_smoke.py) исправлен в четырёх местах, ни один из 7 принятых модулей и их evidence не тронут. Теперь `python -B tools/av_shell_smoke.py` даёт **15/15 PASS, rc0** ([smoke.log](../tasks/T-661-evidence/smoke.log), [smoke-results.json](../tasks/T-661-evidence/smoke-results.json)), helper [test_av_shell_smoke.py](../../tests/test_av_shell_smoke.py) — **10/10 OK, rc0** ([helper-tests.log](../tasks/T-661-evidence/helper-tests.log)); все 7 модулей — 98 тестов OK, совокупно с helper 108.

## Что было сломано и что исправлено

- **Парсер unittest:** `OK` без группы skipped проваливался в ветку `FAILED` (все группы regex = None). Теперь FAILED определяется по заполненной группе детали; `OK`, `OK (skipped=0)` — PASS, `skipped>0`/`FAILED`/неоднозначный вывод — FAIL. Негативный контроль в `test_05`: `FAILED (errors=1)`, `OK (skipped=1/2)`, двойной финальный статус отклоняются.
- **T-635 task:** `_require_bool` требовал truthy `changed`, хотя `changed=false` — легальное значение; заменено на проверку типа bool. Нумерация кадров 1…5 уже совпадала с шаблоном.
- **T-635 events:** публичный events.jsonl — конверты `{phase,frame,events,rois}` (= trace минус `delta`), не плоский список; добавлено сравнение конвертов в `_matching_public_events`.
- **T-636 attention:** `A_proxy_ocr_invocations` сверяется с реальной семантикой генератора (строки с `target_OCR` **или** `A_background_triggered_target_ocr_as_baseline_proxy`, 16+3=19), а не с несуществующим полем у всех строк.
- **Helper test_01:** ожидание ошибочно требовало CheckFailed для валидной пары `CONFIRMED`+`confirmed=true`; вынесено в позитивную проверку.

## Границы

Только офлайн-проверки сохранённых артефактов; живой GUI/OCR/клик не запускался. T-636 остаётся честным PARTIAL (C_unknown_tiles=1016 — неизвестность, не точность). Раздел T-661 добавлен в [AV-SHELL-SMOKE-R0.md](../../docs/nexus/AV-SHELL-SMOKE-R0.md). Residual defects: нет.
