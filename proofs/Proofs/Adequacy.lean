module

/-!
# ADEQUACY-R1: перевод нормы в правило сохраняет семантику
на конечной области

E-0167, задача №79 TASKS.md (блок М планов 08.12, паттерн Catala из
третьего аудита; источник: третий аудит 08.12 + Catala ICFP 2021,
doi 10.1145/3473582, arXiv 2103.03198, кейс IRC §121 — паттерн
«статья закона ↔ правило ↔ теорема», доктринальная ссылка [М, B19]).

Суть: для каждой переведённой нормы перевод артефакт-таблица допусков
`Rule_N` обязан совпадать с деонтической семантикой нормы `Spec_N` на
всей конечной области модели (Catala-стиль: literate-карта
`docs/NORMS.md` строится прибором из реестра `lab/norms/adequacy.json`,
span статьи ↔ правило ↔ теорема). Это ступень «адекватность»
нормативного конвейера: закрытие №48-хвоста на уровне A (над
дифференциальным измерением policy_diff, №48), модельный уровень.

Главные утверждения:
AD1 (адекватность N-001, §5.1): `Rule_1 ctx act = true ↔
Spec_1 ctx act = true` для ВСЕХ ctx, act конечной области
(4 роли × 4 ресурса × 4 действия = 64 входа; cases + decide).
AD2 (адекватность N-002, §5.2): аналогично для раздела обмена.
AD3 (адекватность N-003, §5.3): аналогично для журнала моста.
AD4 (негатив, подложенное расхождение): переводчик ошибся — таблица
`table_bad` допускает peer чтение журнала ячейки, семантика нормы
запрещает; на входе-свидетеле утверждение адекватности ЛОЖНО —
теорема адекватности для плохой таблицы обязана перестать
собираться (машино-проверяемый негатив, decide).
AD5 (дисциплина реестра): каждый proof-статус снабжён именем теоремы
и без причины отказа; каждый отказ/отложка снабжён причиной и БЕЗ
имени теоремы; proved ровно три (по числу переведённых таблиц) —
переведённое правило без теоремы и без явного отказа — RED
(зеркало дисциплины прибора bin/adequacy_registry.py).
AD6 (композиция): объединение переводов (конкатенация таблиц)
адекватно объединению семантик (дизъюнкция Spec) на всей области —
композиция сохраняет адекватность в модели.

T2-словарь (связь с №75 ENFORCEABILITY, доктринальная, БЕЗ импорта):
норма-запрет (safety) переводима в вердикт-на-входе и адекватность
доказуема (AD1–AD3); норма-обязанность (liveness, N-004 §7.1) НЕ
выразима вердиктом-на-входе — адекватность перевода НЕ заявляется,
норма отказана в реестре с причиной (AD5), перевод обязанности
гейтится (№75 EN1, NOT-TRANSLATABLE-LIVENESS).

Границы (NOT-CLAIMED): адекватность доказана ТОЛЬКО на конечной
области модели (Role × Res × Act, 64 входов) — конечная область ≠
все входы; «адекватность для каждого бенефициара» — проверка на
входах, уровень B, НЕ заявляется (категориальная граница третьего
аудита); конфликт норм (пересекающиеся ресурсы) и lex-приоритеты —
№73/№76, композиция AD6 — дизъюнкция допусков непересекающихся
норм; конвейер норма-спека → policy.json — №76, лестница
docs/REFINEMENT.md не перезаписывается срезом; соответствие
Rust-кода Lean-модели не заявляется; юридическая сила REG-JOURNAL
не заявляется (модельный регламент среза, Catala-стиль span);
соответствие живых документов реальному праву не проверялось.

Уровни силы свидетельства: AD1–AD6 — proof на закрытых литералах
(decide); законы прибора bin/adequacy_registry.py (ключи --check и
--runs) — mechanical check; seal/CI — official record; тексты —
reading.

Техника: Lean 4.36, ядро без Mathlib (lake-manifest packages: []);
самодостаточен БЕЗ импортов (прецедент №75), модель новая, namespace
Adequacy; beq на литералах enum'ов вычислим ядром; decide на закрытых
целях после cases (cases + decide — паттерн задачи №79); List.any
с собственным разбором конъюнкций; НЕТ Mathlib, НЕТ sorry; аксиомы
стремятся к ∅ (задача №79): все шесть теорем — decide на закрытых
целях, фактические аксиомы фиксируются в RUNS-артефакте честно.
-/

namespace Adequacy

/-! ## Модель: роли, ресурсы, действия (конечная область) -/

/-- Роль исполнителя (модель REG-JOURNAL, 4 роли). -/
public inductive Role where
  | owner
  | mediator
  | peer
  | auditor
  deriving DecidableEq, Repr

/-- Ресурс ячейки (модель REG-JOURNAL, 4 ресурса). -/
public inductive Res where
  | cellJournal
  | cellShare
  | bridgeLog
  | policyFile
  deriving DecidableEq, Repr

/-- Действие (модель REG-JOURNAL, 4 действия). -/
public inductive Act where
  | read
  | write
  | append
  | erase
  deriving DecidableEq, Repr

/-- Контекст решения: роль × ресурс. Конечная область модели:
    4 × 4 × 4 = 64 входа (Ctx × Act). -/
public abbrev Ctx := Role × Res

/-- Допуск записи таблицы: тройка (роль, ресурс, действие). -/
public abbrev Entry3 := Role × Res × Act

/-- Табличный допуск: таблица содержит точный вход (перевод нормы
    в явный список допусков — артефакт перевода, fail-closed:
    нет в таблице — не допущено). -/
public def tablePermits (t : List Entry3) (ctx : Ctx) (act : Act) : Bool :=
  t.any fun (r, s, a) => r == ctx.1 && s == ctx.2 && a == act

/-! ## Норма N-001 (§5.1): журнал ячейки -/

/-- Перевод N-001: журнал ячейки читают владелец и посредник;
    пишет и дополняет только посредник; стирание запрещено всем. -/
public def table_1 : List Entry3 := [
  (Role.owner, Res.cellJournal, Act.read),
  (Role.mediator, Res.cellJournal, Act.read),
  (Role.mediator, Res.cellJournal, Act.write),
  (Role.mediator, Res.cellJournal, Act.append)
]

/-- Правило-перевод N-001: табличный допуск (артефакт перевода). -/
public def Rule_1 (ctx : Ctx) (act : Act) : Bool :=
  tablePermits table_1 ctx act

/-- Деонтическая семантика N-001: прямые условия нормы
    (двойная реализация — вычисление отлично от таблицы). -/
public def Spec_1 (ctx : Ctx) (act : Act) : Bool :=
  match ctx.2 with
  | Res.cellJournal =>
      match act with
      | Act.read => ctx.1 == Role.owner || ctx.1 == Role.mediator
      | Act.write => ctx.1 == Role.mediator
      | Act.append => ctx.1 == Role.mediator
      | Act.erase => false
  | _ => false

/-! ## Норма N-002 (§5.2): раздел обмена -/

/-- Перевод N-002: раздел обмена читают все роли; дополняет только
    посредник; запись и стирание запрещены всем. -/
public def table_2 : List Entry3 := [
  (Role.owner, Res.cellShare, Act.read),
  (Role.mediator, Res.cellShare, Act.read),
  (Role.peer, Res.cellShare, Act.read),
  (Role.auditor, Res.cellShare, Act.read),
  (Role.mediator, Res.cellShare, Act.append)
]

/-- Правило-перевод N-002. -/
public def Rule_2 (ctx : Ctx) (act : Act) : Bool :=
  tablePermits table_2 ctx act

/-- Деонтическая семантика N-002 (двойная реализация). -/
public def Spec_2 (ctx : Ctx) (act : Act) : Bool :=
  match ctx.2 with
  | Res.cellShare =>
      match act with
      | Act.read => true
      | Act.append => ctx.1 == Role.mediator
      | _ => false
  | _ => false

/-! ## Норма N-003 (§5.3): журнал моста -/

/-- Перевод N-003: журнал моста читают владелец и аудитор; пишет и
    дополняет только посредник; стирание запрещено всем. -/
public def table_3 : List Entry3 := [
  (Role.owner, Res.bridgeLog, Act.read),
  (Role.auditor, Res.bridgeLog, Act.read),
  (Role.mediator, Res.bridgeLog, Act.write),
  (Role.mediator, Res.bridgeLog, Act.append)
]

/-- Правило-перевод N-003. -/
public def Rule_3 (ctx : Ctx) (act : Act) : Bool :=
  tablePermits table_3 ctx act

/-- Деонтическая семантика N-003 (двойная реализация). -/
public def Spec_3 (ctx : Ctx) (act : Act) : Bool :=
  match ctx.2 with
  | Res.bridgeLog =>
      match act with
      | Act.read => ctx.1 == Role.owner || ctx.1 == Role.auditor
      | Act.write => ctx.1 == Role.mediator
      | Act.append => ctx.1 == Role.mediator
      | Act.erase => false
  | _ => false

/-! ## AD4: подложенное расхождение (негативный контроль) -/

/-- Подложенная таблица: переводчик ошибся — добавлен допуск peer
    на чтение журнала ячейки (семантика нормы N-001 запрещает).
    Адекватность для этой таблицы НЕ собирается: AD4 фиксирует
    расхождение на входе-свидетеле (машино-проверяемый негатив:
    утверждение адекватности ложно, decide это доказывает). -/
public def table_bad : List Entry3 :=
  (Role.peer, Res.cellJournal, Act.read) :: table_1

/-- Правило-перевод с подложенным расхождением. -/
public def Rule_bad (ctx : Ctx) (act : Act) : Bool :=
  tablePermits table_bad ctx act

/-! ## Реестр адекватности (модель, зеркало lab/norms/adequacy.json) -/

/-- Запись реестра адекватности: идентификатор правила, span статьи
    модельного регламента, тип нормы, статус, имя теоремы, причина
    отказа. Статусы: proved (перевод адекватен, теорема есть),
    refused (перевод не выражается, причина есть), deferred
    (отложено, причина есть). -/
public structure RegEntry where
  ruleId : String
  span : String
  kind : String
  status : String
  thm : String
  reason : String
  deriving DecidableEq, Repr

/-- Модельный реестр: три переведённых нормы (proved) и одна
    норма-обязанность (refused: liveness не выражается
    вердиктом-на-входе, T2-словарь №75 EN1). -/
public def registryLean : List RegEntry := [
  ⟨"N-001", "REG-JOURNAL §5.1", "safety", "proved", "ad1_rule_matches_spec", ""⟩,
  ⟨"N-002", "REG-JOURNAL §5.2", "safety", "proved", "ad2_rule_matches_spec", ""⟩,
  ⟨"N-003", "REG-JOURNAL §5.3", "safety", "proved", "ad3_rule_matches_spec", ""⟩,
  ⟨"N-004", "REG-JOURNAL §7.1", "liveness", "refused", "", "obligation not expressible as verdict-on-act"⟩
]

/-- Дисциплина записи: proved ⇔ имя теоремы есть И причины нет И
    норма safety (liveness/hybrid не переводимы — №75 EN1);
    refused/deferred ⇔ причина есть И имени теоремы нет. -/
public def entryValid (e : RegEntry) : Bool :=
  (e.status == "proved" && e.thm != "" && e.reason == "" && e.kind == "safety")
  || ((e.status == "refused" || e.status == "deferred")
      && e.thm == "" && e.reason != "")

/-- Число proved-записей (по числу переведённых таблиц). -/
public def provedCount : Nat :=
  (registryLean.filter fun e => e.status == "proved").length

/-! ## Композиция переводов (AD6) -/

/-- Объединённая таблица переводов (конкатенация — нормы действуют
    на непересекающихся ресурсах, конфликт норм вне среза: №73/№76). -/
public def tableAll : List Entry3 := table_1 ++ table_2 ++ table_3

/-- Правило-перевод объединённой политики. -/
public def Rule_all (ctx : Ctx) (act : Act) : Bool :=
  tablePermits tableAll ctx act

/-- Объединённая деонтическая семантика (дизъюнкция допусков). -/
public def Spec_all (ctx : Ctx) (act : Act) : Bool :=
  Spec_1 ctx act || Spec_2 ctx act || Spec_3 ctx act

/-! ## Теоремы среза (cases + decide, аксиомы стремятся к ∅) -/

/-- AD1: перевод N-001 адекватен семантике нормы на всей конечной
    области (64 входа; cases + decide). -/
public theorem ad1_rule_matches_spec (ctx : Ctx) (act : Act) :
    (Rule_1 ctx act = true) ↔ (Spec_1 ctx act = true) := by
  obtain ⟨role, res⟩ := ctx
  cases role <;> cases res <;> cases act <;> decide

/-- AD2: перевод N-002 адекватен семантике нормы на всей конечной
    области (cases + decide). -/
public theorem ad2_rule_matches_spec (ctx : Ctx) (act : Act) :
    (Rule_2 ctx act = true) ↔ (Spec_2 ctx act = true) := by
  obtain ⟨role, res⟩ := ctx
  cases role <;> cases res <;> cases act <;> decide

/-- AD3: перевод N-003 адекватен семантике нормы на всей конечной
    области (cases + decide). -/
public theorem ad3_rule_matches_spec (ctx : Ctx) (act : Act) :
    (Rule_3 ctx act = true) ↔ (Spec_3 ctx act = true) := by
  obtain ⟨role, res⟩ := ctx
  cases role <;> cases res <;> cases act <;> decide

/-- AD4 (негатив): подложенное расхождение ломает адекватность —
    на входе-свидетеле (peer, журнал ячейки, чтение) правило-перевод
    допускает, семантика нормы запрещает: утверждение адекватности
    ЛОЖНО, теорема адекватности для table_bad обязана перестать
    собираться (это утверждение о ложности — доказуемо decide). -/
public theorem ad4_negative :
    ¬ ((Rule_bad (Role.peer, Res.cellJournal) Act.read = true)
        ↔ (Spec_1 (Role.peer, Res.cellJournal) Act.read = true)) := by
  decide

/-- AD5: дисциплина реестра — все записи валидны (proved ⇔ теорема,
    refused/deferred ⇔ причина) и proved ровно три (по числу
    переведённых таблиц); переведённое правило без теоремы и без
    явного отказа — RED (зеркало прибора, decide). -/
public theorem ad5_registry_discipline :
    registryLean.all entryValid = true ∧ provedCount = 3 := by
  decide

/-- AD6: композиция сохраняет адекватность — объединение таблиц
    переводов адекватно дизъюнкции семантик на всей конечной области
    (нормы действуют на непересекающихся ресурсах; cases + decide). -/
public theorem ad6_composition_adequate (ctx : Ctx) (act : Act) :
    (Rule_all ctx act = true) ↔ (Spec_all ctx act = true) := by
  obtain ⟨role, res⟩ := ctx
  cases role <;> cases res <;> cases act <;> decide

end Adequacy
