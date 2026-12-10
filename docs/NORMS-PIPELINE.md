# НОРМЫ-КОНВЕЙЕР: literate-карта право→софт (NORMS-PIPELINE-R1)

Сгенерировано `bin/norms_pipeline.py --docs` из `lab/norms/source.jsonl`,
`lab/norms/rules.jsonl`, `lab/norms/priority.jsonl`, `lab/norms/translation.json`,
`lab/tools/policy.json`, `lab/tools/contracts.json` (порты — bin/bridge_contract.py).
НЕ редактировать руками: `--check` красит расхождение с регенерацией
(прецедент docs/ASSUMPTIONS.md, docs/NORMS.md). Catala-стиль: статья ↔ правило.

## Шаг 1 — источники (5)

- S-001 REG-JOURNAL §5.1 — model/herness, версия 1, sha256 0f61a531…1a96f5c4
- S-002 REG-JOURNAL §5.2 — model/herness, версия 1, sha256 a5bce424…6ee03d8d
- S-003 REG-JOURNAL §5.3 — model/herness, версия 1, sha256 b3e22889…6b410ea3
- S-004 REG-JOURNAL §7.1 — model/herness, версия 1, sha256 779efc00…9cd4f828
- S-005 POLICY-PRINCIPLE §1 — model/herness, версия 1, sha256 0d25d590…a11bb17f

## Шаг 2 — правила (23, deontic ↔ policy.json)

- read-allow — permission
- read-deny-write — prohibition
- read-deny-outside — prohibition
- read-deny-net — prohibition
- head-allow — permission
- head-deny-outside — prohibition
- head-deny-write — prohibition
- head-deny-net — prohibition
- search-allow — permission
- search-deny-write — prohibition
- search-deny-net — prohibition
- list-allow — permission
- list-deny-write — prohibition
- write-allow — permission
- write-deny-outside — prohibition
- write-deny-net — prohibition
- seal-allow — permission
- seal-deny-outside — prohibition
- netprobe-allow — permission
- netprobe-deny-other — prohibition
- netprobe-deny-fs — prohibition
- net-allow-bridge — permission
- net-deny-fs — prohibition

## Шаг 3 — исполнимость (№75 EN1–EN6)

- safety: 23; liveness: 0
- obligation+liveness → ТОЛЬКО refused с кодом (словарь ниже), не classified;
  находки — lab/failures/ (F-0095: обязанность цитировать не переводится)

## Шаг 4 — приоритеты (№73, рёбер 15)

- PR-001: read-deny-write > read-allow — запрет сильнее разрешения (S-005)
- PR-002: read-deny-outside > read-allow — запрет сильнее разрешения (S-005)
- PR-003: read-deny-net > read-allow — запрет сильнее разрешения (S-005)
- PR-004: head-deny-outside > head-allow — запрет сильнее разрешения (S-005)
- PR-005: head-deny-write > head-allow — запрет сильнее разрешения (S-005)
- PR-006: head-deny-net > head-allow — запрет сильнее разрешения (S-005)
- PR-007: search-deny-write > search-allow — запрет сильнее разрешения (S-005)
- PR-008: search-deny-net > search-allow — запрет сильнее разрешения (S-005)
- PR-009: list-deny-write > list-allow — запрет сильнее разрешения (S-005)
- PR-010: write-deny-outside > write-allow — запрет сильнее разрешения (S-005)
- PR-011: write-deny-net > write-allow — запрет сильнее разрешения (S-005)
- PR-012: seal-deny-outside > seal-allow — запрет сильнее разрешения (S-005)
- PR-013: netprobe-deny-other > netprobe-allow — запрет сильнее разрешения (S-005)
- PR-014: netprobe-deny-fs > netprobe-allow — запрет сильнее разрешения (S-005)
- PR-015: net-deny-fs > net-allow-bridge — запрет сильнее разрешения (S-005)

## Шаг 5 — трассируемость (двусторонняя правило↔статья)

- read-allow → S-001, S-005
- read-deny-write → S-001, S-005
- read-deny-outside → S-005
- read-deny-net → S-005
- head-allow → S-002, S-005
- head-deny-outside → S-005
- head-deny-write → S-002, S-005
- head-deny-net → S-005
- search-allow → S-001, S-002, S-005
- search-deny-write → S-001, S-005
- search-deny-net → S-005
- list-allow → S-002, S-005
- list-deny-write → S-002, S-005
- write-allow → S-001, S-005
- write-deny-outside → S-005
- write-deny-net → S-005
- seal-allow → S-001, S-005
- seal-deny-outside → S-005
- netprobe-allow → S-003, S-005
- netprobe-deny-other → S-003, S-005
- netprobe-deny-fs → S-005
- net-allow-bridge → S-003, S-005
- net-deny-fs → S-005
- ОТКАЗ S-004: NOT-ENFORCEABLE-LIVENESS — обязанность цитировать источник — obligation/liveness, verdict-on-act не выражает (№75 EN1, №79 N-004); в allow/deny-политику не переводится — честный отказ с кодом, не молчание

## Шаг 6 — порты (A,G) и мост (bin/bridge_contract.py)

- порт = (A, G): A — duty bearer=agent (допущения), G — duty bearer=harness
  (гарантии); мост право→софт требует A_peer ⊆ G_self: каждое требование
  нормы покрыто гарантией софта (policy/closure) ИЛИ делегировано посреднику
  (ступень 2) ИЛИ честно отказано с кодом; непокрытое без отказа — RED.
- contracts.json НЕ модифицируется: порты выводятся из живых атомов.

## Словарь кодов отказа (fail-closed: отказ с кодом, не молчание)

- BAD-ENTRY — запись без обязательных полей или с повтором id
- MISSING-PROVENANCE — у записи источника нет sha256 (происхождение обязательно)
- MISSING-VERSION — у записи источника нет версии
- BAD-PROVENANCE — sha256 не сходится с текстом статьи
- MISSING-DEONTIC — у правила нет деонтического типа
- BAD-DEONTIC — тип вне {permission, prohibition, obligation}
- DEONTIC-EFFECT-MISMATCH — allow↔permission / deny↔prohibition нарушено
- GHOST-RULE — запись rules.jsonl без правила policy.json
- UNCLASSIFIED-RULE — правило policy.json без записи rules.jsonl
- OBLIGATION-MUST-REFUSE — obligation/liveness обязан быть отказан с кодом, не classified (№75 EN1)
- NOT-ENFORCEABLE-LIVENESS — обязанность liveness не обеспечима монитором allow/block (№75 EN1)
- NOT-TRANSLATABLE-LIVENESS — перевод обязанности в правило запрещён (P-B, №75/№79)
- PRIORITY-CYCLE — цикл приоритетов — единственности нет (№73 NP2)
- UNRESOLVED-CONFLICT — конфликт правил без приоритетного ребра
- NO-UNIQUE-WINNER — конфликт без единственного победителя (№73 NP1)
- ORPHAN-RULE — правило без статьи
- ORPHAN-ARTICLE — статья без правила и без явного отказа
- EMPTY-REASON — отказ без причины
- UNKNOWN-REFUSAL-CODE — код не из словаря кодов отказа
- GHOST-SOURCE — ссылка на несуществующую статью
- GHOST-PRIORITY-RULE — приоритет ссылается на несуществующее правило
- UNDECIDABLE-OVERLAP — перекрытие ресурсов неразрешимо словарём (не молчание)

## Границы (NOT-CLAIMED NC-024)

- юридическая сила, авторитетная интерпретация и полнота охвата закона
  НЕ заявляются: корпус — модельный (jurisdiction model/herness);
- трассируемость структурная (происхождение/тип/приоритет/порт),
  НЕ доказательство соответствия духу закона;
- соответствие Rust-кода Lean-модели не заявляется (№74);
- полный CI-PASS не заявляется (residual C-0358 netns non-blocking).
