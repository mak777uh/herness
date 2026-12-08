import Proofs.Policy

/-!
# TOPOLOGY 4.1: композиция политик как алгебра (COMPOSE-R1)

Задача №47 TASKS.md (фаза 4; источник: эпистемическое ревью 06.12, блок 2 —
«Топология сети: транзитивность доверия, алгебра композиции политик»).

Композиция политик — объединение наборов правил: оба применения действуют,
запрет сильнее разрешения (Policy.T1), неявных разрешений нет (Policy.T2).

Законы моноида:
  M1 ассоциативность — группировка компонентов не меняет вердикт;
  M2 единица — пустой набор правил нейтрален как КОМПОНЕНТ композиции;
     сам по себе он запрещает всё (Policy.empty_policy_denies):
     единица алгебры НЕ есть разрешение;
  M3 наследование ограничений — запрет любой стороны запрещает композицию;
  M4 нет неявных разрешений — без allow ни в одной стороне композиция
     отказывает.

Теорема замены (A ⊑ C, B ⊑ C ⇒ инварианты сети; simulation/refinement,
assume-guarantee) — формулировка-цель следующего подсреза фазы 4
(3CELL-R1/REFUSE-R1): здесь НЕ формулируется и НЕ проверяется.

Модель не зависит от Rust-кода: проверяются свойства модели, не
соответствие кода. Это model_checked, не proven.

Шапка модуля — по прецеденту ChainInstances.lean: import первой строкой,
без module-ключевого слова (module-файлы дерева императивов не имеют,
а import после doc-комментария Lean отвергает). Доказательства — rw-паттерн
без simp-with-args: linter.unusedSimpArgs делает сборку красной.
-/

namespace Compose

/-- Единица композиции: пустой набор правил. -/
def unit : Policy.Rules := []

/-- Композиция политик: объединение наборов правил. -/
def compose (p q : Policy.Rules) : Policy.Rules := p ++ q

/-! ## M1. Ассоциативность -/

/-- Группировка компонентов не меняет вердикт композиции. -/
theorem compose_assoc (p q r : Policy.Rules) (tool action resource : String) :
    Policy.policyAllows (compose (compose p q) r) tool action resource
      = Policy.policyAllows (compose p (compose q r)) tool action resource := by
  unfold compose
  rw [List.append_assoc]

/-! ## M2. Единица -/

/-- Пустой набор правил нейтрален слева как компонент композиции. -/
theorem compose_unit_left (p : Policy.Rules) (tool action resource : String) :
    Policy.policyAllows (compose unit p) tool action resource
      = Policy.policyAllows p tool action resource := by
  unfold compose unit
  rw [List.nil_append]

/-- Пустой набор правил нейтрален справа как компонент композиции. -/
theorem compose_unit_right (p : Policy.Rules) (tool action resource : String) :
    Policy.policyAllows (compose p unit) tool action resource
      = Policy.policyAllows p tool action resource := by
  unfold compose unit
  rw [List.append_nil]

/-! ## M3. Наследование ограничений -/

/-- Запрет левой стороны наследуется композицией. -/
theorem deny_inherits_left (p q : Policy.Rules) (tool action resource : String)
    (h : Policy.hasDeny p tool action resource = true) :
    Policy.policyAllows (compose p q) tool action resource = false := by
  have hd : Policy.hasDeny (p ++ q) tool action resource = true := by
    unfold Policy.hasDeny at h ⊢
    rw [List.any_append, h]
    simp
  exact Policy.deny_beats_allow (p ++ q) tool action resource hd

/-- Запрет правой стороны наследуется композицией. -/
theorem deny_inherits_right (p q : Policy.Rules) (tool action resource : String)
    (h : Policy.hasDeny q tool action resource = true) :
    Policy.policyAllows (compose p q) tool action resource = false := by
  have hd : Policy.hasDeny (p ++ q) tool action resource = true := by
    unfold Policy.hasDeny at h ⊢
    rw [List.any_append, h]
    simp
  exact Policy.deny_beats_allow (p ++ q) tool action resource hd

/-! ## M4. Нет неявных разрешений -/

/-- Без allow ни в одной стороне композиция отказывает. -/
theorem compose_needs_allow (p q : Policy.Rules) (tool action resource : String)
    (hp : Policy.hasAllow p tool action resource = false)
    (hq : Policy.hasAllow q tool action resource = false) :
    Policy.policyAllows (compose p q) tool action resource = false := by
  have ha : Policy.hasAllow (p ++ q) tool action resource = false := by
    unfold Policy.hasAllow at hp hq ⊢
    rw [List.any_append, hp, hq]
    simp
  unfold Policy.policyAllows compose
  rw [ha]
  simp

end Compose
