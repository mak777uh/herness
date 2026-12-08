import Proofs.Policy

/-!
# REFINEMENT-CLOSURE-R1: glob-матчинг внутри Lean-ядра

E-0150, задача №48 TASKS.md (дополнение к №25, M; источник: ревью
политик 06.12: Policy.lean сравнивает ресурс точно, а код посредника
матчит шаблоны; policy_diff 15/18; 3 расхождения = refinement gap).

Путь (б) из трёх в №48: матчер переносится из core-rs/src/admit.rs
в Lean-модель: splitSchemeC (file:/dir:/net:), hasDotSegments (dot —
отказ до матчера), globMatch (** — любой хвост через List.range/drop,
* — ровно один непустой сегмент, иначе литерал; структурная рекурсия
по шаблону), matchesPathC (отрицание ! — дополнение; dot-гвард на
ресурсе выполняется раньше отрицания), resourceMatches (схемы не
смешиваются), ruleMatchesG/hasAllowG/hasDenyG/policyAllowsG (перенос
Policy на шаблоны).

Ядро-вычислимость (пробник 3148c ДО фикса): String.startsWith и
String.splitOn ядром НЕ редуцируются, String.drop в v4.36.0-rc2
возвращает String.Slice; поэтому схема и сегменты считаются по
List Char (dropPrefix/splitSegments), сегменты собираются в строки
вычислимым String.ofList; beq и String.decEq на литералах и
сконструированных строках ядром вычислимы (Policy CI, пробник).

MT1 glob_match_refl: для всех списков сегментов globMatch ps ps = true
— точное совпадение (литеральная модель Policy.ruleMatches) остаётся
частным случаем матчера; refinement-связь: новая модель обобщает
старую, ничего не теряя. MT2 deny_beats_allow_glob, MT3
no_allow_means_denied_glob, MT4 empty_policy_denies_glob — три теоремы
политики переносятся на шаблоны (rw-паттерн как в Policy).

Соответствие Rust-кода Lean-модели НЕ заявляется (граница
C-0303/C-0277): это model_checked, не proven; core-rs/src/admit.rs и
lab/tools/policy.json не меняются. Расширение policy_diff на шаблоны,
Verus (путь а) и дифф-fuzz (путь в) — вне среза; теорема замены и
критерий ацикличности (№25) — вне среза.

Уровни силы свидетельства (практика внешней статьи про логические
ошибки): MT1–MT4 — proof; законы прибора bin/match_gate.py --runs —
mechanical check; seal/CI — official record; тексты — reading. Доля
отсеянного публикуется (58/72 матрицы, 9/11 self-test), не только
успех.

Шапка по прецеденту ChainInstances.lean: import первой строкой (урок
цикла 38). Имена Policy — только с префиксом пространства: Policy.Rule,
Policy.Effect (урок цикла 40). rw-паттерн без simp-with-args; have с
явным типом; случай «**» — через List.range/drop и List.any_eq_true
(урок цикла 39: без rw по бета-редексу). Show-строки без скобок —
ловушка приоритета «&&»/«=» (урок цикла 41: цель уже йота-редуцирована
после if_pos/if_neg — rw [ih] + rfl/simp напрямую).
-/

namespace Match

/-! ## Схема и путь -/

/-- Отрезает префикс по списку символов: ядро Lean вычисляет
сравнение Char напрямую (String.startsWith ядром не редуцируется —
пробник 3148c). -/
def dropPrefix : List Char → List Char → Option (List Char)
  | [], rest => some rest
  | _ :: _, [] => none
  | p :: ps, c :: cs => if p == c then dropPrefix ps cs else none

/-- Дословная модель split_scheme из core-rs/src/admit.rs:
file:/dir:/net: отрезается, остальное — путь-символы; схема — строкой,
остаток — списком символов (String.drop в v4.36.0-rc2 возвращает
String.Slice, String.startsWith ядром не вычислим). -/
def splitSchemeC (cs : List Char) : String × List Char :=
  match dropPrefix ['f', 'i', 'l', 'e', ':'] cs with
  | some rest => ("file:", rest)
  | none =>
    match dropPrefix ['d', 'i', 'r', ':'] cs with
    | some rest => ("dir:", rest)
    | none =>
      match dropPrefix ['n', 'e', 't', ':'] cs with
      | some rest => ("net:", rest)
      | none => ("", cs)

/-- Разбивает путь-символы по «/»: пустые сегменты сохраняются
("" → один пустой сегмент), как split('/').collect() в Rust;
String.splitOn ядром не редуцируется (пробник 3148c). -/
def splitSegments : List Char → List (List Char)
  | [] => [[]]
  | '/' :: rest => [] :: splitSegments rest
  | c :: rest =>
    match splitSegments rest with
    | seg :: segs => (c :: seg) :: segs
    | [] => [[c]]

/-- Сегменты как строки: String.ofList ядром вычислим (пробник
3148c) — decide-примеры матчат сегменты-строки, как в Rust. -/
def segmentsOf (cs : List Char) : List String :=
  (splitSegments cs).map String.ofList

/-- Дословная модель dot-проверки из resource_matches: сегменты «.»
или «..» в ресурсе — отказ до матчера: политика видела только
нормализованный вход. -/
def hasDotSegments (segs : List (List Char)) : Bool :=
  segs.any (fun s => s == ['.'] || s == ['.', '.'])

/-- Дословная модель glob_segments из core-rs/src/admit.rs: «**» —
любой хвост (через List.range/drop), «*» — ровно один непустой
сегмент, иначе литерал; структурная рекурсия по шаблону. -/
def globMatch : List String → List String → Bool
  | [], rs => rs == []
  | p :: ps, rs =>
    if p = "**" then
      (List.range (rs.length + 1)).any (fun k => globMatch ps (rs.drop k))
    else if p = "*" then
      match rs with
      | [] => false
      | r :: rs' => !(decide (r = "")) && globMatch ps rs'
    else
      match rs with
      | [] => false
      | r :: rs' => decide (r = p) && globMatch ps rs'

/-- Путь под матчем: «!» перед шаблоном — дополнение (deny «всё,
кроме»); dot-гвард на ресурсе выполняется раньше отрицания
(resourceMatches). -/
def matchesPathC (patternPath resourcePath : List Char) : Bool :=
  let negated := match patternPath with
    | '!' :: _ => true
    | _ => false
  let p := match patternPath with
    | '!' :: rest => rest
    | _ => patternPath
  let matched := globMatch (segmentsOf p) (segmentsOf resourcePath)
  if negated then !matched else matched

/-- Дословная модель resource_matches из core-rs/src/admit.rs: схемы
не смешиваются, dot-ресурс отказывает до матчера. -/
def resourceMatches (pattern resource : String) : Bool :=
  let (ps, ppath) := splitSchemeC pattern.toList
  let (rs, rpath) := splitSchemeC resource.toList
  ps == rs && !(hasDotSegments (splitSegments rpath)) && matchesPathC ppath rpath

/-! ## Перенос Policy на шаблоны -/

/-- Правило совпадает с запросом под матчером (точное совпадение
Policy.ruleMatches — частный случай). -/
def ruleMatchesG (rule : Policy.Rule) (tool action resource : String) : Bool :=
  rule.tool == tool && rule.action == action && resourceMatches rule.resource resource

/-- Подходит ли под запрос хоть одно allow-правило под матчером. -/
def hasAllowG (p : List Policy.Rule) (tool action resource : String) : Bool :=
  p.any (fun r => ruleMatchesG r tool action resource && r.effect == Policy.Effect.allow)

/-- Подходит ли под запрос хоть одно deny-правило под матчером. -/
def hasDenyG (p : List Policy.Rule) (tool action resource : String) : Bool :=
  p.any (fun r => ruleMatchesG r tool action resource && r.effect == Policy.Effect.deny)

/-- Дословная модель policy_allows из core-rs/src/admit.rs: разрешено
тогда и только тогда, когда есть allow и нет deny — под матчером. -/
def policyAllowsG (p : List Policy.Rule) (tool action resource : String) : Bool :=
  hasAllowG p tool action resource && !hasDenyG p tool action resource

/-! ## MT1. Точное совпадение — частный случай матчера -/

/-- Для всех списков сегментов globMatch ps ps = true: точное
совпадение (литеральная политика Policy.ruleMatches) остаётся частным
случаем матчера — refinement-связь, новая модель обобщает старую,
ничего не теряя. -/
theorem glob_match_refl (ps : List String) : globMatch ps ps = true := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    simp only [globMatch]
    by_cases hp : p = "**"
    · subst hp
      rw [if_pos rfl]
      have hlen : ("**" :: ps).length = ps.length + 1 := rfl
      have hr : 1 < ("**" :: ps).length + 1 := by omega
      have hmem : 1 ∈ List.range (("**" :: ps).length + 1) :=
        List.mem_range.mpr hr
      have hd : ("**" :: ps).drop 1 = ps := rfl
      have hany : ((List.range (("**" :: ps).length + 1)).any
          fun k => globMatch ps (("**" :: ps).drop k)) = true :=
        List.any_eq_true.mpr ⟨1, hmem, by rw [hd]; exact ih⟩
      rw [hany]
    · rw [if_neg hp]
      by_cases hst : p = "*"
      · subst hst
        rw [if_pos rfl]
        rw [ih]
        rfl
      · rw [if_neg hst]
        rw [ih]
        simp

/-! ## MT2. Запрет сильнее разрешения под матчером -/

/-- Если под матчер попадает deny-правило, посредник отказывает —
сколько бы allow-шаблонов ни совпало (перенос Policy.deny_beats_allow
на шаблоны). -/
theorem deny_beats_allow_glob (p : List Policy.Rule) (tool action resource : String)
    (h : hasDenyG p tool action resource = true) :
    policyAllowsG p tool action resource = false := by
  unfold policyAllowsG
  rw [h]
  simp

/-! ## MT3. Нет неявных разрешений под матчером -/

/-- Если ни одно allow-правило не совпало под матчером, посредник
отказывает (перенос Policy.no_allow_means_denied на шаблоны). -/
theorem no_allow_means_denied_glob (p : List Policy.Rule) (tool action resource : String)
    (h : hasAllowG p tool action resource = false) :
    policyAllowsG p tool action resource = false := by
  unfold policyAllowsG
  rw [h]
  simp

/-! ## MT4. Пустая политика отказывает -/

/-- Пустая политика не разрешает ничего и под матчером (перенос
Policy.empty_policy_denies на шаблоны). -/
theorem empty_policy_denies_glob (tool action resource : String) :
    policyAllowsG [] tool action resource = false := by
  apply no_allow_means_denied_glob
  rfl

/-! ## Примеры: матчер вычисляется ядром Lean на реальных шаблонах -/

/-- Шаблон ** матчит глубокий хвост. -/
example : resourceMatches "file:/mnt/**" "file:/mnt/x/y.md" = true := by decide

/-- ** матчит и сам каталог. -/
example : resourceMatches "file:/mnt/**" "file:/mnt" = true := by decide

/-- Точный литерал матчит сам себя (MT1 решается ядром). -/
example : resourceMatches "file:/mnt/a.md" "file:/mnt/a.md" = true := by decide

/-- Схемы не смешиваются: file: не матчит net:. -/
example : resourceMatches "file:/mnt/**" "net:10.0.2.2:8790" = false := by decide

/-- dot-ресурс — отказ до матчера, независимо от шаблона. -/
example : resourceMatches "file:/mnt/**" "file:/mnt/../a.md" = false := by decide

/-- dot-ресурс — отказ и под отрицанием: dot-гвард раньше. -/
example : resourceMatches "file:!/mnt/a.md" "file:./x" = false := by decide

/-- * — ровно один сегмент, глубже не матчит. -/
example : resourceMatches "file:/mnt/*" "file:/mnt/x/y.md" = false := by decide

/-- Отрицание: всё file:, кроме шаблона. -/
example : resourceMatches "file:!/mnt/a.md" "file:/mnt/b.md" = true := by decide

/-- Отрицание не пропускает сам шаблон. -/
example : resourceMatches "file:!/mnt/a.md" "file:/mnt/a.md" = false := by decide

/-- Литерал не матчит другой литерал. -/
example : resourceMatches "file:/mnt/a.md" "file:/mnt/b.md" = false := by decide

/-- Политика под матчером: allow-шаблон разрешает глубокий ресурс. -/
example : policyAllowsG
    [ ⟨"read", "read", "file:/mnt/**", Policy.Effect.allow⟩ ]
    "read" "read" "file:/mnt/x/y.md" = true := by decide

/-- deny-шаблон бьёт allow-шаблон на том же ресурсе (MT2 ядром). -/
example : policyAllowsG
    [ ⟨"read", "read", "file:/mnt/**", Policy.Effect.allow⟩,
      ⟨"read", "read", "file:/mnt/**", Policy.Effect.deny⟩ ]
    "read" "read" "file:/mnt/x/y.md" = false := by decide

/-- Пустая политика отказывает (MT4 решается ядром). -/
example : policyAllowsG [] "read" "read" "file:/mnt/a.md" = false := by decide

/-- Другой инструмент — отказ: правило не совпало. -/
example : policyAllowsG
    [ ⟨"read", "read", "file:/mnt/**", Policy.Effect.allow⟩ ]
    "write" "read" "file:/mnt/x/y.md" = false := by decide

end Match
