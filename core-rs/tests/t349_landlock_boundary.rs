//! T-349 / F-AUD-2: core-rs only probes Landlock ABI; it does not apply a
//! ruleset. These static source checks guard the honest boundary statement
//! from drifting into a false "Landlock enforced" claim.

fn without_line_comments(source: &str) -> String {
    source
        .lines()
        .map(|line| line.split("//").next().unwrap_or(""))
        .collect::<Vec<_>>()
        .join("\n")
}

fn landlock_application_hits(source: &str) -> Vec<&'static str> {
    let code = without_line_comments(source);
    [
        "landlock_add_rule",
        "landlock_restrict_self",
        "LANDLOCK_RULE_",
        "LANDLOCK_ACCESS_",
        "SYS_LANDLOCK_ADD_RULE",
        "SYS_LANDLOCK_RESTRICT_SELF",
    ]
    .into_iter()
    .filter(|needle| code.contains(needle))
    .collect()
}

#[test]
fn t349_core_rs_landlock_is_version_probe_only_not_enforcement() {
    let main = without_line_comments(include_str!("../src/main.rs"));
    let sandbox = without_line_comments(include_str!("../src/sandbox.rs"));
    let lib = include_str!("../src/lib.rs");

    assert!(main.contains("fn landlock_abi()"));
    assert!(main.contains("VERSION_FLAG"));
    assert!(main.contains("std::ptr::null::<libc::c_void>()"));
    assert!(main.contains("landlock ABI:"), "runtime probe print is still present");
    assert!(landlock_application_hits(&main).is_empty());
    assert!(landlock_application_hits(&sandbox).is_empty());
    assert!(
        sandbox.contains("PR_SET_NO_NEW_PRIVS") && sandbox.contains("PR_SET_SECCOMP"),
        "seccomp-BPF socket rule is the active socket layer"
    );
    assert!(lib.contains("NOT-CLAIMED NC-030"));
    assert!(lib.contains("does NOT apply a Landlock ruleset"));
}

#[test]
fn t349_negative_control_application_token_is_caught() {
    // A planted restrict_self/add_rule call must be flagged, so this check
    // cannot silently pass if a real Landlock ruleset is added later.
    let planted_restrict = "unsafe { landlock_restrict_self(ruleset_fd, 0); }";
    let planted_add = "unsafe { landlock_add_rule(ruleset_fd, 1, &rule, 0); }";
    assert_eq!(landlock_application_hits(planted_restrict), vec!["landlock_restrict_self"]);
    assert_eq!(landlock_application_hits(planted_add), vec!["landlock_add_rule"]);
    // A comment mentioning the names is not an implementation call.
    assert!(landlock_application_hits("// landlock_add_rule is not used\nfn probe() {}").is_empty());
}

#[test]
fn t349_not_claimed_states_the_boundary_and_actual_layers() {
    let not_claimed = include_str!("../../NOT-CLAIMED.md");
    let row = not_claimed
        .lines()
        .find(|line| line.starts_with("| `NC-030` |"))
        .expect("NC-030 row must exist in NOT-CLAIMED.md");
    assert!(row.contains("Landlock НЕ применяется"));
    assert!(row.contains("landlock_create_ruleset(NULL, 0, VERSION_FLAG)"));
    assert!(row.contains("openat2"));
    assert!(row.contains("seccomp-BPF"));
    assert!(row.contains("landlock_add_rule"));
    assert!(row.contains("landlock_restrict_self"));
}

#[test]
fn t401_architecture_states_probe_only_and_actual_boundary() {
    let arch = include_str!("../../docs/ARCHITECTURE.md");
    assert!(arch.contains("Landlock только проверяется, не применяется"));
    assert!(arch.contains("landlock_restrict_self"));
    assert!(arch.contains("landlock_add_rule"));
    assert!(arch.contains("openat2"));
    assert!(arch.contains("RESOLVE_BENEATH"));
    assert!(arch.contains("seccomp-BPF"));
    assert!(arch.contains("PR_SET_NO_NEW_PRIVS"));
    assert!(arch.contains("verified-on"));
    assert!(arch.contains("Windows-uid"));
    assert!(arch.contains("WSL-root"));
    assert!(!arch.contains("namespaces, cgroups, Landlock и seccomp"));
}

#[test]
fn t401_boundary_claims_carry_verified_on_and_existing_evidence() {
    let raw = include_str!("../../lab/boundary-claims.json");
    let data: serde_json::Value = serde_json::from_str(raw).expect("boundary claims JSON");
    assert_eq!(data["schema"], "herness.boundary-claims.r1");
    let claims = data["claims"].as_array().expect("claims array");
    assert!(!claims.is_empty());
    for claim in claims {
        let id = claim["id"].as_str().unwrap_or("?");
        let values = claim["verified-on"].as_array().unwrap_or_else(|| panic!("{id}: verified-on missing"));
        assert!(!values.is_empty(), "{id}: verified-on empty");
        for value in values {
            assert!(["WSL-root", "Windows-uid", "CI-Linux"].contains(&value.as_str().unwrap_or("")),
                    "{id}: unknown verified-on {value}");
        }
        let evidence = claim["evidence"].as_array().unwrap_or_else(|| panic!("{id}: evidence missing"));
        assert!(!evidence.is_empty(), "{id}: evidence empty");
        for reference in evidence {
            let rel = reference.as_str().unwrap_or("");
            assert!(
                std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("..").join(rel).is_file(),
                "{id}: evidence not found {rel}"
            );
        }
    }
}
