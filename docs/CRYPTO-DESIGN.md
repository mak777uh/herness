# T-138 — криптография и ключевая иерархия herness (lab design + prototype)

**Статус:** lab-дизайн и прототип T-138; **не production**, не FIPS/HSM/PQ-
сертификация, **не** утверждение «невозможно сломать». Реализация — `crypto/`
(temp/in-memory; активные данные/ключи/root/UI не затрагиваются), тесты —
`tests/crypto_cases.py`, замеры — `bin/crypto_bench.py` и
`lab/tasks/T-138-bench.json`, решение — `docs/ADR-0068-crypto-hierarchy.md`.
Учитывает T-137/T-240/T-235, T-141 provider (Ed25519 capability), T-143
(GAS/GOS: GAS сейчас Ed25519), T-139 (GUS открыт), T-140 (GAS bridge, room-ui).

## 1. Модель угроз и границы защиты

| Угроза | Что делаем | Что НЕ защищено / граница |
|---|---|---|
| Диск/бэкап/атака на at-rest | AEAD-конверты (AES-256-GCM; XChaCha20-Poly1305 как альтернатива), ключи-обёртки не в plaintext; per-project DEK | Скомпрометированный ключ/root/брокер раскрывает проект; метаданные, размеры, имена файлов, времена, swap/hibernation/дампы памяти, резервные копии с ключом; plaintext в момент чтения |
| Память/дамп процесса | Short-lived subkey, scoped grants, TTL; ключи не логируются | Python не zeroize; дамп памяти, cold boot, ptrace/root/гипервизор могут получить ключи; side-channel не исследован |
| Запущенный агент/owner-процесс | Broker выдаёт только scoped subkey через owner-approved grant; cross-project default deny; audit | Агент с правом вызова use_grant получает plaintext/subkey; prompt-injection/компрометация процесса — вне крипто-границы; аудит не tamper-proof без внешнего WORM |
| Удалённый провайдер / LLM | **Ничего не обещаем:** at-rest шифрование не защищает plaintext, отправленный в inference/tools | Провайдер/посредник видит prompt/контекст/ответ; нужен отдельный transport/DP/политика; T-138 это не решает |
| Физический доступ / cold boot | Короткий TTL, отдельная key-room как организационная мера | Без TPM/HSM/полного шифрования диска и контроля загрузки физический доступ остаётся угрозой; наши варианты TPM/HSM/VBS/SEV **не реализованы и не проверены** |
| Квант (Shor) | PQ hybrid KEM X25519+ML-KEM-768 и подписи Ed25519+ML-DSA-65 — lab-прототип | T-141 provider и GAS используют **Ed25519**; Shor ломает Ed25519. Переход на hybrid — отдельное решение/миграция; старые подписи/логи не становятся PQ-стойкими ретроактивно; ML-KEM/ML-DSA библиотеки не аудированы нами |
| Кража ключа (root/DEK/subkey) | Разделение root→KEK→DEK→subkey; wrap, audit, rotation, revoke; нет ключей в логах | Украденный root = все проекты; украденный активный DEK = проект; украденный subkey = его scope до TTL; отзыв не стирает уже полученный ключ |
| Потеря ключа/данных | Явные salt/verifier, документированная процедура восстановления — future | Прототип **не** реализует recovery/escrow/бэкап ключей; потеря root = потеря данных; нет «восстановим всё» |
| Cross-project / чужой агент | Отдельные DEK; grant привязан к project/key_id/version/scope/subject/TTL/nonce; cross-main только по owner approval и через key wrapping | Ошибка в policy/approval/коде — граница доверия; broker — trusted; физическое разделение ключей на одном процессе не изолирует память |
| Replay/rollback | Nonce-кэш, expires_at, version/key_id, revoke; fail-closed | Откат всего хранилища/логов/брокера не обнаружит без внешнего монотонного якоря; nonce-кэш in-memory |
| Утечка через логи/ошибки | Audit хранит только metadata (event, project, key_id, grant_id, subject); ошибки — коды; приватные ключи не печатаются | Логи ОС/swap/приложения вне нашего контроля; Python-исключения/трейсы могут содержать пути, не ключи; наш основной код не логирует ключи; тесты проверяют absence |

**Явная граница:** криптография at-rest не защищает plaintext в запущенном
процессе/агенте и **не защищает plaintext в удалённом inference**. Нет свойства
«невозможно сломать»; модель угроз перечисляет trust anchors: owner root, broker
в отдельной key-room, библиотеки, ОС/железо.

## 2. Примитивы (без самописной криптографии)

| Примитив | Реализация/библиотека | Проверено в T-138 |
|---|---|---|
| AEAD AES-256-GCM | Python `cryptography` 46.0.5 (`AESGCM`) | roundtrip, wrong AAD/key/tag fail |
| AEAD XChaCha20-Poly1305 | libsodium 1.0.20 через ctypes | roundtrip; tamper/AAD fail; KAT не встроен (см. ниже) |
| HKDF-SHA256 | `cryptography` HKDF | RFC 5869 Test Case 1 OKM 42B |
| Argon2id | libargon2 через ctypes (time=2, mem=64 MiB, p=1 для теста) | known vector `09316115…13cf7`; разные salt → разные ключи |
| Ed25519 | `cryptography` (как T-141 capability) | sign/verify; tamper fail |
| X25519 + HKDF + AES-256-GCM key wrap | `cryptography` X25519 + HKDF + AESGCM | wrap/unwrap; wrong AAD/recipient fail |
| PQ hybrid KEM X25519+ML-KEM-768 | X25519 `cryptography`; ML-KEM-768 OpenSSL 3.5.5 CLI; combine HKDF-SHA256 по transcript | shared key совпал; ML-KEM ct 1088B; tamper либо другой ключ, либо отказ |
| PQ hybrid signatures Ed25519+ML-DSA-65 | Ed25519 `cryptography`; ML-DSA-65 OpenSSL 3.5.5 CLI | оба verify → true; tamper message/Ed25519/ML-DSA → false |
| Конверт получателю | X25519 ECDH → HKDF → AES-256-GCM; AAD = канонический grant | raw subkey не возвращается broker-ом |

Все примитивы — проверенные внешние реализации; свой шифр/ASN.1/ML-KEM не
писались. XChaCha20-Poly1305 проверяется roundtrip/tamper через libsodium, без
встроенного внешнего KAT (честно); AES-GCM/HKDF/Argon2id имеют KAT. ML-KEM/ML-DSA
— OpenSSL CLI subprocess (в бенчмарке включает process/tempfile overhead), не
библиотечный throughput. `cryptography` в WSL 46.0.5 не содержит ML-модулей;
PQ-путь T-138 использует OpenSSL 3.5.5; на Windows `.venv` с cryptography 51
имеет ML-модули, но это не стандартный раннер T-141/T-143.

## 3. Иерархия ключей и потоки

```
owner passphrase + salt
        │ Argon2id (offline, вне кода/логов)
        ▼
owner root (32B, только память/HSM future)
        │ HKDF-SHA256 (per project/version/key_id)
        ▼
KEK ──AES-256-GCM(AAD project/version/key_id)──► wrapped per-project DEK
                                                        │ broker unwrap
                                                        ▼
                                             project DEK (32B, project:p1/p2)
                                                        │ HKDF-SHA256 context:
                                                        │ project|key_id|version|subject|scope|grant_id|nonce
                                                        ▼
                                          scoped subkey (32B, TTL)
                                                        │ X25519 wrap (AAD=grant)
                                                        ▼
                                  recipient envelope → recipient unwrap only
```

- **Owner root → key broker/TCP:** root не покидает key-room/процесс; broker
  (`crypto/keybroker.py`) принимает owner-signed approval (Ed25519,
  `herness.key-approval.v1`), проверяет подпись/поля/срок/nonce и выдаёт только
  grant metadata + envelope. `BrokerTCPServer` — loopback-only JSON-lines (без
  TLS), не production; сеть/LLM/общий FS должны быть отключены в отдельной
  key-room (организационная мера, прототип её не эмулирует).
- **Per-project DEK:** каждый проект (`project:p1`, `project:p2`) имеет свой
  случайный 32B DEK, обёрнутый KEK’ом; DEK не возвращается наружу.
- **Subagent scoped grant:** approval содержит project/subject/scope/TTL/nonce;
  subkey = HKDF(DEK, random salt, context); получатель получает X25519-envelope,
  не raw ключ; распаковка локально (`use_grant`), проверка scope/project/version/
  expiry/revoke.
- **Cross-main delegation:** `issue_subkey(..., target_project=...)` после
  owner approval; grant привязан к исходному project/key_id/version; envelope
  получателю через key wrapping; audit `cross_main_delegated`; scope явно
  ограничен (`delegate:project:p2`). Не сырые ключи по API/логам.
- **Audit/rotation/revocation:** audit — metadata-only (event/project/key_id/
  version/grant/subject/reason); без DEK/subkey/envelope/approval. `rotate_project`
  создаёт v2 DEK; старые grants не проходят version check; `revoke_grant` →
  `revoked_or_unknown`; TTL/approval expiry. Отзыв не стирает уже полученный
  ключ; для компрометации нужны ротация + короткий TTL + деинвестиция.
- **Owner approval:** Ed25519 (как T-141 capability), nonce replay-кэш, TTL;
  bad signature/wrong scope/project/subject/nonce → fail-closed коды.

## 4. Key-room, TPM/HSM/VBS/SEV (варианты, не реализовано)

- **Key-room:** отдельный процесс/машина/VM без сети, LLM, общего FS и
  пользовательских сессий; broker + owner root там; приложения получают только
  envelopes. Требует реального администрирования/изоляции; прототип только
  демонстрирует API и loopback TCP.
- **TPM 2.0:** sealing root к PCR/состоянию платформы; нужен доступ к TPM и
  политика аттестации; не проверялось.
- **HSM/KMS:** root/DEK wrap в HSM, ключи не в памяти хоста; pro: граница; con:
  задержка/стоимость/доступность; не проверялось.
- **VBS/SEV-SNP/TDX:** защита памяти от гипервизора/физического доступа; требует
  железа/прошивки/аттестации; не проверялось; T-139 (GUS) остаётся open.
- Никакой из вариантов не даёт «невозможно сломать»; все требуют отдельной
  верификации и модели угроз.

## 5. Замеры (WSL, один хост, без pinning/частоты; полный JSON — `lab/tasks/T-138-bench.json`)

Окружение: Linux WSL2 x86_64, 16 CPU, Python 3.14.4, `cryptography` 46.0.5,
OpenSSL 3.5.5; libsodium/libargon2 доступны. p95 — nearest-rank; `n` — число
итераций. Это микробенчмарк прототипа, не production/латентность системы.

| Операция | median | p95 | примечание |
|---|---:|---:|---|
| AES-256-GCM encrypt 64B / decrypt | 0.0035 / 0.0043 ms | 0.0104 / 0.0166 ms | n=3000; включая random nonce |
| XChaCha20-Poly1305 encrypt 64B / decrypt | 0.0038 / 0.0034 ms | 0.0090 / 0.0113 ms | libsodium via ctypes; n=3000 |
| AES-256-GCM encrypt 4KiB / decrypt | 0.0041 / 0.0036 ms | 0.0124 / 0.0115 ms | n=1500 |
| XChaCha20-Poly1305 encrypt 4KiB / decrypt | 0.0149 / 0.0151 ms | 0.0541 / 0.0499 ms | n=1500 |
| AES-256-GCM encrypt 1MiB / decrypt | 0.4776 / 0.6112 ms | 0.8860 / 0.7736 ms | n=60 |
| XChaCha20-Poly1305 encrypt 1MiB / decrypt | 3.8394 / 2.9179 ms | 4.8390 / 3.8297 ms | n=60 |
| X25519+HKDF+AESGCM wrap 32B | 0.1851 ms | 0.2496 ms | n=300 |
| unwrap (включая wrap в sample) | 0.2330 ms | 0.4423 ms | n=100; см. note в JSON |
| HKDF-SHA256 32B | 0.0092 ms | 0.0236 ms | n=1000 |
| Argon2id 64MiB, t=2, p=1 | 261.55 ms | 291.82 ms | n=3; libargon2; стоимость по замыслу |
| broker issue_subkey + use_grant | 0.7345 ms | 1.5227 ms | n=100; Ed25519 approval verify + wrap/unwrap + audit, in-memory |
| PQ hybrid KEM encaps+decap (OpenSSL CLI) | 35.58 ms | 37.19 ms | n=5; включает subprocess/tempfile, НЕ throughput ML-KEM |
| PQ hybrid sign+verify (Ed25519+ML-DSA-65 CLI) | 33.87 ms | 36.92 ms | n=5; включает CLI overhead |
| Python startup baseline / import cryptography / import crypto.primitives | 36.33 / 28.73 / 186.08 ms | 38.33 / 36.64 / 244.47 ms | n=5; шумно; baseline > cryptography — не вывод, а шум раннера; для T-138 это только ориентир |

Вывод по замерам: AES-GCM быстрее XChaCha на 1MiB в этом окружении (~8× encrypt);
на 64B разница в пределах шума/ctypes; XChaCha удобен 24B nonce, AES-GCM — при
согласованном 96-bit nonce (в прототипе random 12B, лимит сообщений/ключей —
отдельная политика). Argon2id намеренно дорог; PQ CLI-замер не характеризует
библиотеку и требует in-process интеграции для реальной оценки. Брокер/обёртки
дёшевы в этом объёме; это не повод считать границу безопасности проверенной.

## 6. Тесты/негативы (`tests/crypto_cases.py`, WSL — 33/33)

Positive: KAT AES/HKDF/Argon2id, XChaCha/Ed25519/X25519 roundtrip, hybrid KEM/
signatures, broker create→approval→issue→use, TCP loopback envelope-only.
Negative: wrong AAD/key/tag; tampered PQ ct/ephemeral/signature; no approval;
bad owner signature; scope mismatch; expired approval; replay nonce; tampered
envelope; wrong recipient; wrong scope/project; cross-main bad target; revoke;
rotation; expired TTL; audit без ключей/envelope. Отсутствие библиотеки → явный
SKIP (не PASS); в WSL все группы доступны. CI без libsodium/libargon2/OpenSSL
PQ: соответствующие проверки SKIP; базовые AES/HKDF/Ed25519/broker остаются.

## 7. Что не заявлено / следующие шаги

- Не реализованы: key-room как физическая/VM-изоляция, TPM/HSM/VBS/SEV, recovery/
  escrow/бэкап ключей, полноценный at-rest формат файлов/каталогов, миграция
  существующих данных, HSM-интеграция, in-process ML-KEM/ML-DSA (сейчас CLI),
  TLS/mTLS для broker TCP, полный JCS/RFC 8785, FIPS, формальная верификация.
- Не затронуты active root/UI/state/history/keys/intake; данные/ключи test/temp;
  deploy/rebuild нет; новых агентов/ячеек нет.
- Сначала рекомендуется: at-rest per-project DEK + key broker в изолированной
  key-room, с owner approval/audit/rotation; потом PQ hybrid подписи для T-141/
  T-143 (Ed25519 сейчас уязвим к Shor), HSM/TPM/SEV/VBS — отдельные задачи;
  T-139 остаётся open. Решение/границы — `docs/ADR-0068-crypto-hierarchy.md`.
