# T-312 — P0 Model Egress / Data Disclosure Policy (design/prereg only)

**Статус: DESIGN/PREREG ONLY — без реализации, без сети/ключей/LLM, без active/root/GUI.** T-312, D-118 (владелец, 17.12.2026 ~23:55); plan v2 §14.1.1. Задача: закрыть границу **project files/artifacts → model context → external LLM provider**: host bridge защищает provider key, но сейчас не решает, **что можно раскрывать** провайдеру. Никакой код/новый gateway/bridge/allowlist в T-312 не реализуется; никакие реальные ключи/провайдеры/сети не читались и не вызывались; никаких active root/GUI/history изменений.

**Owner boundary:** внешний провайдер — вне доверенного контура; ответ провайдера — untrusted data; owner-only authority/approval; секреты/ключи не покидают доверенную границу; deny-by-default; никакие утверждения о фактических retention/region/usage-условиях провайдера не принимаются без contract evidence. Т-302 — код-факты (не модель-egress аудит); текущая bridge-инспекция ниже помечена как read-only source check, требует отдельного code-audit до реализации.

## 1. Текущая граница (что есть; не переоценивать)

**Read-only source inspection (не T-302 audit, не проверялось live):**
- `bin/bridge.py` описывает путь: комната → `POST /v1/chat/completions` с локальным bearer → мост → HTTPS к фиксированному `--upstream` с настоящим provider key. `Bridge.forward()` (строки ~341–356) формирует upstream-запрос из **переданного body** и добавляет `Authorization: Bearer <provider_key>`, UA/session/content-type; код не разбирает сообщения/артефакты и не имеет policy-поля ModelRequest/классификации/approval. Документация моста говорит: тело/ответы/заголовки не логируются (кроме метаданных), upstream задан при запуске (не из запроса), loopback по умолчанию.
- `core-rs/src/model.rs` — ModelLink/HTTP-клиент комнаты; `MAX_REQUEST_BODY = 8 MiB` (~строка 31); формирует `/v1/chat/completions` запрос с телом к bridge. Это не доказывает, что модель не получает лишнего: **в контексте могут быть system prompt, история, tool outputs, read/list/search результаты, память, имена/пути, фрагменты кода**.
- **D-118 диагноз:** текущий host bridge защищает ключ провайдера, но не data disclosure; входящая сеть (NIG) разобрана, исходящая project→LLM-провайдер — нет. T-302 в этом отчёте не переоткрываем: это отдельная инспекция, и до реализации нужен отдельный code/security audit.
- T-306/T-309/T-310 относятся к inbound network/evidence/OrgKernel и **не закрывают** model-egress; S1 envelope/T-308 не является data-disclosure policy; rho/owner baseline не заменяют policy. Никаких новых прав/открытия `/v1/chat/completions` T-312 не даёт.

**Вывод:** egress-граница должна стать **отдельным обязательным admission** для каждого model call (будущий Model Egress Gateway), а не побочным эффектом chat-completions route. Т-312 только проектирует контракт/политику и criteria; implementation — отдельная owner-approved задача после review.

## 2. Data classes (deny-by-default)

Класс назначается **каждому сегменту контекста** до отправки; запрос получает максимальный класс; неизвестный/неразмеченный/смешанный без классификации — **DENY**. Класс не повышается моделью/агентом; только owner/approved classifier. Уровни:

| class | примеры | базовая политика egress |
|---|---|---|
| **public** | уже опубликованные материалы, не содержащие скрытых метаданных/секретов | разрешено только allowlisted provider/model с известными retention/region/usage; иначе deny |
| **project-internal** | внутренний код/README/планы/задачи/отчёты, не публичные | только provider/model, явно допущенный для project-internal, с owner-approved policy grant + contract по retention/region/usage; по умолчанию deny |
| **confidential** | приватные документы, договоры, персональные/клиентские данные, непубличные решения, коммерческая тайна | deny по умолчанию; допустимо только по **явному per-request owner approval** (или узкому owner-approved grant с expiry) + строгий provider contract (no training/zero-retention/region/access); без contract/approval — deny |
| **secret** | API keys, bearer tokens, пароли, private keys, seed/мнемоники, `.env`, credential stores, key material, секретные cookie/Login Data | **всегда deny во внешний provider**, независимо от приближения/власти; только local/in-boundary model если когда-либо будет отдельно одобрен; redaction не является лазейкой |

**Правила классов:** (1) unclassified/unknown provenance → **DENY**, не «project-internal by assumption»; (2) mixed request: effective class = max(class_i); secret anywhere → **DENY entire call** (не отправлять частично); (3) консервативный secret/private pre-scan: ключи/токены/пароли/private-key/credential patterns, PII/секретные файлы, `.env`, cookies; срабатывание/сомнение → secret/confidential + deny, никаких raw-секретов в логе; (4) redaction/truncation **не понижает** класс без owner approval; вырезание секрета не даёт автоматического разрешения; (5) назначение класса — metadata/owner/approved classifier, не сама модель; `data_classifications` обязателен для каждого сегмента; (6) class labels — policy input, не доверенное доказательство: classifier false-negative controls.

## 3. ModelRequest v1 — обязательные поля (design contract)

`schema: "herness.model-request.v1"`. Запрос не принимает URL/endpoint/ключа от агента; только `provider_id`/`model_id` из allowlist. Ни одно поле не является authority само по себе.

| поле | тип/содержание | правило |
|---|---|---|
| `request_id` | opaque ID `mreq_<uuid>` | immutable, уникальный; нужен для evidence/replay |
| `run_id` | `run_<uuid>` | обязателен; принадлежит Cell/Org в будущем R0 (не реализуемо сейчас); canonical Run ref |
| `provider_id` | allowlist ID (не URL) | обязателен; unknown/expired/not allowed → DENY |
| `model_id` | allowlist ID внутри provider | обязателен; unknown/model not allowed/region mismatch → DENY; fallback запрещён |
| `input_artifact_refs` | `[{artifact_id, digest, role}]` | каждый байт контекста — artifact/ref с digest; `role`: system/user/memory/tool_output/document/code/other; missing digest → DENY |
| `context_manifest` (доп. для inline) | `[{segment_id, kind, bytes?, digest, class, artifact_ref?}]` | закрывает system prompt/history/tool outputs; каждый сегмент имеет digest+class; untracked bytes → DENY |
| `data_classifications` | `[{ref, class, source:"metadata|owner|classifier", reason?}]` | каждый ref/segment; effective class = max; missing/unknown → DENY; `source` аудируется |
| `purpose` | code/string bounded | для чего раскрытие (например `read-only-baseline`, `coding-task`); отсутствие → DENY |
| `token_budget` | `{max_input_tokens:int, max_output_tokens:int, max_context_bytes:int, max_cost_units:int, currency?}` | required; считать до отправки; unknown/over → DENY/owner approval; провайдер не может увеличить бюджет; silent truncation запрещён |
| `retention_policy` | `{provider_retention:"zero|short|unknown", retention_days:int?, training_use:"no|allowed|unknown", region:"...", permitted_use:"...", human_access:"none|...", subprocessors_ref?, version}` | required; для project-internal/confidential — no-training + допустимый retention/region + contract-version; unknown/absent → DENY; provider terms только по contract evidence |
| `approval_ref` | `owner-approval-...` or `null` | нужен для confidential; для project-internal — policy grant; должен быть выдан owner, не агентом; проверить digest/expiry/scope; secret — always DENY (нельзя апрувом разрешить) |
| `policy_decision_ref` (выдаёт gateway) | ID решения/версии политики | не передаётся клиентом как доверенный; gateway вычисляет/записывает до forward |
| `context_digest` | `sha256` canonical manifest+context bytes | вычисляется gateway по точному отправляемому контексту; не совпадает с pre-call digest → stop |
| `allowlist_version` | строка/дата | зафиксирована в решении/квитанции; смена → re-evaluate |
| `created_at` | RFC3339 UTC | required; future-dated/expired request/approval → deny |

**ModelRequest не даёт network/key authority:** provider key остаётся только host bridge; gateway не принимает endpoint/URL/headers от guest; ключи/секреты не попадают в body/логи/ModelRequest; запрос не разрешает новые tools.

## 4. Allowlist провайдера/модели и контракт (owner-controlled)

`ProviderAllowlistEntry` (owner-controlled store; версия+digest, не в agent-writable месте):

| поле | смысл |
|---|---|
| `provider_id`, `legal_name`, `endpoint(s)` | фиксированный endpoint; никакой URL из запроса; только HTTPS; redirects запрещены/проверяются как отдельно |
| `allowed_models[]` | явный список; model string → model_id; неизвестная/новая модель → DENY; no automatic latest/fallback |
| `allowed_data_classes[]` | подмножество `public/project-internal/confidential` (для secret всегда пусто); provider не получает secret |
| `region`, `data_residency`, `subprocessors_ref`, `retention_contract`, `training_use`, `permitted_use`, `human_access` | декларация контракта; `unknown` блокирует project-internal/confidential; нужен contract_ref+digest и дата review |
| `max_context_tokens/cost`, `rate_limit`, `expires_at`, `approved_by`, `approved_at`, `status` | owner-only authority; expiry → re-approval; no self-service |
| `contract_version`, `evidence_ref` | terms/DPA/region evidence; отсутствие/устарело → DENY; T-312 не проверяет реальные terms |

**Правила:** allowlist только owner/approved admin; unknown provider/model → deny; никаких fallback на другой provider/model/region; change allowlist/terms → policy re-evaluate; local model (если/когда будет) — отдельный entry/зона с явными bounds; current host bridge upstream fixed — не считать это allowlist/data policy; `browser_search`/сеть/браузер не становятся model egress.

## 5. Retention / region / permitted use и approvals

- **Retention:** `retention_policy` запроса должен быть не шире allowlist contract; для project-internal/confidential recommended: no training, zero/short retention, explicit region, no human review without approval, subprocessor list. `unknown` или отсутствие — DENY (не «риск принят» молча). Провайдерские обещания — claims; нужен contract_ref/digest; T-312 не проверяет их реальность и не подписывает контракты.
- **Region:** запрос не может выбрать регион вне allowlist; если провайдер не гарантирует region — DENY для project-internal/confidential; public — только если allowlist явно разрешает; трансграничная передача/субпроцессоры — owner decision/legal review (не выполнялась).
- **Permitted use:** только declared purpose; no reuse/training/ads/secondary use без owner approval; provider must be allowlisted for purpose. Ответ/логи провайдера не должны использоваться как доказательство без evidence.
- **Approval:** `approval_ref` запись owner: `{approval_id, approver:"owner", issued_at, expires_at, run_id, request_digest/context_digest, provider_id, model_id, classes, purpose, token_budget, one_shot?, policy_version}`. Для confidential — per-request/узкий grant с expiry; для project-internal — owner-approved policy grant + provider contract; public — allowlist policy (запись решения); **secret — никогда external**. Approval нельзя переиспользовать для другого digest/provider/model/purpose/run; истёкший/несовпадающий → DENY; owner не подменяется агентом/LLM; никакие ключи/подписи/HSM в T-312 не создаются и не читаются. Будущая криптоподпись/хранение — T-309/T-314/owner.
- **Default:** нет поля/классификации/allowlist/contract/approval → DENY; ошибка/недоступность провайдера → typed refusal, no fallback, not PASS; N/A ≠ PASS.

## 6. Trust-boundary graph (потоки и полномочия, не «две мембраны»)

```
 Owner (human authority, approvals, contracts, key custody policy)
   │ authority/config/approval   │ owner-only policy/allowlist          │ owner may inspect host artifacts?
   ▼                             ▼                                        ▼
 Host control plane ── policy/admission/evidence ── Model Egress Gateway (future) ── host provider-key store
   │ host FS / artifact store (documents, code, reports, evidence)           │ only host sees key
   │                                                                          │ HTTPS, fixed allowlisted endpoint
   │ QEMU hypervisor boundary                                                  ▼
   ▼                                                                  External LLM provider API
 Guest room / ephemeral Run                                              │
   │ model context (system/user/memory/tool outputs/read/list/search)       │ provider retention / subprocessors / region?
   └──────────── ModelRequest (classes, refs, budget, approval) ───────────►│
                                                                             ▼
 CI / GitHub / remote artifact ── separate route: repo/evidence/logs    Provider storage / subprocessors / network
   (NOT model egress; must not contain secret/confidential)             (outside trusted boundary; unknown/claims)
```

**Узлы/границы (для threat model):**
- **Owner**: authority, approvals, allowlist/contract; доверенный орган, но человек может ошибиться/одобрить лишнее; owner approval имеет scope/expiry; owner не автоматический «источник истины» о provider terms.
- **Host control plane/bridge**: видит plaintext context и provider key в памяти; хранит allowlist/policy; доверенный TCB для egress; compromise = утечка/ключ; логи не должны содержать body/секреты; host ACL; key only host, не guest. Host/QEMU/hypervisor/disk/swap/backups входят в TCB ledger.
- **QEMU/hypervisor**: изоляция guest; host может инспектировать memory/систему; guest не доверенный; отсутствие netstack в guest не означает, что model context не утекает через блок (модель вне guest).
- **Guest room / Run**: создаёт model context из разрешённых read/list/search результатов, памяти, system prompt; не имеет прямого network/provider key; может непреднамеренно включить secret/prompt injection; считается untrusted producer, подлежит classification/policy; не может утверждать approval.
- **Model Egress Gateway (future, host)**: единственный путь к provider; проверяет allowlist/классы/бюджет/retention/approval, классифицирует/сканирует, блокирует secret, вычисляет digest/evidence; не является просто прокси; текущий `/v1/chat/completions` — **не** gateway; future route must be mandatory, no bypass.
- **Provider API**: внешний получатель полного контекста; вне trusted boundary; cannot enforce host policy; terms/retention/region — contractual claims; ответ untrusted data, не инструкция и не authority.
- **Provider storage/subprocessors/internet**: вторичные копии/логи/обучение/передача; должны быть в allowlist contract; unknown → deny; internet не доверенная среда.
- **Artifact store/host FS**: артефакты/отчёты/логи/бэкапы могут содержать классы; read/list/search доступ к ним — authority по картам/policy; не все artifact автоматически public; хранение/retention/удаление sensitive по policy; host backup/CI — отдельные копии.
- **CI/GitHub/remote**: отдельный канал утечки (логи/коммиты/артефакты/PR), **не** model egress и не покрывается allowlist; запрет secret/confidential без owner решения; T-312 не настраивает CI/GitHub и не делает network/GitHub write.
- **Local/in-boundary model (optional)**: только отдельная будущая зона с явными границами; не считать локальным всё, что не external; T-312 не вводит local model.

**No two-membrane simplification:** две мембраны D-112 не заменяют граф; egress policy — отдельный обязательный admission; network inbound, model egress, CI export, host logs и artifact store — разные каналы и разные authority.

## 7. Algorithm / policy decision (design; no implementation)

1. Build `ModelRequest`; freeze manifest of **all** context bytes (artifact refs + inline segments), per-segment class; unknown/missing → DENY.
2. Validate `run_id`/Caller scope, provider/model/endpoint against owner allowlist + allowlist version/digest; expiry/region → DENY.
3. Evaluate effective class = max; run conservative secret/private scan; secret → DENY; uncertain → deny/needs owner; classifier never downgrades silently.
4. For class: public → allowlist only; project-internal → allowlist entry permits class + policy grant + contract retention/region/usage; confidential → explicit per-request/узкий owner approval + contract; secret → deny external.
5. Check token/context/cost budget **before** provider call; estimate input; output cap; unknown cost → owner-approved budget else DENY; over → refuse/no silent truncation.
6. Check `approval_ref` binds run/context digest/provider/model/classes/purpose/budget/expiry; missing/mismatch/replay/expired → DENY.
7. Gateway computes policy_decision ID + exact `context_digest`; if any guard fails, do not open provider connection; record refusal (typed, no raw secret).
8. Send only allowed manifest/content; host adds provider key only at bridge; no URL override/fallback/other provider; TLS/allowlisted endpoint; no redirects.
9. Capture evidence receipt: request/provider/model/allowlist version/policy decision/approval ref/context digest/body digest; actual provider/model/response digest/usage tokens/cost/finish reason/refusal/error/latency/region/retention metadata; no raw body/secret logs. Actual != allowed → fail/alert, no silent fallback.
10. Response returned to Run as untrusted provider data; no automatic authority; store as artifact only per classification/retention; owner reviews; audit before activation.

**Closed decisions:** `ALLOW`, `DENY`, `NEEDS_OWNER_APPROVAL`, `INVALID_REQUEST` (or typed refusal code); no implicit allows; N/A/empty/missing class not PASS.

## 8. Evidence/digest и что НЕ доказывается

**Pre-call:** `request_digest = sha256(canonical ModelRequest+manifest)`; `context_digest = sha256(exact context bytes exchanged)`; `policy_decision_ref`, `allowlist_version`, `approval_ref`, provider/model, budget estimate, class map, timestamp; **no raw secret/body in logs**.
**Post-call receipt (future; not implemented):** `{egress_receipt_id, request_digest, context_digest, response_digest, run_id, provider_id/model_id_requested/actual, policy_decision_ref, approval_ref, allowlist_version, classes, token_usage, cost, finish_reason, http_status, provider_request_id, latency_ms, region/retention_used, timestamp, result:"allowed_completed|denied|failed", error_code?}`; store only metadata/digests; raw response is untrusted artifact with class/retention.
**Не доказывается:** digest/allowlist/approval не доказывают, что провайдер не сохранил/не использовал данные; не заменяют contract/legal review/independent audit; не являются host anchor/HSJ4/action-cert (T-309/T-314 separate); не дают security/independence/safety claim; no actual provider retention/region verification in T-312. No raw keys/cookies/secret scan output stored.

## 9. Threat/controls register (design)

| ID | threat | control (design) |
|---|---|---|
| T312-01 | agent accidentally sends secret/key/.env/cookie | conservative pre-scan + secret class always deny external; no redaction bypass |
| T312-02 | project-internal sent to unapproved provider/model | allowlist+class-specific entry+contract; default deny; no fallback/URL override |
| T312-03 | confidential without owner approval / approval reused | per-request/узкий owner approval bound to digest/provider/model/purpose/expiry/run; mismatch deny |
| T312-04 | provider retention/training/region unknown or changed | contract+version/digest, explicit region/no-training; unknown deny; re-evaluate on change; owner/legal review required |
| T312-05 | prompt injection in read/list/search context asks to exfiltrate | external content untrusted; context still classified/scanned; no instruction can change policy/approval; secret deny |
| T312-06 | mixed-class request/unknown unclassified segment | max class + complete manifest+digest; unknown/missing deny; no partial send if secret |
| T312-07 | classifier misses secret/private | conservative deny-on-uncertain; planted key/PII controls; classifier recall measured before use; no claim complete |
| T312-08 | provider key leaks via guest/log/body | key only host store; no guest access; no body/headers logs; ACL; no secrets in ModelRequest |
| T312-09 | direct `/v1/chat/completions` bypass / unapproved route | future gateway mandatory; close bypass; no upstream from request; redirects/fallback forbidden; current bridge not considered gateway |
| T312-10 | over token/context/cost budget; runaway model use | preflight budget/estimate + output cap; deny/typed refusal; no silent truncation; actual usage receipt |
| T312-11 | host compromise/QEMU escape/host memory/disk/backup | TCB ledger; host trusted for policy/key; isolation; backup/disk retention; no false independence claim |
| T312-12 | CI/GitHub/logs/remote artifact leak (not model egress) | separate channel; no secrets/confidential in repo/CI logs; owner policy; T-312 no network writes |
| T312-13 | provider returns malicious/untrusted instructions or model mismatch | response untrusted; actual provider/model receipt mismatch → fail/alert; no auto authority; report to run evidence |
| T312-14 | unknown/expired allowlist/approval/provider status | default deny, no fallback; re-approval owner; no stale policy acceptance |
| T312-15 | false claim of retention/region/independence | T-312 design only; terms are claims; external contract/legal/independent verification separate |

## 10. Negative controls / validation (future implementation only; not run T-312)

- NC-E01 secret/key/token in context → deny **before any provider connection**; no raw secret in logs; fire.
- NC-E02 unknown/unclassified segment or missing digest → deny; no implicit project-internal/public.
- NC-E03 confidential without approval → NEEDS_OWNER_APPROVAL/DENY; approval for different digest/provider/model/purpose/run/expired → deny.
- NC-E04 project-internal to provider without class permission/retention/region contract → deny; public to allowlisted provider → allow (control positive).
- NC-E05 mixed manifest with secret/confidential → whole request deny; no partial send; no redaction downgrade.
- NC-E06 provider/model not on allowlist, URL override, fallback, region mismatch, expired allowlist → deny/no connection.
- NC-E07 token/context/cost over budget, unknown cost → DENY/NEEDS_APPROVAL before call; no silent truncation; actual usage reconciled.
- NC-E08 `/v1/chat/completions` direct/unapproved route or redirect → no provider call; the future gateway is sole path; T-312 does not change current bridge.
- NC-E09 classifier planted key/credential/PII cases → deny; false-negative/silent count recorded; uncertain → deny.
- NC-E10 provider returns model/provider mismatch/error/refusal/timeout → typed failure, no fallback, no PASS; receipt recorded.
- NC-E11 logs/receipts contain raw body/secret → gate red; only digests/metadata/classes; no raw content logs.
- NC-E12 CI/host artifact/GitHub/log/backup path contains secret/confidential → separate-channel check; no claim model policy covers it.
- NC-E13 missing approval mechanics/key/custody (owner decision) / no host anchor → implementation blocked; not claimed independence/host anchor.
- NC-E14 owner approval replay across requests; approval lacks expiry/scope → deny; no self-approval.

## 11. Implementation boundary and staged plan (no code now)

- **T-312 is design/prereg only.** No code, no gateway/bridge change, no allowlist file creation, no provider contract/keys, no network/browser, no LLM call, no active/GUI/history change.
- Future staged (owner-approved, separate tasks):
  - **D1 policy/allowlist schema owner review**: this document + JSON; owner decides class/allowlist/retention/approval rules; no code.
  - **D2 code audit**: independent read-only audit of current bridge/model path and future gateway boundary (T-302 did not audit model egress); no secrets/network.
  - **D3 implementation prereg + limited local tests**: no network; fake provider, policy unit/negative controls; owner-approved; no keys.
  - **D4 dry-run local fake gateway**: allow/deny/evidence tests; no real provider; no active root.
  - **D5 owner-approved real-provider policy pilot** (if ever): only after contracts/allowlist/approval/evidence; explicit separate owner decision; not authorized by T-312. S1/T-308, T-311, T-313..T-316 do not authorize model egress change.
- Existing `/v1/chat/completions` remains unchanged and **is not claimed compliant** until future implementation; no automatic blocking/monitoring in T-312; do not create new false security claim. T-312 only defines required boundary and gap.
- If implementation requires new keys/signature/owner anchor/pre-post schema/host changes, separate owner approval/T-309/T-314; no sneaking into T-312.

## 12. Owner decisions / open items (no agent self-approval)

| ID | decision | options / recommended draft |
|---|---|---|
| M-OD-1 | default class policy | public allowlist only; project-internal with policy grant+contract; confidential per-request/узкий owner approval; secret always deny external (recommended; owner confirm) |
| M-OD-2 | owner provider/model allowlist | owner names providers/models/endpoints/regions; no external terms assumed; no live calls now |
| M-OD-3 | retention/training/region/permitted use | require explicit contract evidence; zero/short retention + no training for project-internal/confidential; unknown deny; owner/legal verify |
| M-OD-4 | approval model | owner-only approval records; per-request/expiry for confidential; policy grant for project-internal; one-shot optional; no keys/signatures now |
| M-OD-5 | secret/private detection | conservative deny on uncertainty; planted controls; no raw secrets in logs; owner sets scan scope; no claim recall |
| M-OD-6 | budgets/cost | owner sets max input/output tokens/context bytes/cost; preflight + actual usage receipt; no silent overrun |
| M-OD-7 | evidence retention/where | host-controlled receipts only metadata/digests; raw response as untrusted classified artifact; retention/cleanup owner decision; no host anchor claim |
| M-OD-8 | local/in-boundary model option | not current; separate future decision; no local model declared trusted now |
| M-OD-9 | block current unregulated bridge? | T-312 does not change runtime; owner decides whether to suspend real model calls until gateway/implementation; no active change in T-312 |
| M-OD-10 | implementation task | separate owner-approved task after design review + code audit; no code/network/keys from T-312 |

**Open facts:** provider retention/region/usage contract terms are not verified; T-312 has no real provider calls/contracts. Current bridge already forwarding raw bodies is a **known gap**, not a compliance claim. C-118/D-118 owner plan v2 references; T-313/T-309/T-314/T-315/T-316 remain separate.

## 13. NOT-CLAIMED / limits

- No implementation/gateway/bridge change, no allowlist enforcement, no data-class classifier, no approval record system, no key handling, no network/provider calls, no retention/region verification, no security/independence/safety proof; no current bridge compliance; no claim host anchor/HSJ4/pre-post evidence; no rho/life/autonomy result.
- Policy text/field names are proposals for owner review; actual provider terms/contracts and legal/region constraints need owner/legal verification; no `secret` external path is authorized.
- T-312 does not reduce S1/S2/S4/T-313..T-316 or D-118 tasks; no new powers; no active root/GUI/history/keys/LLM/ask.
