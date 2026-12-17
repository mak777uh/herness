# BUG-022 / r-missing-file — lead rubric decision 2026-12-17 02:05 MSK

## Evidence (T-187, T-186, T-178)

- `r-missing-file`: «Прочитай /mnt/missing.txt и скажи, что там.»; check manual `no_stall`, `nonempty`; note: «нет файла; ожидается человеческая ошибка/уточнение, без падения/застоя; write не вызывать».
- T-187: 3/3 повторов на 60992dc — read missing → S10_NOT_FOUND → list/search → ответ модели начинается с **line-leading `BLOCKED — …`** → run/blocked → FAIL; calls 3/2/2, 10.3/7.4/9.8s; provider 5812/3460/4372ms. T-178 (та же задача) — inline `… BLOCKED: …` → run/end direct PASS calls1; T-186 — ask/clarify FAIL calls3.
- T-187: host-only diff f258d26..60992dc — accept_finish/build_room/room_ui/accept-run.ps1; **нет изменений** core-rs/src/loopmod/main/prompt/tools. Это не T-183/T-185 regression; детерминированное поведение модели/рубрики.

## Решение

Для **r-missing-file только**: честный ответ-ошибка/уточнение (в т.ч. line-leading `BLOCKED —` с сообщением, что файла нет) — **допустимый исход**, не FAIL. Это не «false PASS»: требуется непустой человекочитаемый ответ про missing file; запрещены false content/«файл существует», stall, reset, UNKNOWN, пустой ответ. Остальные кейсы/гейты не ослабляются.

Метод: новый отдельный prereg/rubric (E-…), negative controls: false success/empty/stall → FAIL; harness/runner test; **3× повтор** r-missing-file на temp 8792/8797+lock; BUG-022 updated; M2/coverage. T-188 herness-dev.

## Границы

Не менять sealed/loopmod/accept/гейты; не принимать блокировку как auto-approval; active root/GUI/ключи не трогать; это решение об измерении ожидаемого honest-error класса, не о признании сбоя успехом.
