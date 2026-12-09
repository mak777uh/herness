module

/-!
# NORM-PRIORITY-R1: строгий ацикличный приоритет ⇒ детерминированное разрешение конфликта

E-0161, задача №73 TASKS.md (блок М планов 08.12, T3; источник: план 08.12
T3 + input/output logic [М, B19] — ссылки доктринальные, для внутренних
цитирований; публичные — только после проверки B19). Поглощает плановый
Delegation.lean: цикл делегирования — тот же конечный каркас ацикличности
(ребро делегирования переводится в ребро строгого приоритета, DEL ниже).

Конечная NormBase. Норма: `id`, `applies` (применимость к запросу дана
внешней моделью применимости, здесь не выводится), `higher` — список id
норм, которые данная норма строго побеждает (конфликт разрешается
по правилу приоритета, не переговорами), `delegates` — список id норм,
которым норма делегирует полномочие (делегат превосходит делегатора).

Главные утверждения:
NP1 (детерминизм): строгая тотальность (рефлексивных рёбер нет; каждая
пара различных id сравнима ровно одним ребром) + транзитивность
(транзитивный турнир = конечный строгий линейный порядок; направленный
цикл ломает транзитивность, NP3) + уникальность id + непустые применимые
⇒ ровно один победитель: разрешение конфликта детерминировано.
NP2 (негатив, цикл): конкретная база с 3-циклом приоритетов — тотальная,
но победителей нет: единственности нет, разрешение не детерминировано;
детектор обязан отказать.
NP3 (цикл ломает транзитивность): в тотальной базе направленный 3-цикл
противоречит транзитивности — гипотезы NP1 на цикле невыполнимы.
DEL (делегирование): перевод рёбер делегирования в рёбра приоритета;
конкретная база с 3-циклом делегирования после перевода — победителей
нет: цикл делегирования = цикл приоритетов, ловится тем же детектором.

Границы (NOT-CLAIMED): конечность модельная (список); применимость дана,
не выводится; lex superior/specialis/posterior — доктринальные
мета-правила, юридическая сила не заявляется; детерминизм живой комнаты —
недоказанное допущение (№74); соответствие Rust-кода модели не
заявляется; вывод «нет цикла ⇒ есть линеаризация» (топологическая
сортировка) — вне файла: NP1 проверяет приоритет как ДАННЫЕ при
объявленных гипотезах; инструмент bin/norms_priority.py дублирует
семантику вычислимо и обязан отказывать на циклах/ничьих/дубликатах id
(fail-closed, N/A ≠ PASS).

Уровни силы свидетельства: NP1/NP3 — proof; NP2/DEL — proof на
конкретных базах (decide); законы прибора bin/norms_priority.py --runs —
mechanical check; seal/CI — official record; тексты — reading.

Техника: Lean 4.36, ядро без Mathlib (lake-manifest packages: []);
beq/String.decEq на литералах ядром вычислимы (пробник 3148c), decide
на конкретных базах честен; rw-паттерн как в Policy/Refuse (уроки
циклов 38-41); имена с префиксом пространства; List.filter/any
раскрываются через собственные конс-леммы и List.all_eq_true/
any_eq_true/mem_filter (ядро); разбор && = true — собственными
and_left_true/and_right_true/and_both_true (поимённого
Bool.and_eq_true в ядре нет).
-/

namespace Norms

/-! ## Модель -/

/-- Норма: идентификатор, применимость (дана, не выводится), строгий
    приоритет (список id побеждённых), делегирование (список id
    делегатов: делегат превосходит делегатора). -/
public structure Norm where
  id : String
  applies : Bool
  higher : List String
  delegates : List String
  deriving DecidableEq, Repr

/-- Конечная база норм. -/
public abbrev Base := List Norm

/-- Строгое превосходство: обе применимы и id b ∈ a.higher.
    От базы не зависит: приоритет — данные нормы. -/
public def beats (a b : Norm) : Bool :=
  a.applies && b.applies && a.higher.contains b.id

/-- Применимые нормы базы (порядок базы сохраняется). -/
public def applicable (base : Base) : Base :=
  base.filter (fun n => n.applies)

/-- Норма побеждена, если её побеждает хоть одна норма базы. -/
public def beaten (base : Base) (n : Norm) : Bool :=
  base.any (fun m => beats m n)

/-- Победители: применимые и непобеждённые (всеми членами базы). -/
public def winners (base : Base) : Base :=
  (applicable base).filter (fun n => !beaten base n)

/-- Строгая тотальность: рефлексивных рёбер нет; каждая пара различных
    id сравнима ровно одним ребром (ничья и оба ребра запрещены). -/
public def totalStrict (base : Base) : Bool :=
  base.all (fun a => !beats a a) &&
  base.all (fun a =>
    base.all (fun b => a.id == b.id || Bool.xor (beats a b) (beats b a)))

/-- Транзитивность строгого превосходства на базе. -/
public def transitive (base : Base) : Bool :=
  base.all (fun a =>
    base.all (fun b =>
      base.all (fun c =>
        !(beats a b) || !(beats b c) || beats a c)))

/-! ## Конс-леммы и разбор && (по уравнениям определений) -/

theorem applicable_cons_true {a : Norm} {rest : Base}
    (h : a.applies = true) :
    applicable (a :: rest) = a :: applicable rest := by
  simp only [applicable, List.filter, h]

theorem applicable_cons_false {a : Norm} {rest : Base}
    (h : a.applies = false) :
    applicable (a :: rest) = applicable rest := by
  simp only [applicable, List.filter, h]

/-- `beaten` на конс-базе — по определению List.any. -/
theorem beaten_cons (a : Norm) (rest : Base) (n : Norm) :
    beaten (a :: rest) n = (beats a n || beaten rest n) := rfl

theorem filter_cons_false {α : Type} (p : α → Bool) (a : α) (l : List α)
    (h : p a = false) : List.filter p (a :: l) = List.filter p l := by
  simp only [List.filter, h]

/-- Разбор конъюнкции Bool: левый компонент true. -/
theorem and_left_true {p q : Bool} (h : (p && q) = true) : p = true := by
  cases hp : p with
  | true => rfl
  | false => rw [hp] at h; exact absurd h (by simp)

/-- Разбор конъюнкции Bool: правый компонент true. -/
theorem and_right_true {p q : Bool} (h : (p && q) = true) : q = true := by
  cases hq : q with
  | true => rfl
  | false => rw [hq] at h; exact absurd h (by simp)

/-- Сбор конъюнкции Bool из двух true. -/
theorem and_both_true {p q : Bool} (h1 : p = true) (h2 : q = true) :
    (p && q) = true := by rw [h1, h2]; rfl

/-- Точечное равенство предикатов ⇒ равенство фильтров. -/
theorem filter_pred_eq {α : Type} (p q : α → Bool) (l : List α)
    (h : ∀ x ∈ l, p x = q x) : List.filter p l = List.filter q l := by
  induction l with
  | nil => rfl
  | cons a as ih =>
      have h' : ∀ x ∈ as, p x = q x := by
        intro x hx
        exact h x (List.mem_cons.mpr (Or.inr hx))
      by_cases hpa : p a = true
      · have hpq := h a (by simp)
        have hqa : q a = true := by rw [← hpq, hpa]
        have h1 : List.filter p (a :: as) = a :: List.filter p as := by
          simp only [List.filter, hpa]
        have h2 : List.filter q (a :: as) = a :: List.filter q as := by
          simp only [List.filter, hqa]
        rw [h1, h2, ih h']
      · have hpa' : p a = false := by
          cases h : p a with
          | true => exact absurd h hpa
          | false => rfl
        have hpq := h a (by simp)
        have hqa : q a = false := by rw [← hpq, hpa']
        rw [filter_cons_false p a as hpa',
          filter_cons_false q a as hqa]
        exact ih h'

/-! ## Характеризации членства -/

theorem mem_applicable {base : Base} {n : Norm} :
    n ∈ applicable base ↔ n ∈ base ∧ n.applies = true := by
  induction base with
  | nil =>
      constructor
      · intro h; cases h
      · intro h; cases h.1
  | cons a rest ih =>
      cases hap : a.applies with
      | true =>
          rw [applicable_cons_true hap, List.mem_cons]
          constructor
          · intro h
            obtain rfl | h := h
            · exact ⟨by simp, hap⟩
            · obtain ⟨h1, h2⟩ := ih.mp h
              exact ⟨List.mem_cons.mpr (Or.inr h1), h2⟩
          · intro h
            obtain ⟨h1, h2⟩ := h
            obtain rfl | h1' := List.mem_cons.mp h1
            · exact Or.inl rfl
            · exact Or.inr (ih.mpr ⟨h1', h2⟩)
      | false =>
          rw [applicable_cons_false hap]
          constructor
          · intro h
            obtain ⟨h1, h2⟩ := ih.mp h
            exact ⟨List.mem_cons.mpr (Or.inr h1), h2⟩
          · intro h
            obtain ⟨h1, h2⟩ := h
            obtain rfl | h1' := List.mem_cons.mp h1
            · rw [hap] at h2; exact Bool.noConfusion h2
            · exact ih.mpr ⟨h1', h2⟩

theorem mem_winners {base : Base} {n : Norm} :
    n ∈ winners base ↔
      n ∈ base ∧ n.applies = true ∧ beaten base n = false := by
  unfold winners
  constructor
  · intro h
    obtain ⟨h1, h2⟩ := List.mem_filter.mp h
    obtain ⟨h1', h2'⟩ := mem_applicable.mp h1
    have h2f : beaten base n = false := by
      cases hbb : beaten base n with
      | false => rfl
      | true => rw [hbb] at h2; simp at h2
    exact ⟨h1', h2', h2f⟩
  · intro h
    obtain ⟨h1, h2, h3⟩ := h
    refine List.mem_filter.mpr ⟨mem_applicable.mpr ⟨h1, h2⟩, ?_⟩
    simp only [h3, Bool.not_false]

/-! ## Pairwise-инструменты -/

/-- Pairwise-различность id: два различных члена списка обязаны иметь
    различные id. -/
theorem pairwise_ids_ne {l : List Norm}
    (h : l.Pairwise (fun a b => a.id ≠ b.id))
    {x y : Norm} (hx : x ∈ l) (hy : y ∈ l) (hxy : x ≠ y) :
    x.id ≠ y.id := by
  revert h hx hy
  induction l with
  | nil => intro _ hx; cases hx
  | cons a as ih =>
      intro h hx hy
      obtain ⟨hp, hrest⟩ := List.pairwise_cons.mp h
      obtain rfl | hx' := List.mem_cons.mp hx
      · obtain rfl | hy' := List.mem_cons.mp hy
        · exact absurd rfl hxy
        · exact hp y hy'
      · obtain rfl | hy' := List.mem_cons.mp hy
        · exact (hp x hx').symm
        · exact ih hrest hx' hy'

/-- Pairwise сохраняется фильтром. -/
theorem pairwise_filter {R : Norm → Norm → Prop} (p : Norm → Bool)
    (l : List Norm) (h : l.Pairwise R) :
    (List.filter p l).Pairwise R := by
  revert h
  induction l with
  | nil => intro h; exact List.Pairwise.nil
  | cons a as ih =>
      intro h
      obtain ⟨hp, hrest⟩ := List.pairwise_cons.mp h
      cases hpa : p a with
      | true =>
          have heq : List.filter p (a :: as) = a :: List.filter p as :=
            by simp only [List.filter, hpa]
          rw [heq]
          refine List.pairwise_cons.mpr ⟨?_, ih hrest⟩
          intro b hb
          exact hp b (List.mem_filter.mp hb).1
      | false =>
          rw [filter_cons_false p a as hpa]
          exact ih hrest

/-- Список, все элементы которого равны e, содержащий e, с попарно
    различными id, — это ровно [e]. -/
theorem eq_singleton_of_all_eq {l : List Norm} {e : Norm}
    (hmem : e ∈ l) (hall : ∀ x ∈ l, x = e)
    (hpair : l.Pairwise (fun a b => a.id ≠ b.id)) : l = [e] := by
  cases l with
  | nil => cases hmem
  | cons x xs =>
      have hxe : x = e := hall x (by simp)
      cases xs with
      | nil => rw [hxe]
      | cons y ys =>
          have hne : y.id ≠ x.id :=
            ((List.pairwise_cons.mp hpair).1 y (by simp)).symm
          have hy : y = e := hall y (by simp)
          rw [hy, hxe] at hne
          exact absurd rfl hne

/-! ## Инструменты тотальности -/

/-- Тотальность ⇒ рефлексивных рёбер нет. -/
theorem irrefl_of_total {base : Base} (ht : totalStrict base = true)
    {x : Norm} (hx : x ∈ base) : beats x x = false := by
  unfold totalStrict at ht
  have h1 := and_left_true ht
  have h := List.all_eq_true.mp h1 x hx
  cases hb : beats x x <;> simp_all

/-- Тотальность даёт парное сравнение для каждой пары членов. -/
theorem total_pair {base : Base} (ht : totalStrict base = true)
    {x y : Norm} (hx : x ∈ base) (hy : y ∈ base) :
    (x.id == y.id || Bool.xor (beats x y) (beats y x)) = true := by
  unfold totalStrict at ht
  have h2 := and_right_true ht
  exact List.all_eq_true.mp (List.all_eq_true.mp h2 x hx) y hy

theorem totalStrict_cons {a : Norm} {rest : Base}
    (h : totalStrict (a :: rest) = true) : totalStrict rest = true := by
  unfold totalStrict at h ⊢
  have h1 := and_left_true h
  have h2 := and_right_true h
  have g1 : rest.all (fun x => !beats x x) = true :=
    List.all_eq_true.mpr (fun x hx =>
      List.all_eq_true.mp h1 x (by simp [hx]))
  have g2 : rest.all (fun x =>
      rest.all (fun y => x.id == y.id || Bool.xor (beats x y) (beats y x)))
      = true :=
    List.all_eq_true.mpr (fun x hx =>
      List.all_eq_true.mpr (fun y hy =>
        List.all_eq_true.mp
          (List.all_eq_true.mp h2 x (by simp [hx])) y (by simp [hy])))
  exact and_both_true g1 g2

theorem transitive_cons {a : Norm} {rest : Base}
    (h : transitive (a :: rest) = true) : transitive rest = true := by
  unfold transitive at h ⊢
  exact List.all_eq_true.mpr (fun x hx =>
    List.all_eq_true.mpr (fun y hy =>
      List.all_eq_true.mpr (fun z hz =>
        List.all_eq_true.mp
          (List.all_eq_true.mp
            (List.all_eq_true.mp h x (by simp [hx])) y (by simp [hy]))
          z (by simp [hz]))))

/-- beq на String: различные строки дают false (через LawfulBEq). -/
theorem beq_false_of_ne {s t : String} (h : s ≠ t) : (s == t) = false := by
  cases hbb : (s == t) with
  | true => exact absurd (beq_iff_eq.mp hbb) h
  | false => rfl

/-! ## NP1. Детерминизм строгого ацикличного приоритета -/

/-- Два победителя тотальной базы совпадают: для различных id тотальность
    даёт ребро хотя бы в одну сторону, побеждённый победителем быть
    не может. -/
theorem winners_eq {base : Base} (ht : totalStrict base = true)
    (hnd : base.Pairwise (fun a b => a.id ≠ b.id))
    {x y : Norm} (hx : x ∈ winners base) (hy : y ∈ winners base) :
    x = y := by
  by_cases hxy : x = y
  · exact hxy
  · obtain ⟨hxb, _, hqx⟩ := mem_winners.mp hx
    obtain ⟨hyb, _, hqy⟩ := mem_winners.mp hy
    have hid : x.id ≠ y.id := pairwise_ids_ne hnd hxb hyb hxy
    have hpair := total_pair ht hxb hyb
    rw [beq_false_of_ne hid, Bool.false_or] at hpair
    cases hbx : beats x y with
    | true =>
        have hbeaty : beaten base y = true := by
          unfold beaten
          exact List.any_eq_true.mpr ⟨x, hxb, hbx⟩
        rw [hbeaty] at hqy
        exact Bool.noConfusion hqy
    | false =>
        have hbyx : beats y x = true := by
          cases hby : beats y x with
          | true => rfl
          | false =>
              rw [hbx, hby] at hpair
              exact absurd hpair (by simp)
        have hbeatx : beaten base x = true := by
          unfold beaten
          exact List.any_eq_true.mpr ⟨y, hyb, hbyx⟩
        rw [hbeatx] at hqx
        exact Bool.noConfusion hqx

/-- Побеждённая применимая голова не меняет победителей: побеждающий
    свидетель из хвоста + транзитивность гасят и рёбра головы. -/
theorem winners_cons_beaten {a : Norm} {rest : Base}
    (hap : a.applies = true) (hba : beaten (a :: rest) a = true)
    (ht : totalStrict (a :: rest) = true)
    (htr : transitive (a :: rest) = true) :
    winners (a :: rest) = winners rest := by
  have hself : beats a a = false := irrefl_of_total ht (by simp)
  -- рёбра головы на applicable rest гасятся транзитивностью
  have hpoint : ∀ n ∈ applicable rest,
      (!beaten (a :: rest) n) = (!beaten rest n) := by
    intro n hn
    have hnrest := (mem_applicable.mp hn).1
    by_cases hab : beats a n = true
    · -- свидетель m ∈ rest, beats m a; транзитивность: m бьёт n
      unfold beaten at hba
      obtain ⟨m, hm, hma⟩ := List.any_eq_true.mp hba
      obtain rfl | hm' := List.mem_cons.mp hm
      · rw [hself] at hma; exact Bool.noConfusion hma
      · unfold transitive at htr
        have hall := List.all_eq_true.mp htr m (by simp [hm'])
        have hinner := List.all_eq_true.mp hall a (by simp)
        have htriple := List.all_eq_true.mp hinner n (by simp [hnrest])
        simp only [hma, hab, Bool.not_true, Bool.false_or] at htriple
        have hbn : beaten rest n = true := by
          unfold beaten
          exact List.any_eq_true.mpr ⟨m, hm', htriple⟩
        have hban : beaten (a :: rest) n = true := by
          simp only [beaten_cons, hab, hbn, Bool.true_or]
        simp only [hban, hbn, Bool.not_true]
    · cases habx : beats a n with
      | true => exact absurd habx hab
      | false => simp only [beaten_cons, habx, Bool.false_or]
  -- a непобеждённой быть не может: предикат фильтра на a ложен
  have hqfalse : (!beaten (a :: rest) a) = false := by
    simp only [hba, Bool.not_true]
  unfold winners at ⊢
  rw [applicable_cons_true hap,
    filter_cons_false _ a (applicable rest) hqfalse]
  exact filter_pred_eq (fun n => !beaten (a :: rest) n)
    (fun n => !beaten rest n) (applicable rest) hpoint

/-- NP1: строгий тотальный транзитивный приоритет на непустом множестве
    применимых норм даёт ровно одного победителя — детерминированное
    разрешение конфликта. Уникальность id — условие корректности данных
    (дубликаты ловит прибор, здесь гипотеза). -/
public theorem np1_deterministic (base : Base)
    (ht : totalStrict base = true) (htr : transitive base = true)
    (hnd : base.Pairwise (fun a b => a.id ≠ b.id))
    (hne : applicable base ≠ []) :
    (winners base).length = 1 := by
  revert ht htr hnd hne
  induction base with
  | nil => intro _ _ _ hne; exact absurd rfl hne
  | cons a rest ih =>
      intro ht htr hnd hne
      have hself : beats a a = false := irrefl_of_total ht (by simp)
      cases hap : a.applies with
      | true =>
          cases hba : beaten rest a with
          | true =>
              -- a побеждена: победители не меняются
              have hbeatA : beaten (a :: rest) a = true := by
                simp only [beaten_cons, hself, hba, Bool.false_or]
              -- applicable rest непусты: свидетель m ∈ rest применим
              unfold beaten at hba
              obtain ⟨m, hm, hma⟩ := List.any_eq_true.mp hba
              unfold beats at hma
              have hmap := and_left_true (and_left_true hma)
              have hmemM : m ∈ applicable rest :=
                mem_applicable.mpr ⟨hm, hmap⟩
              have hrest : applicable rest ≠ [] := by
                intro h
                rw [h] at hmemM
                cases hmemM
              rw [winners_cons_beaten hap hbeatA ht htr]
              exact ih (totalStrict_cons ht) (transitive_cons htr)
                (List.pairwise_cons.mp hnd).2 hrest
          | false =>
              -- a непобеждена: a — победитель, все победители равны a
              have hbeatA : beaten (a :: rest) a = false := by
                simp only [beaten_cons, hself, hba, Bool.false_or]
              have hmemA : a ∈ winners (a :: rest) :=
                mem_winners.mpr ⟨by simp, hap, hbeatA⟩
              have hall : ∀ x ∈ winners (a :: rest), x = a := by
                intro x hx
                exact winners_eq ht hnd hx hmemA
              have hpair : (winners (a :: rest)).Pairwise
                  (fun p q => p.id ≠ q.id) := by
                unfold winners
                exact pairwise_filter _ _ (pairwise_filter _ _ hnd)
              exact congrArg List.length
                (eq_singleton_of_all_eq hmemA hall hpair)
      | false =>
          -- голова неприменима: редукция к хвосту
          have hpoint : ∀ n ∈ applicable rest,
              (!beaten (a :: rest) n) = (!beaten rest n) := by
            intro n hn
            have hfalse : beats a n = false := by
              unfold beats
              simp only [hap, Bool.false_and]
            simp only [beaten_cons, hfalse, Bool.false_or]
          have hne' : applicable rest ≠ [] := by
            intro h
            apply hne
            rw [applicable_cons_false hap, h]
          unfold winners at ⊢
          rw [applicable_cons_false hap,
            filter_pred_eq (fun n => !beaten (a :: rest) n)
              (fun n => !beaten rest n) (applicable rest) hpoint]
          exact ih (totalStrict_cons ht) (transitive_cons htr)
            (List.pairwise_cons.mp hnd).2 hne'

/-! ## NP2. Негатив: цикл приоритетов ⇒ единственности нет -/

/-- База с 3-циклом приоритетов: a бьёт b, b бьёт c, c бьёт a. -/
public def cycle3 : Base :=
  [ { id := "n-a", applies := true, higher := ["n-b"], delegates := [] },
    { id := "n-b", applies := true, higher := ["n-c"], delegates := [] },
    { id := "n-c", applies := true, higher := ["n-a"], delegates := [] } ]

/-- Цикл тотален: каждая пара сравнима ровно одним ребром. -/
public theorem cycle3_total : totalStrict cycle3 = true := by decide

/-- Цикл нетранзитивен: гипотеза NP1 ломается. -/
public theorem cycle3_not_transitive : transitive cycle3 = false := by
  decide

/-- NP2: в базе с циклом приоритетов победителей нет — единственности
    нет, разрешение конфликта не детерминировано. -/
public theorem np2_cycle_no_unique_winner :
    (winners cycle3).length ≠ 1 := by decide

/-- Пустой список победителей на цикле — явно. -/
public theorem cycle3_winners_empty : winners cycle3 = [] := by decide

/-! ## NP3. Цикл ломает транзитивность (общая) -/

/-- NP3: направленный 3-цикл в тотальной базе противоречит
    транзитивности — на цикле гипотезы NP1 невыполнимы. -/
public theorem np3_cycle_breaks_transitivity (base : Base)
    (a b c : Norm)
    (hmem : a ∈ base ∧ b ∈ base ∧ c ∈ base)
    (hab : beats a b = true) (hbc : beats b c = true)
    (hca : beats c a = true)
    (ht : totalStrict base = true)
    (hnd : base.Pairwise (fun x y => x.id ≠ y.id)) :
    transitive base = false := by
  obtain ⟨ha, hb, hc⟩ := hmem
  have hcc : beats c c = false := irrefl_of_total ht hc
  -- a ≠ c: иначе c бьёт c
  have hac : a ≠ c := by
    intro he
    rw [he] at hca
    rw [hcc] at hca
    exact Bool.noConfusion hca
  have hid : a.id ≠ c.id := pairwise_ids_ne hnd ha hc hac
  have hpair := total_pair ht ha hc
  rw [beq_false_of_ne hid, Bool.false_or] at hpair
  cases htr : transitive base with
  | false => rfl
  | true =>
      -- транзитивность требует beats a c = true
      unfold transitive at htr
      have hall := List.all_eq_true.mp htr a ha
      have hinner := List.all_eq_true.mp hall b hb
      have htriple := List.all_eq_true.mp hinner c hc
      simp only [hab, hbc, Bool.not_true, Bool.false_or] at htriple
      cases hAC : beats a c with
      | true =>
          -- тогда xor (beats a c) (beats c a) = false против hpair
          rw [hAC, hca] at hpair
          exact absurd hpair (by simp)
      | false =>
          rw [hAC] at htriple
          exact absurd htriple (by simp)

/-! ## DEL. Делегирование: цикл делегирования = цикл приоритетов -/

/-- id норм, делегирующих норме n (делегат превосходит делегатора). -/
public def delegators (base : Base) (n : Norm) : List String :=
  (base.filter (fun m => m.delegates.contains n.id)).map (fun m => m.id)

/-- Перевод: делегат превосходит делегатора — рёбра делегирования
    становятся рёбрами строгого приоритета (направленный перевод;
    обратное не заявляется: приоритет может существовать без
    делегирования). -/
public def translated (base : Base) : Base :=
  base.map (fun n => { n with higher := n.higher ++ delegators base n })

/-- База с 3-циклом делегирования: a делегирует b, b делегирует c,
    c делегирует a. -/
public def delCycle3 : Base :=
  [ { id := "d-a", applies := true, higher := [], delegates := ["d-b"] },
    { id := "d-b", applies := true, higher := [], delegates := ["d-c"] },
    { id := "d-c", applies := true, higher := [], delegates := ["d-a"] } ]

/-- Переведённая база тотальна. -/
public theorem delCycle3_translated_total :
    totalStrict (translated delCycle3) = true := by decide

/-- DEL: после перевода рёбер делегирования в рёбра приоритета цикл
    делегирования даёт базу без победителей — тот же детектор, то же
    отказ. -/
public theorem del_cycle_no_unique_winner :
    (winners (translated delCycle3)).length ≠ 1 := by decide

end Norms
