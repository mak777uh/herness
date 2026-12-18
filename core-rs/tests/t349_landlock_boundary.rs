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
