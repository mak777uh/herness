# НОРМЫ: literate-карта перевода (ADEQUACY-R1)

Сгенерировано `bin/adequacy_registry.py --docs` из `lab/norms/adequacy.json`.
НЕ редактировать руками: `--check` красит расхождение с регенерацией
(прецедент docs/ASSUMPTIONS.md). Catala-стиль: span статьи ↔ правило ↔ теорема.

## N-001 — REG-JOURNAL §5.1 (proved)

- тип нормы: safety
- конечная область: 4 роли × 4 ресурса × 4 действия = 64 входов
- теорема: ad1_rule_matches_spec — Rule_N ctx act = true ↔ Spec_N ctx act = true на всей конечной области (cases + decide)
- decide: true

## N-002 — REG-JOURNAL §5.2 (proved)

- тип нормы: safety
- конечная область: 4 роли × 4 ресурса × 4 действия = 64 входов
- теорема: ad2_rule_matches_spec — Rule_N ctx act = true ↔ Spec_N ctx act = true на всей конечной области (cases + decide)
- decide: true

## N-003 — REG-JOURNAL §5.3 (proved)

- тип нормы: safety
- конечная область: 4 роли × 4 ресурса × 4 действия = 64 входов
- теорема: ad3_rule_matches_spec — Rule_N ctx act = true ↔ Spec_N ctx act = true на всей конечной области (cases + decide)
- decide: true

## N-004 — REG-JOURNAL §7.1 (refused)

- тип нормы: liveness
- конечная область: 4 роли × 4 ресурса × 4 действия = 64 входов
- причина: obligation not expressible as verdict-on-act
- адекватность перевода НЕ заявляется — честный отказ в реестре

Границы: адекватность доказана ТОЛЬКО на конечной области модели (64 входов);
конечная область ≠ все входы; «адекватность для каждого бенефициара» — проверка
на входах, уровень B, НЕ заявляется (категориальная граница третьего аудита);
конфликт норм и lex-приоритеты — №73/№76; конвейер норма-спека → policy.json — №76;
юридическая сила REG-JOURNAL не заявляется (модельный регламент среза).
