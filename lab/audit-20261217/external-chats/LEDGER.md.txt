# Внешние чат-субагенты — очередь и правила (с 2026-12-16)

**Интеграция в цикл:** lead-cycle schedule (каждые 15 мин) теперь содержит шаг 5: прочитать `LEDGER.md`/`TASK-FIT.md`, забрать/проверить активный ответ, при отсутствии активного — отправить Qwen одну конкретную задачу (1 активная, ≤3 сообщения/день), остальных использовать только под узкий фикс/проверку; если нет достойной задачи — skip. Perplexity добавлен как источник быстрого web-research; Qwen — основной код-субагент; TASK-FIT.md — матрица задач.

## Как использовать без пустой траты

- **Только задача с конкретным решением/артефактом**, не «поисследуй тему». У задачи есть baseline commit, границы, формат файла/архива, тест, срок.
- **Qwen — основной**: ему сложные/длинные задачи; один активный вопрос на чат; не более нескольких сообщений в день (лимиты). Остальные — независимый cross-check, узкие ревью или конкретный фикс ранее выданного артефакта.
- Один чат = одна задача. Не дублировать задачу, уже идущую у внутреннего агента (T-157, T-152 и т.д.), кроме независимого ревью с отдельной ценностью.
- **Обязательный результат:** tar.gz/zip с `research/external/EXT-xxx/` (00–07), либо полные файлы/unified diff; тест-команда и сырой вывод; без плейсхолдеров «см. песочницу». Нет артефакта — нет приёмки.
- **Мы всегда перепроверяем сами**: сохранить в lab, распаковать, прочитать, перезапустить тесты, проверить ссылки/лицензии/секреты. Внешний ответ — вход, не PASS.
- После расхождения: один короткий follow-up на исправление; не бесконечный цикл. Если модель не отдала код/данные — reject и не тратить лимит дальше.
- Не давать: приватные данные, ключи, активный root/GUI, owner-gated, sealed-файлы; только публичный репозиторий и temp.
- **Каждый цикл:** взять из очереди максимум 1 новую задачу Qwen + 1 узкую проверку/фикс другому; если достойной задачи нет — пропустить, не спамить. Сначала забрать/проверить предыдущие результаты.

## Состояние на 2026-12-16 22:03 MSK

| Время | Чат | Задача | Статус | Артефакт/вывод |
|---|---|---|---|---|
| 21:12 | Qwen | EXT-001 logs | **verified PARTIAL 22:03** | Файлы в тексте (tar-ссылки нет), скачаны в `EXT-001/`: 00-task, 04-candidates, 05-prereg, 06-test-report, benchmark.py, raw-results.json. **sha256 prereg совпал**, **benchmark sha совпал после нормализации финального newline** (52988cda…), `py_compile` rc=0. Наш независимый прогон `benchmark.py --regime small --force` — rc=0: A1/A2/A3 storage 4.42/25.69/4.41 MB, q_sel median 0.264232/0.000060/0.099622 s. **large не перепрогонял**; RESEARCH_ONLY; OOM SQLite отозван. |
| 21:13 | Mistral Work | EXT-002 speed | **v2 verified 21:30** | v1 `43b40c7c…` FAIL 1/2; v2 `84245c63…` extracted, our `proto/test_ledger.py` **2/2 ok**, rc=0; no live measurements; research pack only. |
| 22:00 | Qwen | EXT-005 parts contracts | **verified PARTIAL 23:24** | Файлы 00–07/checker сохранены в `EXT-005/`; prereg/checker sha совпали. Мой прогон (Windows, PYTHONUTF8=1): C1 recall 0.25, C2 0.25, C3 1.0 на синтетических 8 дефектах/2 чистых; FP 0, controls true; checker падает на финальном print `KeyError: prereg_eval` и без UTF8 на cp1251. RESEARCH_ONLY; no follow-up sent (лимит); не implementation. |
| 01:30 | Qwen | EXT-005 follow-up: fix 2 checker bugs | **sent 01:30; thinking** | Просил исправить `KeyError: prereg_eval` (нужен `evaluation.prereg_eval`) и cp1251 `open(...,'w')` → `encoding='utf-8'`; прислать полный contract_check.py/patch + raw + sha; prereg thresholds/arms не менять. Наш прогон C1 .25/C2 .25/C3 1.0/FP0/controls true. Research-only. |
| 01:30 | Mistral Work | EXT-006 verification walls/bridges V2 | **sent 01:30; thinking** | Research pack по EXT-006: flowguard+lexspec+nomos, TCB ledger, single-control-point/noninterference/composition, policy_diff(3), Lean/Kani/Verus plan, L4/walls seL4. TASK-FIT: research/data/independent critique; no implementation. URL сохранён в LAST_CHECK. |
| 01:30 | DeepSeek | EXT-007 auto AGENT-GUIDE | **sent 01:30; reading repo files** | Research pack по EXT-007: docs-as-code/generated docs/drift detection, science DOI, first-principles candidate, prereg теста дрейфа; no implementation/owner decisions; URL в LAST_CHECK. |
| 01:39 | Qwen | EXT-005 fix1 | **fix verified PASS (2 bugs); research-only** | Прислал фикс: UTF-8 open + `results["evaluation"]["prereg_eval"]`; LF-hashes contract_check `b28eaf61…` и prereg `90bf7472…` совпали с README; независимый прогон fixed на Windows `--no-net` rc=0, C1 .25/C2 .25/C3 1.0, FP0, controls true; `raw-results.json` hash в README `371744…` vs extracted `3e3197…` не совпал (флаг, не acceptance). См. `EXT-005/VERIFY-20261217-0140.md`. |
| 01:39 | Mistral Work | EXT-006 | **received; prototype re-run PASS** | Архив 37,319 b, sha `f5106857…`; 18 файлов, manifest 17/18 (self-hash manifest mismatch); `ext006_diff3_test.py --prereg 05b-prereg-R2.json --all` → PASS; NC1/2/3 caught, PC1 allowed; R1 VOID honest; research-only. См. `EXT-006/VERIFY-20261217-0140.md`. |
| 01:39 | DeepSeek | EXT-007 | **received; UNVERIFIED** | Полный ответ 141,963 b в `EXT-007/deepseek-response.md`; 12 code blocks, нет архива; SHA256SUMS шаблон UNVERIFIED; AGENT-GUIDE public checkout не найден по его словам; research-only. До проверки не принимать. См. `EXT-007/RECEIVED-20261217-0140.md`. |
| 02:49 | Qwen | EXT-005 hash reconciliation | **sent 02:49; thinking** | README raw hash 371744de… vs extracted block LF 3e3197f8… vs мой offline run 62cbc033…; попросил канонический raw/results.json или исправить hash/указать запечатанный evidence; остальное не менять. |
| 02:55 | Qwen | EXT-005 fix2 hash resolved | **canonical 3e3197…; fix2 README only** | Qwen подтвердил canonical `raw/results.json` = `3e3197f8…` (совпадает с нашим extracted LF), наш offline run 62cbc033… — отдельный независимый прогон; README исправлен, код/prereg/parts не менялись. EXT-005 fix1 verification remains PASS; no implementation. |
| 21:12 | DeepSeek | EXT-003 kernels | received, research-only | 161 web pages, no code; unverified. |
| 21:12 | Arena Agent | EXT-004 typography | received, untested | workspace research pack ~67 KB; all arms UNTESTED; no code. |
| — | ChatGPT | — | unavailable | Unable to load site; нужна помощь владельца. |
| 21:35 | Perplexity | задача: сравнить чаты как research/code-субагентов | received | 87 источников, матрица/5 выводов; не является нашим тестом; TASK-FIT.md |

**Проверено нами:** Mistral pack extracted to `lab/external-chats/EXT-002/EXT-002/`; v2 `proto/test_ledger.py` 2/2 ok. Qwen EXT-001: files saved, hashes checked, small regime independently rerun rc=0; **large regime not rerun**. Arena/DeepSeek not independently verified.

**Mistral revision:** v2 archive `EXT-002-research-pack-v2.tar.gz` in lab, sha256 `84245c634770306510795aae4112e8fe0941d5baf3f88e8c613e92b633e20eb5`, extracted to `EXT-002-v2/EXT-002/`; our run `proto/test_ledger.py` — **2/2 ok**, rc=0. The model acknowledged v1 publication defect and added an honest addendum; prereg thresholds unchanged. No production code accepted.

## Кандидаты в очередь (не отправлять без проверки)

- **EXT-005 parts contracts (T-249) — следующий Qwen**, только после проверки/закрытия EXT-001 (1 активная).
- EXT-006 verification V2 (T-242) — Qwen/DeepSeek, research-only.
- EXT-007 auto AGENT-GUIDE (T-237) — later.
- Узкие cross-check: независимый обзор T-152 plan UI или T-157 anti-stagnation — только если даём конкретный commit/артефакт и не дублируем агента.

## Ссылки

- Инструкция: `https://github.com/mak777uh/herness/blob/main/coordination/external/README.md`
- Задачи: `https://github.com/mak777uh/herness/blob/main/coordination/external/TASKS.md`
- Пилот: `PILOT-20261216.md`; формат: `PROMPT-FORMAT.md`.
