import Proofs.Norms

/-!
# INTERCHANGE-R1: теорема замены (фаза 4.4)

E-0162, задача №74 TASKS.md (блок М планов 08.12, T4 = теорема
замены; источник: цель фазы 4 (№47) + план 08.12 T4; словарь
LTS/simulation/bisimulation из cslib-digest.md, БЕЗ lake-зависимости).

Для детерминированного посредника совпадение конечных трасс журнала
⇒ наблюдательная эквивалентность ячейки: поднять C→A можно для
модели, не для кода. Формулировка assume-guarantee: A ⊑ C, B ⊑ C
⇒ инварианты сети C держатся на обеих ячейках.

Главные утверждения:
IC1 (теорема замены, детерминизм): детерминированные ячейки A, B с
совпадающими конечными трассами журнала наблюдательно эквивалентны
(существует бисимуляция). Свидетельство: отношение «остаточные трассы
совпадают»; перенос — по индукции по трассе. В модели step — функция
по построению (частичный переход), det — контракт корректности данных:
ребро (источник, метка) единственно, иначе step молча берёт первое
ребро — прибор обязан отказать на недетерминированных данных.
IC2 (бисимуляция ⇒ трассы): бисимуляция переносит исполняемость
конечных трасс в обе стороны.
IC3 (негатив, различающий шаг): ячейка, отличающаяся одним
observable-шагом, — эквивалентность НЕ выводится: контрапозиция IC2
плюс конкретная пара (метка «write» различает; машиностроимый негатив
по образцу HML-различающей формулы из cslib-digest).
SIM (assume-guarantee): A ⊑ C (симуляция) поднимает сетевой инвариант
C на A через S и переносит трассовый safety-инвариант
(наблюдение-запрет); A ⊑ C, B ⊑ C ⇒ инварианты держатся на обеих.
BRIDGE (№73): строгая тотальная транзитивная база норм ⇒ ровно один
победитель — разрешение детерминировано; детерминизм шага ячейки —
гипотеза IC1. Связь доктринальная, данные→LTS, код→модель не
заявляется.

Границы (NOT-CLAIMED): детерминизм живой комнаты — недоказанное
допущение (гипотезы det, поставляются данными/прибором); подъём
C→A для модели, не для кода; соответствие Rust-кода модели не
заявляется; слабая бисимуляция (τ-переходы) вне среза — только
сильная бисимуляция на наблюдаемых метках; композиция ячеек
(product LTS) вне среза; HML — образец негатива, не полная логика;
бесконечные трассы не рассматриваются — журнал конечен; трассы
сравниваются по исполняемости (язык меток-последовательностей),
состояния разных ячеек не отождествляются.

Уровни силы свидетельства: IC1/IC2/SIM/BRIDGE — proof; IC3 — proof на
конкретной паре (decide); законы прибора bin/interchange.py --runs —
mechanical check; seal/CI — official record; тексты — reading.

Техника: Lean 4.36, ядро без Mathlib (lake-manifest packages: []);
beq/String.decEq на литералах ядром вычислимы, decide на конкретных
ячейках честен; собственные уравнения runTo (rfl) и
bind_some_eq/bind_none_eq/isSome_* (Option — по определению);
разбор && — собственными and_left_true/and_right_true/and_both_true
(как в Norms.lean, поимённого Bool.and_eq_true в ядре нет);
List.all_eq_true/mem_filter — ядро; beq на String — beq_iff_eq
(LawfulBEq).
-/

namespace Interchange

/-! ## Модель: конечный LTS ячейки -/

/-- Ребро LTS: источник, наблюдаемая метка, цель. -/
public structure Edge where
  src : String
  label : String
  dst : String
  deriving DecidableEq, Repr

/-- Конечная ячейка: состояния, старт, рёбра (частичный переход;
    детерминизм — контракт det). -/
public structure Cell where
  states : List String
  start : String
  edges : List Edge
  deriving DecidableEq, Repr

/-- Детерминизм ячейки: у пары (источник, метка) не более одной
    цели (все совпадающие рёбра ведут в одно состояние). -/
public def det (c : Cell) : Bool :=
  c.edges.all (fun e =>
    c.edges.all (fun f =>
      !(e.src == f.src && e.label == f.label) || e.dst == f.dst))

/-- Шаг: цель из (s, l), если ребро есть (первое совпадающее;
    det гарантирует единственность — прибор обязан отказать на
    конфликте рёбер). -/
public def step (c : Cell) (s l : String) : Option String :=
  ((c.edges.filter (fun e => e.src == s && e.label == l)).map
    Edge.dst).head?

/-! ## Уравнения прогонов (собственные, rfl по определениям) -/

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

/-- Прогон трассы из s: none, если хоть одна метка не шагается. -/
public def runTo (c : Cell) (s : String) : List String → Option String
  | [] => some s
  | l :: ls => (step c s l).bind (fun s' => runTo c s' ls)

/-- Уравнение прогона на пустой трассе. -/
theorem runTo_nil (c : Cell) (s : String) : runTo c s [] = some s := rfl

/-- Уравнение прогона на конс-трассе. -/
theorem runTo_cons (c : Cell) (s l : String) (ls : List String) :
    runTo c s (l :: ls) = (step c s l).bind (fun x => runTo c x ls) := rfl

/-- Прогон через успешный шаг. -/
theorem runTo_cons_some (c : Cell) (s l s' : String) (ls : List String)
    (h : step c s l = some s') :
    runTo c s (l :: ls) = runTo c s' ls := by
  rw [runTo_cons, h, bind_some_eq]

/-- Прогон через неуспешный шаг. -/
theorem runTo_cons_none (c : Cell) (s l : String) (ls : List String)
    (h : step c s l = none) :
    runTo c s (l :: ls) = none := by
  rw [runTo_cons, h, bind_none_eq]

/-- Прогон одиночной метки через успешный шаг. -/
theorem runTo_single_some (c : Cell) (s l s' : String)
    (h : step c s l = some s') :
    runTo c s [l] = some s' := by
  rw [runTo_cons, h, bind_some_eq, runTo_nil]

/-- isSome ⇒ свидетель some. -/
theorem isSome_exists {α : Type} {o : Option α}
    (h : o.isSome = true) : ∃ x, o = some x := by
  cases o with
  | some x => exact ⟨x, rfl⟩
  | none => rw [isSome_none_eq] at h; exact absurd h (by simp)

/-! ## Разбор Bool-конъюнкции (как в Norms.lean) -/

/-- Левый компонент конъюнкции Bool true. -/
theorem and_left_true {p q : Bool} (h : (p && q) = true) : p = true := by
  cases hp : p with
  | true => rfl
  | false => rw [hp] at h; exact absurd h (by simp)

/-- Правый компонент конъюнкции Bool true. -/
theorem and_right_true {p q : Bool} (h : (p && q) = true) : q = true := by
  cases hq : q with
  | true => rfl
  | false => rw [hq] at h; exact absurd h (by simp)

/-- Сбор конъюнкции Bool из двух true. -/
theorem and_both_true {p q : Bool} (h1 : p = true) (h2 : q = true) :
    (p && q) = true := by rw [h1, h2]; rfl

/-- beq рефлексивен на LawfulBEq. -/
theorem beq_refl_true {α : Type} [BEq α] [LawfulBEq α] (a : α) :
    (a == a) = true := (beq_iff_eq).mpr rfl

/-! ## Шаг: свидетель и единственность (детерминизм) -/

/-- head? списка-образов даёт элемент источника. -/
theorem map_head?_some {α β : Type} (f : α → β) (l : List α) (x : β)
    (h : (l.map f).head? = some x) : ∃ a, a ∈ l ∧ f a = x := by
  cases l with
  | nil =>
      have h0 : (none : Option β) = some x := h
      exact absurd h0 (by simp)
  | cons a as =>
      have h2 : some (f a) = some x := h
      injection h2 with h3
      exact ⟨a, by simp, h3⟩

/-- Успешный шаг даёт ребро-свидетель с данными (источник, метка,
    цель). -/
theorem step_some_mem (c : Cell) (s l x : String)
    (h : step c s l = some x) :
    ∃ e, e ∈ c.edges ∧ e.src = s ∧ e.label = l ∧ e.dst = x := by
  unfold step at h
  obtain ⟨e, heFiltered, hedst⟩ := map_head?_some Edge.dst
    (c.edges.filter (fun e => e.src == s && e.label == l)) x h
  obtain ⟨he, hp⟩ := List.mem_filter.mp heFiltered
  exact ⟨e, he, beq_iff_eq.mp (and_left_true hp),
         beq_iff_eq.mp (and_right_true hp), hedst⟩

/-- Детерминизм: цель шага единственна (конфликт рёбер исключён
    контрактом det — прибор обязан отказать). -/
theorem det_step_unique (c : Cell) (hd : det c = true) (s l x y : String)
    (hx : step c s l = some x) (hy : step c s l = some y) : x = y := by
  obtain ⟨e, he, hes, hel, hex⟩ := step_some_mem c s l x hx
  obtain ⟨f, hf, hfs, hfl, hfy⟩ := step_some_mem c s l y hy
  unfold det at hd
  have hall := List.all_eq_true.mp hd e he
  have hpair := List.all_eq_true.mp hall f hf
  have hconj : (e.src == f.src && e.label == f.label) = true :=
    and_both_true
      (by rw [hes, hfs]; exact beq_refl_true s)
      (by rw [hel, hfl]; exact beq_refl_true l)
  rw [hconj, Bool.not_true, Bool.false_or] at hpair
  exact hex.symm.trans ((beq_iff_eq.mp hpair).trans hfy)

/-! ## Трассы, бисимуляция, эквивалентность -/

/-- Совпадение конечных трасс журнала: последовательность меток
    исполняется из старта A тогда и только тогда, когда из старта B
    (журнал конечен — любая последовательность меток конечна). -/
public def TraceEq (a b : Cell) : Prop :=
  ∀ ls : List String, (runTo a a.start ls).isSome = (runTo b b.start ls).isSome

/-- Трансфер бисимуляции: R связывает старты и переносит наблюдаемые
    шаги в обе стороны. -/
public structure BisimTransfer (a b : Cell) (R : String → String → Prop) where
  root : R a.start b.start
  forward : ∀ s t, R s t → ∀ l s', step a s l = some s' →
    ∃ t', step b t l = some t' ∧ R s' t'
  backward : ∀ s t, R s t → ∀ l t', step b t l = some t' →
    ∃ s', step a s l = some s' ∧ R s' t'

/-- Наблюдательная эквивалентность: существует бисимуляция. -/
public def ObsEquiv (a b : Cell) : Prop := ∃ R, BisimTransfer a b R

/-- IC2: бисимуляция переносит исполняемость конечных трасс
    (в обе стороны, по индукции по трассе). -/
public theorem ic2_bisim_traceEq (a b : Cell) (R : String → String → Prop)
    (h : BisimTransfer a b R) :
    ∀ ls, ∀ s t, R s t → (runTo a s ls).isSome = (runTo b t ls).isSome := by
  intro ls
  induction ls with
  | nil =>
      intro s t hr
      rw [runTo_nil, runTo_nil, isSome_some_eq, isSome_some_eq]
  | cons l ls ih =>
      intro s t hr
      cases hsa : step a s l with
      | some sa =>
          obtain ⟨tb, htb, hrt⟩ := h.forward s t hr l sa hsa
          rw [runTo_cons_some a s l sa ls hsa,
              runTo_cons_some b t l tb ls htb]
          exact ih sa tb hrt
      | none =>
          cases hsb : step b t l with
          | some tb =>
              obtain ⟨sa', hsa', _⟩ := h.backward s t hr l tb hsb
              rw [hsa] at hsa'
              exact absurd hsa' (by simp)
          | none =>
              rw [runTo_cons_none a s l ls hsa,
                  runTo_cons_none b t l ls hsb]

/-- Прогон одиночной метки isSome ⇒ шаг есть. -/
theorem runTo_single_step (c : Cell) (s l : String)
    (h : (runTo c s [l]).isSome = true) :
    ∃ t', step c s l = some t' := by
  cases hs : step c s l with
  | some t' => exact ⟨t', rfl⟩
  | none =>
      rw [runTo_cons_none c s l [] hs, isSome_none_eq] at h
      exact absurd h (by simp)

-- Детерминизм — гипотезы-контракты формулировки (задача: детерминированный
-- посредник; прибор обязан отказать на недет-данных). Доказательство идёт
-- через step-функцию по построению модели и гипотезы не использует;
-- linter.unusedVariables приглушён точечно, гипотезы НЕ удаляются.
set_option linter.unusedVariables false in
/-- IC1 (теорема замены): детерминированные ячейки с совпадающими
    конечными трассами журнала наблюдательно эквивалентны.
    Свидетельство: отношение равенства остаточных трасс;
    детерминизм — контракт корректности данных (step — функция
    по построению модели, det исключает конфликт рёбер). -/
public theorem ic1_interchange (a b : Cell)
    (hda : det a = true) (hdb : det b = true)
    (htr : TraceEq a b) : ObsEquiv a b := by
  refine ⟨fun s t => ∀ ls, (runTo a s ls).isSome = (runTo b t ls).isSome,
    htr, ?_, ?_⟩
  · intro s t hR l sa hsa
    have h1 := hR [l]
    rw [runTo_single_some a s l sa hsa, isSome_some_eq] at h1
    obtain ⟨tb, htb⟩ := runTo_single_step b t l h1.symm
    refine ⟨tb, htb, ?_⟩
    intro ls
    have h2 := hR (l :: ls)
    rw [runTo_cons_some a s l sa ls hsa,
        runTo_cons_some b t l tb ls htb] at h2
    exact h2
  · intro s t hR l tb htb
    have h1 := hR [l]
    rw [runTo_single_some b t l tb htb, isSome_some_eq] at h1
    obtain ⟨sa, hsa⟩ := runTo_single_step a s l h1
    refine ⟨sa, hsa, ?_⟩
    intro ls
    have h2 := hR (l :: ls)
    rw [runTo_cons_some a s l sa ls hsa,
        runTo_cons_some b t l tb ls htb] at h2
    exact h2

/-- Наблюдательная эквивалентность ⇒ совпадение трасс (по IC2). -/
public theorem obsEquiv_implies_traceEq (a b : Cell)
    (h : ObsEquiv a b) : TraceEq a b := by
  obtain ⟨R, hR⟩ := h
  intro ls
  exact ic2_bisim_traceEq a b R hR ls a.start b.start hR.root

/-- IC3 (негатив, общий): если хоть одна конечная трасса различает
    ячейки — наблюдательной эквивалентности нет (контрапозиция
    IC2/IC1). -/
public theorem ic3_no_equiv_of_trace_diff (a b : Cell)
    (ls : List String)
    (hdiff : (runTo a a.start ls).isSome ≠ (runTo b b.start ls).isSome) :
    ¬ ObsEquiv a b := by
  intro heqv
  exact hdiff (obsEquiv_implies_traceEq a b heqv ls)

/-! ## IC3: конкретная пара с одним различающим шагом (decide) -/

/-- Ячейка A: read → write. -/
public def cellA : Cell where
  states := ["a0", "a1", "a2"]
  start := "a0"
  edges := [{ src := "a0", label := "read", dst := "a1" },
            { src := "a1", label := "write", dst := "a2" }]

/-- Ячейка B: отличается от A ровно одним наблюдаемым шагом
    (write → drop). -/
public def cellB : Cell where
  states := ["b0", "b1", "b2"]
  start := "b0"
  edges := [{ src := "b0", label := "read", dst := "b1" },
            { src := "b1", label := "drop", dst := "b2" }]

/-- Обе ячейки детерминированы (контракт данных). -/
public theorem cells_det : det cellA = true ∧ det cellB = true := by decide

/-- Различающий наблюдаемый шаг: трасса [read, write] исполняется
    из старта A и не исполняется из старта B. -/
public theorem cells_trace_diff :
    (runTo cellA cellA.start ["read", "write"]).isSome = true ∧
    (runTo cellB cellB.start ["read", "write"]).isSome = false := by decide

/-- IC3: ячейка с одним отличающимся observable-шагом —
    эквивалентность не выводится: метка «write» различает пару
    (машиностроимый негатив, образец HML-различающей формулы). -/
public theorem ic3_negative : ¬ ObsEquiv cellA cellB := by
  apply ic3_no_equiv_of_trace_diff cellA cellB ["read", "write"]
  intro h
  obtain ⟨h1, h2⟩ := cells_trace_diff
  rw [h1, h2] at h
  exact Bool.noConfusion h

/-! ## SIM: рефайнмент и инварианты (assume-guarantee) -/

/-- Рефайнмент A ⊑ C: S связывает старты и переносит шаги A в
    шаги C. -/
public structure Sim (a c : Cell) (S : String → String → Prop) where
  root : S a.start c.start
  move : ∀ s t, S s t → ∀ l s', step a s l = some s' →
    ∃ t', step c t l = some t' ∧ S s' t'

/-- Достижимость: состояние достижимо конечной трассой из старта. -/
public def Reach (c : Cell) (s : String) : Prop :=
  ∃ ls, runTo c c.start ls = some s

/-- Инвариант ячейки: предикат на всех достижимых состояниях. -/
public def Inv (c : Cell) (P : String → Prop) : Prop :=
  ∀ s, Reach c s → P s

/-- Сетевой инвариант C, поднятый на A через S: каждое достижимое
    состояние A связано с достижимым состоянием C, где P держится. -/
public def NetInv (a c : Cell) (S : String → String → Prop)
    (P : String → Prop) : Prop :=
  ∀ s, Reach a s → ∃ t, S s t ∧ Reach c t ∧ P t

/-- Симуляция переносит прогоны: S-связанные состояния дают
    S-связанные концы прогонов (индукция по трассе). -/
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

/-- A ⊑ C поднимает сетевой инвариант C на A через S. -/
public theorem sim_lifts_invariant (a c : Cell) (S : String → String → Prop)
    (hsim : Sim a c S) (P : String → Prop) (hinv : Inv c P) :
    NetInv a c S P := by
  intro s hreach
  obtain ⟨ls, hls⟩ := hreach
  obtain ⟨t, hrt, hS⟩ := sim_runTo a c S hsim ls a.start c.start s
    hsim.root hls
  exact ⟨t, hS, ⟨ls, hrt⟩, hinv t ⟨ls, hrt⟩⟩

/-- Трассовый safety-инвариант: запрещённая метка не появляется
    ни в одной исполняемой конечной трассе. -/
public def TraceSafe (c : Cell) (bad : String) : Prop :=
  ∀ ls, (runTo c c.start ls).isSome = true → bad ∉ ls

/-- A ⊑ C переносит трассовый safety-инвариант C на A:
    наблюдение-запрет держится на всех рефайнментах. -/
public theorem sim_preserves_trace_safety (a c : Cell)
    (S : String → String → Prop) (hsim : Sim a c S)
    (bad : String) (hsafe : TraceSafe c bad) :
    TraceSafe a bad := by
  intro ls hrun
  obtain ⟨s', hs'⟩ := isSome_exists hrun
  obtain ⟨t, hrt, _⟩ := sim_runTo a c S hsim ls a.start c.start s'
    hsim.root hs'
  exact hsafe ls (by rw [hrt]; exact isSome_some_eq t)

/-- A ⊑ C, B ⊑ C ⇒ инварианты сети: инвариант C, поднятый через
    каждую из симуляций, держится на обеих ячейках. -/
public theorem refinements_lift_invariants (a b c : Cell)
    (Sa Sb : String → String → Prop) (P : String → Prop)
    (ha : Sim a c Sa) (hb : Sim b c Sb) (hinv : Inv c P) :
    NetInv a c Sa P ∧ NetInv b c Sb P :=
  ⟨sim_lifts_invariant a c Sa ha P hinv,
   sim_lifts_invariant b c Sb hb P hinv⟩

/-! ## Теорема замены (фаза 4.4) и мост к №73 -/

/-- Теорема замены: детерминированные ячейки с совпадающими трассами
    журнала взаимозаменяемы (бисимуляция), и инвариант сети C,
    в которую обе рефайнятся, держится на обеих. -/
public theorem interchangeability (a b c : Cell)
    (Sa Sb : String → String → Prop) (P : String → Prop)
    (ha : Sim a c Sa) (hb : Sim b c Sb) (hinv : Inv c P)
    (hda : det a = true) (hdb : det b = true)
    (htr : TraceEq a b) :
    ObsEquiv a b ∧ NetInv a c Sa P ∧ NetInv b c Sb P :=
  ⟨ic1_interchange a b hda hdb htr,
   sim_lifts_invariant a c Sa ha P hinv,
   sim_lifts_invariant b c Sb hb P hinv⟩

/-- Мост к №73 (критерий ацикличности): строгая тотальная
    транзитивная база норм ⇒ ровно один победитель — разрешение
    конфликта детерминировано; детерминизм шага ячейки — гипотеза
    теоремы замены выше. Связь данных и LTS — доктринальная,
    соответствие Rust-кода модели не заявляется. -/
public theorem acyclic_priority_singleton (base : Norms.Base)
    (ht : Norms.totalStrict base = true) (htr : Norms.transitive base = true)
    (hnd : base.Pairwise (fun x y => x.id ≠ y.id))
    (hne : Norms.applicable base ≠ []) :
    (Norms.winners base).length = 1 :=
  Norms.np1_deterministic base ht htr hnd hne

end Interchange
