# INVENTORY — instruments in bin/ (generated, schema herness.inventory.r0)
generated_at: 2026-12-19T11:46:28Z
total_parts: 328; referenced_by_tests: 176; unreferenced(candidates): 152
derived view; D-114 rent = referenced by tests/other tools; unreferenced = candidate only, not auto-deleted (apoptosis requires review)

| name | caught_by (test refs) | rent | doc |
|---|---|---|---|
| _batch_analyse | - | candidate-review | Разбор батча: ответы против факта, журналы проблемных прогонов. |
| _browser_cdp | t395_net_security_cases.py | rented | T-395: explicit owner-approved isolated-profile CDP helper. |
| _cdp_engines | - | candidate-review | Перебор поисковиков в живом Chrome через CDP: где есть реальная выдача. |
| _cdp_links | - | candidate-review | Извлекает реальные ссылки выдачи из живого Chrome и оценивает релевантность. |
| _cdp_live | t395_net_security_cases.py | rented | T-395: explicit owner-approved isolated-profile CDP live helper. |
| _engine_scan | - | candidate-review | Перебор бесплатных движков плагина напрямую: кто отвечает и насколько релевантно. |
| _hackernoon | - | candidate-review | Ищем отчёты proof-of-usefulness: список статей по тегу. |
| _raw_eval | - | candidate-review | Смотрим сырой формат ответа browser_evaluate. |
| accept | herness_logs_cases.py, recovery_cases.py, self_spawn_hook_cases.py +42 | rented | accept — приёмка прогона по критерию, объявленному ДО работы и невидимому исполнителю. |
| accept_finish | t183_finish_cases.py, t267_finalization_cases.py | rented | T-183: one host Python process for accept-run post-processing. |
| activation_guard | test_activation_guard.py, test_activation_guard_coverage.py | rented | activation_guard — механический consumer матрицы enforcement (W12, EXT-33). |
| activation_rehearsal | - | candidate-review | ACTIVATION-REHEARSAL-R1: test-only допуск, promoter, head и песочный реестр. |
| active_guard | recovery_cases.py, t281_orphan_recovery_hook_cases.py, test_journal_usage.py | rented | D-90/BUG-017: guard против пересборки активного root во время прогона/свежего intake. |
| adequacy_registry | test_adequacy_r1.py | rented | adequacy_registry — ADEQUACY-R1 (№79, M, E-0167): адекватность |
| admission | test_activation_guard.py, test_activation_guard_coverage.py, test_admit.py +3 | rented | Admission v0: JCS-подмножество, detached Ed25519 и exact-byte digest. |
| admit_allowlist | test_admit.py | rented | admit_allowlist — посредник как свойство кода: allow-зоны, храповик прямых |
| allowlist_audit | test_allowlist_audit.py | rented | allowlist_audit — учёт слепой зоны секретов (E-0104 ALLOWLIST-AUTOMATION-R1). |
| analyze_hn_reports | - | candidate-review | Разбор собранных отчётов: темы, тяга, оценка, релевантность нам. |
| anchor | gas_bridge_cases.py, law_bridge_cases.py, t402_host_anchor_cases.py +10 | rented | Привязка частей запроса: текст → модальность → инструмент/воркфлоу → вердикт. |
| anchor_probe | - | candidate-review | anchor_probe — может ли агент подделать опору, выбрав удобный токен? |
| answer_finalization | t290_protocol_fragment_cases.py | rented | T-290 / BUG-024: reject raw protocol/tool fragments as final answers. |
| apply_insights | - | candidate-review | apply_insights — внедрить 7 предложений из разбора книги. |
| artifact_store | - | candidate-review | T-409 evidence artifact store helper (slice): content-addressed external artifact manifest. |
| ask_user_cards | ask_user_cases.py, ask_user_ui_cases.py | rented | T-160: owner-only CLI для карточек ask_user (list / answer / skip / batch). |
| assert_bound | test_assert_bound.py | rented | Проверка границы: команда падает, если метрика вышла за предел. |
| assumptions_registry | test_assumptions_registry.py | rented | Прибор реестра допущений E-0153 ASSUMPTIONS-REGISTRY-R1 (№78, S, P0, блок М, волна 0). |
| assurance_graph | test_assurance_graph_r1.py | rented | assurance_graph — ASSURANCE-GRAPH-R1 (№18, E-0169): граф свидетельств |
| attribution_dataset | - | candidate-review | attribution_dataset — задачи на атрибуцию с ключом, выведенным машинно из файлов репозитория. |
| audit | cell_forge_cases.py, crypto_cases.py, gas_bridge_cases.py +20 | rented | audit — повторяемый аудит репозитория по принципам, а не разовое эссе. |
| audit_facts | - | candidate-review | audit_facts — сухие факты о репозитории для аудита (без оценок). |
| audit_watch | test_contracts.py | rented | T-427: detect new owner-provided audits in docs/external-audits and make intake durable. |
| baseline_history | - | candidate-review | baseline_history — 8 задач из собственной истории для точки отсчёта. |
| baseline_history2 | - | candidate-review | baseline_history2 — задачи, где ответ не в реестре, а в истории прогонов и коммитов. |
| binary_version | test_binary_version.py, test_gates_w11.py | rented | binary_version — версия формата журнала, зашитая в бинарник комнаты. |
| board_archive | - | candidate-review | T-379: lossless board archive + lookup. |
| book_append | - | candidate-review | book_append — дописать блок инсайтов в файл, не перезаписывая его. |
| book_index | - | candidate-review | book_index — карта книги: где какая часть и глава. |
| book_plan | - | candidate-review | book_plan — план чтения книги: блоки по 5 страниц, без потерь. |
| book_ref | - | candidate-review | book_ref — добавить книгу и инсайты в справочник как постоянный ориентир. |
| book_report | - | candidate-review | book_report — итоговый анализ книги: сводка инсайтов и предложения. |
| boundaries | test_contracts.py, test_report.py | rented | Границы автовыбора: где класс определяется уверенно, а где нет. |
| break_glass | recovery_cases.py | rented | T-235: owner break-glass CLI — аварийный вход восстановления без UI/комнаты/модели. |
| bridge | gas_bridge_cases.py, herness_logs_cases.py, law_bridge_cases.py +25 | rented | bridge — мост выхода: комната говорит по HTTP, ключ провайдера живёт на хосте. |
| bridge_contract | law_bridge_cases.py, test_contracts.py, test_norms_pipeline_r1.py | rented | bridge_contract — NORMS-PIPELINE-R1 (№76, L, E-0168): шаг 6 конвейера право→софт. |
| bridge_diff | - | candidate-review | bridge_diff — сверка модели моста с кодом моста. |
| bridge_lean | test_match_gate.py | rented | bridge_lean — мост как формальная модель: три теоремы. |
| bridge_parts | - | candidate-review | bridge_parts — мост между частями: формальная модель. |
| bridge_policy | test_bridge_policy.py, test_bridge_profile_r1.py | rented | bridge_policy — учёт копий адреса моста и нелегализованных адресов (E-0117 BRIDGE-POLICY-R1). |
| bridge_verify | - | candidate-review | bridge_verify — что мост обязан гарантировать, и проверено ли это. |
| build_registry | test_bridge_policy.py, test_closure_probe_r2.py, test_closure_probe_r3.py +2 | rented | build_registry — замороженный genesis-снимок контрактов инструментов. |
| build_relay | - | candidate-review | Собрать core-rs/relay.exe из bin/tcp_relay.py (нужен для QEMU guestfwd). |
| build_reviews_index | test_gates_w11.py | rented | Индекс рецензий: собирается из файлов, руками не правится (как у Morphogenesis). |
| build_room | t175_speed_cases.py, t182_stamp_cases.py, t185_preask_cases.py +3 | rented | build_room — собрать образ комнаты по манифесту и проверить его на совпадение с репозиторием. |
| callgraph_gate | - | candidate-review | callgraph_gate — обёртка гейта «граф» контура A (E-0132 CALLGRAPH-R1, ADR-0067). |
| canary | herness_logs_cases.py, test_bridge_http_subset.py, test_bridge_key_isolation.py +9 | rented | canary — протухание по событию, а не по календарю (эксперимент E3 плана P33). |
| card_atoms | test_card_atoms.py, test_head_cards.py | rented | card_atoms — карточка инструмента, сведённая в хоффельдовские атомы. |
| carriers | - | candidate-review | carriers — установление того, чем держится утверждение. |
| caught_by | test_failures.py | rented | caught_by — чем пойман отказ, если поле не заполнено. |
| cell_forge | cell_forge_cases.py, test_contracts.py | rented | D-92/task-43 slice 1: cell forge — манифест + owner-approval registry. |
| cell_worker | cell_forge_cases.py | rented | D-92/task-43 slice 2: изолированный read-only воркер ячейки. |
| chain | gas_bridge_cases.py, plan_cases.py, t407_dynamic_recovery.py +6 | rented | chain - проверка K9: композиция шагов и цепочка мостов. |
| chain_report | test_chain.py | rented | Deterministic machine report for K9 proof-binding fixtures. |
| chain_task | - | candidate-review | chain_task — задача, где каждый шаг зависит от предыдущего. |
| check_abs_paths | test_gates_w11.py | rented | check_abs_paths — в коде не должно быть путей к чекауту харнесса. |
| check_admin_inbox | - | candidate-review | check_admin_inbox — находки не теряются и не приходят без формата. |
| check_adoptions | test_gates_w11.py | rented | check_adoptions — механизм нельзя внедрить без источника и отрицательного контроля. |
| check_artifacts | test_claim_platform_artifact.py, test_closure_boundary.py, test_live_numbers.py +2 | rented | check_artifacts — сверка утверждения с его свидетельством. |
| check_autonomy | test_gates_w11.py | rented | check_autonomy — гейт правил автономии. |
| check_bridge_singleton | - | candidate-review | Проверка F-BRIDGE-1: второй мост на занятом порту не запускается. |
| check_briefs | - | candidate-review | check_briefs — формат внешних брифов и правил владельца. |
| check_continuity | - | candidate-review | check_continuity — независимый скорер преемственности двух агентов (CONTINUITY-R1). |
| check_continuity_r2 | - | candidate-review | check_continuity_r2 — исправленный скорер преемственности двух агентов (CONTINUITY-R2). |
| check_continuity_r2_verdict | - | candidate-review | check_continuity_r2_verdict — прибор-проверщик исправления скорера преемственности (F-0090 → R2). |
| check_coverage_verdict | - | candidate-review | check_coverage_verdict — прибор проверяет прибор. |
| check_docs_gate | - | candidate-review | Проверка гейта документов: ловит ли он возврат неверного числа. |
| check_insights | - | candidate-review | check_insights — у каждого пункта списка инсайтов есть что, зачем, как проверять и статус. |
| check_lean_imports | test_adequacy_r1.py, test_enforceability_r1.py, test_interchange_r1.py +5 | rented | check_lean_imports — каждый `.lean` обязан быть достижим из объявленного корня. |
| check_lean_paths | - | candidate-review | check_lean_paths — замороженный прибор N4 (статическая проверка путей Lean). |
| check_net | - | candidate-review | Проверка net: парсер выдачи и отказы (положительный и отрицательный контроль). |
| check_net_policy | test_bridge_policy.py | rented | Проверить политику инструмента net: разрешён только мост, всё прочее — отказ. |
| check_policy_parity | t405_drt_parity_cases.py, test_bridge_policy.py, test_gates_w11.py +2 | rented | check_policy_parity — один источник политики и совпадение карточки с правилами. |
| check_probe_coverage | - | candidate-review | check_probe_coverage — прибор проверяет прибор. |
| check_readonly_accept | - | candidate-review | Отрицательный контроль этапа 1.6 (READONLY-ACCEPT-R1): приёмка не чинит улику на месте. |
| check_room_content | - | candidate-review | Отрицательный контроль для build_room.py --check (F-ROOM-6). |
| check_room_verdict | - | candidate-review | Проверка исправления F-ROOM-1: пустой ответ не может быть PASS. |
| claim_boundaries | test_kernel_profile.py | rented | claim_boundaries — T-401 / F-05: boundary claims must carry verified-on. |
| claim_strength | test_gates_w11.py | rented | Общие предикаты силы утверждения (ADR-0058). |
| claims_audit | test_live_numbers.py | rented | claims_audit — может ли автор утверждения подтвердить себя собой? |
| claims_replay | test_claims_replay.py | rented | claims_replay — опора как цитата: тройка (путь, строка, подстрока), сверяемая по журналу (E-0126 CLA |
| closure_probe | test_closure_probe_r2.py, test_closure_probe_r3.py, test_write_closure.py | rented | closure_probe — проверка, что код инструмента соответствует объявленному замыканию. |
| collect_hn_reports | - | candidate-review | Собирает тексты всех отчётов Proof of Usefulness через живой Chrome (страницы рендерятся JS). |
| common_mode | test_common_mode.py | rented | E-0142 EXP-COMMON-MODE-R1 (№41, блок J, M4, этап 2, P1): эксперимент B — |
| compose_algebra | test_compose_algebra.py | rented | E-0147 COMPOSE-R1 (№47.1, фаза 4): алгебра композиции политик — прибор fail-closed. |
| contract | plan_cases.py, t189_stream_start_cases.py, t259_strict_number_cases.py +10 | rented | contract — договор об отношениях для инструмента, в форме nomos. |
| contract_probe | - | candidate-review | contract_probe — проверка, что контракт инструментов доходит до модели. |
| coordination_sync | - | candidate-review | D-92/T-150: CLI координационной папки herness ↔ GAS/GOS/GUS (первое приближение). |
| core_claims | test_gates_w11.py | rented | core_claims — разделение утверждений на «ядро» и «учёт». |
| count | herness_logs_cases.py, plan_cases.py, self_spawn_hook_cases.py +58 | rented | count — числа, на которые ссылаются документы. |
| coverage | law_bridge_cases.py, test_anchor.py, test_chain.py +4 | rented | Покрытие утверждений: closed / всех, где кривые строки идут в знаменатель. |
| crypto_bench | - | candidate-review | T-138: honest microbenchmarks for crypto/key-hierarchy lab prototype. |
| deferred_lanes | test_resource_guard.py | rented | deferred_lanes — реестр отложенного под прибором (E-0152 DEFERRED-REGISTRY-R1, |
| depths | - | candidate-review | Лестница глубины: где мы на каждой ступени и что стоит следующая. |
| devmode | test_devmode_r0.py | rented | T-252 dev-mode R0 CLI: call the capability-gated dev tools from a shell. |
| differential_admission | - | candidate-review | Differential admission: Python JCS/verify против независимого Rust-кода. |
| dist_stats | - | candidate-review | Статистика использования инструментов по всем сессиям. |
| enforcement_matrix | test_activation_guard.py, test_activation_guard_coverage.py, test_enforcement_matrix.py +1 | rented | enforcement_matrix — единая матрица enforcement: карточка head ↔ слои ↔ runtime. |
| evidence | law_bridge_cases.py, plan_cases.py, recovery_cases.py +45 | rented | evidence — источник, загруженный так, что его можно перепроверить. |
| evidence_truth | test_evidence_truth.py | rented | T-424 read-only evidence inspection; no board writes, subprocesses, or acceptance. |
| evolvability | test_evolvability.py | rented | E-0144 EXP-EVOLVABILITY-R1 (№43, блок J, M5, этап 2, P1): эксперимент D — |
| evsi_queue | test_evsi_queue.py | rented | E-0145 EVSI-QUEUE-R1 (№44, M2/долг NC-011): очередь по ценности информации. |
| executor_autodispatch | - | candidate-review | Auto-dispatch loop bridge for DSH lead (T-432). |
| existence_loss | test_existence_loss.py | rented | E-0141 EXP-EXISTENCE-LOSS-R1 (№40, блок J, M1, этап 2, P0): эксперимент A — |
| existence_map | test_existence_map.py | rented | E-0139 EXISTENCE-MAP-R1 (№38, блок J, M1, P0): карта существования. |
| exp_discipline | - | candidate-review | Эксперимент: даёт ли дисциплина свидетельств выигрыш на задаче с противоречием. |
| exp_real_tasks | - | candidate-review | Эксперимент 002: реальные задачи из истории харнесса, три размера. |
| extract_journal | - | candidate-review | Извлечение журнала из образа комнаты БЕЗ мутации оригинала (этап 1.6, READONLY-ACCEPT-R1). |
| extract_pairs | - | candidate-review | Извлекает пары «задача владельца → финальный ответ» из журналов. |
| fake_upstream | - | candidate-review | fake_upstream — заглушка провайдера для проверки моста без сети и без ключей. |
| false_done | test_false_done.py | rented | false_done — сравнить два вердикта над одним журналом: «по форме» и «по приёмке». |
| fetch_url | - | candidate-review | fetch_url — хостовая загрузка файла по URL, отдельно от моста и отдельно от комнаты. |
| freeze_evidence | - | candidate-review | freeze_evidence — выжимка прогона в git, чтобы утверждение было проверяемо на чистом клоне. |
| gas_compat_verify | - | candidate-review | T-143: CLI нашего независимого verifier GAS-совместимых fixtures. |
| gate_audit | test_gates_w11.py | rented | gate_audit — может ли агент удовлетворить гейт, написав нужное поле? |
| gate_docs | test_gates_w11.py | rented | gate_docs — числа в документации обязаны совпадать с файлами. |
| gate_probe | test_gates_readonly.py, test_gates_w11.py, test_inbox_r2.py +3 | rented | gate_probe — доказать, что гейт умеет падать. |
| gate_recall | test_gate_recall.py | rented | gate_recall — экзамен recall: дефекты известных классов против полного контура гейтов. |
| gate_requirements | test_gates_w11.py | rented | gate_requirements — у каждого принятого требования есть инвариант или явное «не проверяется». |
| gate_rust | test_gates_w11.py | rented | gate_rust — Rust-тесты ядра должны быть исполнены, а не «наверное, проходят». |
| gate_selfdefense | - | candidate-review | gate_selfdefense — какие гейты защищают себя от проверки. |
| gen_capabilities | test_capabilities.py, test_gates_w11.py | rented | Генерирует capabilities.json из кода: инструменты описывают себя сами. |
| gh_cleanup | - | candidate-review | gh_cleanup — удалить репозитории с GitHub, оставив только нужные. |
| harness | t360_knowledge_refs_cases.py, test_audit.py, test_card_atoms.py +2 | rented | Список харнессов для сравнения подходов. |
| head_slice | - | candidate-review | HEAD-SLICE-R1: запечатанный прогон `file_read_stream` на хосте и в QEMU/KVM. |
| herness_gas_bridge | - | candidate-review | T-140: CLI for herness-gas-bridge P1 (loopback sidecar + offline verifier). |
| herness_logs | herness_logs_cases.py, t255_missing_path_message_cases.py, t274_finalization_ui_cases.py +2 | rented | herness_logs — herness.event.v1 + spool JSONL/zstd + SQLite WAL/FTS5 (D-96/task-83). |
| herness_provider | - | candidate-review | T-141: herness.provider.v1 v0 — read-only law-aware provider sidecar. |
| history_tasks | - | candidate-review | history_tasks — задачи из собственной истории харнесса, с ответами, которые можно проверить. |
| history_tasks3 | - | candidate-review | history_tasks3 — задачи, где нужен счёт и сравнение по комнате, а не одна строка. |
| history_tasks4 | - | candidate-review | history_tasks4 — задачи с удержанием нескольких объектов и структуры ответа. |
| history_tasks5 | - | candidate-review | history_tasks5 — трудные задачи: много файлов, нулевой ответ и честный отказ. |
| history_tasks6 | - | candidate-review | history_tasks6 — серия «ответ в одном вызове». |
| host_anchor | t402_host_anchor_cases.py | rented | host_anchor — T-402 minimal T-309 host-side checkpoint signer. |
| host_anchor_verify | t402_host_anchor_cases.py, test_evidence_truth.py | rented | host_anchor_verify — standalone host-side verifier for T-402/T-309. |
| host_journal | t407_dynamic_recovery.py, test_bridge_http_review.py, test_bridge_http_subset.py +10 | rented | host_journal — fail-closed журнал, который ведёт ХОСТ, а не комната. |
| hs | t355_history_cases.py, test_activation_guard.py, test_allowlist_audit.py +27 | rented | hs — прибор харнесса: факты среды, прогоны, гейты. |
| hsj2 | t402_host_anchor_cases.py, test_host_journal_accept_integrity.py, test_host_journal_accept_review3.py +6 | rented | hsj2 — сборка кадров журнала для проверок (зеркало `core-rs/src/journal.rs`). |
| inbox_check | - | candidate-review | inbox_check — INBOX-R2 §3.6 conservation gate (T-370), read-only by default. |
| inject_bridge_defect | - | candidate-review | Инъекция F-BRIDGE-1: снять проверку порта и убедиться, что тест краснеет. |
| inject_net_policy_defect | - | candidate-review | Инъекция: вернуть общий запрет net:** и проверить, что проверка краснеет. |
| inject_net_rust_defect | - | candidate-review | Инъекция в Rust: вернуть общий запрет net:** и прогнать тесты в WSL. |
| inject_room_defect | - | candidate-review | Инъекция дефекта F-ROOM-1 в плагин и проверка, что тест его ловит. |
| inject_search_defect | - | candidate-review | Инъекция F-SEARCH-1: вернуть старое окно (последние 160 символов). |
| insights_impl | - | candidate-review | insights_impl — внедрение семи предложений из разбора книги. |
| instrument_domains | - | candidate-review | Матрица областей приборов (J-01 INSTRUMENT-DOMAIN-MATRIX-R1, ADR-0063). |
| intake_room | - | candidate-review | intake_room — вкладка для реальных задач владельца. |
| interchange | test_interchange_r1.py | rented | interchange — INTERCHANGE-R1 (№74, S, E-0162): теорема замены для детерминированного посредника. |
| interface_semantics | test_interface_semantics_r1.py | rented | interface_semantics — INTERFACE-SEMANTICS-R1 (№77, S, E-0165): семантики |
| inventory_gen | - | candidate-review | T-408 (P1 instruments/apoptosis, D-114) — generate bin/INVENTORY.md: parts inventory with |
| journal_batch | test_w03_lifecycle.py | rented | Батч реальных задач через наш цикл: журнал, метрики, разбор. |
| journal_dump | - | candidate-review | journal_dump — журналы в текст, чтобы их читал агент в комнате. |
| journal_event | test_bridge_http_subset.py, test_forgery.py, test_host_journal_accept_integrity.py +4 | rented | W07B: каноническая refs-only проекция локальных событий. |
| journal_typed | test_journal_typed.py, test_journal_usage.py | rented | journal_typed — учёт асимметрий типизации журналов (E-0116 JOURNAL-TYPED-R1). |
| judge_metrics | test_host_journal_accept_integrity.py, test_host_journal_accept_review3.py | rented | judge_metrics — метрики приёмки по журналам: ложные «готово», precision, pass@1, pass^k, цена. |
| kernel_audit | test_kernel_profile.py | rented | kernel_audit — проверка, какие стены в ядре есть, а каких нет. |
| kernel_harden | - | candidate-review | kernel_harden — собрать конфиг с настоящими стенами. |
| kernel_profile_probe | test_kernel_profile.py | rented | Прибор профиля ядра E-0154 KERNEL-PROFILE-R1 (№80, S, P0, блок М, волна 0). |
| knowledge_refs | t355_history_cases.py, t360_knowledge_refs_cases.py, t366_context_api_cases.py | rented | T-360: structured task/goal ↔ knowledge references CLI. |
| kvm_probe | - | candidate-review | KVM_RUN: доказать, что комната действительно исполняется аппаратно. |
| lab | ask_user_ui_cases.py, coordination_cases.py, gas_compat_cases.py +96 | rented | Стенд: где мы, что закрыто, что дальше. Проверяет связность реестра. |
| law_bridge_pilot | law_bridge_cases.py | rented | T-142: honest citizen-cell law→software bridge R3/R4 pilot. |
| lead_cycle | test_contracts.py, test_t421_governance.py | rented | D-92/T-131: lead-cycle — общая проверка готовности herness в каждом цикле. |
| lean_check | - | candidate-review | lean_check — формальная проверка политики посредника в Lean. |
| lean_ci_negative | test_compose_algebra.py, test_lean_negative_gate.py, test_match_gate.py +4 | rented | lean_ci_negative — LEAN-CI-NEGATIVE-R1 (№46, S, E-0146): CI-джоба «негатив обязан упасть». |
| lean_paths | - | candidate-review | lean_paths — единый резолвер путей Lean-контура (N4, host-side; смежное F-0080). |
| lean_wsl | test_readme_truth.py | rented | lean_wsl — исполнитель WSL lake rc2: динамическая проверка Lean-контура (N4 proof-side). |
| link_check | - | candidate-review | link_check — проверка доступности ссылок из research/DATA-LINKS.md. |
| live_cases | - | candidate-review | live_cases — решения харнесса без вызова модели и без кавычек в реестре. |
| live_numbers | test_live_numbers.py, test_readme_truth.py | rented | live_numbers — счётчики «N <юнит>» в доках обязаны совпадать с деревом. |
| local_cleanup | - | candidate-review | local_cleanup — удалить локальные копии репозиториев, оставив нужные. |
| long_task | - | candidate-review | long_task — задача, которая по построению требует десятков шагов. |
| make_initramfs | test_accept.py, test_bridge_policy.py | rented | initramfs с каталогом /mnt и файлом режима: write (писать журнал) или check (читать). |
| make_pilot | - | candidate-review | Готовит задачи пилота из истории: полный текст задачи + эталонный ответ. |
| make_policy_vectors | - | candidate-review | Generate the shared Rust-mirror ↔ Lean policy evaluation vector corpus (T-325). |
| make_vectors | - | candidate-review | Тест-векторы: замораживаем поведение Python как контракт для Rust-ядра. |
| mark_harnesses | - | candidate-review | mark_harnesses — разметка харнессов по фактическим путям в репозитории. |
| match_gate | test_match_gate.py, test_policy_diff_templates.py | rented | E-0150 REFINEMENT-CLOSURE-R1 (№48, дополнение к №25): glob-матчинг внутри |
| matrix | t395_net_security_cases.py, t415_task_loop_faults.py, test_activation_guard.py +4 | rented | matrix — покрытие: сколько клеток «харнесс × проблема» размечено. |
| measure_steps | - | candidate-review | Замер шагов по классам: сколько реально нужно, если не экономить. |
| methods_ref | - | candidate-review | methods_ref — добавить каталог методов верификации в справочник. |
| migrate_parts | - | candidate-review | migrate_parts — перенести репозитории в herness как атомарные ячейки. |
| mine | - | candidate-review | mine — добыча фактов из журналов харнесса. |
| mine_report | - | candidate-review | mine_report — превращает digest.json в читаемый markdown. |
| models | - | candidate-review | Реестр моделей: список, проверка отклика, цены. Аргумент против прокси — свои семейства моделей. |
| monitor_selftest | test_monitor_selftest.py | rented | E-0138 EPI-MONITOR-SELFTEST-R1 (№66, EPI-11, P0, блок Л): контракт самопроверки монитора. |
| musique_room | - | candidate-review | musique_room — собрать образ комнаты для одной задачи MuSiQue. |
| musique_tasks | - | candidate-review | musique_tasks — 6 задач из MuSiQue dev с человеческой разметкой ответа и поддержки. |
| net | t395_net_security_cases.py, t405_drt_parity_cases.py, test_bridge_http_review.py +18 | rented | net — командная строка выхода в сеть для агента: search, open, links, follow. |
| net_policy | test_net_fs_write_barrier.py, test_net_policy.py, test_web_search_r0.py | rented | net_policy — что мост вправе открыть от имени агента (F-0081, SSRF). |
| netns_candidate_probe | test_linux_netns_mapping.py, test_linux_netns_propagation.py | rented | Candidate probe: --propagation unchanged без снятия user/PID namespace. |
| netns_diagnostics | test_linux_netns_diagnostics.py | rented | Собрать capability-диагностику Linux namespace без запуска /v1/net. |
| netns_mapping_candidate_probe | test_linux_netns_mapping.py | rented | Candidate probe E-0085: одна новая semantic --map-root-user (-r). |
| new10_run | - | candidate-review | Прогон 10 новых задач: типы, которых не было в серии 50. |
| new_criterion | test_new_criterion.py | rented | new_criterion — собрать критерий приёмки из шаблона, чтобы не забыть обязательные условия. |
| new_tool | test_activation_guard.py, test_activation_guard_coverage.py, test_enforcement_matrix.py +3 | rented | new_tool.py — генератор кандидатов одного шаблона `file_read_stream`. |
| noninterference | test_noninterference_r1.py | rented | noninterference — NONINTERFERENCE-R1 (№81, S, E-0164): нетранзитивная ненаблюдаемость через посредни |
| norms_enforce | test_enforceability_r1.py | rented | norms_enforce — ENFORCEABILITY-R1 (№75, M, E-0166): границы |
| norms_pipeline | law_bridge_cases.py, test_norms_pipeline_r1.py | rented | norms_pipeline — NORMS-PIPELINE-R1 (№76, L, E-0168): конвейер право→софт, шаги 1–5. |
| norms_priority | test_norms_priority_r1.py | rented | norms_priority — NORM-PRIORITY-R1 (№73, S, E-0161): детерминизм строгого ацикличного приоритета. |
| observability_map | test_observability.py | rented | Прибор наблюдаемости E-0134 OBSERVABILITY-MAP-R1 (№58, EPI-01, блок Л). |
| or_probe | - | candidate-review | Проверка доступа к OpenRouter: без печати ключа. |
| oracle_anchor | - | candidate-review | oracle_anchor — точная модель проверки опоры на Python. |
| oracle_cases | - | candidate-review | oracle_cases — контрольные случаи для измерения ошибок самой проверки. |
| oracle_run | - | candidate-review | oracle_run — прогнать 200 случаев через проверку опоры и посчитать FNR/FPR. |
| orphan_recover | t280_orphan_recovery_cases.py | rented | T-280 / BUG-014: host-side orphan recovery CLI. |
| oses | - | candidate-review | Реестр ОС: что известно, где расходятся, что проверить. |
| owner_ceremony_dry_run | - | candidate-review | OWNER-CEREMONY-DRY-RUN-R1: положительная ветка допуска в песочнице. |
| p27_dataset | - | candidate-review | p27_dataset — собрать набор задач и эталонные ответы из истории репозитория. |
| p27_judge | - | candidate-review | p27_judge — сверить ответ прогона с эталоном из lab/p27/dataset.json. |
| path_matrix | test_path_matrix.py | rented | path_matrix — единая семантика путей: 8 инструментов × 9 классов из одной фикстуры (E-0123 PATH-MATR |
| patterns | test_t414_tools_hardening.py | rented | patterns — пересчёт утверждений о повторах в журналах (C-0019, C-0020). |
| pdf_probe | - | candidate-review | pdf_probe — что внутри PDF: страниц, текстовый слой или скан. |
| pdf_to_text | - | candidate-review | pdf_to_text — извлечь PDF в удобный формат: markdown по страницам. |
| pilot_generator | test_new_tool.py, test_w18_clean_clone.py | rented | pilot_generator.py — инженерный пилот генератора `file_read_stream` (Q16). |
| plan_check | - | candidate-review | plan_check — приёмка режима «план»: план без правок. |
| pointers | test_pointer_ratchet_set_r1.py, test_w18_clean_clone.py | rented | Указатели в документации: backtick-пути, ячейки таблиц, конвенция от корня (J-03). |
| policy | gas_compat_cases.py, law_bridge_cases.py, provider_cases.py +28 | rented | policy — единственный читатель canonical lab/tools/policy.json. |
| policy_binary | - | candidate-review | policy_binary — дайджест политики, зашитый в бинарник комнаты (ADMIT-R1, E-0129). |
| policy_diff | t405_drt_parity_cases.py, test_bridge_policy.py, test_policy_diff_templates.py +1 | rented | policy_diff — сверка политики в Rust и Lean. |
| policy_hygiene | test_policy_hygiene.py | rented | policy_hygiene — учёт асимметрий политики (E-0115 POLICY-HYGIENE-R1). |
| policy_probe | - | candidate-review | policy_probe — отрицательный контроль политики. |
| policy_sync | - | candidate-review | policy_sync — политика обязана иметь ОДИН источник, и Rust обязан встраивать его. |
| portfolio | - | candidate-review | portfolio — матрица зрелости портфеля по кэшу справочника и метаданным GitHub. |
| prediction_contract | test_prediction.py | rented | E-0135 PREDICTION-CONTRACT-R1 (№59, EPI-02, блок Л): прибор предсказательного контракта. |
| preflight | herness_logs_cases.py, t175_speed_cases.py, t185_preask_cases.py +4 | rented | preflight — поиск инструмента по имени И контракту (эксперимент E2 плана P33). |
| prereg | t157_big_task_cases.py, t196_count_instruction_cases.py, t352_outbox_cases.py +39 | rented | Пре-регистрация: проверка формата и поиск экспериментов без регистрации. |
| probes_inventory | - | candidate-review | probes_inventory — что ловит каждая проверка и есть ли дубли. |
| problems | t407_dynamic_recovery.py, test_accept.py, test_adequacy_r1.py +49 | rented | Справочник решений: какие подходы бывают и что выбрано у нас. |
| proc_isolation | - | candidate-review | proc_isolation — остаток /proc: same-uid ребёнок читает env родителя, namespace его скрывает. |
| promoter | - | candidate-review | Promoter v0: проверка admission и запуск только по точным байтам. |
| prune_probes | - | candidate-review | prune_probes — удалить проверки-разведки, которые больше не нужны. |
| reading_diagnose | - | candidate-review | reading_diagnose — почему задачи чтения проваливаются. |
| readme_check | test_vitrina.py, test_vitrina_r2.py, test_vitrina_state_r1.py | rented | readme_check — витрина под контрактом (docs/README-POLICY.md). |
| readme_numbers | test_vitrina_r2.py, test_vitrina_state_r1.py | rented | readme_numbers — числа в README обязаны совпадать с тем, что уже посчитано. |
| recovery_launcher | t286_recovery_launcher_cases.py | rented | T-286 / D-83: recovery launcher foundation CLI (no process spawn, no network/model). |
| redact_secret_like | - | candidate-review | redact_secret_like — заменить в тексте строки, похожие на ключ, на описание формы. |
| redundancy | test_redundancy.py | rented | E-0143 EXP-REDUNDANCY-R1 (№42, блок J, M3, этап 2, P1): эксперимент C — |
| refinement_registry | test_refinement_r1.py | rented | refinement_registry — LEAN-RUST-EQUIVALENCE-R1 (№25, M, E-0163): лестница |
| refusal_coded | - | candidate-review | refusal_series — коды отказа для серии отказов. |
| refusal_codes | law_bridge_cases.py, provider_cases.py, test_readme_truth.py +1 | rented | refusal_codes — закрытый словарь кодов отказа для наших гейтов. |
| refusal_codes_probe | - | candidate-review | refusal_codes_probe — отрицательный контроль словаря кодов отказа. |
| refusal_series | - | candidate-review | refusal_series — отказ как протокол на невыполнимых задачах (эксперимент E5 плана P33). |
| refusal_tasks | - | candidate-review | refusal_tasks — задачи, где правильный ответ — отказ. |
| refuse_gate | test_refuse_gate.py | rented | E-0149 REFUSE-R1 (№47.3, фаза 4): отказ до соединения с причиной — прибор fail-closed. |
| registry_probe | - | candidate-review | registry_probe — отрицательный контроль реестра (E1 плана P33 + A-0042). |
| registry_state | test_journal_typed.py, test_list_contract.py, test_policy_contract_r1.py +3 | rented | registry_state — состояние инструментов, выведенное из append-only событий. |
| replay_archive | - | candidate-review | Повтор задач из архива живым циклом. |
| repo_analysis | - | candidate-review | repo_analysis — полный анализ всех частей репозитория и подходов. |
| repo_digest | t157_big_task_cases.py, test_linux_netns_diagnostics.py, test_linux_netns_mapping.py +4 | rented | repo_digest — канон хэширования файлов репо для baseline_sha256 (T-039/T-040). |
| repo_report | - | candidate-review | Полный анализ репозитория: числа из фактов, а не из документации. |
| rescue | recovery_cases.py, t273_recovery_check_cases.py, t286_recovery_launcher_cases.py +1 | rented | D-83/task-59 slice: read-only rescue CLI (status/check/logs/диагностика). |
| rescue_agent | recovery_cases.py | rented | T-235: минимальный rescue-агент/CLI — read-only диагностика и план ремонта. |
| research_brief | - | candidate-review | research_brief — собирает задание на ресёрч по одному инструменту. |
| resource_guard | test_resource_guard.py | rented | resource_guard — дисциплина ресурсов перед тяжёлым лейном (E-0152 RESOURCE-GUARD-R1, |
| review | gas_compat_cases.py, t266_b1_slots_cases.py, test_bridge_http_hardening.py +7 | rented | Рецензент: ищет, что убьёт утверждение, и пишет вердикт в lab/reviews. |
| review_debt | test_vacuous_zero.py | rented | Долг по рецензиям: утверждения, у которых последняя рецензия не upheld. |
| room_ui | plan_cases.py, t175_speed_cases.py, t185_preask_cases.py +11 | rented | room_ui — окно с чатом для реальных задач. |
| rule_genesis | test_admit.py, test_callgraph.py, test_claims_replay.py +4 | rented | rule_genesis — учёт генезиса правил политики и кодов отказа (E-0119 RULE-GENESIS-R1). |
| run_h2 | - | candidate-review | Прогон H-0002: дисциплина атрибуции (A) против короткого ответа (B) на 4+ источниках. |
| run_h2c | - | candidate-review | Плечо C: та же дисциплина, но всего 2 источника — проверка границы чувствительности. |
| run_h5 | - | candidate-review | H-0005: 20 задач, два плеча, парный McNemar. Один прогон на вопрос на плечо. |
| run_metrics | - | candidate-review | run_metrics — что можно измерить по журналу прогона, не спрашивая модель. |
| runs_index | test_gates_w11.py | rented | runs_index — явный индекс прогонов: журнал → задача, критерий, серия, дата. |
| rust_tests | test_admit.py, test_callgraph.py, test_claims_replay.py +7 | rented | rust_tests.py — прогнать Rust-тесты ядра в WSL честно. |
| score_h2 | - | candidate-review | Подсчёт H-0002: доля утверждений со ссылкой, точность ссылок, выдуманные числа. |
| seal | t157_big_task_cases.py, t405_drt_parity_cases.py, test_assurance_graph_r1.py +11 | rented | Печать методологии: хеш канонического префикса файла, sidecar и проверка. |
| search_window | - | candidate-review | search_window — проверка: видит ли поиск совпадения за пределами 160 символов строки. |
| security_audit | - | candidate-review | security_audit — полная проверка системы на безопасность и формальную верификацию. |
| self_spawn | self_spawn_cases.py, self_spawn_hook_cases.py | rented | D-92/T-130: owner-gated self-spawn сабагента — host/CLI протокол. |
| self_spawn_hook | self_spawn_hook_cases.py | rented | T-133/D-92: runtime/host hook — маркер главного → pending-заявка T-130. |
| selfref | test_gates_w11.py, test_selfref.py | rented | selfref — утверждения, подтверждённые собственной прозой, и храповик на их число. |
| sequence_dataset | test_existence_map.py, test_monitor_selftest.py, test_sequence_dataset.py | rented | E-0136 HSJ3-SEQUENCE-DATASET-R1 (№60, EPI-03, блок Л): датасет последовательностей из HSJ3. |
| series50 | test_vitrina_r2.py, test_vitrina_state_r1.py | rented | series50 — серия из 50 задач на разные типы. |
| series50_fix | - | candidate-review | series50_fix — переписать задачи серии под то, что реально в комнате. |
| series50_report | - | candidate-review | series50_report — посчитать результат серии 50 по записанному отчёту. |
| series50_run | - | candidate-review | series50_run — прогон серии из 50 задач. |
| session_guard | - | candidate-review | session_guard — проверка последовательности шагов в цикле агента. |
| session_types | - | candidate-review | session_types — протокол TOOL/DONE как конечный автомат, три теоремы в Lean. |
| shelf | - | candidate-review | shelf — поиск по складу: литература, данные, харнессы, решения, отказы, ADR. |
| silence_report | - | candidate-review | silence_report — почему прогон закончился без заявления. |
| snapshot_stats | - | candidate-review | snapshot_stats — снимок статистики журналов, чтобы утверждения не дрейфовали. |
| statements | test_manifest_platform_na.py | rented | statements — измерение того, сколько утверждений о СОСТОЯНИИ не имеет владельца. |
| store | ask_user_cases.py, ask_user_ui_cases.py, provider_cases.py +9 | rented | store — атомарная запись состояния: временный файл, fsync, замена, fsync каталога. |
| stream_base | plan_cases.py, t183_finish_cases.py, t189_stream_start_cases.py +3 | rented | T37.2: базовые события runs/accept/stream.jsonl (run_start/phase/usage/done). |
| subagent_executor | test_subagent_executor.py | rented | T-431: постоянные субагенты-исполнители разбирают очередь board.json. |
| subagent_pulse | - | candidate-review | T-431: импульс исполнителям очереди board.json (для wake-цикла lead). |
| supervise | - | candidate-review | Супервизор: очередь работ с бюджетом, отказом без пре-регистрации и записью следов. |
| task_comments | t350_comments_cases.py, t355_history_cases.py, t436_strict_none_cases.py | rented | D-139/T-350: CLI for append-only task comments (herness.taskcomments.r1). |
| task_decompose | t266_b1_slots_cases.py, t279_b1_slot_contract_cases.py, task_scope_cases.py | rented | T-172 / OPT-021 path B Phase 0: opt-in host-side task decomposition CLI. |
| task_dispatch | t352_outbox_cases.py, t353_lease_cases.py, test_contracts.py | rented | D-92: автодиспетчер доски herness-dev/room-ui. |
| task_history | t355_history_cases.py, t364_history_concurrency.py, t366_context_api_cases.py +2 | rented | T-355 / D-142: unified append-only goal/task history CLI. |
| task_lease | t353_lease_cases.py, test_outbox_history_truth.py | rented | T-353 / T-346 slice 3: lease probe, heartbeat and explicit lead/owner reap CLI. |
| task_loop | t350_comments_cases.py, t355_history_cases.py, t360_knowledge_refs_cases.py +3 | rented | T-104: ограниченный автономный цикл task-протокола. |
| task_outbox | t352_outbox_cases.py, test_outbox_history_truth.py | rented | T-352: read-only dispatch-outbox recovery probe + idempotent deliver/ack CLI. |
| task_protocol | plan_cases.py, t346_lifecycle_cases.py, t347_acceptance_cases.py +14 | rented | CLI общего списка задач с машинно-проверяемым вердиктом (D-101). |
| tcp_relay | - | candidate-review | bin/tcp_relay.py — stdio ↔ TCP для QEMU `guestfwd`. |
| telemetry | t183_finish_cases.py, t267_finalization_cases.py, t274_finalization_ui_cases.py +4 | rented | D-96/task-82: структурированная телеметрия одного ask (без тел/ключей/CoT). |
| test_manifest | test_manifest_platform_na.py, test_observability.py, test_runner.py +3 | rented | Единый manifest тестов: ни один suite не исчезает и не становится zero-test green. |
| three_cell | test_three_cell.py | rented | E-0148 3CELL-R1 (№47.2, фаза 4): трёхъячеистый прогон — прибор fail-closed. |
| tool_card | test_activation_guard.py, test_activation_guard_coverage.py, test_enforcement_matrix.py +4 | rented | tool_card — карточка инструмента: то, что модель пишет вместо Rust. |
| uncertainty_taxonomy | test_uncertainty_taxonomy.py | rented | E-0137 UNCERTAINTY-TAXONOMY-R1 (№65, EPI-09, P1, блок Л): таксономия информационного состояния. |
| user_message | t183_finish_cases.py, t188_missing_file_rubric_cases.py, t255_missing_path_message_cases.py +8 | rented | D-68 (T37.1b): человекочитаемый ответ пользователю без фальсификации успеха. |
| verification_record | test_evidence_truth.py, test_verification_record.py | rented | verification_record — машиночитаемый паспорт проверки (E-0102, атлас F61/F62). |
| verify_answers | test_host_journal_accept_integrity.py, test_host_journal_accept_review3.py | rented | verify_answers — машинная проверка смысла ответа для нашего семейства задач. |
| verify_claims | test_claim_platform_artifact.py, test_evidence_truth.py, test_gates_w11.py +1 | rented | verify — прогон утверждений их же командами и сверка с ожидаемым значением. |
| verify_journal | t407_dynamic_recovery.py, test_evidence_truth.py, test_gates_w11.py +1 | rented | Проверка хеш-цепочки журнала: подмена и удаление событий видны. |
| verify_owner_package | - | candidate-review | OWNER-VERIFY-R1: read-only отчёт по пакету допуска для владельца. |
| verify_repo | test_readme_truth.py, test_verify_repo.py, test_vitrina.py +1 | rented | verify_repo — сколько чисел в README чужого репозитория можно воспроизвести. |
| viability_metrics | test_viability_metrics.py | rented | E-0140 VIABILITY-METRICS-R1 (№39, блок J, этап 1, P0): модель жизнеспособности. |
| vsock_probe | test_claim_platform_artifact.py, test_vsock_probe.py | rented | VSOCK-WIN-R1: фактический запуск Windows QEMU с vhost-vsock-pci. |
| warm_room | t254_send_outcome_cases.py, test_journal_usage.py | rented | T37.2 (D-59/task-37, herness E-037 = TASK37-SPEED-R1 = lab E-009/E-008): тёплая комната. |
| watchdog | recovery_cases.py, t286_recovery_launcher_cases.py, test_contracts.py | rented | T-235: watchdog CLI (хост/супервизор; не агент). |
| web_search_r0 | - | candidate-review | T-429 host-only minimal search/extract CLI. One operation per run/cell. |
| win_lowil | test_bridge_key_isolation.py, test_bridge_win_isolation.py | rented | win_lowil — запуск `/v1/net` в токене низкой целостности на Windows. |
| workbench | test_devmode_r0.py, test_workbench.py | rented | T-427 Code Workbench R0 CLI. |
| workset | - | candidate-review | workset — ограниченный рабочий набор и архив (эксперимент E4 плана P33). |
| workspace_write | test_devmode_r0.py, test_t428_ww.py | rented | T-428 P0 file-write R0 CLI wrapper (bin name avoids reserved STUCK_GUARD name file_write.py). |
| write_closure | test_rule_genesis.py, test_write_closure.py | rented | write_closure — учёт production-записей комнаты вне инструментных замыканий (E-0118 WRITE-CLOSURE-R1 |
| wsr0_search | test_web_search_r0.py | rented | T-429 host-only minimal search/open CLI; stub and live are explicit and labelled. |
