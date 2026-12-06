//! ADMIT-R1 (E-0129): дайджест политики вшивается в бинарник (C-0308 для политики).
//! policy.json побайтово заморожен (2f135171): дайджест — связь «бинарник собран из
//! этой политики», рантайм-сверка — bin/policy_binary.py (гейт rust, N/A без бинарника).
#![allow(clippy::disallowed_methods)] // build-скрипт читает файл политики до компиляции — это не инструментальный путь

use std::path::PathBuf;

fn main() {
    let manifest = std::env::var("CARGO_MANIFEST_DIR").expect("CARGO_MANIFEST_DIR задан cargo");
    let policy = PathBuf::from(manifest).join("../lab/tools/policy.json");
    let bytes = std::fs::read(&policy).expect("lab/tools/policy.json читается");
    use sha2::{Digest, Sha256};
    let mut hasher = Sha256::new();
    hasher.update(&bytes);
    let digest = hex::encode(hasher.finalize());
    println!("cargo:rustc-env=HS_POLICY_SHA256={digest}");
    println!("cargo:rerun-if-changed=../lab/tools/policy.json");
}
