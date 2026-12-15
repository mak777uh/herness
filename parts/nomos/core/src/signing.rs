//! Ed25519 signing over canonical bytes.
//!
//! The signature covers the canonical bytes of the payload, never the file as it
//! happens to be stored: a re-indented JSON file must verify, a changed value must
//! not. Verification is strict (no malleability) and offline.

use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};

pub fn keygen() -> ([u8; 32], [u8; 32]) {
    let mut seed = [0u8; 32];
    getrandom::getrandom(&mut seed).expect("the operating system must provide randomness");
    let signing = SigningKey::from_bytes(&seed);
    (seed, signing.verifying_key().to_bytes())
}

pub fn sign(seed: &[u8; 32], message: &[u8]) -> [u8; 64] {
    SigningKey::from_bytes(seed).sign(message).to_bytes()
}

pub fn verify(public: &[u8; 32], message: &[u8], signature: &[u8; 64]) -> bool {
    match VerifyingKey::from_bytes(public) {
        Ok(key) => key.verify_strict(message, &Signature::from_bytes(signature)).is_ok(),
        Err(_) => false,
    }
}

pub fn to_hex(bytes: &[u8]) -> String {
    let mut out = String::with_capacity(bytes.len() * 2);
    for byte in bytes {
        out.push_str(&format!("{:02x}", byte));
    }
    out
}

pub fn from_hex(text: &str) -> Option<Vec<u8>> {
    if text.len() % 2 != 0 {
        return None;
    }
    let bytes = text.as_bytes();
    let mut out = Vec::with_capacity(text.len() / 2);
    for pair in bytes.chunks(2) {
        let high = (pair[0] as char).to_digit(16)?;
        let low = (pair[1] as char).to_digit(16)?;
        out.push((high * 16 + low) as u8);
    }
    Some(out)
}

pub fn seed_from_hex(text: &str) -> Option<[u8; 32]> {
    let bytes = from_hex(text)?;
    bytes.try_into().ok()
}

pub fn public_from_hex(text: &str) -> Option<[u8; 32]> {
    let bytes = from_hex(text)?;
    bytes.try_into().ok()
}

pub fn signature_from_hex(text: &str) -> Option<[u8; 64]> {
    let bytes = from_hex(text)?;
    bytes.try_into().ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_signature_verifies_over_the_same_message() {
        let (seed, public) = keygen();
        let message = b"canonical bytes";
        let signature = sign(&seed, message);
        assert!(verify(&public, message, &signature));
    }

    #[test]
    fn a_changed_message_does_not_verify() {
        let (seed, public) = keygen();
        let signature = sign(&seed, b"one");
        assert!(!verify(&public, b"two", &signature));
    }

    #[test]
    fn another_key_does_not_verify() {
        let (seed, _) = keygen();
        let (_, other_public) = keygen();
        let signature = sign(&seed, b"message");
        assert!(!verify(&other_public, b"message", &signature));
    }

    #[test]
    fn hex_round_trips() {
        let bytes = [0u8, 1, 15, 16, 255];
        assert_eq!(from_hex(&to_hex(&bytes)).unwrap(), bytes);
        assert_eq!(from_hex("abc"), None);
        assert_eq!(from_hex("zz"), None);
    }
}
