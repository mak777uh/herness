# T-157 — разбор больших read-only задач Q1–Q5 / B1–B5

**Статус:** исправление T-157 (W03 R16 successor) + лимиты/подсказки вне
sealed loopmod. Это не заявление, что live-модель теперь проходит большие
задачи: live-перепрогон через провайдера/active root не выполнялся
(owner-gated); воспроизводимые проверки — детерминированный Rust probe и
обновлённые W03/W18. Исходные QA evidence:
`C:/111/herness-lab/QA-FULL-20261216/` (`REPORT.md`, `Q1…Q5`, `B1…B5`);
T-155-result фиксирует PARTIAL, OPT-020 → T-157.

## 1. Что было в QA (без подгонки)

По сохранённым JSON (10 задач): 5 застой (`Q2`, `Q3`, `Q4`, `B1`, `B5`) и
4 «шаги кончились…» (`Q1`, `Q5`, `B2`, `B4`); `B3` — PASS с честным
частичным ответом (в комнате отсутствует parts/VecDHT). В Q1 после BUG-019
ответ сменился с ложного PASS на «шаги кончились (попыток 2)»; Q1–Q5 итого:
3 застоя + 2 «шаги». В старом QA REPORT/ранних прогонах Q1 мог быть застоем —
счётчик зависит от ревизии; T-157 разбирает обе причины.

**Пробел evidence:** QA `run_big_tasks.py` сохранял только stdout/stderr и
timing; stream/journal для этих прогонов не сохранён (runs/accept перезаписан
последующими тестами). Поэтому точную причину `Reply::Error` vs `Truncated`
vs `End` для каждого «шаги кончились» восстановить нельзя; ниже —
установленные по коду/счётчикам механизмы, а не выдуманные сообщения.

## 2. Гипотезы и что подтвердилось

### H1 — ложный застой из-за слово-новизны (подтверждено кодом и probe)

`core-rs/src/loopmod.rs` считал результат «новым», только если в нём есть
слова длиной ≥4, которых не было в прежних результатах. Большие документы
читаются кусками по 20 строк: продолжение часто использует уже виденные слова,
хотя это **новый текст**. После трёх таких результатов `stall_hits >= 3` →
`run/blocked «застой: 3 результата подряд без новых данных»`.

Воспроизведение: `core-rs/tests/t157_big_task.rs` создаёт 80-строчный файл,
где все строки используют один словарь, и сценарий читает диапазоны 1/21/41/61
(четыре разных новых фрагмента), затем DONE с цитатой. До R16 третий-четвёртый
read давали `fresh=0` → застой; после R16 — все 4 read исполняются, ответ
доходит до DONE.

Исправление R16: новизна результата = **новый текст результата** (хеш полного
текста в `seen_results`), а не только новые слова. Повтор того же текста
(в том числе другим запросом) по-прежнему копит `stall_hits`; точный повтор
того же вызова+текста дополнительно ловит существующий `loop_seen`/`LOOP_STOP`.
`STALL_STOP=3`, `LOOP_STOP=3`, claim/anchored после инструментов не ослаблены.
Заблокированный ранее «перебор синонимов» (разные запросы → тот же результат)
сохраняет защиту; чтение новых разделов больше не наказывается.

### H2 — «шаги кончились» на самом деле не исчерпание 24 шагов (подтверждено)

QA-критерии имели `max_steps: 24`. В telemetry/ответах у «шаговых» задач
`попыток` = 2/5/7/3, а `calls` (число tool-вызовов) = 1/4/6/2:
попыток = calls + 1. Это меньше 24; значит, цикл вышел не по `budget.steps`.
В loopmod `Reply::Error`, `Reply::Truncated`, `Reply::End` делали `break`, а
финальный fallback при отсутствии `run/end` всегда писал «шаги кончились…»
(кроме `bad-step`). Так ошибка/пустой/обрезанный ответ провайдера
**маскировались** под исчерпание шагов и уводили разбор в неверную сторону.

Исправление R16: `stop_reason` (`provider-empty`, `model-error`, `truncated`)
и честный `run/end` («остановлен: провайдер не дал ответа…», «остановлен:
ошибка модели или провайдера…», «остановлен: ответ модели обрезан…»);
`derive_status` для этих причин возвращает `no-done` (как раньше для
«шаги кончились»), а не «done-без-опоры». Реальный бюджет шагов (probe с
`Budget {steps: 2}`) всё ещё даёт «шаги кончились без сигнала завершения
(попыток 2)» — регрессия сохранена.

**Честная граница:** по старым JSON нельзя доказать, был ли это `Error`,
`Truncated` или `End`; после R16 такой ответ будет явно назван. Если live-QA
после обновления снова даст «ошибка модели/провайдера» или «ответ обрезан» —
это отдельный вопрос к провайдеру/лимиту токенов, а не к anti-stagnation.

### H3 — скрытый дефолт 8 шагов (найдено и исправлено профилактически)

В `main.rs` `/v1/ask` и `loop-bridge(-resume)` имели дефолт
`Budget { steps: 8, seconds: 120 }`, тогда как критерий комнаты —
`max_steps: 24`. QA warm-путь передаёт `/budget` из критерия (24), поэтому
именно он не был причиной QA-«шаговых» ответов; но HTTP/иные пути могли
получить скрытый предел 8. R16-коммит T-157 меняет дефолты в main.rs на
24 шага/300 с; `/budget` по-прежнему может переопределить; `accept.py`,
W03 loopmod-пины и S13 не ослаблены.

### H4 — prompt/tool discoverability и рамки (улучшено, live не доказано)

В live-пути `system_for(granted)` уже перечисляет только выданные инструменты
(для QA: read/list/search), но большие задачи просят таблицы/7 расхождений/
10 шагов по многим файлам за один прогон. Добавлена подсказка: сначала
мысленный план (какие файлы/вопросы), читать разные файлы и следующие
диапазоны строк (`read <файл> <следующая_строка>`), не перечитывать ради
полноты, при достатке цитат — DONE, при отсутствии факта — BLOCKED. Это
prompt-улучшение, а не доказательство модели; широкие Q1–Q5 лучше давать
рамками: список файлов + ожидаемые разделы/число пунктов + требование цитат
+ `max_steps` 24; при переполнении — декомпозировать на 1–2 файла.

## 3. Что изменено (W03 successor R16)

- `core-rs/src/loopmod.rs` (sealed-совместимо через W03 R16):
  content-новизна (`seen_results`) вместо слово-новизны; `stop_reason` и
  честные `run/end`; `derive_status` для новых остановок. Loopmod CRLF
  282102 байт / 5167 CRLF; SHA-256 `40341ac4…`.
- `lab/prereg/T157-BIG-TASKS-BASELINE.json` (carrier E-0192) +
  `lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R16.json` (E-0193) + sidecars;
  `tests/test_w03_lifecycle_review3.py` — R16 блок, R15 skip loopmod;
  `tests/test_w18_clean_clone.py` — новые CHECKOUT/BLOB пины. Исторические
  R1..R15 не переписаны; `bin/accept.py` — R15/pin b5a7c2f0 без изменений.
- `core-rs/src/main.rs` — дефолты 24 шага/300 с в трёх местах (`/v1/ask`,
  `loop-bridge`, `loop-bridge-resume` fallback) + plan/read-continuation
  подсказка в `system_for`. Это вне sealed loopmod.
- `core-rs/tests/t157_big_task.rs` — воспроизводимые детерминированные
  regressions: новый текст без новых слов → не застой; Reply::Error → честная
  причина, не «шаги»; реальный budget=2 → «шаги кончились».
- `lab/tasks/T-157-result.json`, board/worklist; отчёт этот.
- QA evidence не перезаписывалось; active root/UI/state/history/keys не
  затрагивались; новых агентов/ячеек нет; live-провайдер не вызывался.

## 4. Воспроизведение и гейты

```bash
# W03 lifecycle sealed pins + R16 successor (Python)
python tests/test_w03_lifecycle_review3.py       # 9/9

# Rust probe (WSL; offline cargo cache via Windows mount)
cd core-rs
CARGO_HOME=/mnt/c/Users/Admin/.cargo CARGO_TARGET_DIR=/tmp/t157-target \
  cargo test --release --test t157_big_task --offline   # 1 passed
CARGO_HOME=/mnt/c/Users/Admin/.cargo CARGO_TARGET_DIR=/tmp/t157-target \
  cargo test --release --lib loopmod:: --offline        # 118 passed

# W18 clean-clone/CRLF pins — после коммита
python tests/test_w18_clean_clone.py             # 14/14 (на коммите)
python tests/test_contracts.py                   # см. T-157 result
python bin/pointers.py --check                   # 0
python bin/seal.py --verify                       # все sidecar сходятся
```

## 5. Ограничения и следующий шаг

- Live-модель/провайдер после R16 **не перезапускались**: это требует
  owner/provider и активной комнаты; T-157 не заявляет, что большие задачи
  теперь PASS. Любой live-прогон должен сохранять stream/journal; старые QA
  streams потеряны.
- W03 successor разрешает только перечисленные изменения loopmod; main.rs
  дефолты/подсказка не sealed. W18 пины обновлены на new checkout/blob;
  исторические carrier/successor и R1..R15 не переписаны.
- Prompt-совет (H4) не проверен на живой модели; он не отменяет рамки/
  декомпозицию и не является обещанием качества ответа.
- H2 остаётся диагностической находкой: если live-прогон даст
  Error/Truncated, нужно разбирать провайдера/лимит токенов отдельно; это
  не anti-stagnation и не автоматически «24 шага».
- Активные root/UI/state/history/keys/intake не менялись; deploy/rebuild нет;
  T-139/GUS, T-140/GAS bridge, T-144, T-146, T-152 не затрагиваются.

## 6. R17 — successor T-257/T-258 (canonical-path citation verification)

- R16 остаётся историческим sealed successor (E-0193); его baseline и loopmod
  hash 40341ac4… не переписаны. Новый T-257 loopmod проходит штатный W03
  successor R17: carrier E-0200 lab/prereg/CLAIM-CITATION-PATH-R1-BASELINE.json
  + R17 E-0201 lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R17.json (+ sidecars).
- Новый checkout loopmod: all-CRLF 293839 байт / 5441 CRLF, SHA-256
  `02c58bdb…`; Git blob LF 288398 байт, SHA-256 `f1dbb730…`. W18 пины и
  `tests/t157_big_task_cases.py` обновлены на R17; R1..R16 не переписаны,
  `bin/accept.py` остаётся R15/pin b5a7c2f0.
- R17 авторизует только T-257/E-0199 canonical-path citation verification:
  wrong extension/dir, ambiguous, wrong-source/misquoted/unanchored отклоняются;
  per-citation outcomes; all-required done; partial S15 и legacy any_anchored
  сохранены. T-257 tests остаются зелёными; gates/accept не ослаблены.

## 7. R18 — successor T-262 (E-0202 read digest scope/full EOF scan)

- R17 остаётся историческим sealed successor (E-0201); его baseline и loopmod
  hash 02c58bdb… не переписаны. T-262 read digest scope реализует E-0202
  (T-261 RED): после заполнения 8KiB-окна форматирование прекращается, но
  открытый bounded поток дочитывается до чистого EOF с SHA256 всех raw bytes
  и total_lines; метаданные отдельно сообщают shown_range, next_line,
  total_lines, digest_scope, complete. Ошибки чтения/UTF-8 и длинная первая
  строка не дают full/complete; from>1 не обещает, что модель видела весь текст.
- Штатный W03 successor R18: carrier E-0203
  lab/prereg/READ-DIGEST-SCOPE-R1-BASELINE.json + R18 E-0204
  lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R18.json (+ sidecars). Новый
  checkout loopmod: all-CRLF 303241 байт / 5624 CRLF, SHA-256 f3ac7e72…;
  Git blob LF 297617 байт, SHA-256 935d0374…. W18 пины и T-157 helper
  обновлены на R18; R1..R17 не переписаны; bin/accept.py остаётся R15.

## 8. R19 — successor T-264 (OPT-024 strict-only-number prompt exception)

- R18 остаётся историческим sealed successor (E-0204); его baseline и loopmod
  hash f3ac7e72… не переписаны. T-264 (E-0205) исправляет конфликт system/DONE
  prompt с явным «Ответь только числом»: system_for в main.rs и compose_prompt
  в loopmod добавляют исключение — финальный answer ровно одно число, без
  DONE/пути/цитаты/пояснений; evidence остаётся в tool/result (read meta)
  и журнале. Ответы не извлекаются постфактум; для остальных задач DONE
  сохраняется.
- Штатный W03 successor R19: carrier E-0206
  lab/prereg/OPT-024-STRICT-COUNT-R1-BASELINE.json + R19 E-0207
  lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R19.json (+ sidecars). Новый
  checkout loopmod: all-CRLF 304939 байт / 5646 CRLF, SHA-256 e189bed6…;
  Git blob LF 299293 байт, SHA-256 6c490b7b…; main prompt repo digest
  b27a10e9…. W18/T-157 пины обновлены на R19; R1..R18 не переписаны;
  bin/accept.py остаётся R15.

## 9. R20 — successor T-403 (egress policy в loopmod)

- R19 остаётся историческим sealed successor (E-0207); его baseline и loopmod
  hash e189bed6… не переписаны. T-403 (коммит 63d744ec) добавил egress-policy
  блок в `loopmod.rs`: allow/deny-правила для сетевых вызовов инструментов,
  журналирование отказов; поведение по умолчанию не менялось, но hash ушёл.
- Штатный W03 successor R20: carrier E-0215
  lab/prereg/T403-EGRESS-LOOPMOD-R1-BASELINE.json + R20 E-0216
  lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R20.json (+ sidecars). Новый
  checkout loopmod: all-CRLF 308091 байт / 5694 CRLF, SHA-256 8c48a570…;
  Git blob LF 302397 байт, SHA-256 9e061e7d…; bin/accept.py остаётся
  b5a7c2f0…. W18/T-157 пины обновлены на R20; R1..R19 не переписаны.
- Граница: successor авторизует только новый hash loopmod; main.rs,
  accept.py и прочие sealed-файлы не менялись и не авторизуются заново.
