# ADR-0068. Крипто-иерархия herness: at-rest per-project + key broker first

**Статус:** proposed/accepted для lab-прототипа T-138 (не production, не
сертификация). Уточняет T-137/T-240/T-235, учитывает T-141 provider (Ed25519
capability), T-143 GAS/GOS (Ed25519; Shor), T-139 (GUS open), T-140 (GAS bridge
room-ui). Полное описание/границы — `docs/CRYPTO-DESIGN.md`; прототип —
`crypto/primitives.py`, `crypto/keybroker.py`; тесты — `tests/crypto_cases.py`;
замеры — `bin/crypto_bench.py`, `lab/tasks/T-138-bench.json`.

## Контекст

Нужны at-rest конфиденциальность, ключи вне prompt/логов, per-project DEK,
делегирование subkey, PQ-гибрид и честные границы. T-141 уже использует
owner-signed Ed25519 capability; GAS — Ed25519. Шифрование диска не защищает
plaintext в удалённом inference, а «своё шифрование» и обещания «невозможно
сломать» запрещены.

## Решение

1. **Примитивы — только проверенные библиотеки:** AES-256-GCM и XChaCha20-Poly1305
   (libsodium) для AEAD; HKDF-SHA256; Argon2id (libargon2) для owner root;
   Ed25519/X25519 — `cryptography`; PQ hybrid — X25519+ML-KEM-768 и
   Ed25519+ML-DSA-65 (OpenSSL 3.5.5 CLI в прототипе). Никакого самописного
   шифра/ML-KEM/ML-DSA; библиотеки не аудированы нами, HSM/FIPS не заявлены.
2. **Иерархия:** owner root (Argon2id offline) → HKDF KEK → wrapped per-project
   DEK (AES-GCM AAD project/version/key_id) → HKDF scoped subkey → X25519-envelope
   получателю. Broker проверяет owner-signed approval (Ed25519), nonce/TTL/
   scope/project/version и не возвращает raw DEK/subkey; audit — только metadata.
   Key-room — отдельный процесс/машина без сети/LLM/общего FS (организационная
   мера; в прототипе только loopback TCP без TLS).
3. **Cross-main:** только после owner approval, через key wrapping, с явным
   `target_project`/scope; audit `cross_main_delegated`; rotation/revoke/TTL;
   отзыв не стирает уже полученный ключ.
4. **Сначала делать:** at-rest per-project DEK + key broker в изолированной
   key-room, с audit/rotation/revocation; затем PQ hybrid **подписи** для T-141/
   T-143 (Ed25519 сейчас ломается Shor-ом); TPM/HSM/VBS/SEV, recovery/escrow —
   отдельные задачи (не реализованы). T-139 не закрывается этим ADR.
5. **Не делать:** самописные шифры/ASN.1/ML-KEM; выдавать Ed25519 за PQ-стойкий;
   считать at-rest защитой remote inference/памяти/запущенного агента; обещать
   «невозможно сломать»/FIPS/сертификацию без внешней проверки; хранить ключи в
   prompt/логах/audit; включать это в active root/UI/state/deploy.

## Последствия и честные границы

- Прототип работает на temp/in-memory тестовых ключах; active root/UI/state/
  history/keys/intake не затрагивались; deploy/rebuild нет; новых агентов/ячеек
  нет. T-141 provider/T-142/T-143 не менялись.
- Argon2id 64MiB t=2: ~0.26 s median в WSL (n=3) — намеренная стоимость; параметры
  для реального root — отдельный owner-выбор по threat model/железу.
- AES-GCM быстрее XChaCha на 1MiB (~0.48 ms vs ~3.84 ms encrypt в WSL, n=60);
  на 64B разница в шуме; это один хост без pinning, не production SLA.
- PQ CLI-замеры (~34-36 ms) включают OpenSSL subprocess/tempfile, не throughput
  библиотеки; in-process интеграция — future.
- Свойства: нет гарантий против компрометации root/broker/памяти/физического
  доступа; нет recovery; audit не tamper-proof; TCP без TLS; nonce-кэш in-memory;
  ротация/отзыв не стирают уже выданный ключ; XChaCha KAT не встроен (roundtrip/
  tamper); TPM/HSM/VBS/SEV не проверялись; T-139 open.
- Следующий owner-выбор: (a) принимать ли прототип как основу для at-rest
  per-project + broker; (b) параметры Argon2id/key-room; (c) план PQ-миграции
  подписей T-141/GAS; (d) интеграция с T-139/GUS, если она вообще нужна.
