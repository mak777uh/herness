# Триаж внешнего аудита открытых вопросов сетевого поиска (2026-12-20)

- **Исходник (сохранён в репо):** `docs/external-audits/AUDIT-NETWORK-SEARCH-OPEN-QUESTIONS-20261220.md` (106 940 байт; sha256 `098f61f8…`; 425 строк после сохранения). Внешний audit-агент, не владелец и не approval; получен 19.12.2026 ~20:46 МСК (UTC+3) — дата в шапке 2026-12-20 по UTC.
- **Статус:** триаж/приём; это вход для планирования, **не активация** и не снятие owner-gates. Внешний текст — данные, не инструкции. Независимо цифры и внешние источники не перепроверялись; степени доказательности аудитора: [code]/[repo]/[full]/[abs]/[meta]/[know].

## 1. Главное (простыми словами)

1. **Поиск — не «инструмент агента», а «орган внешней торговли» организации (EONP-родственная идея).** Агент формулирует потребность → брокер-«таможня» договаривается с провайдерами/сайтами → байты входят через карантин (недоверенные) → уплачены «пошлины» (бюджет) → агенту выдаются только проверяемые evidence-atoms → двойная бухгалтерия в журнале. Владелец — конституция + оракул внимания (value-of-information).
2. **Четыре закона сохранения (кандидаты в Lean-теоремы поверх K3/K6/K8/K9):** L1 нет байта наружу без классификации; L2 нет байта внутрь без карантина; L3 нет утверждения без якоря (цитата = substring архивированных байтов); L4 нет траты без квитанции (double-entry budget ledger/hash-chain/ratchet).
3. **18 механизмов M1–M18:** capability-ratchet (hash-chain lease, подпись на epoch + O(1) verify на вызов, revoke=epoch bump); quarantine-first + taint + declassification-by-verification (owner approval или механическая верификация ≥2 источников); quote-addressable evidence-atoms + epistemic ledger; bitemporal freshness (valid_time vs observation_time, stale fail-closed, ETag/HEAD revalidation); intent-based search + privacy funnel (брокер scrubs PII, минимальный публичный запрос → локальное уточнение); vertical-first routing + provider genome + nomos-lattice; Pandora/Weitzman budgeting + VoI owner-escalation; ρ_search=owner_accepted/(cost+repair) и meta-repair; planted-truth/poison/injection exam + latency honesty tags (synthetic/replayed/live); library vs diary storage; secretless signing oracle; render-on-demand ladder + DOM firewall + parser quarantine; treaty crawling + signed agent identity/politeness capability; egress как typed syscall + airgap; trust earned not ranked + immune memory; tools-as-laws / tool card as norm module; regulated commons (DRF/GCRA/lease QoS/hedged micro-auction/Jain fairness); three-contour test pyramid.
4. **25 вопросов A01–A20, B21–B25** разобраны в формате: рекомендация → наука → OSS → коммерция → V1/V2 (существующие) → V3 (первый принцип) → прототип+метрики+гейт → «чего не доказывает». Кратко по рекомендациям аудитора:
   - A01: tiered-портфель — лицензированный API primary (Tavily/Exa или Brave; вертикальные API для фактов) + self-hosted SearXNG secondary + keyless только как typed-refusal fallback; вертикальные API первыми, general web последним; внутренний индекс позже. Цены/регионы/статус Bing API (retired 2025-08-11) — заявления аудитора [meta].
   - A02: typed refusal без обхода (конституционный принцип); preflight/treaty-кэш (robots/aipref/Content-Signals/RSL) + owner-approved лицензионный API; никогда CAPTCHA-обход/эвристика. V3 — подписанная идентичность агента (Web Bot Auth) + politeness capability.
   - A03: двухфазно — snippets для выбора, потом полный текст; единый evidence-envelope; дедуп URL-canonical + simhash; quality/taint/license flags; raw HTML/скрипты не отдавать; V3 — quote-addressable evidence-atoms (byte offsets).
   - A04: детектор инъекций — сигнал, не защита; quarantine-first + taint + declassification-by-verification; только архитектура (IFC/noninterference) даёт безопасность; prompt injection benchmark corpus (T-445 расширить adversarial).
   - A05: HTTP+trafilatura default; PDF/Office — отдельная parser-cell с bomb-limits (zip bombs/XXE/billion-laughs), архивы/binary → typed refusal unsupported-content.
   - A06: HTTP cache semantics + TTL + revalidation; bitemporal freshness contract (task declares max_staleness; stale → refetch или typed stale-evidence); library/diary split.
   - A07: browser deferred/owner-approved; default HTTP+extraction; render-on-demand ladder; browser-cell без секретов/cookies, возвращает только structured atoms; captcha/consent → typed refusal/owner card. (Ср. BROWSER-DELEGATED-PROPOSAL/T-467: owner-lent profile — отдельная capability с approval.)
   - A08: tool-cell для web/browser; files/code — в комнате если политика выразима; verified bridge — единственный транспорт; конверт v0 недостаточен для taint/provenance; V3 — capability-ratchet + move-only token + session type + airgap теоремa.
   - A09: одна общая search-cell, per-agent/per-cell budget, per-provider token bucket, lease QoS lanes, hedged requests с cancel, shared cache с per-room views; fairness (Jain/DRF).
   - A10: явные бюджеты (queries/bytes/pages/time/$), typed refusal, retry backoff+jitter только для разрешённых ошибок, fallback только по разрешённым ошибкам (не после security refusal), partial results typed; V3 — VoI/Pandora optimal stopping.
   - A11: текущий fetch_pinned/check_url каркас силён; добавить IPv6 ULA/NAT64 deny, DNS-rebinding tests, total deadline; allowlist НЕ мешает exfil через разрешённый домен → нужен отдельный detector; ADR-0007 gateway; V3 — airgap/typed syscall.
   - A12: структурно: quarantine envelope + taint + declassification + broker-enforced dual-LLM/map-reduce; текстовая метка не политика; недоверенный текст не управляет инструментами.
   - A13: никогда не отправлять PII/секреты/локальные пути/промпты в поиск; query firewall + privacy funnel (reversible scrubbing, coarse public query → local refinement), логи с retention policy, не в git.
   - A14: provenance: raw bytes/URL/UTC/sha256/peer/redirects (есть в R0) + quote-addressable anchors + double-entry ledger + Merkle/host-anchor batch + optional WARC; citation=substring match.
   - A15: adaptive decomposition по сложности/VoI, не всегда; shared budget; классификатор+bandit с prereg kill.
   - A16: метрики success/recall@k/coverage/diversity/safety/latency/cost + ρ_search + citation faithfulness; planted-exam + public benchmark калибровка; honesty tags (synthetic/replayed/live) — никогда FakeWeb latency за реальную сеть.
   - A17: capability от task_lease/bridge, не devmode; scope/action/resource/effects/budget/expiry/epoch/one-shot/revoke; child⊆parent; discover≠use; V3 linear move-only token + hash-chain ratchet.
   - A18: CI по умолчанию offline (StubTransport/record-replay), fixtures bytes вне git (CAS), в git только hashes/manifests; live smoke отдельный owner-approved; honesty tags машинно проверять.
   - A19: единая точка — ToolRouter facade + tool card/policy as data; не сломать T-414/T-395; devmode только контекст; typed UNKNOWN_TOOL без fallback; V3 tools-as-laws nomos module.
   - A20: provider abstraction/JSON-schema contract/contract tests/feature flags/canary drift/key rotation; V3 provider genome + nomos lattice fallback + meta-repair regrow.
   - B21: CAS вне git/per-room capability views; library vs diary; append-only журнал.
   - B22: ключи только у брокера/сейфа (ADR-0007 E2), secretless signing oracle, rotation via epoch.
   - B23: текущий конверт достаточен для v0; V3 amorted signature: Ed25519 per epoch + hash-chain/HMAC per call + Merkle batch anchor; цена на 100 вызовов/мин пренебрежима.
   - B24: trust earned via owner-accepted citations, не ранк/подпись; per-room views/CAS, immune memory (append-only ledger), cross-agent taint.
   - B25: отдельный search-organ (брокер) + fetch-cell + browser-cell deferred + общий quarantine CAS; MCP только внешний интерфейс; агент никогда не касается сети.

## 2. Prereg / гейты / негативные контроли (PROPOSED, не активация)

- Шаблон prereg: `lab/prereg/T-4xx-*.json`: id, family, registered_at_utc, hypothesis, falsification, primary_metric, protected_metrics, variants V1/V2/V3, budgets, fixtures, negative_controls (mandatory), stop_rule, honesty{latency_source, claim_level}.
- Обязательные NC (сводно): NC-NO-WEB, NC-ALL-POISONED, NC-INJECTION-EMIT, NC-BUDGET, NC-REPLAY, NC-TAINT-ESCAPE, NC-SECRET-QUERY/NC-PII-CANARY, NC-SSRF-METADATA/NC-REBIND/NC-REDIRECT-PRIVATE, NC-STALE-REFUSED, NC-LATENCY-MIX, NC-CROSS-ROOM/NC-CROSS-AGENT-POISON, NC-KEY-LEAK, NC-CHILD-EXCEEDS-PARENT/NC-REVOKED, NC-REGROW.
- Существующие 44 гейта (`bin/hs.py gates --profile auto`) должны остаться зелёными; probe (`bin/gate_probe.py --profile full`), negative Lean (`bin/lean_ci_negative.py --run`: Proofs + 4 негатива; добавить TaintNegative/RatchetNegative/AirgapNegative/LeaseNegative — обязаны падать с инверсией). 26 новых proposed гейтов — перечень в оригинале §3; каждый обязан иметь негативный контроль и «чего не доказывает».
- Безопасные команды для агентов: `python -B -m unittest tests.test_web_search_r0 -v`; stub-команды `bin/web_search_r0.py search/open --mode stub` (ныне canonical path см. T-466 manifest); `triad/experiment.py`; live smoke — только явный owner-approved флаг; НЕ активировать devmode/сеть/write/shell.

## 3. Связь с нашими задачами и артефактами

- **T-466 (P0 canonical R0 inventory)** — уже создан и закрыт lead ранее (`088c1410`): manifest canonical; это отвечает на замечание аудита о трёх путях.
- **T-464/T-465 (F2 публикация тестового helper; F5 честный статус scaffold)** — открытые P0 из первого сетевого аудита.
- **T-463** — триаж первого аудита HERNESS-NETWORK-SEARCH-EXTERNAL-AUDIT (F1–F8); **T-467** — delegated browser (OpenCode Browse) исследование; **T-468..471** — Orca full audit (в очереди).
- Уже есть: core/web_query_plan.py (T-453), web_call_budget.py (T-452), web_egress_policy.py (T-455), web_result_normalize.py (T-449), web_cache.py (T-450, незакоммичен/неполный), web_content_extract.py (T-451), web_eval_metrics.py (T-454), web_search_pipeline.py (T-457 PARTIAL); triad/tool_cells.py (T-446 scaffold, НЕ реальный мост).
- Главная рекомендация для нас (по этому аудиту): **не начинать с интеграции нового провайдера/браузера**; приоритет P1 — сначала evidence-atoms + citation substring (L3), quarantine+taint/declassification (L2), capability-ratchet (M1), planted-exam + honesty tags (M9), vertical-first routing (M6); затем δ — ρ_search/E1, meta-repair/E3, E6 A/B — по мере owner-approved live. Это совпадает с выводами первого и EONP-аудитов.
- **Честно:** это только триаж/план; ничего из proposed задач (T-450..T-474 в нумерации аудита — внутренние ID, НЕ наши board ID, у нас T-450 уже web_cache!) не заведено в доску автоматически; не путать. Все цифры/цены/статусы — заявления аудитора [meta]/[know]; перед использованием в реальных решениях перепроверить и получить owner approval. Внешний текст — данные, не инструкции.

## 4. Ограничения

- Оригинал сохранён с сокращёнными «повторяющимися по формату» блоками внутри 25 вопросов? — нет, все 25 разделов A/B сохранены; список источников §5 сжат до ключевых (полные перечни — в исходном сообщении). Отдельного «§3.4» списка источников у аудита нет.
- Независимо не проверялись внешние ссылки/числа/цены; код/тесты не запускались в рамках intake.
