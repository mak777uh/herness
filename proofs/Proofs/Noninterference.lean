import Proofs.Interchangeability

/-!
# NONINTERFERENCE-R1: нетранзитивная ненаблюдаемость через посредника

E-0164, задача №81 TASKS.md (блок М планов 08.12, центральный тезис
ячейки; волна 2, рядом с №74 и №25; словарь LTS из №74 через импорт,
БЕЗ lake-зависимости, packages: []).

Доктрина: Rushby 1992 (нетранзитивная ненаблюдаемость, SRI-CSL-92-2,
подтверждено B19) и Greve, Wilding, Vanfleet (ненаблюдаемость ядер
разделения, подтверждено B19): потоки между ячейками запрещены,
посредник — единственный объявленный канал; наблюдение ячейки не
зависит от скрытых событий другой ячейки. Объявленный профиль каналов
(mediatorProfile) — доктринальный аналог объявленного профиля ядра
(№80 lab/kernel_profile.json): профиль объявлен декларацией, прибор
сверяет события трасс с объявлением; аргумент необходимости посредника
зависит ТОЛЬКО от объявления, не от конкретного Linux.

Главные утверждения:
NI1 (теорема purge): при уважении объявленного профиля вычёркивание
событий скрытого домена cellB не меняет меток, наблюдаемых ячейкой
cellA. Ключ: событие с целью cellA приходит только из cellA или из
посредника — прямое ребро cellB→cellA запрещено объявлением; скрытые
события cellB наблюдению cellA не видны, purge их не трогает.
NI2 (обязанность посредника — только от объявления): для ЛЮБОГО
профиля без прямого ребра cellB→cellA аргумент «событие с целью
cellA приходит из cellA или из посредника» выводится только из
объявленного профиля. Профиль — декларация, никакого конкретного
Linux в аргументе нет.
NI3 (нет прямого потока): в уважающей профиль трассе нет ни событий
cellB→cellA, ни событий cellA→cellB — прямые каналы между ячейками
запрещены объявлением.
NI4 (негативный контроль, decide): профиль, объявляющий прямое ребро
cellA→cellB, ломает теорему — witness-трасса из одного события утечки
готовая проба-дефект: cellB видит метку утечки, purge cellA её
вычёркивает; вычислимый контрпример к универсальному утверждению.
NI5 (мост к №74): наблюдательная эквивалентность ячеек №74 переносит
ненаблюдаемость на прогоны: isSome-наблюдение трассы меток не
зависит от того, какая из эквивалентных ячеек наблюдает.
NI6 (инвариантность наблюдения): isSome-прогон наблюдения cellA
инвариантен вычёркиванию скрытых событий cellB (следствие NI1).

Границы (NOT-CLAIMED): соответствие Rust-кода Lean-модели не
заявляется; связь объявленного профиля ядра (№80) с профилем каналов
— доктринальная, не побайтовая; слабая ненаблюдаемость
(τ-переходы), бесконечные трассы, вероятностные и тайминговые каналы,
композитные сети — вне среза; что злоумышленник МОЖЕТ — задача
№54 THREAT-MODEL, срезы НЕ сливаются (здесь — что НЕ может течь);
полный CI-PASS не заявляется (residual C-0358 netns non-blocking).

Уровни силы свидетельства: NI1, NI2, NI3, NI5, NI6 — proof; NI4 —
proof на witness-трассе (decide); законы прибора bin/noninterference.py
(ключи check и runs) — mechanical check; seal и CI — official record;
тексты — reading.

Техника: Lean 4.36, ядро без Mathlib; собственные уравнения purge и
obsLabels (rfl по определениям); разбор конъюнкций Bool — cases с
absurd и decide на закрытых литералах (domEq на конструкторах
вычислим); имплицитный List.mem_cons_self не вызывается по имени;
Option.noConfusion не используется (absurd надёжнее, прецедент №74).
-/

namespace Noninterference

open Interchange (Cell runTo ObsEquiv obsEquiv_implies_traceEq)

/-! ## Модель: домены, события, профиль каналов -/

/-- Домены ячейки: две изолированные ячейки и посредник между ними. -/
public inductive Dom where
  | cellA : Dom
  | mediator : Dom
  | cellB : Dom
  deriving DecidableEq, Repr

/-- Вычислимое равенство доменов (собственное, match по парам
    конструкторов — конс-уравнения rfl-вычислимы). -/
public def domEq : Dom → Dom → Bool
  | Dom.cellA, Dom.cellA => true
  | Dom.cellA, Dom.mediator => false
  | Dom.cellA, Dom.cellB => false
  | Dom.mediator, Dom.cellA => false
  | Dom.mediator, Dom.mediator => true
  | Dom.mediator, Dom.cellB => false
  | Dom.cellB, Dom.cellA => false
  | Dom.cellB, Dom.mediator => false
  | Dom.cellB, Dom.cellB => true

/-- Перечисление доменов: ровно три, других нет. -/
theorem dom_enum (d : Dom) :
    d = Dom.cellA ∨ d = Dom.mediator ∨ d = Dom.cellB := by
  cases d with
  | cellA => exact Or.inl rfl
  | mediator => exact Or.inr (Or.inl rfl)
  | cellB => exact Or.inr (Or.inr rfl)

/-- Событие трассы: источник, метка, цель (словарь Edge №74, домены
    вместо строк). -/
public structure Ev where
  src : Dom
  label : String
  dst : Dom
  deriving DecidableEq, Repr

/-- Разрешает ли профиль пару доменов (источник, цель). Собственная
    рекурсия по списку пар — конс-уравнение rfl, поимённые List-леммы
    ядра не привлекаются. -/
public def profAllows : List (Dom × Dom) → Dom → Dom → Bool
  | [], _, _ => false
  | h :: rest, x, y => (domEq h.1 x && domEq h.2 y) || profAllows rest x y

/-- Объявленный профиль каналов ячейки: всё через посредника, прямые
    рёбра между ячейками запрещены (7 пар из 9; ср. №80: объявление
    декларацией, прибор сверяет события). -/
public def mediatorProfile : List (Dom × Dom) :=
  [(Dom.cellA, Dom.cellA), (Dom.cellA, Dom.mediator),
   (Dom.mediator, Dom.cellA), (Dom.mediator, Dom.mediator),
   (Dom.mediator, Dom.cellB), (Dom.cellB, Dom.mediator),
   (Dom.cellB, Dom.cellB)]

/-- Событие разрешено профилем (объявлением каналов). -/
public def allowed (prof : List (Dom × Dom)) (e : Ev) : Bool :=
  profAllows prof e.src e.dst

/-- Трасса уважает профиль: каждое событие разрешено объявлением
    (∀-форма, индукция дружит; НЕ List.all). -/
public def respects (prof : List (Dom × Dom)) (α : List Ev) : Prop :=
  ∀ e ∈ α, allowed prof e = true

/-! ## Purge и наблюдение (собственные уравнения rfl) -/

/-- Вычёркивание событий источника d из трассы (классический purge
    Раша: скрытые события не наблюдаемы, если теорема держится). -/
public def purge (d : Dom) : List Ev → List Ev
  | [] => []
  | e :: α =>
      match domEq e.src d with
      | true => purge d α
      | false => e :: purge d α

/-- Уравнение purge на пустой трассе. -/
theorem purge_nil (d : Dom) : purge d [] = [] := rfl

/-- Уравнение purge на конс-трассе. -/
theorem purge_cons (d : Dom) (e : Ev) (α : List Ev) :
    purge d (e :: α) =
      match domEq e.src d with
      | true => purge d α
      | false => e :: purge d α := rfl

/-- Скрытое событие вычёркивается. -/
theorem purge_cons_hide (d : Dom) (e : Ev) (α : List Ev)
    (h : domEq e.src d = true) :
    purge d (e :: α) = purge d α := by rw [purge_cons, h]

/-- Чужое событие остаётся. -/
theorem purge_cons_keep (d : Dom) (e : Ev) (α : List Ev)
    (h : domEq e.src d = false) :
    purge d (e :: α) = e :: purge d α := by rw [purge_cons, h]

/-- Метки, наблюдаемые доменом x: метки событий с целью x, в порядке
    трассы. -/
public def obsLabels (x : Dom) : List Ev → List String
  | [] => []
  | e :: α =>
      match domEq e.dst x with
      | true => e.label :: obsLabels x α
      | false => obsLabels x α

/-- Уравнение наблюдения на пустой трассе. -/
theorem obsLabels_nil (x : Dom) : obsLabels x [] = [] := rfl

/-- Уравнение наблюдения на конс-трассе. -/
theorem obsLabels_cons (x : Dom) (e : Ev) (α : List Ev) :
    obsLabels x (e :: α) =
      match domEq e.dst x with
      | true => e.label :: obsLabels x α
      | false => obsLabels x α := rfl

/-- Событие с целью x наблюдается. -/
theorem obsLabels_cons_see (x : Dom) (e : Ev) (α : List Ev)
    (h : domEq e.dst x = true) :
    obsLabels x (e :: α) = e.label :: obsLabels x α := by
  rw [obsLabels_cons, h]

/-- Событие с целью не x пропускается. -/
theorem obsLabels_cons_skip (x : Dom) (e : Ev) (α : List Ev)
    (h : domEq e.dst x = false) :
    obsLabels x (e :: α) = obsLabels x α := by
  rw [obsLabels_cons, h]

/-! ## Полная спецификация профиля и запрет прямых рёбер -/

/-- Полная спецификация объявленного профиля перечислением всех 9 пар
    доменов: разрешено всё, кроме прямых рёбер cellA→cellB и
    cellB→cellA (ALL-форма Or/And, decide-дружелюбная). -/
theorem mediatorProfile_enum (a b : Dom) :
    (profAllows mediatorProfile a b = true ∧
      (domEq a Dom.cellA && domEq b Dom.cellB) = false ∧
      (domEq a Dom.cellB && domEq b Dom.cellA) = false)
    ∨ (profAllows mediatorProfile a b = false ∧
      (((domEq a Dom.cellA && domEq b Dom.cellB) = true) ∨
       ((domEq a Dom.cellB && domEq b Dom.cellA) = true))) := by
  cases a <;> cases b <;> decide

/-- Из спецификации: разрешённая пара — не прямое ребро cellB→cellA. -/
theorem mediator_no_b_to_a (a b : Dom)
    (h : profAllows mediatorProfile a b = true) :
    (domEq a Dom.cellB && domEq b Dom.cellA) = false := by
  obtain h1 | h2 := mediatorProfile_enum a b
  · exact h1.2.2
  · rw [h2.1] at h; exact absurd h (by simp)

/-- Из спецификации: разрешённая пара — не прямое ребро cellA→cellB. -/
theorem mediator_no_a_to_b (a b : Dom)
    (h : profAllows mediatorProfile a b = true) :
    (domEq a Dom.cellA && domEq b Dom.cellB) = false := by
  obtain h1 | h2 := mediatorProfile_enum a b
  · exact h1.2.1
  · rw [h2.1] at h; exact absurd h (by simp)

/-- Если домен равен cellA, то это не cellB. -/
theorem eqA_not_B {d : Dom} (h : domEq d Dom.cellA = true) :
    domEq d Dom.cellB = false := by
  obtain hr | hr | hr := dom_enum d
  · subst hr; rfl
  · subst hr; rfl
  · subst hr; exact absurd h (by decide)

/-- Если домен равен mediator, то это не cellB. -/
theorem eqM_not_B {d : Dom} (h : domEq d Dom.mediator = true) :
    domEq d Dom.cellB = false := by
  obtain hr | hr | hr := dom_enum d
  · subst hr; rfl
  · subst hr; rfl
  · subst hr; exact absurd h (by decide)

/-- Ключ NI1 и NI2: в уважающей профиль трассе событие с целью cellA
    приходит только из cellA или из посредника — аргумент зависит
    ТОЛЬКО от объявления профиля (гипотеза о запрете прямого ребра),
    не от конкретного Linux. -/
theorem reachA_fromA_or_M (prof : List (Dom × Dom)) (α : List Ev)
    (hprof : ∀ a b, profAllows prof a b = true →
      (domEq a Dom.cellB && domEq b Dom.cellA) = false)
    (hres : respects prof α) {e : Ev} (he : e ∈ α)
    (hdst : domEq e.dst Dom.cellA = true) :
    domEq e.src Dom.cellA = true ∨ domEq e.src Dom.mediator = true := by
  have hallowed := hres e he
  have hnb := hprof e.src e.dst hallowed
  cases hb : domEq e.src Dom.cellB with
  | true =>
      rw [hb, hdst] at hnb
      exact absurd hnb (by decide)
  | false =>
      obtain hr | hr | hr := dom_enum e.src
      · rw [hr]; exact Or.inl rfl
      · rw [hr]; exact Or.inr rfl
      · rw [hr] at hb; exact absurd hb (by decide)

/-! ## NI1: теорема purge (главная) -/

/-- NI1 (главная теорема, Rushby purge): при уважении объявленного
    профиля наблюдение ячейки cellA не зависит от скрытых событий
    cellB — вычёркивание их из трассы не меняет наблюдаемых меток.
    Индукция по трассе; ключ reachA: событие, наблюдаемое cellA,
    не имеет источником cellB. -/
public theorem ni1_noninterference_purge :
    ∀ α : List Ev, respects mediatorProfile α →
      obsLabels Dom.cellA α = obsLabels Dom.cellA (purge Dom.cellB α) := by
  intro α
  induction α with
  | nil => intro _; rfl
  | cons e β ih =>
      intro hres
      cases hdst : domEq e.dst Dom.cellA with
      | true =>
          have hseen : obsLabels Dom.cellA (e :: β) =
              e.label :: obsLabels Dom.cellA β :=
            obsLabels_cons_see Dom.cellA e β hdst
          have hAM := reachA_fromA_or_M mediatorProfile (e :: β)
            mediator_no_b_to_a hres (by simp) hdst
          have hsrcB : domEq e.src Dom.cellB = false := by
            obtain h1 | h2 := hAM
            · exact eqA_not_B h1
            · exact eqM_not_B h2
          have hkeep : purge Dom.cellB (e :: β) =
              e :: purge Dom.cellB β :=
            purge_cons_keep Dom.cellB e β hsrcB
          have hseen2 : obsLabels Dom.cellA (e :: purge Dom.cellB β) =
              e.label :: obsLabels Dom.cellA (purge Dom.cellB β) :=
            obsLabels_cons_see Dom.cellA e (purge Dom.cellB β) hdst
          rw [hseen, hkeep, hseen2,
              ih (fun x hx => hres x (by simp [hx]))]
      | false =>
          have hskip : obsLabels Dom.cellA (e :: β) =
              obsLabels Dom.cellA β :=
            obsLabels_cons_skip Dom.cellA e β hdst
          cases hb : domEq e.src Dom.cellB with
          | true =>
              rw [hskip, purge_cons_hide Dom.cellB e β hb]
              exact ih (fun x hx => hres x (by simp [hx]))
          | false =>
              rw [hskip, purge_cons_keep Dom.cellB e β hb,
                  obsLabels_cons_skip Dom.cellA e (purge Dom.cellB β) hdst]
              exact ih (fun x hx => hres x (by simp [hx]))

/-! ## NI2: обязанность посредника — только от объявления -/

-- Переменная e используется неявно (в типах he/hdst), явной ссылки в
-- теле нет; linter приглушён точечно, прецедент №74 (IC1).
set_option linter.unusedVariables false in
/-- NI2: для ЛЮБОГО профиля без прямого ребра cellB→cellA (гипотеза о
    объявлении) в уважающей его трассе событие с целью cellA приходит
    только из cellA или из посредника. Аргумент необходимости
    посредника зависит ТОЛЬКО от объявленного профиля, не от
    конкретного Linux. -/
public theorem ni2_mediator_obligation_profile_only
    (prof : List (Dom × Dom)) (α : List Ev)
    (hprof : ∀ a b, profAllows prof a b = true →
      (domEq a Dom.cellB && domEq b Dom.cellA) = false)
    (hres : respects prof α) :
    ∀ e ∈ α, domEq e.dst Dom.cellA = true →
      domEq e.src Dom.cellA = true ∨ domEq e.src Dom.mediator = true :=
  fun e he hdst => reachA_fromA_or_M prof α hprof hres he hdst

/-! ## NI3: нет прямого потока между ячейками -/

/-- NI3: в уважающей объявленный профиль трассе нет ни событий
    cellB→cellA, ни событий cellA→cellB — прямые каналы между
    ячейками запрещены объявлением (конъюнкция двух запретов). -/
public theorem ni3_no_direct_flow (α : List Ev)
    (hres : respects mediatorProfile α) :
    (∀ e ∈ α, (domEq e.src Dom.cellB && domEq e.dst Dom.cellA) = false) ∧
    (∀ e ∈ α, (domEq e.src Dom.cellA && domEq e.dst Dom.cellB) = false) :=
  ⟨fun e he => mediator_no_b_to_a e.src e.dst (hres e he),
   fun e he => mediator_no_a_to_b e.src e.dst (hres e he)⟩

/-! ## NI4: негативный контроль — прямое ребро ломает теорему -/

/-- Профиль негативного контроля: объявлено прямое ребро cellA→cellB
    (witness-профиль для пробы-дефекта). -/
public def directProfile : List (Dom × Dom) :=
  mediatorProfile ++ [(Dom.cellA, Dom.cellB)]

/-- Событие утечки: прямая передача по объявленному ребру. -/
public def leakEvent : Ev where
  src := Dom.cellA
  label := "leak"
  dst := Dom.cellB

/-- Трасса утечки: один прямой канал (List.Mem индуктивна; у tail первый
    явный аргумент — элемент, доказательство — второй). -/
theorem leakTrace_respects : respects directProfile [leakEvent] := by
  intro e he
  cases he with
  | head => rfl
  | tail b hmem => nomatch hmem

/-- NI4 (негативный контроль): с профилем, объявляющим прямое ребро
    cellA→cellB, теорема ненаблюдаемости НЕ может держаться —
    witness-трасса из одного события утечки: cellB видит метку,
    purge cellA её вычёркивает. Прямое ребро в объявлении — готовая
    проба-дефект (decide-контрпример). -/
public theorem ni4_negative :
    ¬ (∀ α : List Ev, respects directProfile α →
        obsLabels Dom.cellB α = obsLabels Dom.cellB (purge Dom.cellA α)) := by
  intro h
  have h1 := h [leakEvent] leakTrace_respects
  have hL : obsLabels Dom.cellB [leakEvent] = ["leak"] := rfl
  have hR : obsLabels Dom.cellB (purge Dom.cellA [leakEvent]) = [] := rfl
  rw [hL, hR] at h1
  exact absurd h1 (by decide)

/-- Witness-трасса как decide-конъюнкт (готовая проба-дефект):
    наблюдение cellB видит утечку, purge cellA её вычёркивает,
    профиль её разрешает, cellA её не видит. -/
public theorem ni4_witness_decide :
    obsLabels Dom.cellB [leakEvent] = ["leak"] ∧
    obsLabels Dom.cellB (purge Dom.cellA [leakEvent]) = [] ∧
    profAllows directProfile Dom.cellA Dom.cellB = true ∧
    obsLabels Dom.cellA [leakEvent] = [] := by decide

/-! ## NI5 и NI6: мост к №74 и инвариантность наблюдения -/

/-- NI5 (мост к №74): наблюдательная эквивалентность ячеек (№74)
    переносится на наблюдения трасс — isSome-прогон любой трассы
    меток не зависит от того, какая из эквивалентных ячеек наблюдает
    (прямое следствие obsEquiv_implies_traceEq). -/
public theorem ni5_interchange_noninterference (a b : Cell)
    (heqv : ObsEquiv a b) :
    ∀ (x : Dom) (α : List Ev),
      (runTo a a.start (obsLabels x α)).isSome =
      (runTo b b.start (obsLabels x α)).isSome :=
  fun x α => obsEquiv_implies_traceEq a b heqv (obsLabels x α)

/-- NI6 (инвариантность наблюдения от purge): isSome-прогон
    наблюдения cellA по трассе меток инвариантен вычёркиванию
    скрытых событий cellB (следствие NI1: метки не меняются —
    прогон по ним не меняется). -/
public theorem ni6_view_invariance_purge (c : Cell) (α : List Ev)
    (hres : respects mediatorProfile α) :
    (runTo c c.start (obsLabels Dom.cellA α)).isSome =
    (runTo c c.start (obsLabels Dom.cellA (purge Dom.cellB α))).isSome := by
  rw [ni1_noninterference_purge α hres]

end Noninterference
