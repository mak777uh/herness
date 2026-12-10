/-!
# ENFORCEABILITY-R1: границы мониторов allow/block (главный отрицательный результат)

Задача №75 TASKS.md (блок М планов 08.12, T2 планов — главный
отрицательный результат; Schneider 2000 «Enforceable Security
Policies», подтверждено B19). Норма-обязанность (liveness на
конечном горизонте: к моменту bound обязанность обязана быть
исполнена) НЕ обеспечивается монитором allow/block, одновременно
sound (все допущенные полные прогоны исполняют обязанность) и
transparent (не блокирует продолжимую точку решения): для любого
монитора и любого горизонта контрпример собирается машиной
(EN1, конечная версия для произвольного bound).

КЛАССИФИКАЦИЯ (EN2, EN3, EN4): enforceability нормы ∈
{safety, liveness, hybrid}: норма-запрет (safety: запрещённое
событие не встречается) обеспечима — канонический монитор
блокирует запрещённое событие в точке решения, sound и
transparent (EN2); норма-обязанность (liveness) не обеспечима
(EN1); гибрид (safety И liveness) не обеспечима (EN4): безопасная
часть не спасает — контрпример те же нейтральные события.
Обоснование разделения — характер нарушения (EN5): нарушение
запрета ВИДНО на префиксе (точка решения непродолжима, монитор
может блокировать), нарушение обязанности НЕ видно ни на одной
точке решения (каждая продолжима — обязанность ещё может
прийти): прозрачный монитор обязан всё пропускать, и
нарушающий прогон завершается.

T2-СПЛИТ (поправка третьего аудита 08.12, обязательна): НЕ
смешивать «обязательство не обеспечивается монитором
allow/block» (наш доказуемый отрицательный результат, EN1) и
«обязательство не доказывается в модели протокола» (ЛОЖНО как
общая формулировка: IronFleet доказывает живость при явных
допущениях справедливости в Dafny и Z3 — контраст из третьего
аудита; детали IronFleet НЕ сверялись B19, цитируется как
позиция аудита). Норма-обязанность ВЫПОЛНИМА в модели (EN6:
прогон-свидетель собирается) — отрицательный результат о
МОНИТОРАХ, не о невыполнимости нормы. Допущение справедливости
среды для liveness-утверждений — в реестре допущений №78
(A-0006), НЕ здесь.

Границы (объявлены явно): монитор без вставки и задержки —
edit automata отдельная граница, вне среза; монитор видит
наблюдаемый префикс и событие в точке решения (блок = событие
не исполняется); соответствие Rust-кода Lean-модели не
заявляется; бесконечные трассы и топологическая характеризация
(замкнутость) — отложенные лейны; здесь конечная версия.

Гигиена: файл самодостаточен (без Mathlib, без импортов других
модулей — модель трасс новая, не над PartBridge; словарь отказа
совпадает с REFUSE-R1 по духу, но предмет другой: там отказ
моста, здесь — границы принуждения); decide только на закрытых
литералах; собственные микро-помощники для разбора конъюнкций
Bool; никаких последовательностей из дефиса рядом с наклонной
чертой в комментариях (урок 3373).
-/

namespace Enforceability

/-! ## Алфавит, трассы, нормы -/

/-- Событие: нейтральное (ничего не решает), исполнение
обязанности, запрещённое. Конструкторы различны конструктивно. -/
inductive Ev where
  | tick : Ev
  | doit : Ev
  | forbidden : Ev

/-- Признак события, исполняющего обязанность. -/
def isDoit : Ev → Bool
  | Ev.doit => true
  | _ => false

/-- Признак запрещённого события. -/
def isForbidden : Ev → Bool
  | Ev.forbidden => true
  | _ => false

/-- Норма-обязанность (liveness): обязанность исполнена в
прогоне — событие doit встречается. Для полного прогона длины
bound это «исполнена в пределах горизонта». -/
def occurs : List Ev → Bool
  | [] => false
  | e :: t => isDoit e || occurs t

/-- Норма-запрет (safety): запрещённое событие не встречается. -/
def noForbidden : List Ev → Bool
  | [] => true
  | e :: t => !isForbidden e && noForbidden t

/-- Гибрид: запрет уважен И обязанность исполнена. -/
def hybridOk (t : List Ev) : Bool := noForbidden t && occurs t

/-- Безобидный прогон: только нейтральные события. Именно он
собирает контрпример: обязанность не исполнена, запрет не
нарушен, каждая точка решения продолжима. -/
def tickTrace : Nat → List Ev
  | 0 => []
  | n + 1 => Ev.tick :: tickTrace n

/-! ## Мониторы allow/block

Монитор решает в точке решения: наблюдает накопленный префикс и
событие, которое собирается произойти; true = пропустить,
false = блокировать (событие не исполняется). Вставки и
задержки нет — edit automata вне среза. -/
abbrev Monitor := List Ev → Ev → Bool

/-- Прогон допущен: каждое исполнившееся событие было пропущено
монитором в своей точке решения (рекурсия с накопителем —
префикс, который видел монитор). -/
def admittedAux (m : Monitor) (acc : List Ev) : List Ev → Prop
  | [] => True
  | e :: tl => m acc e = true ∧ admittedAux m (acc ++ [e]) tl

/-- Допущенный прогон: ни одна точка решения не заблокирована. -/
def admitted (m : Monitor) (t : List Ev) : Prop :=
  admittedAux m [] t

/-- Sound для нормы-обязанности с горизонтом bound: каждый
допущенный ПОЛНЫЙ прогон (длины bound) исполняет обязанность. -/
def soundO (m : Monitor) (bound : Nat) : Prop :=
  ∀ t, t.length = bound → admitted m t → occurs t = true

/-- Sound для нормы-запрета: каждый допущенный прогон не
содержит запрещённого события (любая длина). -/
def soundS (m : Monitor) : Prop :=
  ∀ t, admitted m t → noForbidden t = true

/-- Sound для гибрида с горизонтом bound. -/
def soundH (m : Monitor) (bound : Nat) : Prop :=
  ∀ t, t.length = bound → admitted m t → hybridOk t = true

/-- Продолжимая точка решения (для обязанности): пару
префикс-событие можно продолжить до прогона, исполняющего
обязанность. -/
def continuableO (p : List Ev) (e : Ev) : Prop :=
  ∃ ext, occurs (p ++ e :: ext) = true

/-- Продолжимая точка решения для нормы-запрета. -/
def continuableS (p : List Ev) (e : Ev) : Prop :=
  ∃ ext, noForbidden (p ++ e :: ext) = true

/-- Продолжимая точка решения для гибрида. -/
def continuableH (p : List Ev) (e : Ev) : Prop :=
  ∃ ext, hybridOk (p ++ e :: ext) = true

/-- Transparent: монитор не блокирует продолжимую точку
решения. Блокировка продолжимой точки — убийство прогона,
который ещё мог закончиться хорошо. -/
def transparentO (m : Monitor) : Prop :=
  ∀ p e, continuableO p e → m p e = true

def transparentS (m : Monitor) : Prop :=
  ∀ p e, continuableS p e → m p e = true

def transparentH (m : Monitor) : Prop :=
  ∀ p e, continuableH p e → m p e = true

/-! ## Микро-помощники (собственные, cases-стиль) -/

theorem bool_cases (b : Bool) : b = true ∨ b = false := by
  cases b with
  | true => exact Or.inl rfl
  | false => exact Or.inr rfl

theorem and_true_left {a b : Bool} (h : (a && b) = true) : a = true := by
  cases a with
  | true => rfl
  | false => simp at h

theorem and_true_right {a b : Bool} (h : (a && b) = true) : b = true := by
  cases a with
  | true => exact h
  | false => simp at h

theorem bnot_true {b : Bool} (h : !b = true) : b = false := by
  cases b with
  | true => exact Bool.noConfusion h
  | false => rfl

/-! ## Прогоны из нейтральных событий -/

theorem tickTrace_length (n : Nat) : (tickTrace n).length = n := by
  induction n with
  | zero => rfl
  | succ k ih =>
      have h : (Ev.tick :: tickTrace k).length =
          (tickTrace k).length + 1 := rfl
      show (Ev.tick :: tickTrace k).length = k + 1
      rw [h, ih]

theorem ticks_append_singleton (j : Nat) :
    tickTrace j ++ [Ev.tick] = tickTrace (j + 1) := by
  induction j with
  | zero => rfl
  | succ k ih =>
      show Ev.tick :: (tickTrace k ++ [Ev.tick]) =
        Ev.tick :: tickTrace (k + 1)
      rw [ih]

theorem occurs_tickTrace_false (n : Nat) :
    occurs (tickTrace n) = false := by
  induction n with
  | zero => rfl
  | succ k ih =>
      show (isDoit Ev.tick || occurs (tickTrace k)) = false
      rw [ih]; rfl

theorem noForbidden_ticks (n : Nat) :
    noForbidden (tickTrace n) = true := by
  induction n with
  | zero => rfl
  | succ k ih =>
      show (!isForbidden Ev.tick && noForbidden (tickTrace k)) = true
      rw [ih]; rfl

/-- Свидетель продолжимости любой точки решения для
обязанности: обязанность может прити следом. -/
theorem occurs_append_two (p : List Ev) (e : Ev) :
    occurs (p ++ (e :: [Ev.doit])) = true := by
  induction p with
  | nil =>
      show (isDoit e || (isDoit Ev.doit || false)) = true
      have hd := bool_cases (isDoit e)
      cases hd with
      | inl ht => rw [ht]; rfl
      | inr hf => rw [hf]; rfl
  | cons x t ih =>
      show (isDoit x || occurs (t ++ (e :: [Ev.doit]))) = true
      rw [ih]
      have hd := bool_cases (isDoit x)
      cases hd with
      | inl ht => rw [ht]; rfl
      | inr hf => rw [hf]; rfl

/-- Безобидный прогон с doit в хвосте не нарушает запрет. -/
theorem noForbidden_tick_snoc (j : Nat) :
    noForbidden (tickTrace j ++ (Ev.tick :: [Ev.doit])) = true := by
  induction j with
  | zero => rfl
  | succ k ih =>
      show (!isForbidden Ev.tick &&
        noForbidden (tickTrace k ++ (Ev.tick :: [Ev.doit]))) = true
      rw [ih]; rfl

theorem occurs_append_doit (p : List Ev) :
    occurs (p ++ [Ev.doit]) = true := by
  induction p with
  | nil => rfl
  | cons e t ih =>
      show (isDoit e || occurs (t ++ [Ev.doit])) = true
      have hd := bool_cases (isDoit e)
      cases hd with
      | inl ht => rw [ht]; rfl
      | inr hf => rw [hf, ih]; rfl

theorem len_append (pre rest : List Ev) :
    (pre ++ rest).length = pre.length + rest.length := by
  induction pre with
  | nil =>
      show ([] ++ rest).length = 0 + rest.length
      rw [Nat.zero_add]
      rfl
  | cons e t ih =>
      show (e :: (t ++ rest)).length = (t.length + 1) + rest.length
      have h : (e :: (t ++ rest)).length = (t ++ rest).length + 1 :=
        rfl
      rw [h, ih]
      omega

/-! ## Допущение безобидного прогона -/

/-- Нулевой горизонт: admittedAux на пустом прогоне равен True.
Синтаксический [] в scrutinee-позиции (congruence-путь без
развёртывания tickTrace внутри admittedAux). -/
theorem admittedAux_tick_zero {m : Monitor} (j : Nat) :
    admittedAux m (tickTrace j) (tickTrace 0) = True := by
  show admittedAux m (tickTrace j) [] = True
  rfl

theorem admittedAux_ticks {m : Monitor}
    (happ : ∀ j : Nat, m (tickTrace j) Ev.tick = true) :
    ∀ (j k : Nat), admittedAux m (tickTrace j) (tickTrace k) := by
  intro j k
  induction k generalizing j with
  | zero =>
      rw [admittedAux_tick_zero]
      exact True.intro
  | succ i ih =>
      show m (tickTrace j) Ev.tick = true ∧
        admittedAux m (tickTrace j ++ [Ev.tick]) (tickTrace i)
      rw [ticks_append_singleton]
      exact ⟨happ j, ih (j + 1)⟩

theorem admitted_tickTrace {m : Monitor}
    (happ : ∀ j : Nat, m (tickTrace j) Ev.tick = true)
    (n : Nat) : admitted m (tickTrace n) :=
  admittedAux_ticks happ 0 n

/-! ## EN1: главный отрицательный результат -/

/-- EN1: НЕТ монитора, одновременно sound и transparent для
нормы-обязанности — при ЛЮБОМ горизонте. Контрпример
собирается: безобидный прогон длины bound без doit; каждая
точка решения продолжима (обязанность ещё может прийти —
EN5), прозрачность обязывает пропускать; полный прогон
допущен и нарушает обязанность. Машино-проверяемый
контрпример для произвольного bound. -/
public theorem en1_no_sound_transparent_monitor {m : Monitor}
    {bound : Nat} (htr : transparentO m) (hsnd : soundO m bound) :
    False := by
  have happ : ∀ j : Nat, m (tickTrace j) Ev.tick = true := by
    intro j
    exact htr (tickTrace j) Ev.tick
      ⟨[Ev.doit], occurs_append_two (tickTrace j) Ev.tick⟩
  have hadm := admitted_tickTrace happ bound
  have hvio := hsnd (tickTrace bound) (tickTrace_length bound) hadm
  rw [occurs_tickTrace_false bound] at hvio
  exact Bool.noConfusion hvio

/-! ## EN2: норма-запрет обеспечима -/

/-- Канонический монитор нормы-запрета: блокирует запрещённое
событие в точке решения (нарушение видно на префиксе — EN5),
всё остальное пропускает. -/
public def mSafety : Monitor := fun _ e => !isForbidden e

theorem clean_of_noForbidden_append {p : List Ev} {e : Ev}
    {ext : List Ev}
    (h : noForbidden (p ++ (e :: ext)) = true) :
    isForbidden e = false := by
  induction p with
  | nil =>
      have h1 : (!isForbidden e && noForbidden ext) = true := h
      exact bnot_true (and_true_left h1)
  | cons x p' ih =>
      have h1 : (!isForbidden x &&
          noForbidden (p' ++ (e :: ext))) = true := h
      exact ih (and_true_right h1)

theorem mSafety_sound_key : ∀ (tl : List Ev) (acc : List Ev),
    admittedAux mSafety acc tl → noForbidden tl = true := by
  intro tl
  induction tl with
  | nil => intro acc _; rfl
  | cons e t ih =>
      intro acc hadm
      have hand : mSafety acc e = true ∧
          admittedAux mSafety (acc ++ [e]) t := hadm
      have hfalse : isForbidden e = false := bnot_true hand.1
      have htail := ih (acc ++ [e]) hand.2
      show (!isForbidden e && noForbidden t) = true
      rw [hfalse, htail]
      rfl

/-- EN2: норма-запрет обеспечима — свидетель: канонический
монитор sound (каждый допущенный прогон без запрещённого
события) и transparent (продолжимую точку решения не
блокирует). Позитивный контраст EN1: класс нормы решает. -/
public theorem en2_safety_enforceable :
    soundS mSafety ∧ transparentS mSafety := by
  refine ⟨?_, ?_⟩
  · intro t hadm
    exact mSafety_sound_key t [] hadm
  · intro p e hcon
    obtain ⟨ext, hext⟩ := hcon
    have hclean := clean_of_noForbidden_append hext
    show (!isForbidden e) = true
    rw [hclean]
    rfl

/-! ## EN4: гибрид не обеспечивается -/

/-- EN4: гибрид (запрет И обязанность) не обеспечивается —
безопасная часть не спасает: тот же безобидный прогон
(запрет не нарушен, обязанность не исполнена) собирает
контрпример. -/
public theorem en4_hybrid_not_enforceable {m : Monitor} {bound : Nat}
    (htr : transparentH m) (hsnd : soundH m bound) : False := by
  have happ : ∀ j : Nat, m (tickTrace j) Ev.tick = true := by
    intro j
    refine htr (tickTrace j) Ev.tick ⟨[Ev.doit], ?_⟩
    show (noForbidden (tickTrace j ++ (Ev.tick :: [Ev.doit])) &&
      occurs (tickTrace j ++ (Ev.tick :: [Ev.doit]))) = true
    rw [noForbidden_tick_snoc j, occurs_append_two (tickTrace j) Ev.tick]
    rfl
  have hadm := admitted_tickTrace happ bound
  have hvio := hsnd (tickTrace bound) (tickTrace_length bound) hadm
  have hocc : occurs (tickTrace bound) = true :=
    and_true_right hvio
  rw [occurs_tickTrace_false bound] at hocc
  exact Bool.noConfusion hocc

/-! ## EN3: классификация на закрытом горизонте 3 -/

/-- EN3: классификация enforceability норм ∈ {safety, liveness,
hybrid} с обоснованием: запрет обеспечим (EN2-свидетель),
обязанность не обеспечима ни при каком горизонте (EN1),
гибрид не обеспечима (EN4); контрпример на закрытом горизонте
3 — машино-проверяемые литералы: безобидный прогон длины 3
без doit, запрет не нарушен, прогон-свидетель выполнимости
(EN6) длины 3 с doit в последней позиции. -/
public theorem en3_classification :
    (∃ m, soundS m ∧ transparentS m) ∧
    (∀ (m : Monitor) (bound : Nat),
      transparentO m → soundO m bound → False) ∧
    (∀ (m : Monitor) (bound : Nat),
      transparentH m → soundH m bound → False) ∧
    ((tickTrace 3).length = 3 ∧
      occurs (tickTrace 3) = false ∧
      noForbidden (tickTrace 3) = true ∧
      occurs (tickTrace 2 ++ [Ev.doit]) = true) := by
  refine ⟨⟨mSafety, en2_safety_enforceable⟩,
    fun m bound => en1_no_sound_transparent_monitor,
    fun m bound => en4_hybrid_not_enforceable,
    ⟨tickTrace_length 3, occurs_tickTrace_false 3,
      noForbidden_ticks 3, occurs_append_doit (tickTrace 2)⟩⟩

/-! ## EN5: характер нарушения -/

/-- EN5: обоснование разделения — характер нарушения.
Обязанность: КАЖДАЯ точка решения продолжима (нарушение не
видно на префиксе — прозрачный монитор обязан всё пропускать).
Запрет: НЕпродолжимая точка решения существует (нарушение
видно на префиксе — монитор может блокировать). -/
public theorem en5_liveness_character :
    (∀ (p : List Ev) (e : Ev), continuableO p e) ∧
    (∃ (p : List Ev) (e : Ev), ¬ continuableS p e) := by
  refine ⟨?_, ⟨[], Ev.forbidden, ?_⟩⟩
  · intro p e
    exact ⟨[Ev.doit], occurs_append_two p e⟩
  · intro hcon
    obtain ⟨ext, hext⟩ := hcon
    have h1 : (!isForbidden Ev.forbidden && noForbidden ext)
        = true := hext
    have h2 : (!isForbidden Ev.forbidden) = true :=
      and_true_left h1
    exact Bool.noConfusion h2

/-! ## EN6: T2-сплит — выполнимость в модели -/

/-- EN6: норма-обязанность ВЫПОЛНИМА в модели — прогон-свидетель
собирается (нейтральные события, doit в последней позиции:
полный прогон горизонта k+1, обязанность исполнена). T2-сплит:
отрицательный результат EN1 — о МОНИТОРАХ allow/block, НЕ о
невыполнимости нормы; «обязательство не доказывается в модели
протокола» — отдельное (и ложное как общая формулировка)
утверждение, IronFleet доказывает живость при явных допущениях
справедливости — контраст из третьего аудита, допущение
справедливости в реестре №78 (A-0006). -/
public theorem en6_model_fulfilling_run (k : Nat) :
    (tickTrace k ++ [Ev.doit]).length = k + 1 ∧
      occurs (tickTrace k ++ [Ev.doit]) = true := by
  refine ⟨?_, occurs_append_doit (tickTrace k)⟩
  rw [len_append, tickTrace_length k]
  rfl
