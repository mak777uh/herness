# README-TRUTH-R1 RUNS-свидетельство (E-0171, №21, волна 1 очереди F1 по внешнему аудиту 11.12.2026 — запуск по решению владельца об автономии, TASKS.md правило 1)
Дата: 2026-12-13 19:43:36
Baseline: f14d61a16488073180ed0a79849cb28dcd8d601f; prereg-коммит: 7b64be70906d2b193c560a265fc83a9251551496
Prereg: E-0171, запечатан ДО кода (lab/prereg/README-TRUTH-R1.json, печать a87a5b8abc7e31ebb80b39f0fc7e35d7d8b7243fac67f54d96448389174024eb; CI 49131619790 completed success).
RED: research/outputs/README-TRUTH-R1-RED.txt (0/6 rc=1 TOOL-ABSENT; мост 3340, печать 12b6d749dd34351b458eac5b0b80b2d7d2400709b73321cc2898f82e46e2802b).
№21 БЕЗ Lean: proofs/ байт-в-байт, lake НЕ используется, packages: [] инвариант; REFINEMENT.md НЕ тронут (scope_out); словарь отказов tool-card v3/28 НЕ тронут
(host-only пивот: каскад 3330/3332 — поправка словаря ломает provenance.schema_digest карточек и card_sha256 реестра; код PYTHON_TOO_OLD — только в bin/hs.py,
refusal --check PYTHON_TOO_OLD → «нет такого кода» rc=2; разведка 3334 зелёная: 427/0, словарь sha байт-в-байт, PINREPL_FACTUAL=74/35 файлов).
Транспорт код-шага честно: 3342 A-I исполнены (apply 8 патчей, ext4-копия → audit → перенос артефакта, ОДИНАРНЫЙ --fix — артефакт проб НЕ
регенерировался, набор 37/35 из 35/N/A 2 без изменений), ABORT на J: транзиентный OOM WSL «OSError: [Errno 12] Cannot allocate memory»
на C-0297/C-0214 при 427 форках; fast 3468: оба claims зелёные поодиночке; 3344 (продолжение): drop_caches + verify_claims 427/0
с первой попытки, suite 6/6, live_numbers rc=0, замороженные пути байт-в-байт — НЕ дефект дерева.

## Полный вывод python3 bin/readme_numbers.py (живое дерево)
[ok] числа README совпадают с артефактами

## Вердикт: PASS — прибор зелёный на живом дереве с точными маркерами (блок 459/0.48/90/«35 из 35», сверка rc=0, ОДИНАРНЫЙ --fix без регена артефакта проб); юнит job свёрнут (ci_jobs 7), гейт «живые числа» усилен без нового гейта.
