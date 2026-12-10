import Proofs.Refuse

/-!
# INTERFACE-SEMANTICS-R1: семантики совместимости над PartBridge и Refuse

Задача №77 TASKS.md (блок М планов 08.12, T1 планов как уточнение):
пессимистическая (совместимость в ЛЮБОЙ среде) и оптимистическая
(СУЩЕСТВУЕТ полезная среда) семантики совместимости интерфейсов
(interface automata, de Alfaro и Henzinger 2001; Benveniste et al.,
Contracts for System Design; обе ссылки подтверждены B19) поверх
СУЩЕСТВУЮЩИХ PartBridge и Refuse (НЕ с нуля: REFUSE-R1 закрыт E-0149,
PartBridge.Bridge и no_bridge_of_incompatible в дереве, негативы
инвертируются в CI).

ВЫБОР СЕМАНТИКИ ОБЪЯВЛЕН ЯВНО (это разные теоремы): совместимость
моста частей — ПЕССИМИСТИЧЕСКАЯ (IS1: легальность в любой среде;
IS5: конструктивность — значение Bridge легально до знания среды).
Оптимистическая семантика — ОТДЕЛЬНАЯ теорема (IS2). В статической
модели пулов семантики СОВПАДАЮТ: причина конфликта обязанность
против запрета АБСОЛЮТНА (IS6) — полезная среда не может скрыть
конфликт, не создав собственный конфликт с носителем обязанности.
Расхождение семантик — свойство поведенческих моделей (состояния,
трассы): вне среза, отложенный лейн, не заявляется.

Портовые контракты (A,G) (Benveniste; словарь №76 шага 6):
A части = её обязанности (duty-цели: должны оставаться исполнимыми),
G части = её запреты (deny-цели: отказ гарантируется). Совместимость
равносильна уважению гарантий каждой части к предположениям другой
(IS3). Consistency и compatibility (Benveniste) различны ОБЕ
стороны: самонепротиворечивость не влечёт совместимость и наоборот
(IS4, decide на закрытых литералах).

Гигиена: import первой строкой без module (прецедент
ChainInstances.lean); имена PartBridge и Refuse ВСЕГДА с префиксом
пространства; никаких вложенных открывашек комментариев в тексте
(урок 3373); List.any_eq_true для свидетелей (прецедент Refuse.lean);
собственные и-помощники для разбора конъюнкций Bool; decide только
на закрытых литералах; без Mathlib.
-/

namespace InterfaceSemantics

/-! ## Среда и семантики совместимости -/

/-- Среда исполнения — тот же тип пула правил, что и у частей:
среда может запрещать цели, делая их неисполнимыми. -/
abbrev Env := PartBridge.Pool

/-- Пустая среда: ничего не запрещает. -/
public def emptyPool : PartBridge.Pool := ⟨"env:empty", []⟩

/-- Правило активно в среде (исполнимо): среда не запрещает его
цель. -/
public def activeIn (e : Env) (r : PartBridge.Rule) : Bool :=
  !(PartBridge.hasDeny e.rules r.subject r.action r.resource)

/-- Конфликт ИСПОЛНЁН в среде: пара правил конфликтует и оба активны
(вычислительное ядро легальности состава). -/
public def exercisedClash (a b : PartBridge.Part) (e : Env) : Bool :=
  a.pool.rules.any (fun ra =>
    b.pool.rules.any (fun rb =>
      PartBridge.clashes ra rb && activeIn e ra && activeIn e rb))

/-- Легальность состава в среде: ни один конфликт частей не исполнен
(пессимистическая семантика требует это в КАЖДОЙ среде). -/
public def legalIn (a b : PartBridge.Part) (e : Env) : Bool :=
  !exercisedClash a b e

/-- Полезная среда: сама совместима с обеими частями (не мешает ни
одной; оптимистическая семантика требует существование такой среды
с одновременной легальностью). -/
public def usefulEnv (e : Env) (a b : PartBridge.Part) : Bool :=
  PartBridge.compatCheck e a.pool && PartBridge.compatCheck e b.pool

/-- Нарушение направления A/G на паре правил: обязанность rx
встречает запрет ry на общей цели (гарантии ry-части не уважают
предположения rx-части). -/
public def dutyHitsDeny (rx ry : PartBridge.Rule) : Bool :=
  PartBridge.sameTarget rx ry && rx.effect == PartBridge.Effect.duty &&
    ry.effect == PartBridge.Effect.deny

/-- Нарушение направления A/G между частями: у x есть обязанность,
которую запрещает y. -/
public def hitsUD (x y : PartBridge.Part) : Bool :=
  x.pool.rules.any (fun rx => y.pool.rules.any (fun ry => dutyHitsDeny rx ry))

/-- Самонепротиворечивость части (consistency по Benveniste):
в собственном пуле нет пары обязанность против запрета. -/
public def selfConsistent (p : PartBridge.Part) : Bool :=
  PartBridge.compatCheck p.pool p.pool

/-! ## Микро-помощники для разбора конъюнкций Bool
(собственные, паттерн Refuse.lean; имена core-лемм не поимённо). -/

theorem and_true_left {a b : Bool} (h : (a && b) = true) : a = true := by
  cases a with
  | true => rfl
  | false => simp at h

theorem and_true_right {a b : Bool} (h : (a && b) = true) : b = true := by
  cases a with
  | true => exact h
  | false => simp at h

theorem or_true_cases {a b : Bool} (h : (a || b) = true) :
    a = true ∨ b = true := by
  cases a with
  | true => exact Or.inl rfl
  | false =>
      cases b with
      | true => exact Or.inr rfl
      | false => simp at h

/-! ## Поддержка сред -/

/-- В пустой среде активно каждое правило (среда ничего не
запрещает). -/
theorem activeIn_empty (r : PartBridge.Rule) :
    activeIn emptyPool r = true := rfl

/-- Симметрия общей цели. -/
theorem same_target_symm {r s : PartBridge.Rule}
    (h : PartBridge.sameTarget r s = true) :
    PartBridge.sameTarget s r = true := by
  unfold PartBridge.sameTarget at h ⊢
  have q1 : (r.subject == s.subject) = true := and_true_left (and_true_left h)
  have q2 : (r.action == s.action) = true :=
    and_true_right (and_true_left h)
  have q3 : (r.resource == s.resource) = true := and_true_right h
  have e1 : r.subject = s.subject := by simp at q1; exact q1
  have e2 : r.action = s.action := by simp at q2; exact q2
  have e3 : r.resource = s.resource := by simp at q3; exact q3
  rw [← e1, ← e2, ← e3]
  simp

/-- Активность переносится по общей цели: среда запрещает цель,
а не конкретное правило. -/
theorem activeIn_same_target {e : Env} {r s : PartBridge.Rule}
    (hst : PartBridge.sameTarget r s = true) (h : activeIn e r = true) :
    activeIn e s = true := by
  have hs := hst
  unfold PartBridge.sameTarget at hs
  have q1 : (r.subject == s.subject) = true := and_true_left (and_true_left hs)
  have q2 : (r.action == s.action) = true :=
    and_true_right (and_true_left hs)
  have q3 : (r.resource == s.resource) = true := and_true_right hs
  have e1 : r.subject = s.subject := by simp at q1; exact q1
  have e2 : r.action = s.action := by simp at q2; exact q2
  have e3 : r.resource = s.resource := by simp at q3; exact q3
  unfold activeIn at h ⊢
  rw [← e1, ← e2, ← e3]
  exact h

/-- Пустая среда совместима с любой частью: конфликтов с пустым
списком правил не бывает. -/
theorem compatCheck_empty_left (x : PartBridge.Part) :
    PartBridge.compatCheck emptyPool x.pool = true := rfl

/-! ## Исполнение и статическая совместимость -/

/-- Свидетель конфликта, активный в среде, даёт исполненный конфликт
(сборка свидетеля через List.any_eq_true). -/
theorem clash_active_exercised {a b : PartBridge.Part} {e : Env}
    {ra rb : PartBridge.Rule} (ha : ra ∈ a.pool.rules)
    (hb : rb ∈ b.pool.rules) (hcl : PartBridge.clashes ra rb = true)
    (hac : activeIn e ra = true) (hbc : activeIn e rb = true) :
    exercisedClash a b e = true := by
  unfold exercisedClash
  exact List.any_eq_true.mpr ⟨ra, ha,
    List.any_eq_true.mpr ⟨rb, hb, by rw [hcl, hac, hbc]; simp⟩⟩

/-- Исполненный конфликт в ЛЮБОЙ среде влечёт статическую
несовместимость: легальность во всех средах не слабее
совместимости, а эквивалентность — IS1. -/
theorem exercised_implies_static {a b : PartBridge.Part} {e : Env}
    (h : exercisedClash a b e = true) :
    PartBridge.compatCheck a.pool b.pool = false := by
  unfold exercisedClash at h
  rw [List.any_eq_true] at h
  obtain ⟨ra, ha, hinner⟩ := h
  rw [List.any_eq_true] at hinner
  obtain ⟨rb, hb, hcond⟩ := hinner
  have hpair : (PartBridge.clashes ra rb && activeIn e ra) = true :=
    and_true_left hcond
  have hclash : PartBridge.clashes ra rb = true := and_true_left hpair
  unfold PartBridge.compatCheck
  rw [List.any_eq_true.mpr ⟨ra, ha, List.any_eq_true.mpr ⟨rb, hb, hclash⟩⟩]
  rfl

/-- Запрет среды по цели обязанности конфликтует с носителем
обязанности: если среда подавляет правило-обязанность, она сама
несовместима с частью (ядро IS6). -/
theorem envDeny_hits_duty (e : Env) (x : PartBridge.Part)
    (r : PartBridge.Rule) (hr : r ∈ x.pool.rules)
    (heff : r.effect = PartBridge.Effect.duty)
    (hin : activeIn e r = false) :
    PartBridge.compatCheck e x.pool = false := by
  unfold activeIn at hin
  cases hd : PartBridge.hasDeny e.rules r.subject r.action r.resource with
  | false =>
      rw [hd] at hin
      simp at hin
  | true =>
      unfold PartBridge.hasDeny at hd
      rw [List.any_eq_true] at hd
      obtain ⟨re, hre, hcond⟩ := hd
      have q1 : (re.subject == r.subject) = true :=
        and_true_left (and_true_left (and_true_left hcond))
      have q2 : (re.action == r.action) = true :=
        and_true_right (and_true_left (and_true_left hcond))
      have q3 : (re.resource == r.resource) = true :=
        and_true_right (and_true_left hcond)
      have q4 : (re.effect == PartBridge.Effect.deny) = true :=
        and_true_right hcond
      have hst : PartBridge.sameTarget re r = true := by
        unfold PartBridge.sameTarget
        rw [q1, q2, q3]
        simp
      have hclash : PartBridge.clashes re r = true := by
        unfold PartBridge.clashes
        rw [hst, q4, heff]
        simp
      unfold PartBridge.compatCheck
      rw [List.any_eq_true.mpr ⟨re, hre,
        List.any_eq_true.mpr ⟨r, hr, hclash⟩⟩]
      rfl

/-! ## IS1, IS5: пессимистическая семантика -/

/-- IS1: ОБЪЯВЛЕНИЕ ВЫБРАННОЙ СЕМАНТИКИ (пессимистическая):
совместимость частей равносильна легальности состава в КАЖДОЙ
среде. Направление вправо — польза пустой среды; влево — через
Refuse.refuse_reason_exists: статическая причина исполняется в
пустой среде. -/
public theorem is1_pessim_compat_char (a b : PartBridge.Part) :
    (∀ e : Env, legalIn a b e = true) ↔
      PartBridge.compatCheck a.pool b.pool = true := by
  constructor
  · intro hall
    cases hcc : PartBridge.compatCheck a.pool b.pool with
    | true => rfl
    | false =>
        exfalso
        obtain ⟨ra, rb, ha, hb, hcl⟩ := Refuse.refuse_reason_exists a b hcc
        have hexe : exercisedClash a b emptyPool = true :=
          clash_active_exercised ha hb hcl rfl rfl
        have hbad := hall emptyPool
        unfold legalIn at hbad
        rw [hexe] at hbad
        simp at hbad
  · intro hcompat e
    unfold legalIn
    cases hex : exercisedClash a b e with
    | false => rfl
    | true =>
        exfalso
        have hstat := exercised_implies_static hex
        rw [hstat] at hcompat
        simp at hcompat

/-- IS5: конструктивность выбранной семантики: значение Bridge
легально в ЛЮБОЙ среде — доказательство совместимости не требует
знания среды. -/
public theorem is5_bridge_any_env (a b : PartBridge.Part)
    (br : PartBridge.Bridge a b) (e : Env) :
    legalIn a b e = true :=
  (is1_pessim_compat_char a b).mpr br.compat e

/-! ## IS6: абсолютность причины -/

/-- IS6: причина отказа АБСОЛЮТНА. Конкретная пара правил
конфликтует (обязанность против запрета на общей цели): в КАЖДОЙ
среде, где состав легален, среда НЕПОЛЕЗНА — полезная среда не может
скрыть конфликт, не создав собственный конфликт с носителем
обязанности. Конструктивное усиление Refuse.FR2 (не просто «моста
нет», а «среда не поможет») и ядро совпадения семантик (IS2). -/
public theorem is6_reason_absoluteness (a b : PartBridge.Part)
    (ra rb : PartBridge.Rule) (ha : ra ∈ a.pool.rules)
    (hb : rb ∈ b.pool.rules) (hcl : PartBridge.clashes ra rb = true)
    (e : Env) (hlegal : legalIn a b e = true) :
    usefulEnv e a b = false := by
  have hclc := hcl
  unfold PartBridge.clashes at hclc
  have hst : PartBridge.sameTarget ra rb = true := and_true_left hclc
  have hdisj : ((ra.effect == PartBridge.Effect.duty &&
                  rb.effect == PartBridge.Effect.deny) ||
                (ra.effect == PartBridge.Effect.deny &&
                  rb.effect == PartBridge.Effect.duty)) = true :=
    and_true_right hclc
  rcases or_true_cases hdisj with hd | hd
  · -- обязанность в a (ra) против запрета в b (rb)
    have hra_duty : ra.effect = PartBridge.Effect.duty := by
      have q := and_true_left hd
      simp at q
      exact q
    cases hac : activeIn e ra with
    | false =>
        unfold usefulEnv
        rw [envDeny_hits_duty e a ra ha hra_duty hac]
        rfl
    | true =>
        exfalso
        have hbc : activeIn e rb = true := activeIn_same_target hst hac
        have hexe : exercisedClash a b e = true :=
          clash_active_exercised ha hb hcl hac hbc
        unfold legalIn at hlegal
        rw [hexe] at hlegal
        simp at hlegal
  · -- запрет в a (ra) против обязанности в b (rb)
    have hrb_duty : rb.effect = PartBridge.Effect.duty := by
      have q := and_true_right hd
      simp at q
      exact q
    cases hbc : activeIn e rb with
    | false =>
        unfold usefulEnv
        rw [envDeny_hits_duty e b rb hb hrb_duty hbc]
        cases hX : PartBridge.compatCheck e a.pool with
        | true => rfl
        | false => rfl
    | true =>
        exfalso
        have hac : activeIn e ra = true :=
          activeIn_same_target (same_target_symm hst) hbc
        have hexe : exercisedClash a b e = true :=
          clash_active_exercised ha hb hcl hac hbc
        unfold legalIn at hlegal
        rw [hexe] at hlegal
        simp at hlegal

/-! ## IS2: оптимистическая семантика как отдельная теорема -/

/-- IS2: оптимистическая семантика («СУЩЕСТВУЕТ полезная среда с
легальностью») — ОТДЕЛЬНАЯ теорема. В статической модели пулов она
СОВПАДАЕТ с пессимистической: причина абсолютна (IS6), а пустая
среда всегда полезна. Совпадение — свойство этой модели; расхождение
семантик требует поведенческой модели (отложенный лейн). -/
public theorem is2_optimistic_useful_char (a b : PartBridge.Part) :
    (∃ e : Env, usefulEnv e a b = true ∧ legalIn a b e = true) ↔
      PartBridge.compatCheck a.pool b.pool = true := by
  constructor
  · rintro ⟨e, huse, hlegal⟩
    cases hcc : PartBridge.compatCheck a.pool b.pool with
    | true => rfl
    | false =>
        exfalso
        obtain ⟨ra, rb, ha, hb, hcl⟩ := Refuse.refuse_reason_exists a b hcc
        have hbad := is6_reason_absoluteness a b ra rb ha hb hcl e hlegal
        have hcontr : usefulEnv e a b = true := huse
        rw [hbad] at hcontr
        simp at hcontr
  · intro hcompat
    refine ⟨emptyPool, ?_, ?_⟩
    · unfold usefulEnv
      rw [compatCheck_empty_left a, compatCheck_empty_left b]
      rfl
    · exact (is1_pessim_compat_char a b).mpr hcompat emptyPool

/-! ## IS3: портовые контракты (A,G) -/

/-- IS3: портовые контракты (Benveniste; словарь №76 шага 6):
A части = её обязанности, G = её запреты. Совместимость равносильна
отсутствию нарушения направления A/G в обе стороны: гарантии каждой
части уважают предположения другой. -/
public theorem is3_ag_compat_char (a b : PartBridge.Part) :
    (hitsUD a b = false ∧ hitsUD b a = false) ↔
      PartBridge.compatCheck a.pool b.pool = true := by
  constructor
  · intro ⟨h1, h2⟩
    cases hcc : PartBridge.compatCheck a.pool b.pool with
    | true => rfl
    | false =>
        exfalso
        obtain ⟨ra, rb, ha, hb, hcl⟩ := Refuse.refuse_reason_exists a b hcc
        have hclc := hcl
        unfold PartBridge.clashes at hclc
        have hst : PartBridge.sameTarget ra rb = true := and_true_left hclc
        have hdisj : ((ra.effect == PartBridge.Effect.duty &&
                        rb.effect == PartBridge.Effect.deny) ||
                      (ra.effect == PartBridge.Effect.deny &&
                        rb.effect == PartBridge.Effect.duty)) = true :=
          and_true_right hclc
        rcases or_true_cases hdisj with hd | hd
        · -- обязанность a против запрета b: hitsUD a b = true
          have hstb : PartBridge.sameTarget ra rb = true := hst
          have hd1 : (ra.effect == PartBridge.Effect.duty) = true :=
            and_true_left hd
          have hd2 : (rb.effect == PartBridge.Effect.deny) = true :=
            and_true_right hd
          have hw : dutyHitsDeny ra rb = true := by
            unfold dutyHitsDeny
            rw [hstb, hd1, hd2]
            simp
          have hbad : hitsUD a b = true :=
            List.any_eq_true.mpr ⟨ra, ha, List.any_eq_true.mpr ⟨rb, hb, hw⟩⟩
          rw [hbad] at h1
          simp at h1
        · -- запрет a против обязанности b: hitsUD b a = true
          have hdsym : PartBridge.sameTarget rb ra = true :=
            same_target_symm hst
          have hd1 : (rb.effect == PartBridge.Effect.duty) = true :=
            and_true_right hd
          have hd2 : (ra.effect == PartBridge.Effect.deny) = true :=
            and_true_left hd
          have hw : dutyHitsDeny rb ra = true := by
            unfold dutyHitsDeny
            rw [hdsym, hd1, hd2]
            simp
          have hbad : hitsUD b a = true :=
            List.any_eq_true.mpr ⟨rb, hb, List.any_eq_true.mpr ⟨ra, ha, hw⟩⟩
          rw [hbad] at h2
          simp at h2
  · intro hcompat
    constructor
    · cases hu : hitsUD a b with
      | false => rfl
      | true =>
          exfalso
          unfold hitsUD at hu
          rw [List.any_eq_true] at hu
          obtain ⟨ra, ha, hinner⟩ := hu
          rw [List.any_eq_true] at hinner
          obtain ⟨rb, hb, hcond⟩ := hinner
          unfold dutyHitsDeny at hcond
          have hst : PartBridge.sameTarget ra rb = true :=
            and_true_left (and_true_left hcond)
          have hd1 : (ra.effect == PartBridge.Effect.duty) = true :=
            and_true_right (and_true_left hcond)
          have hd2 : (rb.effect == PartBridge.Effect.deny) = true :=
            and_true_right hcond
          have hclash : PartBridge.clashes ra rb = true := by
            unfold PartBridge.clashes
            rw [hst, hd1, hd2]
            simp
          have hstat : PartBridge.compatCheck a.pool b.pool = false := by
            unfold PartBridge.compatCheck
            rw [List.any_eq_true.mpr ⟨ra, ha,
              List.any_eq_true.mpr ⟨rb, hb, hclash⟩⟩]
            rfl
          rw [hstat] at hcompat
          simp at hcompat
    · cases hu : hitsUD b a with
      | false => rfl
      | true =>
          exfalso
          unfold hitsUD at hu
          rw [List.any_eq_true] at hu
          obtain ⟨rb, hb, hinner⟩ := hu
          rw [List.any_eq_true] at hinner
          obtain ⟨ra, ha, hcond⟩ := hinner
          unfold dutyHitsDeny at hcond
          have hst : PartBridge.sameTarget rb ra = true :=
            and_true_left (and_true_left hcond)
          have hd1 : (rb.effect == PartBridge.Effect.duty) = true :=
            and_true_right (and_true_left hcond)
          have hd2 : (ra.effect == PartBridge.Effect.deny) = true :=
            and_true_right hcond
          have hclash : PartBridge.clashes ra rb = true := by
            have hst2 : PartBridge.sameTarget ra rb = true :=
              same_target_symm hst
            unfold PartBridge.clashes
            rw [hst2, hd2, hd1]
            simp
          have hstat : PartBridge.compatCheck a.pool b.pool = false := by
            unfold PartBridge.compatCheck
            rw [List.any_eq_true.mpr ⟨ra, ha,
              List.any_eq_true.mpr ⟨rb, hb, hclash⟩⟩]
            rfl
          rw [hstat] at hcompat
          simp at hcompat

/-! ## IS4: consistency против compatibility (Benveniste) -/

/-- Литералы разделения: две самонепротиворечивые, но
несовместимые части (запрет против обязанности на общей цели). -/
public def sepHumanPool : PartBridge.Pool :=
  ⟨"sep-human", [⟨"cell", "transfer", "data:personal",
    PartBridge.Effect.deny⟩]⟩

public def sepGreedyPool : PartBridge.Pool :=
  ⟨"sep-greedy", [⟨"cell", "transfer", "data:personal",
    PartBridge.Effect.duty⟩]⟩

public def sepHuman : PartBridge.Part := ⟨"part:human", sepHumanPool⟩

public def sepGreedy : PartBridge.Part := ⟨"part:greedy", sepGreedyPool⟩

/-- Литералы разделения: самопротиворечивая часть (обязанность и
запрет на одной цели в одном пуле), совместимая с пустой. -/
public def sepSelfClashPool : PartBridge.Pool :=
  ⟨"sep-self", [⟨"cell", "transfer", "data:shared",
    PartBridge.Effect.deny⟩,
    ⟨"cell", "transfer", "data:shared", PartBridge.Effect.duty⟩]⟩

public def sepSelfClash : PartBridge.Part :=
  ⟨"part:selfclash", sepSelfClashPool⟩

public def sepEmptyPool : PartBridge.Pool := ⟨"sep-empty", []⟩

public def sepEmpty : PartBridge.Part := ⟨"part:empty", sepEmptyPool⟩

/-- IS4: consistency ≠ compatibility (Benveniste), обе стороны
разделения, decide на закрытых литералах: (1) обе части
самонепротиворечивы, но несовместимы (совместимость не следует из
consistency); (2) самопротиворечивая часть совместима с пустой
(consistency не следует из совместимости). Готовые пробы-дефекты
для детектора прибора. -/
public theorem is4_consistency_separation :
    selfConsistent sepHuman = true ∧ selfConsistent sepGreedy = true ∧
      PartBridge.compatCheck sepHuman.pool sepGreedy.pool = false ∧
      PartBridge.compatCheck sepSelfClash.pool sepEmpty.pool = true ∧
      selfConsistent sepSelfClash = false := by
  refine ⟨?_, ?_, ?_, ?_, ?_⟩ <;> decide
