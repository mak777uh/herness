//! `nomos-core` — the second implementation, limited on purpose.
//!
//!   nomos-core digest <file.json>              canonical SHA-256
//!   nomos-core canon  <file.json>              canonical bytes
//!   nomos-core resolve <case.json>             intra-order precedence
//!   nomos-core keygen                          a fresh Ed25519 key pair (hex)
//!   nomos-core sign <seed-hex> <file.json>     signature over canonical bytes
//!   nomos-core verify <pub-hex> <file.json> <signature-hex>

use std::io::Write;
use std::process::ExitCode;

use nomos_core::{canonical_bytes, deontic::Deontic, digest, precedence, sandbox, signing};
use serde_json::{json, Value};

fn usage() {
    eprintln!(
        "usage:\n  nomos-core digest <file.json>\n  nomos-core canon <file.json>\n  \
         nomos-core resolve <case.json>\n  nomos-core keygen\n  \
         nomos-core sign <seed-hex> <file.json>\n  nomos-core verify <pub-hex> <file.json> <signature-hex>"
    );
}

fn deontic_from_code(code: i32) -> Option<Deontic> {
    match code {
        0 => Some(Deontic::Obligation),
        1 => Some(Deontic::Forbidden),
        2 => Some(Deontic::Permission),
        3 => Some(Deontic::PermissionNot),
        4 => Some(Deontic::None),
        _ => None,
    }
}

fn read_value(path: &str) -> Result<Value, String> {
    let text = std::fs::read_to_string(path).map_err(|error| format!("cannot read {path}: {error}"))?;
    serde_json::from_str(&text).map_err(|error| format!("invalid JSON in {path}: {error}"))
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        usage();
        return ExitCode::from(2);
    }
    match args[0].as_str() {
        "keygen" => {
            let (seed, public) = signing::keygen();
            println!("{}", json!({"private": signing::to_hex(&seed), "public": signing::to_hex(&public)}));
            ExitCode::SUCCESS
        }
        "digest" => match args.get(1) {
            Some(path) => match read_value(path) {
                Ok(value) => {
                    println!("{}", digest(&value));
                    ExitCode::SUCCESS
                }
                Err(message) => {
                    eprintln!("{message}");
                    ExitCode::from(1)
                }
            },
            None => {
                usage();
                ExitCode::from(2)
            }
        },
        "canon" => match args.get(1) {
            Some(path) => match read_value(path) {
                Ok(value) => {
                    let bytes = canonical_bytes(&value);
                    match std::io::stdout().write_all(&bytes) {
                        Ok(()) => ExitCode::SUCCESS,
                        Err(error) => {
                            eprintln!("cannot write: {error}");
                            ExitCode::from(1)
                        }
                    }
                }
                Err(message) => {
                    eprintln!("{message}");
                    ExitCode::from(1)
                }
            },
            None => {
                usage();
                ExitCode::from(2)
            }
        },
        "resolve" => match args.get(1) {
            Some(path) => match read_value(path) {
                Ok(value) => {
                    let a = match precedence::side_from_json(&value["a"]) {
                        Some(side) => side,
                        None => {
                            eprintln!("resolve: the case needs a and b with module, atom, jurisdiction and instrument");
                            return ExitCode::from(1);
                        }
                    };
                    let b = match precedence::side_from_json(&value["b"]) {
                        Some(side) => side,
                        None => {
                            eprintln!("resolve: the case needs a and b with module, atom, jurisdiction and instrument");
                            return ExitCode::from(1);
                        }
                    };
                    match precedence::resolve(&a, &b) {
                        Some(resolution) => println!(
                            "{}",
                            json!({"rule": resolution.rule, "winner": resolution.winner, "basis": resolution.basis})
                        ),
                        None => println!("null"),
                    }
                    ExitCode::SUCCESS
                }
                Err(message) => {
                    eprintln!("{message}");
                    ExitCode::from(1)
                }
            },
            None => {
                usage();
                ExitCode::from(2)
            }
        },
        "wat" => {
            if args.len() != 3 {
                usage();
                return ExitCode::from(2);
            }
            let text = match std::fs::read_to_string(&args[1]) {
                Ok(text) => text,
                Err(error) => {
                    eprintln!("cannot read {}: {error}", args[1]);
                    return ExitCode::from(1);
                }
            };
            match wat::parse_str(&text) {
                Ok(bytes) => match std::fs::write(&args[2], bytes) {
                    Ok(()) => ExitCode::SUCCESS,
                    Err(error) => {
                        eprintln!("cannot write {}: {error}", args[2]);
                        ExitCode::from(1)
                    }
                },
                Err(error) => {
                    eprintln!("invalid wat: {error}");
                    ExitCode::from(1)
                }
            }
        }
        "sandbox" => {
            if args.len() != 4 {
                usage();
                return ExitCode::from(2);
            }
            let wasm = match std::fs::read(&args[1]) {
                Ok(bytes) => bytes,
                Err(error) => {
                    eprintln!("cannot read {}: {error}", args[1]);
                    return ExitCode::from(1);
                }
            };
            let left = match args[2].parse::<i32>().ok().and_then(deontic_from_code) {
                Some(deontic) => deontic,
                None => {
                    eprintln!("sandbox: the first code must be 0..4");
                    return ExitCode::from(2);
                }
            };
            let right = match args[3].parse::<i32>().ok().and_then(deontic_from_code) {
                Some(deontic) => deontic,
                None => {
                    eprintln!("sandbox: the second code must be 0..4");
                    return ExitCode::from(2);
                }
            };
            match sandbox::Sandbox::new(&wasm).and_then(|instance| instance.run(left, right)) {
                Ok((code, fuel)) => {
                    println!("{}", json!({"verdict": sandbox::verdict_name(code), "fuel": fuel}));
                    ExitCode::SUCCESS
                }
                Err(error) => {
                    eprintln!("sandbox: {error}");
                    ExitCode::from(1)
                }
            }
        }
        "sign" => {
            if args.len() != 3 {
                usage();
                return ExitCode::from(2);
            }
            let seed = match signing::seed_from_hex(&args[1]) {
                Some(seed) => seed,
                None => {
                    eprintln!("sign: the seed must be 64 hex characters");
                    return ExitCode::from(2);
                }
            };
            match read_value(&args[2]) {
                Ok(value) => {
                    let signature = signing::sign(&seed, &canonical_bytes(&value));
                    println!("{}", signing::to_hex(&signature));
                    ExitCode::SUCCESS
                }
                Err(message) => {
                    eprintln!("{message}");
                    ExitCode::from(1)
                }
            }
        }
        "verify" => {
            if args.len() != 4 {
                usage();
                return ExitCode::from(2);
            }
            let public = match signing::public_from_hex(&args[1]) {
                Some(public) => public,
                None => {
                    eprintln!("verify: the public key must be 64 hex characters");
                    return ExitCode::from(2);
                }
            };
            let signature = match signing::signature_from_hex(&args[3]) {
                Some(signature) => signature,
                None => {
                    eprintln!("verify: the signature must be 128 hex characters");
                    return ExitCode::from(2);
                }
            };
            match read_value(&args[2]) {
                Ok(value) => {
                    if signing::verify(&public, &canonical_bytes(&value), &signature) {
                        println!("ok");
                        ExitCode::SUCCESS
                    } else {
                        println!("invalid");
                        ExitCode::from(1)
                    }
                }
                Err(message) => {
                    eprintln!("{message}");
                    ExitCode::from(1)
                }
            }
        }
        other => {
            eprintln!("unknown command {other}");
            usage();
            ExitCode::from(2)
        }
    }
}
