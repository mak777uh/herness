import Proofs.PartBridge

/-!
# TOPOLOGY 4.3: отказ до соединения с причиной (REFUSE-R1)

Задача №47 TASKS.md (фаза 4.3; источник: эпистемическое ревью 06.12,
блок 1 «Топология сети»).

Отказ до соединения с причиной: семантика причины отказа переносится
из текста задачи №47 в машинный контур. Стартовая точка — вычислимая
проверка совместимости пулов PartBridge.compatCheck и теорема
no_bridge_of_incompatible (T1): несовместимые пулы не соединяются.

Три вопроса:
  1. Порождает ли несовместимость причину — конкретную пару правил?
  2. Опровергает ли предъявленная причина сам мост?
  3. Есть ли ложные отказы — отказ без причины?

Ответы:
  FR1 — порождает: PartBridge.compatCheck = false ⇒ существует
        свидетель-пара ra ∈ a.pool.rules, rb ∈ b.pool.rules с
        PartBridge.clashes ra rb = true (пара duty/deny на общей цели);
  FR2 — опровергает: из свидетеля восстанавливается any = true,
        что противоречит br.compat — PartBridge.Bridge a b пуст. Это
        конструктивное усиление no_bridge_of_incompatible: не просто
        «моста нет», а вот причина;
  FR3 — нет: если все пары правил бесконфликтны,
        PartBridge.compatCheck = true.

Вместе FR1+FR3: отказ ⇔ причина. Транспорт причины (HSJ-журнал,
сеть) вне среза. Теорема замены (A ⊑ C, B ⊑ C ⇒ инварианты сети;
simulation/refinement, assume-guarantee) — формулировка-цель
следующего этапа фазы 4: здесь НЕ формулируется и НЕ проверяется.
Критерий ацикличности — из №25, вне этого среза.

Модель не зависит от Rust-кода: проверяются свойства модели, не
соответствие кода. Это model_checked, не proven.

Шапка модуля — по прецеденту ChainInstances.lean: import первой
строкой, без module-ключевого слова (урок цикла 38: import после
doc-комментария Lean отвергает). Доказательства rw-паттерном без
simp-with-args (урок цикла 38: linter.unusedSimpArgs красит сборку);
have с явным типом вместо rw по бета-редексу — unfold и rw только
по термам, СОДЕРЖАЩИМСЯ синтаксически (урок цикла 39). Имена PartBridge
ВСЕГДА с префиксом пространства (фикс 3142b: голые имена autoImplicit
принимает за неизвестные переменные).
-/

namespace Refuse

/-! ## FR1. Несовместимость порождает свидетель-пару -/

/-- Отказ до соединения с причиной: если пулы несовместимы
(PartBridge.compatCheck = false), существует свидетель-пара правил
duty/deny на общей цели — причина отказа извлекается из самой проверки. -/
theorem refuse_reason_exists (a b : PartBridge.Part)
    (h : PartBridge.compatCheck a.pool b.pool = false) :
    ∃ ra rb, ra ∈ a.pool.rules ∧ rb ∈ b.pool.rules ∧
      PartBridge.clashes ra rb = true := by
  unfold PartBridge.compatCheck at h
  cases hany : (a.pool.rules.any fun ra => b.pool.rules.any fun rb => PartBridge.clashes ra rb) with
  | true =>
      rw [List.any_eq_true] at hany
      obtain ⟨ra, hra, hinner⟩ := hany
      have hinner' : (b.pool.rules.any fun rb => PartBridge.clashes ra rb) = true := hinner
      rw [List.any_eq_true] at hinner'
      obtain ⟨rb, hrb, hcl⟩ := hinner'
      exact ⟨ra, rb, hra, hrb, hcl⟩
  | false =>
      rw [hany] at h
      simp at h

/-! ## FR2. Свидетель опровергает мост -/

/-- Предъявленный свидетель опровергает сам мост: если пара правил
конфликтует, значение PartBridge.Bridge a b невозможно — его
доказательство br.compat противоречило бы any = true, восстановленному
из свидетеля. -/
theorem reason_refutes_bridge (a b : PartBridge.Part) (ra rb : PartBridge.Rule)
    (ha : ra ∈ a.pool.rules) (hb : rb ∈ b.pool.rules)
    (hcl : PartBridge.clashes ra rb = true)
    (br : PartBridge.Bridge a b) : False := by
  have hany : (a.pool.rules.any fun ra' => b.pool.rules.any fun rb' => PartBridge.clashes ra' rb') = true :=
    List.any_eq_true.mpr ⟨ra, ha, List.any_eq_true.mpr ⟨rb, hb, hcl⟩⟩
  have hc : PartBridge.compatCheck a.pool b.pool = true := br.compat
  unfold PartBridge.compatCheck at hc
  rw [hany] at hc
  simp at hc

/-! ## FR3. Нет ложных отказов -/

/-- Если конфликтных пар нет — все пары правил бесконфликтны —
пулы совместимы: PartBridge.compatCheck = true, отказа без причины
не бывает. -/
theorem compat_from_no_reason (a b : PartBridge.Part)
    (h : ∀ ra rb, ra ∈ a.pool.rules → rb ∈ b.pool.rules →
      PartBridge.clashes ra rb = false) :
    PartBridge.compatCheck a.pool b.pool = true := by
  unfold PartBridge.compatCheck
  cases hany : (a.pool.rules.any fun ra => b.pool.rules.any fun rb => PartBridge.clashes ra rb) with
  | false => rfl
  | true =>
      rw [List.any_eq_true] at hany
      obtain ⟨ra, hra, hinner⟩ := hany
      have hinner' : (b.pool.rules.any fun rb => PartBridge.clashes ra rb) = true := hinner
      rw [List.any_eq_true] at hinner'
      obtain ⟨rb, hrb, hcl⟩ := hinner'
      have hcl' : PartBridge.clashes ra rb = true := hcl
      rw [h ra rb hra hrb] at hcl'
      exact Bool.noConfusion hcl'

end Refuse
