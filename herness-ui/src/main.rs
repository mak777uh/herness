#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod app;

use herness_ui::{default_root, ensure_runtime, runtime_dir};
use std::path::PathBuf;
use std::sync::Arc;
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
    // Скрытый режим снимка окна: egui сам отдаёт пиксели (без PrintWindow/CopyFromScreen и без
    // зависимости от того, что видно на экране). Окно не активируется и закрывается после снимка.
    let mut shot: Option<String> = None;
    let mut shot_exit = false;
    let mut inner_size: Option<[f32; 2]> = None;
    if let Some(value) = arg_value(tail, "--screenshot") {
        shot = Some(value);
        shot_exit = true;
    }
    if let Some(value) = arg_value(tail, "--screenshot-delay-ms") {
        std::env::set_var("HERNESS_UI_SHOT_DELAY_MS", value);
    }
    if let Some(value) = arg_value(tail, "--size") {
        if let Some((w, h)) = value.split_once('x') {
            if let (Ok(w), Ok(h)) = (w.parse::<f32>(), h.parse::<f32>()) {
                inner_size = Some([w, h]);
            }
        }
    }
    if let Some(path) = &shot {
        std::env::set_var("HERNESS_UI_SHOT", path);
        if shot_exit {
            std::env::set_var("HERNESS_UI_SHOT_EXIT", "1");
        }
    }

    let runtime = runtime_dir();
    let _ = ensure_runtime(&runtime);
    herness_ui::log_line(&format!("gui: старт root={}", root.display()));

    // The room draws its own graphite title bar and window controls. Native
    // decorations were left in the old white theme on some Windows builds and
    // could hide the controls; keep Windows resize/snap via the invisible
    // native caption area, not an oversized dark strip when maximized.
    let mut viewport = egui::ViewportBuilder::default()
        .with_inner_size(inner_size.unwrap_or([1180.0, 780.0]))
        .with_min_inner_size([900.0, 600.0])
        .with_decorations(false)
        .with_resizable(true)
        .with_active(shot.is_none())
        .with_icon(Arc::new(egui::IconData {
            rgba: include_bytes!("../assets/herness-icon-256.rgba").to_vec(),
            width: 256,
            height: 256,
        }))
        .with_title("herness — комната");
    // Start maximized (work area, with the taskbar and all window buttons
    // available), not borderless fullscreen. Screenshot mode keeps its requested
    // size so automatic snapshots remain deterministic.
    if shot.is_none() && std::env::var("HERNESS_UI_WINDOWED").ok().as_deref() != Some("1") {
        viewport = viewport.with_maximized(true);
    }
    let options = eframe::NativeOptions {
        viewport,
        renderer: eframe::Renderer::Glow,
        ..Default::default()
    };
    eframe::run_native(
        "herness — комната",
        options,
        Box::new(move |cc| Ok(Box::new(app::HerenessApp::new(cc, root)))),
    )
}
