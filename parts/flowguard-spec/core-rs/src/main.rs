//! fg-core — the verifying core (ADR-0017).
//!
//! `fg-core verify --bundle <dir> [--trusted-keys k1 k2] [--expect-target commit] [--expect-address hex]`
//! prints the verdict as JSON and exits 0 only when the artifact is `SIGNED_AND_CONSISTENT`. It consumes a
//! bundle and nothing else: no database, no repository.
//!
//! Two anchors exist because a bundle that agrees with itself proves nothing about the question the caller
//! asked. `--trusted-keys` says whose signatures count, `--expect-target` says which state of the repository
//! is under review, `--expect-address` says which artifact was reviewed. Without the last one, a correctly
//! re-signed bundle about a different commit passes whatever it claims (E-M9 D-2); without the third, a
//! different artifact that is internally consistent passes as well.

mod bundle;
mod canonical;
mod claim;
mod levels;
mod report;

use serde_json::json;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::ExitCode;

struct Refusal {
    code: &'static str,
    subject: String,
    expected: String,
    observed: String,
}

fn read_json(path: &Path) -> Result<serde_json::Value, String> {
    let text = fs::read_to_string(path).map_err(|e| format!("cannot read {}: {e}", path.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{} is not JSON: {e}", path.display()))
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("report") => {
            let mut dir: Option<PathBuf> = None;
            let mut out: Option<PathBuf> = None;
            let mut i = 1;
            while i < args.len() {
                match args[i].as_str() {
                    "--bundle" => { dir = args.get(i + 1).map(PathBuf::from); i += 2; }
                    "--out" => { out = args.get(i + 1).map(PathBuf::from); i += 2; }
                    other => { eprintln!("unknown argument: {other}"); return ExitCode::from(2); }
                }
            }
            return match (dir, out) {
                (Some(d), Some(o)) => match report::read_bundle(&d) {
                    Ok(inp) => {
                        let page = report::render(&inp);
                        match std::fs::write(&o, page.as_bytes()) {
                            Ok(_) => { println!("wrote {} ({} bytes)", o.display(), page.len()); ExitCode::SUCCESS }
                            Err(e) => { eprintln!("cannot write {}: {e}", o.display()); ExitCode::from(2) }
                        }
                    }
                    Err(e) => { eprintln!("{e}"); ExitCode::from(2) }
                },
                _ => { eprintln!("usage: fg-core report --bundle <dir> --out <file.html>"); ExitCode::from(2) }
            };
        }
        Some("verify") => {}
        Some("verify-claim") => {
            let mut claim: Option<PathBuf> = None;
            let mut inventory: Option<PathBuf> = None;
            let mut report: Option<PathBuf> = None;
            let mut i = 1;
            while i < args.len() {
                match args[i].as_str() {
                    "--claim" => {
                        claim = args.get(i + 1).map(PathBuf::from);
                        i += 2;
                    }
                    "--inventory" => {
                        inventory = args.get(i + 1).map(PathBuf::from);
                        i += 2;
                    }
                    "--report" => {
                        report = args.get(i + 1).map(PathBuf::from);
                        i += 2;
                    }
                    other => {
                        eprintln!("unknown argument: {other}");
                        return ExitCode::from(2);
                    }
                }
            }
            return match (claim, inventory) {
                (Some(c), Some(i)) => verify_claim_cmd(&c, &i, report.as_deref()),
                _ => {
                    eprintln!("usage: fg-core verify-claim --claim c.json --inventory i.json [--report r.json]");
                    ExitCode::from(2)
                }
            };
        }
        _ => {
            eprintln!("usage: fg-core verify --bundle <dir> [--trusted-keys k1 k2]");
            eprintln!("                         [--expect-target <commit>] [--expect-address <hex>]");
            eprintln!("                         [--as-of <YYYY-MM-DD>]");
            eprintln!("       fg-core verify-claim --claim c.json --inventory i.json [--report r.json]");
            eprintln!("       fg-core report --bundle <dir> --out <file.html>");
            return ExitCode::from(2);
        }
    }
    let mut dir: Option<PathBuf> = None;
    let mut trusted: Vec<PathBuf> = Vec::new();
    let mut expect_target: Option<String> = None;
    let mut expect_address: Option<String> = None;
    let mut as_of: Option<String> = None;
    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--bundle" => {
                dir = args.get(i + 1).map(PathBuf::from);
                i += 2;
            }
            "--expect-target" => {
                expect_target = args.get(i + 1).cloned();
                i += 2;
            }
            "--expect-address" => {
                expect_address = args.get(i + 1).cloned();
                i += 2;
            }
            "--as-of" => {
                as_of = args.get(i + 1).cloned();
                i += 2;
            }
            "--trusted-keys" => {
                i += 1;
                while i < args.len() && !args[i].starts_with("--") {
                    trusted.push(PathBuf::from(&args[i]));
                    i += 1;
                }
            }
            other => {
                eprintln!("unknown argument: {other}");
                return ExitCode::from(2);
            }
        }
    }
    match dir {
        Some(d) => {
            let anchors = Anchors {
                trusted_keys: !trusted.is_empty(),
                expect_target: expect_target.clone(),
                expect_address: expect_address.clone(),
                as_of: as_of.clone(),
            };
            verify(&d, &trusted, &anchors)
        }
        None => {
            eprintln!("usage: fg-core verify --bundle <dir> [--trusted-keys k1 k2]");
            ExitCode::from(2)
        }
    }
}

/// What the caller anchored the question to. Every field is optional and each one is reported in the output,
/// so a reader can tell "internally consistent" from "consistent with the key and target I named" (ADR-0010).
struct Anchors {
    trusted_keys: bool,
    expect_target: Option<String>,
    expect_address: Option<String>,
    as_of: Option<String>,
}

impl Anchors {
    fn as_json(&self) -> serde_json::Value {
        json!({
            "trusted_keys": self.trusted_keys,
            "expect_target": self.expect_target.is_some(),
            "expect_address": self.expect_address.is_some(),
            "as_of": self.as_of.clone(),
            "anchored": self.trusted_keys && self.expect_target.is_some(),
        })
    }
}



/// The role table of `fixtures/sample-bundle/README.md` §8, as code: what each role must carry and what its
/// digest covers. It is written here rather than read from `policies/signature-roles.json` because that file
/// does not travel inside a bundle and the page says a verifier must not depend on reading it.
fn role_fields(asserts: &str) -> Option<(&'static [&'static str], &'static [&'static str])> {
    const PROVENANCE_REQ: &[&str] = &["issuer"];
    const PROVENANCE_DIGEST: &[&str] = &["asserts", "issuer"];
    const VERDICT_REQ: &[&str] = &["issuer", "policy_digest"];
    const VERDICT_DIGEST: &[&str] = &["asserts", "issuer", "policy_digest"];
    const ACCEPT_REQ: &[&str] = &["issuer", "accepted_scope", "residual_risk", "valid_until", "statement"];
    const ACCEPT_DIGEST: &[&str] = &["asserts", "issuer", "residual_risk", "valid_until", "statement"];
    match asserts {
        "analysis_provenance" | "process_attestation" => Some((PROVENANCE_REQ, PROVENANCE_DIGEST)),
        "consistency_verdict" => Some((VERDICT_REQ, VERDICT_DIGEST)),
        "risk_acceptance" => Some((ACCEPT_REQ, ACCEPT_DIGEST)),
        _ => None,
    }
}

/// A JSON array of strings as a sorted set, so two orders of the same codes compare equal. `None` when the
/// field is absent or is not an array of strings: absence is a separate refusal, not an empty set.
fn str_set(value: Option<&serde_json::Value>) -> Option<Vec<String>> {
    let arr = value?.as_array()?;
    let mut out: Vec<String> = arr.iter().filter_map(|v| v.as_str()).map(str::to_string).collect();
    out.sort();
    out.dedup();
    Some(out)
}

/// Answer the claim question with the Rust arithmetic. Exit 0 only when the verdict is what the claim
/// asked for or stronger; 1 when the claim was lowered; 2 when the input could not be read.

fn refuse_document(subject: &str, reason: &str) -> ExitCode {
    let doc = json!({
        "verdict": "INVALID",
        "errors": [{"code": "REPORT_BUNDLE_INCONSISTENT", "subject": subject,
                     "expected": "a JSON document", "observed": reason}],
    });
    println!("{}", serde_json::to_string_pretty(&doc).unwrap());
    // docs/37: 2 is "the tool could not read its input". This returned 1, which a caller reads as a refusal
    // about the artifact — blaming the claimant for a typo in the command line.
    ExitCode::from(2)
}

fn verify_claim_cmd(claim_path: &Path, inv_path: &Path, report_path: Option<&Path>) -> ExitCode {
    // A malformed document is a refusal, not a crash: the format page says so, and a caller reading only
    // the exit code must be able to tell a refusal from a broken tool.
    let claim = match read_json(claim_path) {
        Ok(v) => v,
        Err(e) => return refuse_document("claim", &e),
    };
    let inventory = match read_json(inv_path) {
        Ok(v) => v,
        Err(e) => return refuse_document("inventory", &e),
    };
    let report = report_path.and_then(|p| read_json(p).ok());

    let outcome = claim::verify_claim(&claim, &inventory, report.as_ref());
    let doc = json!({
        "verdict": outcome.verdict.as_str(),
        "claimed_level": outcome.claimed.to_string(),
        "computed_coverage": outcome.coverage,
        "distinct_paths": outcome.distinct_paths,
        "db_logic_band": outcome.band,
        "errors": outcome.refusals.iter().map(|r| json!({
            "code": r.code, "subject": r.subject, "expected": r.expected, "observed": r.observed
        })).collect::<Vec<_>>(),
    });
    println!("{}", serde_json::to_string_pretty(&doc).unwrap());

    match &outcome.verdict {
        claim::Verdict::Invalid => ExitCode::from(1),
        claim::Verdict::Level(l) if l.rank() >= outcome.claimed.rank() => ExitCode::SUCCESS,
        claim::Verdict::Level(_) => ExitCode::FAILURE,
    }
}

fn verify(dir: &Path, trusted: &[PathBuf], anchors: &Anchors) -> ExitCode {
    let mut errors: Vec<Refusal> = Vec::new();
    let mut checked: Vec<&str> = Vec::new();
    let mut bindings = serde_json::Map::new();

    macro_rules! refuse {
        ($code:expr, $subject:expr, $expected:expr, $observed:expr) => {
            errors.push(Refusal {
                code: $code,
                subject: $subject.to_string(),
                expected: $expected.to_string(),
                observed: $observed.to_string(),
            })
        };
    }

    // 1. the manifest: 64 lowercase hex and one LF, 65 bytes
    let addr_path = dir.join("manifest.sha256");
    let raw = match fs::read(&addr_path) {
        Ok(b) => b,
        Err(_) => {
            refuse!("MISSING_EVIDENCE", "manifest.sha256", "the bundle address", "absent");
            return finish(None, None, bindings, errors, checked, anchors, json!(null));
        }
    };
    let recorded = String::from_utf8_lossy(&raw).trim().to_string();
    if raw.len() != 65 || raw[64] != b'\n' {
        refuse!(
            "REPORT_BUNDLE_INCONSISTENT",
            "manifest.sha256",
            "64 hex characters and one LF (65 bytes)",
            format!("{} bytes", raw.len())
        );
    }
    checked.push("manifest shape");

    // one shortener for every message in this function: a refusal is read by a person, so it names twelve
    // characters of a digest, not sixty-four
    // one shortener for every message below: a refusal is read by a person, so it names twelve characters
    // of a digest, not sixty-four
    let short = |s: &str| s.chars().take(12).collect::<String>();

    // 2. the address recomputed in canonical form
    let bundle = match read_json(&dir.join("bundle.json")) {
        Ok(v) => v,
        Err(e) => {
            refuse!("REPORT_BUNDLE_INCONSISTENT", "bundle.json", "a JSON document", e);
            return finish(Some(recorded), None, bindings, errors, checked, anchors, json!(null));
        }
    };
    let recomputed = canonical::address_of(&bundle).ok();
    match &recomputed {
        Some(addr) if *addr != recorded => {
            let short = |s: &str| s.chars().take(12).collect::<String>();
            refuse!(
                "REPORT_BUNDLE_INCONSISTENT",
                "manifest.sha256",
                format!("address {}", short(addr)),
                format!("recorded {}", short(&recorded))
            );
        }
        Some(_) => {}
        None => refuse!(
            "REPORT_BUNDLE_INCONSISTENT",
            "bundle.json",
            "a canonicalisable document",
            "canonicalisation failed"
        ),
    }
    checked.push("address");

    // 2b. the artifact the caller pinned. A different bundle that is internally consistent is still not the
    // bundle under review, and without this anchor nothing in the output separates the two.
    if let Some(expected) = &anchors.expect_address {
        if !recorded.eq_ignore_ascii_case(expected) {
            refuse!(
                "ADDRESS_MISMATCH",
                "manifest.sha256",
                format!("address {}", short(expected)),
                format!("recorded {}", short(&recorded))
            );
        }
        checked.push("address anchor");
    }

    // 3. a version this core knows
    let version = bundle.get("bundle_version").and_then(|v| v.as_str()).unwrap_or("");
    if version != "fg-bundle/1" && version != "fg-bundle/2" {
        refuse!(
            "REPORT_BUNDLE_INCONSISTENT",
            "bundle_version",
            "fg-bundle/1 or fg-bundle/2",
            version
        );
    }
    checked.push("bundle_version");

    // 3a. §8b: claim.target_lock.commit equals the inventory's target_lock, and this needs no anchor from the
    // caller — the artifact is meant to be self-checking here. The independent verifier implements it and
    // neither of our cores did (E-M87, open finding 1).
    if let Some(inv_digest) = bundle.get("inventory_digest").and_then(|v| v.as_str()) {
        if let Ok(text) = fs::read_to_string(dir.join("objects").join(inv_digest)) {
            if let Ok(inventory) = serde_json::from_str::<serde_json::Value>(&text) {
                let want = bundle
                    .get("claim")
                    .and_then(|c| c.get("target_lock"))
                    .and_then(|t| t.get("commit"))
                    .and_then(|v| v.as_str())
                    .unwrap_or("");
                let got = inventory.get("target_lock").and_then(|v| v.as_str()).unwrap_or("");
                if !want.is_empty() && !got.is_empty() && want != got {
                    refuse!(
                        "TARGET_MISMATCH",
                        "claim.target_lock",
                        format!("the inventory's target {got}"),
                        format!("the claim's target {want}")
                    );
                }
            }
        }
    }

    // 3b. the repository state the caller is actually looking at, not the one the bundle chose for itself
    if let Some(expected) = &anchors.expect_target {
        let got = bundle
            .get("claim")
            .and_then(|c| c.get("target_lock"))
            .and_then(|t| t.get("commit"))
            .and_then(|v| v.as_str())
            .unwrap_or("");
        if got != expected {
            refuse!(
                "TARGET_MISMATCH",
                "claim.target_lock",
                format!("commit {expected}"),
                format!("commit {got}")
            );
        }
        checked.push("target anchor");
    }

    // 4. objects, in both directions
    let obj_dir = dir.join("objects");
    let declared: Vec<String> = bundle
        .get("objects")
        .and_then(|v| v.as_object())
        .map(|m| m.keys().cloned().collect())
        .unwrap_or_default();
    let present: Vec<String> = match fs::read_dir(&obj_dir) {
        Ok(rd) => rd
            .filter_map(|e| e.ok())
            .map(|e| e.file_name().to_string_lossy().to_string())
            .filter(|n| !n.starts_with('.'))
            .collect(),
        Err(_) => Vec::new(),
    };
    for name in &present {
        if !declared.contains(name) {
            refuse!(
                "REPORT_BUNDLE_INCONSISTENT",
                format!("object {}…", short(name)),
                "declared in the manifest",
                "present but undeclared"
            );
        }
    }
    for digest in &declared {
        if !present.contains(digest) {
            refuse!(
                "MISSING_EVIDENCE",
                format!("object {}…", short(digest)),
                "present on disk",
                "declared but absent"
            );
        }
    }
    // §5: `objects` maps digest -> {bytes, name}, and `bytes` must equal the file's length. The size half
    // of that sentence was never checked, so a truncated payload with an unchanged name passed (M8).
    for digest in &declared {
        let declared_bytes = bundle
            .get("objects")
            .and_then(|v| v.get(digest))
            .and_then(|m| m.get("bytes"))
            .and_then(|b| b.as_u64());
        let raw_bytes = bundle
            .get("objects")
            .and_then(|v| v.get(digest))
            .and_then(|m| m.get("bytes"));
        if let Some(value) = raw_bytes {
            if value.as_u64().is_none() {
                refuse!(
                    "REPORT_BUNDLE_INCONSISTENT",
                    format!("object {}…", short(digest)),
                    "an integer byte count",
                    value.to_string()
                );
            }
        }
        if let (Some(declared_bytes), Ok(meta)) = (declared_bytes, fs::metadata(obj_dir.join(digest))) {
            if meta.len() != declared_bytes {
                refuse!(
                    "REPORT_BUNDLE_INCONSISTENT",
                    format!("object {}…", short(digest)),
                    format!("{declared_bytes} bytes, as declared"),
                    format!("{} bytes on disk", meta.len())
                );
            }
        }
    }
    // an object must hash to its own name: presence is not integrity
    for digest in &declared {
        let path = obj_dir.join(digest);
        if let Ok(bytes) = fs::read(&path) {
            let actual = canonical::sha256_hex(&bytes);
            if actual != *digest {
                refuse!(
                    "REPORT_BUNDLE_INCONSISTENT",
                    format!("object {}…", short(digest)),
                    "a file that hashes to its own name",
                    format!("hashes to {}…", short(&actual))
                );
            }
        }
    }
    // §5: "subjects.<name>.sha256 and inventory_digest must both be keys in objects." The Rust core checked
    // neither, so a bundle could certify a payload it does not carry (cross-family attack, 2026-11-03).
    if let Some(subjects) = bundle.get("subjects").and_then(|v| v.as_object()) {
        for (name, sub) in subjects {
            let digest = sub.get("sha256").and_then(|v| v.as_str()).unwrap_or("");
            if !declared.iter().any(|d| d == digest) {
                refuse!(
                    "MISSING_EVIDENCE",
                    format!("subject {name}"),
                    "digest listed in objects",
                    "digest not listed"
                );
            }
        }
    }
    if let Some(inv) = bundle.get("inventory_digest").and_then(|v| v.as_str()) {
        if !declared.iter().any(|d| d == inv) {
            refuse!(
                "MISSING_EVIDENCE",
                "inventory_digest",
                "a digest listed in objects",
                &inv.chars().take(20).collect::<String>()
            );
        }
    }
    checked.push("objects");

    // 5. signatures, and which message form each used
    let sig_dir = dir.join("signatures");
    let mut sigs: Vec<String> = match fs::read_dir(&sig_dir) {
        Ok(rd) => rd
            .filter_map(|e| e.ok())
            .map(|e| e.file_name().to_string_lossy().to_string())
            .filter(|n| n.ends_with(".sig"))
            .collect(),
        Err(_) => Vec::new(),
    };
    sigs.sort();
    // a role without a signature is a claim about a party that nobody signed
    if let Ok(rd) = fs::read_dir(&sig_dir) {
        for entry in rd.filter_map(|e| e.ok()) {
            let name = entry.file_name().to_string_lossy().to_string();
            if let Some(signer) = name.strip_suffix(".role") {
                if !sigs.iter().any(|s| s == &format!("{signer}.sig")) {
                    refuse!(
                        "SIGNATURE_ROLE_UNKNOWN",
                        format!("role {signer}"),
                        "a .sig by the party asserting this role",
                        "unsigned role: nobody signed this assertion"
                    );
                }
            }
        }
    }
    if sigs.is_empty() {
        refuse!("MISSING_EVIDENCE", "signatures", "at least one signature", "none");
    }
    // (signer, asserts, raw public key bytes) — identity is the key, not the PEM text (§6b). Comparing the
    // text let one party be two by re-wrapping its own key, and the negative control passed because the
    // files happened to be byte-identical (cross-family attack, 2026-11-03).
    let mut role_asserts: Vec<(String, String, Vec<u8>)> = Vec::new();
    for sig_file in &sigs {
        let signer = sig_file.trim_end_matches(".sig").to_string();
        let pub_pem = match fs::read_to_string(sig_dir.join(format!("{signer}.pub"))) {
            Ok(s) => s,
            Err(_) => {
                refuse!(
                    "MISSING_EVIDENCE",
                    format!("signature {signer}"),
                    "a .pub beside the signature",
                    "absent"
                );
                continue;
            }
        };
        if !trusted.is_empty()
            && !trusted.iter().any(|k| {
                fs::read_to_string(k)
                    .map(|t| t.trim() == pub_pem.trim())
                    .unwrap_or(false)
            })
        {
            refuse!(
                "POLICY_UNTRUSTED",
                format!("signature {signer}"),
                "a key from the trusted set",
                "key is not trusted"
            );
            continue;
        }
        let role = fs::read_to_string(sig_dir.join(format!("{signer}.role")))
            .ok()
            .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok());
        let sig_raw = match fs::read_to_string(sig_dir.join(sig_file)) {
            Ok(s) => s,
            Err(_) => continue,
        };
        let key = match bundle::public_key_from_pem(&pub_pem) {
            Ok(k) => k,
            Err(e) => {
                refuse!("MISSING_EVIDENCE", format!("signature {signer}"), "a public key", e);
                continue;
            }
        };
        let sig = match bundle::signature_from_base64(&sig_raw) {
            Ok(s) => s,
            Err(e) => {
                refuse!("MISSING_EVIDENCE", format!("signature {signer}"), "a signature", e);
                continue;
            }
        };
        match bundle::verify_binding(&recorded, &key, &sig, role.as_ref()) {
            None => refuse!(
                "MISSING_EVIDENCE",
                format!("signature {signer}"),
                "a valid signature",
                "verification failed"
            ),
            Some(binding) => {
                bindings.insert(signer.clone(), json!(binding.as_str()));
                if let Some(role) = &role {
                    let asserts = role.get("asserts").and_then(|v| v.as_str()).unwrap_or("");
                    let raw_key = bundle::public_key_from_pem(&pub_pem)
                        .map(|k| k.to_bytes().to_vec())
                        .unwrap_or_default();
                    role_asserts.push((signer.clone(), asserts.to_string(), raw_key));
                    if asserts == "liability_agreement" {
                        refuse!(
                            "LIABILITY_NOT_A_ROLE",
                            format!("role {signer}"),
                            "no liability role",
                            "liability_agreement"
                        );
                    }
                    match role_fields(asserts) {
                        None => refuse!(
                            "SIGNATURE_ROLE_UNKNOWN",
                            format!("role {signer}"),
                            "one of: analysis_provenance, process_attestation, consistency_verdict, risk_acceptance",
                            asserts
                        ),
                        Some((required, allowed)) => {
                            // §8 of the fixture page: the stem names the party everywhere else, so a
                            // document whose issuer disagrees with its own file name is ambiguous about
                            // who asserted it. The page promised this and no core checked it (M8).
                            if let Some(issuer) = role.get("issuer").and_then(|v| v.as_str()) {
                                if issuer != signer {
                                    refuse!(
                                        "SIGNATURE_ROLE_UNKNOWN",
                                        format!("role {signer}"),
                                        format!("issuer = {signer} (the file stem)"),
                                        issuer
                                    );
                                }
                            }
                            // §4: a key the role does not list is refused, not silently covered by the
                            // digest — otherwise the digest covers text nobody has a rule for.
                            if let Some(obj) = role.as_object() {
                                for key in obj.keys() {
                                    if key != "accepted_scope" && !allowed.contains(&key.as_str()) {
                                        refuse!(
                                            "REPORT_BUNDLE_INCONSISTENT",
                                            format!("role {signer}"),
                                            format!("a key §8 allows for {asserts}: {}", allowed.join(", ")),
                                            format!("unlisted key {key}")
                                        );
                                    }
                                }
                            }
                            // §3: an address-only signature "cannot assert a role at all ... is never
                            // sufficient for consistency_verdict or risk_acceptance". Only the acceptance
                            // half was enforced here.
                            if matches!(asserts, "consistency_verdict" | "risk_acceptance")
                                && binding == bundle::Binding::V1Address
                            {
                                refuse!(
                                    if asserts == "risk_acceptance" {
                                        "RISK_ACCEPTANCE_INCOMPLETE"
                                    } else {
                                        "MISSING_EVIDENCE"
                                    },
                                    format!("role {signer}"),
                                    "a signature covering the role's terms",
                                    "bound to the address alone"
                                );
                            }
                            for field in required {
                                if *field == "accepted_scope" {
                                    let scope = role.get("accepted_scope").and_then(|v| v.as_str());
                                    if scope != Some(recorded.as_str()) {
                                        refuse!(
                                            "RISK_ACCEPTANCE_INCOMPLETE",
                                            format!("role {signer}"),
                                            "accepted_scope equal to the address",
                                            scope.unwrap_or("absent")
                                        );
                                    }
                                    continue;
                                }
                                // §6b: a risk_acceptance missing a field is incomplete. `get` returns
                                // Some(Null) for JSON null, so an explicit null passed as "present" and the
                                // §8b set comparison was then skipped — absent-vs-null type confusion.
                                if role.get(*field).map(|v| v.is_null()).unwrap_or(true) {
                                    refuse!(
                                        if asserts == "risk_acceptance" {
                                            "RISK_ACCEPTANCE_INCOMPLETE"
                                        } else {
                                            "MISSING_EVIDENCE"
                                        },
                                        format!("role {signer}"),
                                        *field,
                                        "absent"
                                    );
                                }
                            }
                            // §8b: the acceptance's residual_risk is the claim's not_claimed set, as
                            // sets. A subset is not a match: an acceptance that drops a non-claim
                            // accepts less than the artifact says it accepts.
                            if asserts == "risk_acceptance" {
                                // A string "NC-01, NC-02" is not a set of codes: `str_set` returned None
                                // and the comparison vanished, so a wrong type deleted the check instead of
                                // triggering it (E-M87, open finding 2).
                                if let Some(value) = role.get("residual_risk") {
                                    if !value.is_null() && value.as_array().is_none() {
                                        refuse!(
                                            "RISK_ACCEPTANCE_INCOMPLETE",
                                            format!("role {signer}"),
                                            "residual_risk as a list of NC codes",
                                            value.to_string()
                                        );
                                    }
                                }
                                let stated = str_set(role.get("residual_risk"));
                                let claimed = str_set(bundle.get("claim").and_then(|c| c.get("not_claimed")));
                                if let (Some(stated), Some(claimed)) = (stated, claimed) {
                                    if stated != claimed {
                                        refuse!(
                                            "RISK_ACCEPTANCE_INCOMPLETE",
                                            format!("role {signer}"),
                                            format!("residual_risk = the claim's not_claimed set {claimed:?}"),
                                            format!("{stated:?}")
                                        );
                                    }
                                }
                                if binding == bundle::Binding::V1Address {
                                    refuse!(
                                        "RISK_ACCEPTANCE_INCOMPLETE",
                                        format!("role {signer}"),
                                        "a signature covering the role's terms",
                                        "bound to the address alone"
                                    );
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    checked.push("signatures and roles");

    // 6. separation of duties, by public-key bytes
    for (v_signer, v_asserts, v_pem) in &role_asserts {
        for (a_signer, a_asserts, a_pem) in &role_asserts {
            if v_asserts == "consistency_verdict"
                && a_asserts == "risk_acceptance"
                && !v_pem.is_empty()
                && v_pem == a_pem
            {
                refuse!(
                    "SEPARATION_OF_DUTIES_VIOLATED",
                    format!("roles {v_signer} and {a_signer}"),
                    "a different key from the verdict holder",
                    "the same public key holds both"
                );
            }
        }
    }
    checked.push("separation of duties");

    // §3: "A claim that declares PROVEN or SCOPED_ASSURANCE must be signed by a consistency_verdict holder."
    // Nothing read claim.declared_level during verification, so the strongest level could ride on a
    // provenance signature alone (cross-family attack, 2026-11-03).
    let level = bundle
        .get("claim")
        .and_then(|c| c.get("declared_level"))
        .and_then(|v| v.as_str())
        .unwrap_or("");
    if matches!(level, "PROVEN" | "SCOPED_ASSURANCE")
        && !role_asserts.iter().any(|(_, asserts, _)| asserts == "consistency_verdict")
    {
        refuse!(
            "MISSING_EVIDENCE",
            "claim.declared_level",
            format!("a consistency_verdict signature for a claim of {level}"),
            "no consistency_verdict holder signed this bundle"
        );
    }

    // 7. the acceptance's expiry (M10). Decorative until now: create wrote a date, verify never compared it
    // with anything. The clock is consulted only when the caller names the date they rely on — a verdict that
    // changes with the calendar cannot be reproduced, and reproducibility is what this artifact is for.
    let mut acceptance = json!({"valid_until": serde_json::Value::Null, "checked": false,
                                "as_of": serde_json::Value::Null});
    if let Ok(rd) = fs::read_dir(&sig_dir) {
        for entry in rd.filter_map(|e| e.ok()) {
            let name = entry.file_name().to_string_lossy().to_string();
            let Some(stem) = name.strip_suffix(".role") else { continue };
            let Ok(text) = fs::read_to_string(entry.path()) else { continue };
            let Ok(doc) = serde_json::from_str::<serde_json::Value>(&text) else { continue };
            if doc.get("asserts").and_then(|v| v.as_str()) != Some("risk_acceptance") {
                continue;
            }
            let valid_until = doc.get("valid_until").and_then(|v| v.as_str());
            acceptance["valid_until"] = json!(valid_until);
            if let Some(as_of) = &anchors.as_of {
                acceptance["checked"] = json!(true);
                acceptance["as_of"] = json!(as_of);
                match valid_until {
                    Some(v) if v.len() == 10 => {
                        if v < as_of.as_str() {
                            errors.push(Refusal {
                                code: "ACCEPTANCE_EXPIRED",
                                subject: format!("role {stem}"),
                                expected: format!("an acceptance valid on {as_of}"),
                                observed: format!("expired {v}"),
                            });
                        }
                    }
                    _ => errors.push(Refusal {
                        code: "RISK_ACCEPTANCE_INCOMPLETE",
                        subject: format!("role {stem}"),
                        expected: "valid_until as YYYY-MM-DD".to_string(),
                        observed: format!("{valid_until:?}"),
                    }),
                }
            }
            break;
        }
    }

    finish(Some(recorded), recomputed, bindings, errors, checked, anchors, acceptance)
}

fn finish(
    recorded: Option<String>,
    recomputed: Option<String>,
    bindings: serde_json::Map<String, serde_json::Value>,
    errors: Vec<Refusal>,
    checked: Vec<&str>,
    anchors: &Anchors,
    acceptance: serde_json::Value,
) -> ExitCode {
    let verdict = if errors.is_empty() {
        "SIGNED_AND_CONSISTENT"
    } else {
        "INVALID"
    };
    // docs/37: "At most three errors per response, in the first blocking ring. A wall of forty refusals is a
    // refusal to communicate." The Rust core printed every one of them.
    // docs/37: three errors "in the first blocking ring". Insertion order made a signature that fails
    // because the address changed push the actual cause out of the window.
    const BLOCKING: [&str; 6] = [
        "TARGET_MISMATCH", "REPORT_BUNDLE_INCONSISTENT", "POLICY_UNTRUSTED",
        "SEPARATION_OF_DUTIES_VIOLATED", "LIABILITY_NOT_A_ROLE", "ACCEPTANCE_EXPIRED",
    ];
    let mut ordered: Vec<&Refusal> = errors.iter().collect();
    ordered.sort_by_key(|r| if BLOCKING.contains(&r.code) { 0 } else { 1 });
    let reported: Vec<&Refusal> = ordered.into_iter().take(3).collect();
    let doc = json!({
        "verdict": verdict,
        "address": {
            "recorded": recorded.clone().unwrap_or_default(),
            "recomputed": recomputed.clone().unwrap_or_default(),
            "match": recorded.is_some() && recorded == recomputed,
        },
        "anchors": anchors.as_json(),
        "acceptance": acceptance,
        "signature_binding": bindings,
        "errors": reported.iter().map(|e| json!({
            "code": e.code, "subject": e.subject, "expected": e.expected, "observed": e.observed
        })).collect::<Vec<_>>(),
        "checked": checked,
    });
    println!("{}", serde_json::to_string_pretty(&doc).unwrap());
    if errors.is_empty() {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    }
}
