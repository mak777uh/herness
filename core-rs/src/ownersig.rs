//! Подпись кадра журнала owner-ключом — механика для №32 (петля NC-019).
//!
//! Границы, опубликованные честно:
//! - owner-ключ здесь НЕ создаётся и НЕ хранится в дереве: решение о хранении —
//!   за владельцем (№32 blocked). NC-019 «настоящий owner-ключ не создавался»
//!   остаётся правдой и после этого среза; закрыта петля «механики нет».
//! - ed25519-dalek уже в зависимостях (admission.rs: Signature/VerifyingKey/
//!   SigningKey) — НОВЫХ зависимостей срез не вводит.
//! - Подпись ложится на байты кадра HSJ3 (заголовок записи + payload — тот же
//!   материал, который покрывает CRC кадра), поэтому подписанный кадр переносим
//!   между копиями журнала, а подмена payload видна проверке.
//! - Врезка в живой прогон (подпись коммит-кадра прогона) — №32, после решения
//!   о хранении ключа; здесь только подпись/проверка над заданными байтами.
//!
//! Смысловое отличие от CRC (ADR-0056): CRC ловит случайные повреждения и виден
//! любому читателю; подпись ловит ЗАМЫСЛЕННУЮ подмену тем, у кого нет ключа, и
//! предъявляет имя проверяющего (VerifyingKey). Подпись не заменяет CRC и не
//! делает журнал «доказанным»: это аттестация кадра, не доказательство прогона.

use ed25519_dalek::{Signature, Signer, SigningKey, Verifier, VerifyingKey};

/// Подписать байты кадра owner-ключом. Подпись детерминирована (RFC 8032):
/// одинаковые кадр и ключ дают одинаковую подпись.
pub fn sign_frame(key: &SigningKey, frame: &[u8]) -> Signature {
    key.sign(frame)
}

/// Проверить подпись кадра. Подмена кадра, чужой ключ или повреждённая подпись —
/// false, без паники: проверка — вопрос, а не исключение.
pub fn verify_frame(key: &VerifyingKey, frame: &[u8], signature: &Signature) -> bool {
    key.verify(frame, signature).is_ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    // Тестовый ключ — НЕ настоящий owner-ключ (NC-019 остаётся правдой).
    const SEED: [u8; 32] = [7u8; 32];

    #[test]
    fn ownersig_r1_подпись_кадра_сходится_с_ключом() {
        let key = SigningKey::from_bytes(&SEED);
        let frame = b"commit";
        let signature = sign_frame(&key, frame);
        assert!(
            verify_frame(&key.verifying_key(), frame, &signature),
            "подпись кадра обязана сходиться с тем же ключом"
        );
        // Детерминизм: тот же кадр и ключ — та же подпись (RFC 8032).
        assert_eq!(
            sign_frame(&key, frame).to_bytes(),
            signature.to_bytes(),
            "ed25519 подпись обязана быть детерминированной"
        );
    }

    #[test]
    fn ownersig_r1_подменённый_кадр_отвергнут() {
        let key = SigningKey::from_bytes(&SEED);
        let frame = b"commit";
        let signature = sign_frame(&key, frame);
        let tampered = b"cornmit";
        assert!(
            !verify_frame(&key.verifying_key(), tampered, &signature),
            "подменённый кадр обязан быть отвергнут"
        );
    }

    #[test]
    fn ownersig_r1_чужой_ключ_отвергнут() {
        let key = SigningKey::from_bytes(&SEED);
        let other = SigningKey::from_bytes(&[9u8; 32]);
        let frame = b"commit";
        let signature = sign_frame(&key, frame);
        assert!(
            !verify_frame(&other.verifying_key(), frame, &signature),
            "подпись чужим ключом обязана быть отвергнута"
        );
    }
}
