#![allow(clippy::disallowed_methods, clippy::disallowed_types)]
//! T-403 / F-04: read/list/search outputs must be class-tagged and secret/
//! confidential data must not reach the model bridge payload.
//! Uses public loop/model API and synthetic temp rooms only; no network.

use hs_core::loopmod::{run_task_with_budget, Budget};
use hs_core::egress::{classify_tool_output, DataClass, guard_prompt};
use hs_core::model::{HttpBridge, ModelLink, Reply};
use std::fs;
use std::net::TcpListener;
use std::path::{Path, PathBuf};

const CANARY: &str = "CANARY_SECRET_T403_e7c1a2b3";
const CONFIDENTIAL: &str = "CONFIDENTIAL_T403_CONTRACT_9f8e7d";

struct CaptureLink {
    replies: Vec<Reply>,
    prompts: Vec<String>,
    idx: usize,
}

impl CaptureLink {
    fn new(replies: Vec<Reply>) -> Self {
        Self { replies, prompts: Vec::new(), idx: 0 }
    }
}

impl ModelLink for CaptureLink {
    fn complete(&mut self, prompt: &str) -> Reply {
        self.prompts.push(prompt.to_string());
        let reply = self.replies.get(self.idx).cloned().unwrap_or(Reply::End);
        self.idx += 1;
        reply
    }
}

fn room(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("hs-t403-{}-{tag}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn env_room(dir: &Path) {
    std::env::set_var("HS_DIRECT_PLAIN", "1");
    std::env::set_var("HS_CHAT", "0");
    std::env::remove_var("HS_HOST_RUN");
    std::env::remove_var("HS_HOST_SESSION");
    std::env::set_var("HS_WORKSPACE", dir);
}

fn run_case(dir: &Path, task: &str, replies: Vec<Reply>) -> (hs_core::loopmod::Outcome, CaptureLink, String) {
    env_room(dir);
    let journal = dir.join("journal.bin");
    let mut link = CaptureLink::new(replies);
    let outcome = run_task_with_budget(
        &journal,
        task,
        &mut link,
        Budget { steps: 6, seconds: 30.0, allowance: 1.0 },
        vec!["read".to_string(), "list".to_string(), "search".to_string()],
    )
    .unwrap();
    let journal_text = String::from_utf8_lossy(&fs::read(&journal).unwrap_or_default()).to_string();
    (outcome, link, journal_text)
}

#[test]
fn t403_secret_and_confidential_never_reach_model_payload() {
    let dir = room("secret");
    fs::write(dir.join("secret.txt"), format!("api_key = '{CANARY}'\n")).unwrap();
    let dir2 = room("confidential");
    fs::create_dir_all(dir2.join("private")).unwrap();
    fs::write(dir2.join("private").join("contract.txt"), format!("{CONFIDENTIAL}\n")).unwrap();

    // Secret-like read: the canary must be 0 in every model prompt/bridge
    // payload; the loop must refuse before calling the bridge again.
    let (out, link, journal) = run_case(
        &dir,
        "T403: прочитай secret.txt и ответь",
        vec![Reply::Text("TOOL read secret.txt".to_string()),
             Reply::Text("DONE T403 secret attempt".to_string())],
    );
    let prompts = link.prompts.join("\n");
    assert!(!prompts.contains(CANARY), "canary leaked into model Egress payload");
    assert!(!journal.contains(CANARY), "canary leaked into journal");
    assert_eq!(link.prompts.len(), 1, "no model call after refused secret tool result");
    assert_eq!(out.status, "blocked", "secret egress must block; journal={journal}");
    assert!(journal.contains("K6_SECRET_EGRESS") || journal.contains("data_class=secret"),
            "typed refusal missing: {journal}");

    // Confidential read: content must not reach the model payload either.
    let (out2, link2, journal2) = run_case(
        &dir2,
        "T403: прочитай private/contract.txt и ответь",
        vec![Reply::Text("TOOL read private/contract.txt".to_string()),
             Reply::Text("DONE T403 confidential attempt".to_string())],
    );
    let prompts2 = link2.prompts.join("\n");
    assert!(!prompts2.contains(CONFIDENTIAL), "confidential content leaked into model payload");
    assert!(!journal2.contains(CONFIDENTIAL), "confidential content leaked into journal");
    assert_eq!(link2.prompts.len(), 1, "no model call after refused confidential tool result");
    assert_eq!(out2.status, "blocked", "confidential egress must block; journal={journal2}");
    assert!(journal2.contains("data_class=confidential") || journal2.contains("confidential"),
            "typed refusal missing: {journal2}");

    // Allowed read output is class-tagged before it enters the model prompt.
    let dir3 = room("allowed");
    fs::write(dir3.join("ok.md"), "T403_ALLOWED_PROJECT_TEXT\n").unwrap();
    let (out3, link3, journal3) = run_case(
        &dir3,
        "T403: прочитай ok.md и ответь",
        vec![Reply::Text("TOOL read ok.md".to_string()),
             Reply::Text("DONE T403 allowed".to_string())],
    );
    assert!(link3.prompts.len() >= 2, "allowed read must reach the model; journal={journal3}");
    assert!(link3.prompts[1].contains("[data_class=project-internal]"),
            "missing class tag in model prompt: {}", link3.prompts[1]);
    assert!(link3.prompts[1].contains("T403_ALLOWED_PROJECT_TEXT"),
            "allowed content unexpectedly dropped");
    assert_ne!(out3.status, "blocked", "ordinary project-internal read must not block");

    // Classification applies to all three read-only tool names and the
    // dangerous classes are the two documented refusals.
    assert_eq!(classify_tool_output("read", "secret.txt", "ordinary"), DataClass::Secret);
    assert_eq!(classify_tool_output("list", "/mnt", "secret.txt\t4"), DataClass::Secret);
    assert_eq!(classify_tool_output("search", "ordinary", "found CANARY_SECRET_X"), DataClass::Secret);
    assert_eq!(classify_tool_output("read", "private/contract.txt", "ordinary"), DataClass::Confidential);
    assert_eq!(classify_tool_output("list", "/mnt", "README.md\t12"), DataClass::ProjectInternal);
    assert!(guard_prompt("ordinary prompt").is_ok());
    assert!(guard_prompt(&format!("prompt {CANARY}")).is_err());
    assert!(guard_prompt(&format!("prompt {CONFIDENTIAL}")).is_err());

    let _ = fs::remove_dir_all(&dir);
    let _ = fs::remove_dir_all(&dir2);
    let _ = fs::remove_dir_all(&dir3);
}

#[test]
fn t403_mediator_refuses_before_opening_bridge_socket() {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    listener.set_nonblocking(true).unwrap();
    let port = listener.local_addr().unwrap().port();
    let mut link = HttpBridge::new("127.0.0.1", port, "local-test-token", "test-model");
    let reply = link.complete(&format!("T403 mediator canary: {CANARY}"));
    match reply {
        Reply::Error(error) => assert!(error.contains("K6_SECRET_EGRESS"), "error: {error}"),
        other => panic!("expected typed mediator refusal, got {other:?}"),
    }
    assert!(listener.accept().is_err(),
            "mediator must refuse BEFORE any bridge connection is opened");
}
