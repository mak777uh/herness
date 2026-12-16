# T-142 — citizen-cell law→software bridge pilot (R3/R4)

**Статус:** один честный read-only pilot; **не** legal advice/validity, **не**
production/G1, **не** Union. Текущая ячейка — **один гражданин/одна единица**
(`citizen:pilot`, `kind=citizen`, `parent=null`). Семья/поселение/город/страна/
цифровое сообщество — future T-146 (`docs/UNION-LAYER.md`), в pilot не входят.

## Что это

Один цикл право→софт для citizen-ячейки:

1. **lexspec** (`pilot/citizen-cell/law/lexspec/citizen-access.lex.json` + `pilot/citizen-cell/law/lexspec/corpus/citizen-access-2026-12-16.txt`): два
   анкерованных атома — право читать собственный архив и обязанность посредника
   обрабатывать обращение; `lexcheck` (pinned `parts/lexspec`) → `CHECKED_ANCHORED`,
   coverage 1.0, 2/2 anchored. `not_claimed` обязателен.
2. **nomos** (pinned `parts/nomos`): стек `["ca-pipeda-4-10-2"]` — procedure-модуль
   без gaps; `stack.check_stack` → `COMPATIBLE`, gaps 0, pins в law digest.
3. **norms_pipeline** (pinned `bin/norms_pipeline.py`, 6 шагов): source (sha256) →
   rules (deontic ↔ policy) → enforceability (safety; obligation/liveness → refusal
   NOT-ENFORCEABLE-LIVENESS) → priority (deny > allow) → translation (двусторонняя;
   S-004 obligation → refusal) → ports.
4. **bridge_contract** (pinned `bin/bridge_contract.py`): порты `(A,G,R)` для
   read/search; `A_peer ⊆ G_self`; read.a2 (обязанность цитировать) —
   `NOT-TRANSLATABLE-LIVENESS` + живой `pilot/citizen-cell/lab/failures/F-0095.md`; read/search
   покрыты policy/closure/runtime-delegated/refused.
5. **T-141 provider/verifier** (`provider/`): citizen `citizen:pilot` с law stack
   (`nomos=["ca-pipeda-4-10-2"]`, custom pilot lexspec root, allowed read/search,
   resource `archive:citizen`, liveness `cite`), owner-signed capability;
   `policy.evaluate` allow для read/search; deny для write/cite и для
   CONFLICT/UNDETERMINED/gaps/lexspec REFUSED/liveness (fail-closed).
6. **policy bundle + generated read-only bridge/tests**: `pilot/citizen-cell/generated/policy-bundle.json`,
   `pilot/citizen-cell/generated/read_only_bridge.py`, `pilot/citizen-cell/generated/test_read_only_bridge.py`,
   `pilot/citizen-cell/generated/evidence/deed.json`; deed **unsigned** (`signed:false`) — внешний
   verify/deed — T-143/P2.

## Файлы

- `pilot/citizen-cell/law/lexspec/` — модельный текст, `citizen-access.lex.json` (LF, revision header).
- `pilot/citizen-cell/lab/norms/` — `source.jsonl`, `rules.jsonl`, `priority.jsonl`, `translation.json`.
- `pilot/citizen-cell/lab/tools/policy.json`, `pilot/citizen-cell/lab/tools/contracts.json` — read/search, ресурсы
  `/citizen/archive/**`; `pilot/citizen-cell/lab/failures/F-0095.md` — liveness refusal;
  `pilot/citizen-cell/lab/tools/norms-pipeline-examples.json` — data-only примеры конвейера.
- `bin/law_bridge_pilot.py` — драйвер (read-only, temp; ничего не пишет в pilot,
  кроме явно указанного `--out`).
- `pilot/citizen-cell/generated/` — сгенерированные артефакты (read_only bridge/tests/bundle/deed).

## Запуск/проверка

```bash
python3 bin/law_bridge_pilot.py --out /tmp/t142-pilot
python3 tests/law_bridge_cases.py     # helper (WSL/cryptography Ed25519)
python3 tests/test_contracts.py       # T-142 case
cd pilot/citizen-cell/generated && python3 test_read_only_bridge.py
```

Драйвер проверяет: lexspec `CHECKED_ANCHORED`; nomos `COMPATIBLE`/gaps 0;
`norms_pipeline.check` и `bridge_contract.check` rc=0; T-141 provider positive
allow/deny и negatives `LAW_CONFLICT`/`LAW_UNDETERMINED`/`UNCOVERED-ATOM`/
`NOT-TRANSLATABLE-LIVENESS`/`LEXSPEC_REFUSED`; `bridge_contract` negative
(удаление `read-allow`) → `UNCOVERED-ATOM`/rc≠0. Все temp; активные
root/UI/state/history/keys/intake не используются.

## Границы/ограничения

- **Не legal advice/validity**: `not_claimed` в lexspec/policy/bundle/deed;
  модельный текст и модель-законы, не реальный закон; `nomos` процедурный модуль
  выбран как pinned procedure (complaint procedure), не утверждение о праве;
  структурная трассировка, не «дух закона».
- **Read-only**: bridge только `read`/`search` в `archive:citizen`; write/net/
  shell/cite/outside → deny; никаких записей/сети/shell; provider loopback.
- **Deed unsigned**: `signed:false`, `signature:null`; no owner/provider private key
  в pilot/generated; внешний deed.verify/подпись — T-143/P2.
- **No Union**: family/domus/territory/country/союзы не реализуются; T-146 future.
- **Pilot-specific**: один citizen; T-141 provider v0 + optional custom lexspec
  root (`--lexspec-root`) для pilot-текста; pinned nomos/lexspec code не копируется;
  bridge adapter фильтрует словари `RUNTIME_DELEGATED`/`REFUSED_LIVENESS` до
  атомов пилота (read/search) без изменения `bin/bridge_contract.py`.
- **No active root/GUI/state/history/keys/intake; no deploy/rebuild; no new
  agents/cells.** T-143/T-144 — следующие; T-146 — future.
