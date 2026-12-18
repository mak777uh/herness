//! T-348/F-AUD-1 standalone allowlist probe (new binary; existing hs-core modes untouched).
//! Run after `cargo build --release --target x86_64-unknown-linux-musl`.
use std::process::ExitCode;

fn main() -> ExitCode {
    match hs_core::sandbox::probe_allowlist() {
        Ok(checks) => {
            let mut all_ok = true;
            let mut parts: Vec<String> = Vec::new();
            for (name, ok) in checks {
                if !ok {
                    all_ok = false;
                }
                parts.push(format!("{name}: {}", if ok { "да" } else { "НЕТ" }));
            }
            println!("sandbox-allowlist: {}", parts.join(", "));
            if all_ok { ExitCode::SUCCESS } else { ExitCode::FAILURE }
        }
        Err(error) => {
            println!("sandbox-allowlist: правило не установлено ({error})");
            ExitCode::FAILURE
        }
    }
}
