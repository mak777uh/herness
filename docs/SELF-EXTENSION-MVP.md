# SELF-EXTENSION MVP — owner-gated self-extension (D-92/M31, T-240)

**Статус:** спецификация (design/spec only). **Код, UI, ядро и активный root не менялись;
deploy/rebuild не выполнялись.** Это не реализованная фича и не production/G1: ниже —
поток, границы, phase 1, acceptance/negative tests, rollback и owner decisions.

**Основание:** `T-240` (D-92/M31), `PLAN-ALIGNED.md` (сортировка 16.12), `T-137` /
[TECH-SELECTION.md](TECH-SELECTION.md) (ADR: Python host/UI; Rust — крипто/OS-sandbox;
Python audit-hook не граница безопасности; WASM/WASI не проверялся), `T-235` (recovery,
open), `T-226`/`T-227` (UI/cell forge, blocked), `T-241`/`T-242` (verified walls,
см. §6/§10), `T-109..116/127`, `T-124/126`, `T-130/133/134/135`.

---

## 1. Цель и не-цели

**Цель MVP:** дать главному агенту **запросить** безопасное расширение (extension layer)
через capability, получить **owner approval**, выполнить **safe transform** (детерминированная
проверка/канонизация/подготовка, без исполнения кода), **verify**, **атомарно применить** и
иметь **rollback/audit**. Агент не пишет state/GUI/ядро напрямую; owner-approval и
применение — отдельные owner-only шаги.

**Не-цели этого среза (T-240):** не писать код/CLI/тесты, не менять UI/ядро/root, не
включать WASM/произвольный код, не делать hot-swap, не создавать ячейки/агентов, не
трогать GAS/GUS/крипто-иерархию (T-138/T-139/T-140), не деплоить и не заявлять
production/«всё работает» без active/G1 и owner acceptance.

**Честная граница:** M31 — это **не** право агента менять защищённое ядро. MVP работает
только с **кастомизируемым extension layer** (декларативные UI-модули), а не с
launcher/rescue/owner-auth/LKG/root/UI-бинарником. Защищённое ядро меняется только
owner-signed/owner-approved обновлением поколения (ADR-0006/`RECOVERY.md`, T-235).

---

## 2. Что уже есть и чего нет

| слой | что уже есть (evidence) | чего нет / границы |
|---|---|---|
| **Декларативные UI-модули** | T-109..116/127: манифест `herness.ui-module.v1` (id/version/slot/title/description/permissions=`["declarative"]`/actions); панель «Модули», hot-reload из `data/ui-modules`; действия — только вставка prompt в композер (отправляет владелец); audit нажатий `ui-module-actions.jsonl` без prompt/секретов; enable/disable владельцем + `ui-modules-enabled.json` (T-111), LKG enabled (T-115), digest SHA-256 канонического манифеста (T-116), панель журнала (T-127). | Только декларативные prompt-кнопки; **нет WASM/кода/сетей/файлов/автоотправки**, нет слотов/WASM, нет `ui.edit`-гранта, нет подписи owner (digest — целостность, не подпись), owner-gate enable — нажатие в UI, не крипто-авторизация; модули — данные, доступные при доступе к `data`. |
| **Cell forge (read-only)** | T-124: `herness.cell-spec.v1`, только `read/list/search`, `write/shell/network=false`, budget 1..8; propose в pending, owner-auth approve/revoke, audit. T-126: запуск **approved** cell в temp-копии входа, воркер только read/list/search, timeout/max_calls, Python audit-hook guard, audit/очистка temp. | Нет builder-сборки, создания ячейки/агента, `cell.create`, произвольного кода/LLM-цикла/сети/записи, UI-интеграции, LKG/отката реестра; guard — Python-level, **не** seccomp/OS-граница (T-137). |
| **Self-spawn (owner-gated action)** | T-130: request → pending-очередь → owner CLI approve/deny → host-брокер создаёт subagent+сессию в state с LKG; T-133: host hook маркера `[[herness-spawn-subagent: name=...]]` из `run/end` → только pending (gated, в активном root выключен); T-134: UI read-only очередь заявок/reload; T-135: UI-полировка/архив проектов. | Это создание сабагента, **не** изменение extension layer; UI не одобряет; T-133 не подключён в активном root; T-130 пишет state только host-брокером; end-to-end в активном GUI не заявлен. |
| **Recovery** | T-105..108, 117..123: safe-mode, LKG, restore-image, disable-extension, owner-auth, часть rescue/UI; `RECOVERY.md` — инварианты/уровни. | **T-235 open (blocked)**: остаток recovery core — owner break-glass, watchdog, минимальный rescue-агент/CLI, R1–R10 E2E; **до** активации self-extension обязателен. |
| **Verification walls** | T-137 (ADR proposed); существующие gates/claims/Lean/Rust/negatives. | T-241/T-242 в текущем board — legacy blocked (T-241 — части/DESIGN-0002; T-242 — верификация стен V2); их критерий/владелец должны быть подтверждены и не считаться готовыми verified walls без evidence (см. §6). |

**Вывод:** есть строительные блоки (декларативные модули, digest/LKG enabled, read-only
cell registry, self-spawn owner-queue, recovery-инварианты), но **нет** единого owner-gated
self-extension потока «запрос → capability → approval → transform → verify → rollback/audit»
и нет WASM/UI-слотов/cell builder (T-226/T-227).

---

## 3. Границы зрелости: read-only → sandboxed patch → UI-модули/WASM-слоты → cell forge

| уровень | что разрешено | что запрещено / gate | статус |
|---|---|---|---|
| **R0. Read-only** | агент читает/видит; UI-модули декларативны (T-109..116/127); cell — только manifest + read-only sandbox (T-124/126); self-spawn — только pending-заявка (T-130/133/134) | писать extension layer/state/ядро; исполнять произвольный код; WASM/сеть/shell; auto-approve | есть (с границами) |
| **R1. Sandboxed patch (MVP phase 1)** | агент **предлагает** кандидат декларативного UI-модуля; host делает staging, canonical/digest, diff; owner-auth approval; verify; атомарное применение **только extension layer**; LKG/rollback; audit | код/WASM, любые файлы вне allowlist, state/UI-бинарник/ядро/ключи/история; auto-enable; активный UI-home в phase 1 | **эта спецификация; не реализовано** |
| **R2. UI-модули/WASM-слоты** | T-226: слоты/манифесты/digest, hot-swap <100ms, `ui.edit`-грант, rollback; WASM-рантайм/рантайм-код только после T-137 follow-up/WASM PoC | произвольный нативный код, сеть/файлы без capability; unrestricted `ui.edit`; до T-235/T-241/242 | blocked (T-226) |
| **R3. Cell forge** | T-227: builder-сборка, создание ячейки, capability, acceptance/verify, каталог/карта, quarantine; OS-уровень sandbox (seccomp/Landlock/namespaces/WASM/WASI по T-137) | произвольный код/LLM-цикл/сеть/запись без отдельного гранта; обход owner approval; до T-235/T-241/242 | blocked (T-227) |

**Safe transform** в R1 — это **не** исполнение кода агента. Это детерминированная
проверка/нормализация/канонизация **данных** (JSON манифеста), построение diff, проверка
schema/permissions/digest/путей/размеров и staged-копии. Агент не получает shell/write;
host не запускает код из кандидата; WASM/нативный код в R1 отсутствует.

---

## 4. Поток MVP (R1): запрос → capability → owner approval → safe transform → verify → apply/rollback/audit

```
главный агент (или host/CLI от его имени)
  │  1. request (НЕ пишет state/extension layer)
  │     request.json: extension kind=ui-module, target id, base version/digest,
  │     candidate manifest, reason, запрашиваемая capability; без секретов
  ▼
host: capability check + staging request (pending)
  │  2. capability: ui-module.propose для конкретного target; default deny;
  │     лимиты; id/version; path allowlist; unknown fields reject
  ▼
owner: approval (owner-auth, отдельно; агент не может)
  │  3. owner видит diff/digest/capability/риски; approve|deny; one-shot/expiry
  │     отказ/неверный auth/просрочка → no staging/no apply; audit
  ▼
host: safe transform (staging, temp)
  │  4. canonical JSON (T-116), digest; diff; schema/permissions; размер;
  │     запрет путей/симлинков/кода; копия текущего + LKG
  ▼
verify (без активного GUI/root)
  │  5. manifest schema; permissions=declarative; actions только prompt;
  │     digest совпадает; negative tests; T-116-helper/Rust-parser parity;
  │     (когда есть) T-241/T-242 gates; при провале — quarantine/no apply
  ▼
apply (extension layer only) → LKG → audit → rollback
  │  6. атомарная замена/module file; enabled-файл НЕ меняется (T-111);
  │     owner решает включать модуль в UI; при ошибке — restore LKG;
  │     7. rollback одной командой/через T-235 break-glass; audit
```

**Ключевые инварианты:**
1. Агент не может approve/apply/rollback; owner-auth обязателен на approve/apply
   (apply может быть следствием approve, но отдельный вызов с owner-auth проще
   аудировать; см. owner decision Q2).
2. Никакого прямого write в `state.json`, `intake/history.jsonl`, UI-бинарник, root,
   ключи, rescue/launcher/owner-auth, `ui-modules-enabled.json` (последний — T-111,
   только владелец в UI) — ни на одном шаге.
3. Целевой путь — только `data/ui-modules/<id>.json` (allowlist), ничего вне
   extension layer; path traversal/симлинки/абсолютные пути отвергаются.
4. **Никакого auto-enable**: новый модуль остаётся выключенным до явного действия
   владельца в UI (T-111); self-extension не обходит owner-gate UI-модулей.
5. Ошибка/отказ/таймаут/повтор/подмена → нет активации; state/extension layer не
   меняются (или восстанавливаются из LKG); запись в audit с причиной.
6. Один писатель/lease на target/transaction; staging-путь уникален; атомарная
   замена tmp+rename; LKG до замены; аудит не удаляется.
7. Секреты/ключи/промпты/сырой ответ агента не пишутся в audit; candidate проходит
   secret-scan/запрет неизвестных полей; логи — только метаданные/хвосты.

### 4.1 Предлагаемые артефакты/схемы (data-only; не реализованы)

- `herness.extension-request.v1` (request): `schema`, `request_id`, `parent_id` (main),
  `kind` (`ui-module`), `target` `{id, action: "create"|"update", base_version?,
  base_digest?}`, `candidate` (JSON-манифест), `capability_requested`
  (`ui-module.propose`), `reason` (короткая строка), `requested_by`, `created_at`.
  Запрещены неизвестные поля/ключи/секреты; `prompt` ≤ 4000 (T-109), `actions` —
  только declarative prompt; `id`/`version` по правилам UI-модуля.
- `herness.extension-capability.v1`: `request_id`, `principal` (main-agent/cell),
  `action` (`ui-module.propose`), `target`, `constraints` `{code:false, wasm:false,
  write:false, shell:false, network:false, auto_enable:false, allow_paths:
  ["data/ui-modules/<id>.json"], max_bytes: 32768, single_use:true, expires_at}`,
  `candidate_digest`. Capability — **не** постоянный грант; на R1 — одна заявка.
- `audit.jsonl`: `at`, `action` (`request|capability|approve|deny|stage|verify|
  apply|rollback|quarantine`), `request_id`, `target`, `digest`, `result`
  (`ok|refused|error`), `reason`, `created_version`; **без prompt/секретов/сырого
  candidate/пароля**. Append-only; отдельный файл self-extension.
- LKG/transaction: `data/self-extension/lkg/<target>/<digest>.json` (предыдущий/новый
  manifest), `transactions/<request_id>.json` (что/куда/owner/results), staging в
  temp; после apply — указатель/LKG; rollback восстанавливает manifest.

Это проектные имена; реализация phase 1 может уточнить их, но не ослаблять инварианты.
Capability/schema нельзя расширять на код/WASM/сеть/файлы/state в phase 1.

---

## 5. Capability, owner approval, audit, rollback (детали)

### 5.1 Capability
- **Default deny.** Агент запрашивает только `ui-module.propose` для конкретного target;
  это право **предложить**, не применить/одобрить/включить.
- Capability привязана к `request_id` + target + candidate digest; single-use и срок
  (owner decision Q7; рекомендуем 24 ч / one-shot). Повторное использование/подмена
  digest → отказ.
- Нет `ui.edit`-гранта в phase 1; `ui.edit` относится к T-226 (WASM/слоты/hot-swap) и
  потребует отдельной модели угроз. Нет `cell.create`/`shell`/`write`/`net`.
- Права агента/ячейки не расширяются; capability не даёт доступа к owner-auth,
  rescue/launcher, root, state, истории, ключам.
- Роль/лейн: запрос может инициировать главный агент/main cell; сабагент — только через
  своего main/parent (T-128/T-130); capability не обходит project scoping.

### 5.2 Owner approval
- Owner-auth — существующий локальный механизм (`owner_auth`/S13; env/getpass, не
  аргумент командной строки); пароль/секрет не пишется в prompt/audit/логи.
- Владелец видит: target id/version, base digest, candidate digest, diff, capabilities,
  что **не** меняется (state/root/UI binary/enabled), риски/лимиты.
- `approve`/`deny` — owner-only; отказ/неверный auth/истёкший срок/повтор не создают
  staging/apply. Маркер агента (`T-133`-подобный) может создать только request, не
  approval; в phase 1 — CLI/host request, не активный агент-end-to-end.
- Будущая крипто-подпись owner-решения (S13/T-138) — отдельный срез; digest T-116 —
  целостность, не подпись; local owner-auth — не HSM/неproduction-церемония.

### 5.3 Audit
- Append-only JSONL; каждое действие/отказ с request_id/target/digest/reason; audit
  не блокирует UI-вставку (T-110-style: ошибка записи не ломает apply, но показывается
  и не маскируется; для apply ошибка audit — ошибка транзакции/откат по решению Q;
  рекомендуем: не активировать без успешной записи audit).
- Audit не является HSJ-подписью/неизменяемым журналом в phase 1; tamper-evident —
  будущее (T-235/HSJ/подпись). Не заявлять защиту от root-владельца.
- Секреты/ключи/промпты не пишутся; только метаданные/digest/короткий reason.

### 5.4 Rollback
- До apply: staging/LKG созданы, текущий manifest скопирован; verify fail → удалить
  staging, state/extension layer не трогать.
- Apply fail/health fail/owner rollback: восстановить LKG manifest атомарно; enabled-файл
  не менять; audit `rollback`; при неудаче rollback → quarantine + safe mode/T-235
  break-glass (не продолжать цикл).
- Rollback new module: удалить установленный candidate (если он был создан), сохранить
  audit/transaction/LKG; rollback update: вернуть предыдущий manifest.
- Rollback — одна owner-команда (и break-glass T-235); не требует участия агента/LLM;
  history/intake не удаляются.

---

## 6. Prerequisites и порядок

| prerequisite | статус сейчас | требование к self-extension MVP |
|---|---|---|
| **T-137 tech selection** | done PASS (`docs/TECH-SELECTION.md`); ADR proposed | считать ADR: Python host/UI; Python audit-hook не граница безопасности; Rust/OS-sandbox для будущего кода/WASM; не тащить low-level в R1 без нужды; WASM — после PoC/рантайма. |
| **T-235 recovery core** | **open**, blocked; `RECOVERY.md` — инварианты, safe-mode/LKG/disable-extension/часть rescue уже есть; owner break-glass/watchdog/rescue-agent/R1–R10 — остаток | **До активации/apply** (не только «до спеки»): защищённое ядро, LKG, owner break-glass, отключение extension без внешнего DSH, проверка R1–R10. Пока T-235 не закрыт — R1 допускается только как temp-стенд, без apply в активный UI/root. |
| **T-241/T-242 verified walls** | в текущем board — legacy blocked: T-241 «части/DESIGN-0002», T-242 «верификация стен/мостов V2/L4»; **критерий/владелец не формализованы** (PLAN-ALIGNED требует подтверждения) | Нужны как **verified walls** до агрессивной самодификации/доверия к safe-transform; для R1 phase 1 — минимум schema/digest/negative tests + owner-acceptance; если T-241/T-242 не готовы, не заявлять «верифицировано» и не применять в активный root. **Owner decision Q4: подтвердить формулировку/владельца и gate.** |
| **T-226 UI extension** | blocked; остаток: WASM/слоты/манифесты/digest, hot-swap <100ms, `ui.edit`-грант, rollback | Не входит в R1; R2 после T-240/T-235 и T-137 follow-up (WASM PoC/рантайм); T-226 не блокирует R1-декларативный модуль, но R1 не должна подменять T-226. |
| **T-227 cell forge** | blocked; остаток: builder, создание ячейки, `cell.create`, verify→каталог/карта, quarantine | Не входит в R1; R3 после T-240/T-235/T-241/T-242 и OS/WASM-sandbox; R1 не создаёт агентов/ячеек. |
| **T-130/T-133/134/135 self-spawn** | done; T-133 gated host hook, T-134 UI read-only queue, T-130 host state broker; end-to-end active не заявлен | Использовать как **precedent** owner-queue/capability/audit/UI, но не как approval для extension; self-spawn пишет state host-брокером, а R1 пишет только extension layer; не смешивать. |
| **GAS/GUS** | вне scope (T-140/T-139; R&D) | R1 не использует GAS/GUS/llm.asm; не обещать их интеграцию/trust. |

**Gate-порядок:** T-240 spec (этот документ) → T-235 recovery remainder → подтверждение
T-241/T-242 walls → R1 (temp-стенд, phase 1) → owner acceptance → только потом
обсуждение активного применения/деплоя (owner decision, G1). T-226/T-227 — после
T-235/T-241/T-242, не раньше.

---

## 7. Минимальный phase 1 (R1) — declarative UI-module safe transform

**Почему это минимально:** использует уже существующие T-109..116/127 (манифест,
панель, digest, owner enable, audit), не требует WASM/UI-кода/ядра/root/state и
не создаёт ячеек. Агент/CLI предлагает только **декларативный prompt-модуль**; host
проверяет/стадирует; владелец одобряет; модуль появляется в `data/ui-modules`, но
**остаётся выключенным** до T-111 действия владельца.

### 7.1 Что можно менять (future implementation; сейчас не создаётся)
- **Новые файлы (future):** `bin/self_extension.py` (request/inspect/approve/deny/
  stage/verify/apply/rollback/status), `core/self_extension.py`, `tests/self_extension_cases.py`
  (+ test_contracts case), `docs/SELF-EXTENSION-MVP.md` (этот документ).
- **Extension layer:** `data/ui-modules/<id>.json` (target, allowlist) в **temp UI home**;
  `data/self-extension/{requests,staging,lkg,transactions,audit.jsonl}` в temp/owner home.
- **Переиспользовать:** `core/owner_auth` (owner-auth); T-116 canonical digest helper/
  спецификацию; T-109 manifest schema; T-111 `ui-modules-enabled.json` — **только
  читать**, не менять; T-110/T-127 audit-панель — только как существующий журнал.
- **Не менять:** `state.json`, `data/self-spawn/*`, `data/cell-forge/*`, `intake/*`,
  `research/*`, UI-бинарник/UI-исходники, `core-rs/*`, root/launcher/rescue/owner-auth/
  ключи, `ui-modules-enabled.json`, LKG защищённого ядра; не создавать агентов/ячеек.
- **UI:** phase 1 не требует изменений UI (панель T-109 уже читает `data/ui-modules`);
  активный GUI не перезапускается; UI-тесты — только temp-home/существующие тесты;
  `ui.edit`/WASM/слоты — T-226, не R1.

### 7.2 Модель транзакции
1. `request` — host/CLI (или будущий host-хук маркера) пишет pending-заявку; **state и
   extension layer не меняются**; проверяет лимиты/схему;
2. `approve` — owner-auth; owner видит diff/digest; one-shot; после approve кандидат
   попадает в staging (host safe transform), не в active data;
3. `verify` — canonical digest T-116, schema/T-109 permissions, actions только prompt,
   запрет fs/net/process/WASM/unknown, размер, путь; сравнение digest; negative tests;
   проверка что enabled-файл не меняется; evidence;
4. `apply` — только после verify и owner-auth (если принято отдельным шагом); атомарный
   tmp+rename; LKG старого manifest; audit; enabled не меняется;
5. `rollback` — owner-auth/owner-команда; LKG restore; audit; если применён новый
   модуль — удалить только установленный candidate; чужое/историю не трогать.
- **Атомарность:** staging в отдельном каталоге; prepare → verify → switch; нет
  «частично применённого» модуля; ошибка на любом шаге → исходный manifest/state целы.
- **Идемпотентность:** повторный запрос/approve/apply того же request_id не создаёт
  дубль; повторная доставка — no-op/refused с audit; один writer/lock.

### 7.3 Acceptance criteria phase 1 (future; проверяемо)
1. **Positive (temp):** request → pending, файлы/state не изменены; owner approve →
   staging/verify → apply создаёт/обновляет `ui-modules/<id>.json`; digest совпадает с
   T-116; Rust UI parser/T-109-тесты принимают модуль (temp/парсер-тест); LKG сохранён;
   audit содержит request/approve/verify/apply; rollback возвращает прежний manifest;
   enabled-файл байт-в-байт не изменён; `modules` не автоматически включён.
2. **Owner gate:** без owner-auth/неверный пароль/не настроен owner-auth → ни staging,
   ни apply; pending остаётся; audit `refused`; пароль нигде не сохранён.
3. **Agent boundary:** request/маркер не может approve/apply/rollback; прямой вызов
   owner-only операции агентом невозможен; capability только `ui-module.propose`;
   никаких `shell/write/net/cell.create/state` операций.
4. **Schema/безопасность:** unknown fields, `permissions` не `["declarative"]`,
   `fs/net/process`, WASM/код, недопустимый `actions`, невалидный id/version, `prompt`
   >4000, >max_bytes, path traversal (`../`, абсолютный путь), symlink, неверный
   digest/base digest, дубль id/version, candidate изменён после approve, повтор/истёкший
   срок — отказ, state/extension layer не меняются; negative tests записаны.
5. **Отказы/сбои:** verify fail → нет apply; apply fail → LKG restore/целостность;
   rollback fail → quarantine + safe-mode/T-235 break-glass (не цикл); audit ошибки не
   маскируются; повторный apply/rollback не ломает.
6. **Границы:** active root/GUI/state/история/ключи/`intake`/`research` не изменены;
   новых агентов/ячеек нет; никакого кода агента не исполняется; deploy/rebuild не
   выполнялись; evidence — temp-пути/хеши/аудит/тест-лог.
7. **Evidence:** `lab/tasks/T-xxx-result.json` (future) с командами/negative tests/
   audit/хешами/limitations; при отсутствии active/G1 — явно «phase 1 temp, не
   production».

### 7.4 Negative tests (минимальный набор phase 1)
- owner-auth: отсутствует/неверный/не настроен/неверный env; пароль в audit/выводе;
- approval: повтор, истёк, чужой request_id, approve от агента/маркера, approve без
  capability, подмена capability;
- capability: неизвестная/запрещённая (`ui.edit`, `write`, `shell`, `net`, `cell.create`,
  `state.write`), scope/путь вне allowlist, prompt/секрет в capability/audit;
- candidate: unknown fields, declarative-only нарушен, fs/net/process, WASM/код,
  auto-enable, неверный id/version, oversize, prompt>4000, action не prompt, symlink,
  path traversal, неверный digest T-116, base digest mismatch/TOCTOU, candidate changed
  after approve, дубль/гонка, staging tampered;
- transaction: apply fail (read-only/диск/гонка), rollback fail, audit fail, crash между
  prepare/switch, повтор apply/rollback, lock/lease;
- isolation: active home/state/history/keys untouched; никаких subprocess/socket/open
  write в кандидате; UI-парсер не принимает запрещённое; (future) T-241/T-242 gates;
  (future) seccomp/Landlock/WASM для R3 — отдельно.
- secret scan: случайные ключи/пароли в candidate/audit/логах не допускаются (T-116/
  allowlist/gates; audit без prompt/секретов).

---

## 8. Owner decisions (нужно решение; не блокирует спеку)

| # | вопрос | рекомендуемый default |
|---|---|---|
| Q1 | Phase 1 target — только **декларативный UI-модуль** (T-109) или ещё prompt/конфиг другого слоя? | только declarative UI-module; R2/R3 — после T-226/T-227 |
| Q2 | Нужен ли отдельный owner-auth на **apply**, или approve сразу разрешает apply? | **отдельный owner-auth на apply** (проще аудит/отзыв; или approve+apply одним owner-действием, но с явным подтверждением) |
| Q3 | Разрешать ли apply в **активный UI-home** после temp-тестов, или только temp до T-235/T-241/242? | только temp/staging до T-235 + owner acceptance; активный apply — отдельное решение и деплой |
| Q4 | T-241/T-242: подтвердить их формулировку/владельца как **verified walls**; текущий board — legacy blocked (parts/DESIGN-0002, walls V2). Нужны ли они до R1 или до агрессивной самодификации? | подтвердить/переформулировать; R1 не заявлять verified; walls — gate до активного/агрессивного self-mod |
| Q5 | T-226/T-227 не входят в phase 1; подтвердить, что R1 их не подменяет? | да; после T-235/T-241/T-242 |
| Q6 | Включать ли new module автоматически после apply? | **нет**; только T-111 owner enable в UI |
| Q7 | Capability lifetime: one-shot + 24 ч? | one-shot, срок 24 ч (или owner-set); без постоянного гранта |
| Q8 | Owner-auth: локальный PBKDF2 (как T-124/T-130) или ждать T-138/S13-подпись? | PBKDF2 локально в R1; подпись/HSM — T-138/отдельный срез; не заявлять signed |
| Q9 | Rollback/break-glass: кто владелец команды в R1 — T-235 rescue CLI или self-extension CLI? | self-extension rollback + T-235 break-glass/safe-mode; R1 не дублирует rescue |
| Q10 | Заявлять ли agent-end-to-end request через runtime-tool/маркер в phase 1? | нет: CLI/host request; marker/TS-133-хук — только pending-заявка, не approval; active end-to-end — после деплоя/G1 |
| Q11 | Аудит: отдельный `data/self-extension/audit.jsonl` или расширять T-110/T-127? | отдельный append-only + UI-панель позже; не смешивать с UI-action audit |

---

## 9. Риски и ограничения

- **Spec only:** кода/CLI/тестов phase 1 нет; acceptance выше — план будущей задачи, не
  текущее evidence. T-240 ничего не активирует.
- **T-235 открыт:** owner break-glass/watchdog/rescue-agent/R1–R10 не готовы; без них
  применение даже декларативного модуля в активном UI небезопасно (откат/восстановление
  не доказаны). R1 — temp/staging.
- **T-241/T-242 не подтверждены как verified walls** (в board — legacy blocked,
  критерий/владелец не формализованы). Не заменять их локальными тестами и не заявлять
  «верифицировано».
- **T-226/T-227 blocked:** WASM/слоты/hot-swap/`ui.edit`/cell builder/cell.create не
  входят; WASM/WASI не проверялся (T-137), рантайм не установлен. R2/R3 требуют
  отдельных PoC/стендов и OS-изоляции (Python audit-hook не граница).
- **Digest ≠ подпись:** T-116 SHA-256 не аутентифицирует владельца; owner-auth PBKDF2
  локальный; файлы `data` доступны при доступе к ФС; tamper-evident/HSJ/HSM — будущее.
- **Canonicalization drift:** Python host validator и Rust UI parser должны давать
  одинаковый канонический digest; нужен общий corpus/фикстуры (T-116 helper уже
  сверялся с Rust-фикстурой, но phase 1 обязан повторить parity-тест).
- **Races/TOCTOU:** один writer/lease, staging/атомарная замена, revalidate digest после
  approve; без этого — подмена между verify/apply; audit ошибка не маскируется.
- **Owner fatigue/approval:** слишком широкий capability/частые запросы → риск
  «нажал не глядя»; diff/digest/риски, лимиты, one-shot.
- **Секреты:** prompt/манифест может содержать чувствительные данные; secret-scan,
  audit без prompt/секретов, ключи не передаются; residual risk не исключён.
- **Active/G1:** active GUI/root/state не менялись; deploy/rebuild не выполнялись;
  G1/owner acceptance не пройдены. **Не production, не «всё работает»**; до active/G1
  любые заявления — только «spec/phase 1 temp evidence».
- **Смешение с self-spawn:** T-130/133/134/135 — owner-gated создание сабагента/очередь,
  не extension patch; не считать их approval/transform/rollback для self-extension.
- **GAS/GUS вне scope:** T-137 ADR — proposed; low-level/Rust/C/ASM/WASM — по
  отдельным задачам; GAS/GUS/llm.asm не входят и не обещаются.

---

## 10. Ссылки на задачи/документы

- T-235 — recovery core remainder (open, блокирует активацию/apply; `docs/RECOVERY.md`);
- T-226 — UI extension remainder: WASM/слоты/hot-swap/`ui.edit`/rollback (blocked);
- T-227 — cell forge remainder: builder/`cell.create`/verify→каталог/карантин
  (blocked);
- T-241/T-242 — verified walls / parts/verification (в board legacy blocked; требуется
  подтверждение критерия/владельца; см. Q4);
- T-137 — `docs/TECH-SELECTION.md` (ADR proposed; Python host/UI, Rust crypto hot path/
  OS-sandbox; Python audit-hook не граница; WASM не проверялся);
- T-109..116/127 — declarative UI modules, audit, owner enable, LKG, digest, journal;
  UI-док: `C:/111/herness-ui-rs/docs/UI-MODULES.md`;
- T-124/T-126 — cell forge manifest/owner registry + read-only sandbox;
  `docs/CELL-FORGE.md`;
- T-130/T-133/T-134/T-135 — owner-gated self-spawn queue/hook/UI/hot-swap/архив;
  `docs/SELF-SPAWN.md`;
- ADR-0006 — самоизменение только поколениями/откатом; ADR-0015 — recursive improvement;
- `PLAN-ALIGNED.md` — порядок T-240 → T-235 → T-226/T-227; T-226/T-227 нельзя открывать
  без role/lane (автодиспетчер role-blind).

**Итог:** MVP — это узкий owner-gated R1 для декларативного UI-модуля: запрос →
capability → owner approval → safe transform → verify → apply/rollback/audit. Он
**не** реализован, **не** активен и **не** production; prerequisite gates T-235 и
T-241/T-242 (после подтверждения) и owner decisions выше.
