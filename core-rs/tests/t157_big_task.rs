#![allow(clippy::disallowed_methods, clippy::disallowed_types)]
//! T-157: reproducible regressions for big read-only tasks.
//! Run: cargo test --release --test t157_big_task
//! Uses public loopmod/model API + temp room; no active root/UI/keys/network.

use hs_core::loopmod::{run_task_with_budget, Budget};
use hs_core::model::{ModelLink, Reply, Stub};
use std::fs;
use std::path::PathBuf;

struct ErrorAfterTool {
    replies: Vec<Reply>,
    idx: usize,
}

impl ModelLink for ErrorAfterTool {
    fn complete(&mut self, _prompt: &str) -> Reply {
        let reply = self.replies.get(self.idx).cloned().unwrap_or(Reply::End);
        self.idx += 1;
        reply
    }
}

fn room(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("hs-t157-{}-{tag}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    let mut body = String::new();
    for i in 1..=80 {
        // Тот же словарь во всех строках: старое слово-новизна ошибочно считало
        // продолжение файла «застоем», хотя каждый read — новая часть документа.
        body.push_str(&format!("строка номер {i} повтор слово раз\n"));
    }
    fs::write(dir.join("a.md"), body).unwrap();
    dir
}

fn journal_text(path: &std::path::Path) -> String {
    String::from_utf8_lossy(&fs::read(path).unwrap_or_default()).to_string()
}

#[test]
fn t157_big_readonly_regressions() {
    std::env::set_var("HS_DIRECT_PLAIN", "1");
    std::env::set_var("HS_CHAT", "0");
    std::env::remove_var("HS_HOST_RUN");
    std::env::remove_var("HS_HOST_SESSION");
    let dir = room("novelty");
    std::env::set_var("HS_WORKSPACE", &dir);
    let journal = dir.join("journal.bin");
    let replies = vec![
        "TOOL read a.md 1".to_string(),
        "TOOL read a.md 21".to_string(),
        "TOOL read a.md 41".to_string(),
        "TOOL read a.md 61".to_string(),
        "DONE a.md:2 «строка номер 2 повтор слово раз»".to_string(),
    ];
    let mut link = Stub::new(replies);
    let outcome = run_task_with_budget(
        &journal,
        "T157: прочитай новые части файла и дай ответ с цитатой",
        &mut link,
        Budget { steps: 8, seconds: 30.0, allowance: 1.0 },
        vec!["read".to_string(), "list".to_string(), "search".to_string()],
    )
    .unwrap();
    let text = journal_text(&journal);
    assert_eq!(outcome.steps, 4, "все четыре read должны исполниться; status={} text={}", outcome.status, text);
    assert_ne!(outcome.status, "blocked", "новый текст без новых слов не должен быть застоем: {text}");
    assert!(!text.contains("застой:"), "ложный застой в журнале: {text}");

    // Reply::Error после инструмента — это ошибка модели/провайдера, НЕ «шаги кончились».
    let dir2 = room("error");
    std::env::set_var("HS_WORKSPACE", &dir2);
    let journal2 = dir2.join("journal.bin");
    let mut link2 = ErrorAfterTool {
        replies: vec![Reply::Text("TOOL read a.md 1".to_string()),
                     Reply::Error("t157 synthetic provider error".to_string())],
        idx: 0,
    };
    let outcome2 = run_task_with_budget(
        &journal2, "T157: ошибка провайдера после чтения", &mut link2,
        Budget { steps: 24, seconds: 30.0, allowance: 1.0 },
        vec!["read".to_string(), "list".to_string(), "search".to_string()],
    )
    .unwrap();
    let text2 = journal_text(&journal2);
    assert_eq!(outcome2.calls, 1);
    assert!(text2.contains("ошибка модели или провайдера"), "нет честной причины ошибки: {text2}");
    assert!(!text2.contains("шаги кончились"), "ошибка модели замаскирована под шаги: {text2}");

    // Нехватка шагов (реальный budget=2) по-прежнему даёт «шаги кончились».
    let dir3 = room("steps");
    std::env::set_var("HS_WORKSPACE", &dir3);
    let journal3 = dir3.join("journal.bin");
    let mut link3 = Stub::new(vec!["TOOL read a.md 1".to_string(), "TOOL read a.md 21".to_string()]);
    let outcome3 = run_task_with_budget(
        &journal3, "T157: бюджет 2 шага", &mut link3,
        Budget { steps: 2, seconds: 30.0, allowance: 1.0 },
        vec!["read".to_string(), "list".to_string(), "search".to_string()],
    )
    .unwrap();
    let text3 = journal_text(&journal3);
    assert_eq!(outcome3.calls, 2);
    assert!(text3.contains("шаги кончились без сигнала завершения (попыток 2)"), "{text3}");

    let _ = fs::remove_dir_all(&dir);
    let _ = fs::remove_dir_all(&dir2);
    let _ = fs::remove_dir_all(&dir3);
}
