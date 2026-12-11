# ASSURANCE-GRAPH — граф свидетельств (№18, E-0169)

Сгенерировано: python3 bin/assurance_graph.py --docs. Файл НЕ
правится руками: --check сверяет его с регенерацией, рукописная
правка — RED MISSING-DOCS (прецедент ASSUMPTIONS.md,
docs/NORMS-PIPELINE.md).

## Механика (fail-closed)

- узлы: компоненты (lab/assurance/components.jsonl) и свидетели
  (lab/assurance/witnesses.jsonl); живая версия компонента —
  sha256 канонических байтов файла дерева (CRLF→LF),
  пересчитывается прибором и НИКОГДА не
  хранится в данных;
- ребро DEPENDS_ON: свидетель → компонент из deps свидетеля;
- ребро INVALIDATED_BY: версия dep ≠ живой sha256 файла →
  свидетель инвалидирован механически (изменение компонента
  инвалидирует зависимые свидетельства без человеческого суждения);
- свидетель — ре-аффирмация поверх паспорта №3 (verification-
record-v1): schema, 10 ключей, self-seal, claim паспорта ==
  claim свидетеля;
- отказ с кодом, не молчание: словарь кодов запечатан в prereg
  E-0169; N/A ≠ PASS.

## Компоненты (5)

- COMP-001 (instrument) bin/verification_record.py — sha256:a89e5e5eb1170c2d2d9cad4432fa0f91ddd64ca074655d46bd7af54cb392d246
- COMP-002 (instrument) bin/check_artifacts.py — sha256:9b8bb16c8ca456d8178c2b38da5a55398d96e8c990d6ac927514c67094a49ddd
- COMP-003 (instrument) bin/seal.py — sha256:d4567c35ab378c85b9c3410b638dbbff959bbc1d5517837bfd1d82045fe85a3f
- COMP-004 (data) lab/tools/policy.json — sha256:2f135171a355fbd7cffdafbf179013556682e5756c4bde3dc3d1a64ce0539802
- COMP-005 (data) lab/tools/contracts.json — sha256:86597a82fdb8e3447278101b9d952c14e30b66ead877faa0ff6b4b7e38fbcf08

## Свидетели (6)

- W-0001 (2026-12-11) claim C-0457: research/outputs/ENFORCEABILITY-R1-CLOSURE.verification-record.json
  deps: COMP-001, COMP-002, COMP-003 — жив
- W-0002 (2026-12-11) claim C-0459: research/outputs/ADEQUACY-R1-CLOSURE.verification-record.json
  deps: COMP-001, COMP-002, COMP-003 — жив
- W-0003 (2026-12-11) claim C-0461: research/outputs/NORMS-PIPELINE-R1-CLOSURE.verification-record.json
  deps: COMP-001, COMP-002, COMP-003, COMP-004, COMP-005 — жив
- W-0004 (2026-12-11) claim C-0373: research/outputs/VERIFICATION-RECORD-R1-CLOSURE.verification-record.json
  deps: COMP-001, COMP-002, COMP-003 — жив
- W-0005 (2026-12-11) claim C-0427: research/outputs/REFUSE-R1-CLOSURE.verification-record.json
  deps: COMP-001, COMP-002, COMP-003 — жив
- W-0006 (2026-12-11) claim C-0433: research/outputs/RESOURCE-GUARD-R1-CLOSURE.verification-record.json
  deps: COMP-001, COMP-002, COMP-003 — жив

## Долг свидетельств

- долг свидетельств: 0 (счётчик, не score);
- рёбер DEPENDS_ON: 20;
- рёбер INVALIDATED_BY: 0;
- долг — число инвалидированных зарегистрированных свидетелей;
  ликвидируется пере-регистрацией свидетеля на живых версиях
  (новая строка witnesses.jsonl, история не переписывается).

## Границы (NOT-CLAIMED NC-025)

- набор компонент и свидетелей — зарегистрированные списки, НЕ
  инвентаризация репозитория; неперечисленные компоненты не
  заявляются ни свежими, ни безопасными;
- долг — счётчик, не мера риска и не единый score (принцип 10);
- свежесть ≠ истинность: инвалидированный свидетель не обязан
  быть ложным, валидный — не пере-подтверждён содержательно;
- commit-привязка и controls паспортов не пересчитываются (№3);
- полный CI-PASS не заявляется (residual C-0358 netns
  non-blocking).
