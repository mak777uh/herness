# README-TRUTH-R1 RED-свидетельство (E-0171, №21, волна 1 очереди F1 по внешнему аудиту 11.12.2026)
Дата: 2026-12-13 19:09:04
Baseline: f14d61a16488073180ed0a79849cb28dcd8d601f (git archive, копия ТОЛЬКО tests/test_readme_truth.py)
Prereg: E-0171, запечатан в 7b64be70906d2b193c560a265fc83a9251551496 ДО кода (печать a87a5b8abc7e31ebb80b39f0fc7e35d7d8b7243fac67f54d96448389174024eb; CI 49131619790 completed success).
Прогноз prereg: итог 0/6 rc=1 — ровно 6 красных TOOL-ABSENT, зелёных нет
(подтверждено разведкой 3334 секцией P: FAILS=6 OKS=0 TRACEBACK=0):
  T1 дрейф числа job'ов: у живых чисел нет юнита job — «шесть job'ов» словом
     на baseline не ловится (F-0097);
  T2 счётчика ci_jobs в tree_counts нет — сверять «7 job'ов» нечем (MOD_OK);
  T3 fail-closed-ветки «нет источника счётчика» нет (MOD_OK);
  T4 у hs.py нет python_version_refusal — старый интерпретатор падает
     SyntaxError, а не отказывает поимённо (MOD_OK);
  T5 именованного отказа порога среды PYTHON_TOO_OLD не существует —
     код host-only ещё не введён (MOD_OK);
  T6 проза README не истинна («шесть» словом, Lean в «не проверяет»,
     быстрый старт без Python/jsonschema), манифест 148 (не 149),
     entry нет, статика прибора не оценивается.

## Прогон suite на baseline (полный вывод)
[FAIL] T1 дрейф числа job'ов: «6 job'ов» при 7 job'ов в gates.yml → проблема гейта «живые числа» (юнит job + счётчик ci_jobs; число словом на baseline не ловится — F-0097)
[FAIL] T2 свежая проза: счётчика ci_jobs в tree_counts нет — сверять «7 job'ов» нечем (MOD_OK)
[FAIL] T3 fail-closed: нет gates.yml → «нет источника счётчика «ci_jobs»» — красная строка, не молчание и не PASS
[FAIL] T4 отказ PYTHON_TOO_OLD: у hs.py нет python_version_refusal — старый интерпретатор падает SyntaxError, а не отказывает (MOD_OK)
[FAIL] T5 host-only граница кода: у hs.py нет python_version_refusal — именованного отказа порога среды не существует (MOD_OK)
[FAIL] T6 проза README истинна (7 job'ов цифрой, граница Lean точная, быстрый старт Python/jsonschema) + манифест 149 + entry после test_vitrina_r2.py (custom-main, minimum_checks 6) + статика прибора без socket/urllib/requests/http.client
итог: 0/6

## Вердикт: RED итог 0/6 rc=1 по прогнозу prereg — срез не писал зелёного о baseline (на baseline у гейта «живые числа» нет юнита job и счётчика ci_jobs, у hs.py нет поимённого отказа PYTHON_TOO_OLD, проза «шесть job'ов» словом при 7 job'ах в gates.yml, манифест 148 — все 6 проверок красные честно TOOL-ABSENT, без traceback).
