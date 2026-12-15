#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod app;

use herness_ui::{default_root, ensure_runtime, runtime_dir};
use std::path::PathBuf;
use std::time::Duration;

fn arg_value(args: &[String], key: &str) -> Option<String> {
    let mut index = 0;
    while index < args.len() {
        if args[index] == key {
            return args.get(index + 1).cloned();
        }
        index += 1;
    }
    None
}

fn main() -> eframe::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let tail = &args[1..];
    let mut root: PathBuf = default_root();
    if let Some(value) = arg_value(tail, "--root") {
        root = PathBuf::from(value);
    }
    // Скрытые bench-флаги — контрольные «подложенные дефекты» для E-001 (измерение старта/RSS).
    if let Some(value) = arg_value(tail, "--bench-startup-delay-ms") {
        if let Ok(ms) = value.parse::<u64>() {
            std::thread::sleep(Duration::from_millis(ms));
        }
    }
    if let Some(value) = arg_value(tail, "--bench-mem-mb") {
        if let Ok(mb) = value.parse::<usize>() {
            let mut blob = vec![0u8; mb.saturating_mul(1024 * 1024)];
            let mut index = 0;
            while index < blob.len() {
                blob[index] = 1;
                index += 4096;
            }
            std::hint::black_box(&blob);
            std::mem::forget(blob);
        }
    }

    let runtime = runtime_dir();
    let _ = ensure_runtime(&runtime);
    herness_ui::log_line(&format!("gui: старт root={}", root.display()));

    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1180.0, 780.0])
            .with_min_inner_size([900.0, 600.0])
            .with_title("herness — комната"),
        renderer: eframe::Renderer::Glow,
        ..Default::default()
    };
    eframe::run_native(
        "herness — комната",
        options,
        Box::new(move |cc| Ok(Box::new(app::HerenessApp::new(cc, root)))),
    )
}
