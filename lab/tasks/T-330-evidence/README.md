# T-330 — одна карточка решения T-319 + Decision contract R0 (design only)

Главный документ: [T-330-DECISION-CONTRACT-R0.md](../../reports/T-330-DECISION-CONTRACT-R0.md) · [JSON](../../reports/T-330-DECISION-CONTRACT-R0.json).

**Только дизайн/текст:** одна owner-facing карточка T-319 — вопрос, 3 варианта A/B/C, рекомендация A, последствия, evidence links; минимальный `herness.decision.r0` — [schema](decision-r0.schema.json) и [design-only пример карточки](decision-card-t319.json) (не persisted, не ответ, не новая запись).

**Decision R0:** поля, состояния open/deferred/answered/withdrawn/expired; ответы option one-click / custom / later / batch; urgency, due_at, waiting_since, defer_until; evidence[] структурированные ссылки; ответы только owner. Сопоставление с data gaps и UI «что от меня» — в отчёте.

**Owner decisions:** выбрать A/B/C по T-319; при A — отдельно подписать re-admission D1/W03 D4; одобрить Decision contract + persisted write path для реальных ответов/очереди; одобрить следующий read-only UI slice. Кода/active deploy/новых полномочий нет; QF-hold/T-318 blocked.
