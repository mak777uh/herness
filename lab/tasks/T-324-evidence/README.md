# T-324 — автоматические предложения вариантов интерфейса (design/prereg)

Главный документ: [T-324-AUTO-UI-VARIANT-PROPOSALS.md](../../reports/T-324-AUTO-UI-VARIANT-PROPOSALS.md) · [JSON](../../reports/T-324-AUTO-UI-VARIANT-PROPOSALS.json).

**Optional static mock:** [proposal-in-context.png](proposal-in-context.png) — 1600×860, synthetic. Пример «Как показывать 100 задач?»: A1 Плотные строки (рекомендован), A2 Фокус-инбокс, A3 Две вкладки; trade-offs, один клик / свой вариант / позже / не спрашивать; запись выбора.

Схема и prereg: [proposal.schema.json](proposal.schema.json), [prereg.json](prereg.json), [feedback-questions.json](feedback-questions.json).

**Коротко:** предлагать только когда (T4) нужна преференция владельца + (T5) дёшево вариантить + есть T1 новый класс / T2 повторяющаяся боль ≥2 / T3 дорогая неоднозначность / T6 явная просьба; не каждый чих; бюджеты ≤1/задачу, ≤1/день, ≤3/неделю; 2–4 варианта с одним recommended и честными trade-offs; рекомендация не выбирается сама; место — задача/очередь решений, не мета-чат; запись выбора + короткий фидбек; baseline NOT_RUN; стоп при шуме/отсутствии пользы.

Только design/prereg/static mock; no runtime/deploy/network/LLM/keys/active/new powers; QF hold T-317 NO-GO/BLOCKED 0/4 и T-318 blocked остаются. Synthetic data; кнопки в HTML — демо-заглушки.
