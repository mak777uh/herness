import Proofs.Interchangeability

/-!
# LEAN-RUST-EQUIVALENCE-R1: forward simulation моста Impl↔Spec (№25)

E-0163, задача №25 TASKS.md (расширение третьего аудита 08.12,
docs/PLAN-ADEQUACY-REFINEMENT-LOWMEM-2026-12-08.md; доктрина:
CompCert — forward simulation, seL4 — лестница refinement;
словарь LTS/simulation из cslib-digest.md, ОБЩИЙ с №74 —
import Proofs.Interchangeability; БЕЗ lake-зависимости).

Мост Impl↔Spec на конечных трассах: forward simulation (рефайнмент
Impl ⊑ Spec) — S связывает старты и переносит каждый наблюдаемый шаг
Impl в шаг Spec; тогда всякая конечная трасса журнала Impl
исполняется и в Spec (FS1). Рефайнмент транзитивен (FS2) — лестница
норма-спека → policy.json → Rust-посредник → бинарник композиционна
в модели (ступень за ступенью). Негативный контроль: одна
отличающаяся observable-поле (метка ребра) — симуляция НЕ выводится
(FS3 контрапозиция FS1 + FS4 decide-пара implCell (read→audit) vs
specCell (read→write): ровно одно поле различает пару; машиностроимый
негатив по образцу HML-различающей формулы cslib-digest). Мост к №74
(FS5): наблюдательная эквивалентность ⇒ симуляции в обе стороны;
FS6: замена компонуется с рефайнментом (часть сети можно заменить,
рефайнмент на сеть сохраняется).

Главные утверждения (public, все — proof):
FS1 fs1_sim_trace_incl: Sim a c S поднимает исполняемость конечных
     трасс из a в c на S-связанных состояниях (индукция по трассе).
FS2 fs2_sim_trans: Sim a b S1 ∧ Sim b c S2 ⇒ ∃ S3, Sim a c S3
     (транзитивность ⊑ — композиция ступеней лестницы).
FS3 fs3_no_sim_of_trace_diff: трасса исполняется из старта a и не
     исполняется из старта c ⇒ симуляции a ⊑ c нет (контрапозиция).
FS4 fs4_negative: implCell/specCell — одно отличающееся
     observable-поле: симуляции НЕТ ни в одну сторону (decide на
     литералах + FS3; ядро вычислимо, пробник 3148c).
FS5 fs5_interchange_refinement: ObsEquiv a b (№74) ⇒ ∃ S, Sim a b S ∧
     ∃ T, Sim b a T (замена даёт рефайнмент в обе стороны).
FS6 fs6_refine_after_interchange: ObsEquiv a b ∧ Sim b c S ⇒
     ∃ S', Sim a c S' (замена части + рефайнмент сети компонуются).

Границы (NOT-CLAIMED): доказано о МОДЕЛИ (конечные LTS-ячейки), не о
Rust-коде — соответствие Rust-кода Lean-модели не заявляется
(лестница docs/REFINEMENT.md фиксирует статусы ступеней честно:
proved только для модельного моста, measured для паритета политики
и CI-сборки, absent для адекватности норм; прибор
bin/refinement_registry.py обязан красить ступень без статуса);
подъём Impl→Spec для модели, не для кода; бесконечные трассы не
рассматриваются (журнал конечен); слабая симуляция (τ-переходы) и
композиция ячеек (product LTS) — вне среза; детерминизм живой
комнаты — недоказанное допущение: контракт данных прибора, а НЕ
гипотеза теорем FS1-FS6 (формулировки от det не зависят);
Mathlib-версии (Deterministic.bisim_tfae) — отложенный лейн
(lake-manifest packages: [] — инвариант).

Уровни силы свидетельства: FS1-FS6 — proof; decide-факты пары —
proof на литералах (beq/String.decEq вычислимы ядром); законы
прибора bin/refinement_registry.py (ключи --check и --runs) — mechanical
check; seal/CI — official record; тексты — reading.

Техника: Lean 4.36, ядро без Mathlib; из №74 используются ТОЛЬКО
public-декларации (Cell/Edge/det/step/runTo/Sim/BisimTransfer/
ObsEquiv) — уравнения прогонов и перенос прогонов №74 непубличны,
поэтому здесь СВОИ уравнения (rfl) и свой перенос sim_runTo
(индукция по трассе, тот же скелет, что №74); absurd h (by simp)
вместо Option.noConfusion на none = some (урок 3363:
universe-mismatch); selective open — только нужные имена, свои
леммы не тенятся.
-/

namespace Simulation

open Interchange (Cell Edge det step runTo Sim BisimTransfer ObsEquiv)

/-! ## Собственные уравнения прогонов (непубличные уравнения №74 — свои rfl) -/

/-- bind на some — определение. -/
theorem bind_some_eq {α β : Type} (f : α → Option β) (x : α) :
    (some x).bind f = f x := rfl

/-- bind на none — определение. -/
theorem bind_none_eq {α β : Type} (f : α → Option β) :
    (none : Option α).bind f = none := rfl

/-- isSome на some — определение. -/
theorem isSome_some_eq {α : Type} (x : α) : (some x).isSome = true := rfl

/-- isSome на none — определение. -/
theorem isSome_none_eq {α : Type} : (none : Option α).isSome = false := rfl

/-- isSome ⇒ свидетель some. -/
theorem isSome_exists {α : Type} {o : Option α}
    (h : o.isSome = true) : ∃ x, o = some x := by
  cases o with
  | some x => exact ⟨x, rfl⟩
  | none => rw [isSome_none_eq] at h; exact absurd h (by simp)

/-- Прогон пустой трассы — уравнение (rfl по определению №74). -/
theorem runTo_nil (c : Cell) (s : String) :
    runTo c s [] = some s := rfl

/-- Прогон конс-трассы — уравнение (rfl по определению №74). -/
theorem runTo_cons (c : Cell) (s l : String) (ls : List String) :
    runTo c s (l :: ls) =
    (step c s l).bind (fun x => runTo c x ls) := rfl

/-- Симуляция переносит прогоны: S-связанные состояния дают
    S-связанные концы прогонов (индукция по трассе; свой перенос —
    уравнения №74 непубличны, скелет тот же). -/
theorem sim_runTo (a c : Cell) (S : String → String → Prop)
    (hsim : Sim a c S) :
    ∀ ls s t s', S s t → runTo a s ls = some s' →
    ∃ t', runTo c t ls = some t' ∧ S s' t' := by
  intro ls
  induction ls with
  | nil =>
      intro s t s' hS h
      rw [runTo_nil] at h
      injection h with hss
      exact ⟨t, runTo_nil c t, by rw [← hss]; exact hS⟩
  | cons l ls ih =>
      intro s t s' hS h
      rw [runTo_cons] at h
      cases hs : step a s l with
      | some sa =>
          rw [hs, bind_some_eq] at h
          obtain ⟨tc, htc, hSt⟩ := hsim.move s t hS l sa hs
          obtain ⟨t', hrt, hS'⟩ := ih sa tc s' hSt h
          refine ⟨t', ?_, hS'⟩
          rw [runTo_cons, htc, bind_some_eq]
          exact hrt
      | none =>
          rw [hs, bind_none_eq] at h
          exact absurd h (by simp)

/-! ## FS1: симуляция поднимает исполняемость трасс -/

/-- FS1: forward simulation поднимает исполняемость конечных трасс
    из реализации в спецификацию на S-связанных состояниях. -/
public theorem fs1_sim_trace_incl (a c : Cell) (S : String → String → Prop)
    (hsim : Sim a c S) :
    ∀ ls s t, S s t → (runTo a s ls).isSome = true →
    (runTo c t ls).isSome = true := by
  intro ls s t hS h
  obtain ⟨s', hs'⟩ := isSome_exists h
  obtain ⟨t', hrt, _⟩ := sim_runTo a c S hsim ls s t s' hS hs'
  rw [hrt]
  exact isSome_some_eq t'

/-! ## FS2: транзитивность рефайнмента (лестница композиционна) -/

/-- FS2: рефайнмент транзитивен — композиция симуляций снова
    симуляция; ступени лестницы docs/REFINEMENT.md собираются
    в модельную цепочку (норма → политика → посредник → бинарник
    доказывается ступень за ступенью в модели). -/
public theorem fs2_sim_trans (a b c : Cell)
    (S1 S2 : String → String → Prop)
    (h1 : Sim a b S1) (h2 : Sim b c S2) :
    ∃ S3, Sim a c S3 := by
  refine ⟨fun s t => ∃ u, S1 s u ∧ S2 u t, ⟨⟨b.start, h1.root, h2.root⟩, ?_⟩⟩
  intro s t ⟨u, hu1, hu2⟩ l s' hsa
  obtain ⟨u', hbu, hu1'⟩ := h1.move s u hu1 l s' hsa
  obtain ⟨t', hct, hu2'⟩ := h2.move u t hu2 l u' hbu
  exact ⟨t', hct, u', hu1', hu2'⟩

/-! ## FS3: различающая трасса ⇒ симуляции нет -/

/-- FS3: если конечная трасса исполняется из старта реализации и не
    исполняется из старта спецификации — никакой forward simulation
    Impl ⊑ Spec нет (контрапозиция FS1). -/
public theorem fs3_no_sim_of_trace_diff (a c : Cell) (ls : List String)
    (h1 : (runTo a a.start ls).isSome = true)
    (h2 : (runTo c c.start ls).isSome = false) :
    ∀ S, ¬ Sim a c S := by
  intro S hsim
  have hlift := fs1_sim_trace_incl a c S hsim ls a.start c.start
    hsim.root h1
  rw [hlift] at h2
  exact absurd h2 (by simp)

/-! ## FS4: конкретная пара с одним отличающимся observable-полем (decide) -/

/-- Модель реализации (Impl): read → audit. -/
public def implCell : Cell where
  states := ["i0", "i1", "i2"]
  start := "i0"
  edges := [{ src := "i0", label := "read", dst := "i1" },
            { src := "i1", label := "audit", dst := "i2" }]

/-- Модель спецификации (Spec): отличается от реализации ровно
    одним observable-полем — меткой второго ребра (write, не audit). -/
public def specCell : Cell where
  states := ["s0", "s1", "s2"]
  start := "s0"
  edges := [{ src := "s0", label := "read", dst := "s1" },
            { src := "s1", label := "write", dst := "s2" }]

/-- Обе ячейки детерминированы (контракт данных прибора; теоремы
    FS1-FS3 от det не зависят — детерминизм здесь не гипотеза). -/
public theorem cells_det : det implCell = true ∧ det specCell = true := by
  decide

/-- Различающие трассы: [read, audit] исполняется только
    реализацией, [read, write] — только спецификацией (одно
    observable-поле различает пару в обе стороны). -/
public theorem cells_trace_diff :
    (runTo implCell implCell.start ["read", "audit"]).isSome = true ∧
    (runTo specCell specCell.start ["read", "audit"]).isSome = false ∧
    (runTo specCell specCell.start ["read", "write"]).isSome = true ∧
    (runTo implCell implCell.start ["read", "write"]).isSome = false := by
  decide

/-- FS4: ячейки с одним отличающимся observable-полем — симуляция
    не выводится НИ В ОДНУ сторону (машиностроимый негатив по
    образцу HML-различающей формулы cslib-digest). -/
public theorem fs4_negative :
    (∀ S, ¬ Sim implCell specCell S) ∧ (∀ S, ¬ Sim specCell implCell S) := by
  obtain ⟨h1, h2, h3, h4⟩ := cells_trace_diff
  exact ⟨fs3_no_sim_of_trace_diff implCell specCell ["read", "audit"] h1 h2,
         fs3_no_sim_of_trace_diff specCell implCell ["read", "write"] h3 h4⟩

/-! ## FS5/FS6: мост к №74 — замена компонуется с рефайнментом -/

/-- FS5: наблюдательная эквивалентность (№74, ObsEquiv) даёт
    рефайнмент в обе стороны: замена частей сети не ломает
    модельную лестницу (бисимуляция — частный случай симуляции
    в каждую сторону). -/
public theorem fs5_interchange_refinement (a b : Cell)
    (h : ObsEquiv a b) :
    ∃ S, Sim a b S ∧ ∃ T, Sim b a T := by
  obtain ⟨R, hR⟩ := h
  refine ⟨R, ⟨hR.root, ?_⟩, fun t s => R s t, ⟨hR.root, ?_⟩⟩
  · intro s t hr l s' hsa
    exact hR.forward s t hr l s' hsa
  · intro t s hts l t' hbt
    exact hR.backward s t hts l t' hbt

/-- FS6: замена (№74) компонуется с рефайнментом (№25): если часть
    сети заменяема на b и сеть рефайнится в c, то и с частью a сеть
    рефайнится в c (лестница: эквивалентная подстановка не меняет
    отношение к спецификации). -/
public theorem fs6_refine_after_interchange (a b c : Cell)
    (hab : ObsEquiv a b) (S : String → String → Prop)
    (hbc : Sim b c S) :
    ∃ S', Sim a c S' := by
  obtain ⟨S1, h1⟩ := fs5_interchange_refinement a b hab
  obtain ⟨S3, h3⟩ := fs2_sim_trans a b c S1 S h1.1 hbc
  exact ⟨S3, h3⟩

end Simulation
