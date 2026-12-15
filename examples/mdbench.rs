//! E-002: замер рендера markdown — egui_commonmark против plain-метки (мини-рендер).
//! Запуск: cargo run --release --example mdbench

use std::time::Instant;

use egui_commonmark::{CommonMarkCache, CommonMarkViewer};

fn normal_message(i: usize) -> String {
    format!(
        "## Шаг {i}: проверка `NOT-CLAIMED.md`\n\n\
         Прочитал файл, строка **{i}** содержит утверждение с опорой на журнал. \
         Смотри [детали](https://example.org/doc/{i}) и `run/end`.\n\n\
         - пункт A: **жирный** и *курсив*\n\
         - пункт B: `код` и ссылка [тут](https://example.org/{i})\n\n\
         ```text\nDONE {i} — NOT-CLAIMED.md:35\n```\n\n\
         | поле | значение |\n|---|---|\n| вердикт | PASS |\n| шагов | 2 |\n"
    )
}

fn pathological_markdown() -> String {
    let mut text = String::from("# Большой ответ\n\n");
    for i in 0..2000 {
        text.push_str(&format!(
            "- **пункт {i}**: `code_{i}` с *курсивом* и [ссылкой](https://example.org/{i}) — текст для проверки скорости\n"
        ));
    }
    text.push_str("\n```rust\nfn main() { println!(\"hello\"); }\n```\n");
    text
}

fn run_commonmark(msgs: &[String], frames: usize, cache: &mut CommonMarkCache) -> Vec<f64> {
    let ctx = egui::Context::default();
    let mut totals = Vec::new();
    for frame in 0..frames {
        let mut input = egui::RawInput::default();
        input.screen_rect = Some(egui::Rect::from_min_size(
            egui::Pos2::ZERO,
            egui::vec2(1280.0, 2000.0),
        ));
        let started = Instant::now();
        let _ = ctx.run_ui(input, |ui| {
            egui::CentralPanel::default().show(ui, |ui| {
                ui.set_max_width(900.0);
                for msg in msgs {
                    CommonMarkViewer::new().show(ui, cache, msg);
                }
            });
        });
        let elapsed = started.elapsed().as_secs_f64() * 1000.0;
        if frame >= 2 {
            totals.push(elapsed / msgs.len() as f64);
        }
    }
    totals
}

fn run_plain(msgs: &[String], frames: usize) -> Vec<f64> {
    let ctx = egui::Context::default();
    let mut totals = Vec::new();
    for frame in 0..frames {
        let mut input = egui::RawInput::default();
        input.screen_rect = Some(egui::Rect::from_min_size(
            egui::Pos2::ZERO,
            egui::vec2(1280.0, 2000.0),
        ));
        let started = Instant::now();
        let _ = ctx.run_ui(input, |ui| {
            egui::CentralPanel::default().show(ui, |ui| {
                ui.set_max_width(900.0);
                for msg in msgs {
                    // уникальный хвост на кадр, чтобы обойти кэш галерей egui (иначе plain-плечо
                    // измеряет попадание в кэш, а не раскладку текста)
                    let text = format!("{msg}\n[{frame}]");
                    ui.add(egui::Label::new(egui::RichText::new(text)).wrap());
                }
            });
        });
        let elapsed = started.elapsed().as_secs_f64() * 1000.0;
        if frame >= 2 {
            totals.push(elapsed / msgs.len() as f64);
        }
    }
    totals
}

fn median(values: &mut [f64]) -> f64 {
    values.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    values[values.len() / 2]
}

fn main() {
    let normal: Vec<String> = (1..=30).map(normal_message).collect();
    let patho = vec![pathological_markdown()];

    let mut cache = CommonMarkCache::default();
    let mut a_normal = run_commonmark(&normal, 7, &mut cache);
    let mut b_normal = run_plain(&normal, 7);
    let mut a_patho = run_commonmark(&patho, 4, &mut cache);
    let mut b_patho = run_plain(&patho, 4);

    let record = serde_json::json!({
        "arm": "commonmark_vs_plain",
        "normal_messages": normal.len(),
        "pathological_bytes": patho[0].len(),
        "commonmark_normal_ms_per_msg": (median(&mut a_normal) * 100.0).round() / 100.0,
        "commonmark_patho_ms_per_msg": (median(&mut a_patho) * 100.0).round() / 100.0,
        "plain_normal_ms_per_msg": (median(&mut b_normal) * 100.0).round() / 100.0,
        "plain_patho_ms_per_msg": (median(&mut b_patho) * 100.0).round() / 100.0,
        "commonmark_normal_raw": a_normal,
        "plain_normal_raw": b_normal,
    });
    println!("{}", serde_json::to_string_pretty(&record).unwrap_or_default());
}
