import Proofs.Policy
import Proofs.Compose

/-!
# TOPOLOGY 4.2: трёхъячеистый прогон (3CELL-R1)

Задача №47 TASKS.md (фаза 4.2; источник: эпистемическое ревью 06.12,
блок 1 «Топология сети» и блок 2).

Трёхъячеистый прогон сети: субъект A соединяется с C через среднюю
ячейку B. Строится НА алгебре композиции из среза 4.1 (Compose.lean):
цепочка — это дважды применённая композиция, единица и ассоциативность
наследуются из моноида.

Три вопроса:
  1. Видит ли A ограничения C через B?
  2. Меняет ли формально пустая средняя ячейка видимость?
  3. Влияет ли расстановка скобок (A·B)·C vs A·(B·C)?

Ответы:
  R1 — видит: запрет удалённой ячейки C запрещает цепочку при любом
       содержимом A и B — локальные разрешения не перекрывают
       удалённый запрет (запрет сильнее разрешения, Policy.T1);
  R2 — не меняет: средняя ячейка-единица (Compose.unit) нейтральна;
  R3 — не влияет: группировка ячеек не меняет вердикт
       (списковая ассоциативность).

Теорема замены (A ⊑ C, B ⊑ C ⇒ инварианты сети; simulation/refinement,
assume-guarantee) — формулировка-цель следующего подсреза 4.3
(REFUSE-R1): здесь НЕ формулируется и НЕ проверяется. Критерий
ацикличности — из №25, вне этого среза.

Модель не зависит от Rust-кода: проверяются свойства модели, не
соответствие кода. Это model_checked, не proven.

Шапка модуля — по прецеденту ChainInstances.lean: import первой
строкой, без module-ключевого слова (урок цикла 38: import после
doc-комментария Lean отвергает). Доказательства rw-паттерном без
simp-with-args (урок цикла 38: linter.unusedSimpArgs красит сборку);
have-шаги с уже развёрнутой формой (b ++ c) — по прецеденту
Compose.lean M3 deny_inherits_right: unfold в гипотезе без compose-терма
падает (дефект 3132, фикс 3132b).
-/

namespace ThreeCell

/-- Цепочка трёх ячеек: A соединяется с C через среднюю ячейку B. -/
def chain3 (a b c : Policy.Rules) : Policy.Rules :=
  Compose.compose a (Compose.compose b c)

/-! ## R1. A видит ограничения C через B -/

/-- Удалённый запрет: если ячейка C запрещает запрос, цепочка A→B→C
отказывает при любом содержимом A и B — локальные разрешения не
перекрывают удалённый запрет. -/
theorem remote_deny_visible (a b c : Policy.Rules)
    (tool action resource : String)
    (h : Policy.hasDeny c tool action resource = true) :
    Policy.policyAllows (chain3 a b c) tool action resource = false := by
  have hbc : Policy.hasDeny (b ++ c) tool action resource = true := by
    unfold Policy.hasDeny at h ⊢
    rw [List.any_append, h]
    simp
  have hchain : Policy.hasDeny (a ++ (b ++ c)) tool action resource
      = true := by
    unfold Policy.hasDeny at hbc ⊢
    rw [List.any_append, hbc]
    simp
  unfold chain3 Compose.compose
  exact Policy.deny_beats_allow (a ++ (b ++ c)) tool action resource hchain

/-! ## R2. Пустая средняя ячейка нейтральна -/

/-- Средняя ячейка-единица (Compose.unit) не меняет видимость:
цепочка A→[]→C совпадает по вердикту с композицией A и C. -/
theorem middle_unit_neutral (a c : Policy.Rules)
    (tool action resource : String) :
    Policy.policyAllows (chain3 a Compose.unit c) tool action resource
      = Policy.policyAllows (Compose.compose a c) tool action resource := by
  unfold chain3 Compose.compose Compose.unit
  rw [List.nil_append]

/-! ## R3. Группировка ячеек не влияет -/

/-- Группировка (A·B)·C совпадает по вердикту с A·(B·C): видимость
ограничений в цепочке не зависит от расстановки скобок. -/
theorem chain3_regroup (a b c : Policy.Rules)
    (tool action resource : String) :
    Policy.policyAllows (chain3 a b c) tool action resource
      = Policy.policyAllows
        (Compose.compose (Compose.compose a b) c) tool action resource := by
  unfold chain3 Compose.compose
  rw [List.append_assoc]

end ThreeCell
