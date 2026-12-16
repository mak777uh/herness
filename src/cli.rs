//! herness-cli — headless проверка комнаты/моста и прогон задачи (для диагностики и приёмки).

use std::path::PathBuf;
use std::os::windows::process::CommandExt;
use std::process::Command;

use herness_ui::bridge;
use herness_ui::room;
use herness_ui::{default_root, ensure_runtime, runtime_dir};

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

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let tail = &args[1..];
    let mut root: PathBuf = default_root();
    if let Some(value) = arg_value(tail, "--root") {
        root = PathBuf::from(value);
    }
    let runtime = runtime_dir();
    let _ = ensure_runtime(&runtime);

    if tail.iter().any(|a| a == "--help" || a == "-h") {
        println!("herness-cli [--root <path>] [--check [--fast|--deep]] [--bridge] [--ask \"<задача>\"] [--vision <png> [--prompt <текст>] [--model <имя>]]");
        return;
    }
    if let Some(image) = arg_value(tail, "--vision") {
        let data_dir = herness_ui::data_dir();
        let _ = std::fs::create_dir_all(&data_dir);
        let _ = herness_ui::metrics::ensure_models_file(&data_dir);
        let prompt = arg_value(tail, "--prompt").unwrap_or_default();
        let model = arg_value(tail, "--model").unwrap_or_else(|| bridge::VISION_MODEL.to_string());
        match herness_ui::attach::vision_probe(
            std::path::Path::new(&image),
            &prompt,
            &model,
            &bridge::key_file(),
            &runtime,
        ) {
            Ok(probe) => {
                let window = probe
                    .model
                    .as_deref()
                    .and_then(|m| herness_ui::metrics::context_window_for(&data_dir, m));
                let row = herness_ui::metrics::MetricRow::build(
                    "vision",
                    "cli",
                    "cli",
                    probe.model.as_deref(),
                    probe.usage.clone(),
                    Some(probe.wall_ms),
                    None,
                    None,
                    window,
                    Some("herness-cli --vision"),
                );
                if let Err(err) = herness_ui::metrics::append_row(&data_dir, &row) {
                    eprintln!("metrics: {err}");
                }
                println!("{}", serde_json::to_string_pretty(&row).unwrap_or_default());
                println!("{}", probe.text);
            }
            Err(err) => {
                eprintln!("vision: ОШИБКА: {err}");
                std::process::exit(1);
            }
        }
        return;
    }
    if tail.iter().any(|a| a == "--bridge") {
        match bridge::ensure_bridge(&root, &runtime) {
            Ok(started) => println!("мост: ok ({})", if started { "запущен" } else { "уже работает" }),
            Err(err) => {
                eprintln!("мост: ОШИБКА: {err}");
                std::process::exit(1);
            }
        }
        return;
    }
    if tail.iter().any(|a| a == "--diag") {
        let path = room::child_path_env(&runtime);
        println!("PATH={}", path.to_string_lossy());
        let cwd = std::env::current_dir().unwrap_or_default();
        println!("cli cwd={}", cwd.display());
        for (label, exe, args, cwd_opt, flags) in [
            ("sys32-nowin-workspace-cwd", r"C:\Windows\System32\wsl.exe", vec!["-e", "bash", "-lc", "echo hi"], Some(cwd.clone()), room::CREATE_NO_WINDOW),
            ("sys32-flags0-junction-cwd", r"C:\Windows\System32\wsl.exe", vec!["-e", "bash", "-lc", "echo hi"], Some(root.clone()), 0u32),
            ("plain-wsl-flags0-workspace-cwd", "wsl", vec!["-e", "bash", "-lc", "echo hi"], Some(cwd.clone()), 0u32),
        ] {
            let mut cmd = Command::new(exe);
            cmd.args(&args).env("PATH", &path);
            if let Some(dir) = cwd_opt { cmd.current_dir(dir); }
            if flags != 0 { cmd.creation_flags(flags); }
            match cmd.output() {
                Ok(o) => {
                    let out = String::from_utf16_lossy(&o.stdout.chunks(2).map(|c| if c.len() == 2 { u16::from_le_bytes([c[0], c[1]]) } else { 0 }).collect::<Vec<u16>>());
                    let err = String::from_utf8_lossy(&o.stderr);
                    println!("[{label}] rc={:?} out={:?} err={:?}", o.status.code(), out.chars().take(80).collect::<String>(), err.chars().take(80).collect::<String>());
                }
                Err(e) => println!("[{label}] spawn err: {e}"),
            }
        }
        let direct = Command::new("wsl")
            .args(["-u", "root", "-e", "bash", "-lc", "echo hi"])
            .current_dir(&root)
            .env("PATH", &path)
            .creation_flags(room::CREATE_NO_WINDOW)
            .output();
        match direct {
            Ok(o) => println!(
                "direct rc={:?} out={} err={}",
                o.status.code(),
                String::from_utf8_lossy(&o.stdout),
                String::from_utf8_lossy(&o.stderr)
            ),
            Err(e) => println!("direct spawn err: {e}"),
        }
        // A: Rust -> pwsh -> wsl ; B: Rust -> cmd -> wsl ; E: Rust -> wsl with minimal env
        let pwsh = room::find_pwsh().unwrap_or_else(|| PathBuf::from("pwsh"));
        match Command::new(&pwsh).args(["-NoProfile", "-Command", "wsl -e bash -lc 'echo pwsh_child_ok'"]).output() {
            Ok(o) => println!("[A rust->pwsh->wsl] rc={:?} out={:?} err={:?}", o.status.code(), String::from_utf8_lossy(&o.stdout).chars().take(120).collect::<String>(), String::from_utf8_lossy(&o.stderr).chars().take(120).collect::<String>()),
            Err(e) => println!("[A] spawn err {e}"),
        }
        match Command::new("cmd").args(["/c", "wsl -e bash -lc \"echo cmd_child_ok\""]).output() {
            Ok(o) => println!("[B rust->cmd->wsl] rc={:?} out={:?} err={:?}", o.status.code(), String::from_utf8_lossy(&o.stdout).chars().take(120).collect::<String>(), String::from_utf8_lossy(&o.stderr).chars().take(120).collect::<String>()),
            Err(e) => println!("[B] spawn err {e}"),
        }
        let mut minimal = Command::new("wsl");
        minimal.args(["-e", "bash", "-lc", "echo minimal_env_ok"]).env_clear();
        for key in ["SYSTEMROOT", "WINDIR", "PATH", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP", "APPDATA", "LOCALAPPDATA", "COMSPEC", "PATHEXT", "USERNAME", "USERDOMAIN", "COMPUTERNAME"] {
            if let Some(value) = std::env::var_os(key) { minimal.env(key, value); }
        }
        match minimal.output() {
            Ok(o) => println!("[E minimal env] rc={:?} out={:?} err={:?}", o.status.code(), String::from_utf8_lossy(&o.stdout).chars().take(120).collect::<String>(), String::from_utf8_lossy(&o.stderr).chars().take(120).collect::<String>()),
            Err(e) => println!("[E] spawn err {e}"),
        }
        if let Some(python) = room::find_python() {
            let out = Command::new(&python)
                .args([
                    "-c",
                    "import subprocess;r=subprocess.run(['wsl','-u','root','-e','bash','-lc','echo hi'],capture_output=True);print(r.returncode,r.stdout[:100],r.stderr[:300])",
                ])
                .current_dir(&root)
                .env("PATH", &path)
                .env("PYTHONPATH", &runtime)
                .creation_flags(room::CREATE_NO_WINDOW)
                .output();
            match out {
                Ok(o) => println!(
                    "python rc={:?} out={} err={}",
                    o.status.code(),
                    String::from_utf8_lossy(&o.stdout),
                    String::from_utf8_lossy(&o.stderr)
                ),
                Err(e) => println!("python spawn err: {e}"),
            }
        }
        return;
    }
    if let Some(dir) = arg_value(tail, "--bench-persist") {
        let base = PathBuf::from(&dir);
        let _ = std::fs::create_dir_all(&base);
        let path = base.join("bench-jsonl.jsonl");
        let _ = std::fs::remove_file(&path);
        let rows: Vec<herness_ui::cells::ChatRow> = (0..10_000)
            .map(|i| herness_ui::cells::ChatRow {
                task: format!("задача {i}: сколько строк в NOT-CLAIMED.md? ответь только числом, пожалуйста"),
                display: None,
                files: Vec::new(),
                answer: format!("{i} — NOT-CLAIMED.md содержит 35 строк (последняя, NOT-CLAIMED.md:35, — пункт NC-019); проверено в комнате"),
                verdict: "PASS".to_string(),
                seconds: 20.2,
                at: "2026-12-15T11:00:00".to_string(),
                user_message: None,
                diagnostic: None,
                actions: Vec::new(),
                todos: Vec::new(),
                pending: false,
                id: None,
                extra: std::collections::HashMap::new(),
            })
            .collect();
        let started = std::time::Instant::now();
        let mut write_errors = 0;
        for row in &rows {
            if herness_ui::cells::append_row(&path, row).is_err() {
                write_errors += 1;
            }
        }
        let write_ms = started.elapsed().as_secs_f64() * 1000.0;
        let started = std::time::Instant::now();
        let read = herness_ui::cells::read_rows(&path);
        let read_ms = started.elapsed().as_secs_f64() * 1000.0;
        let size = std::fs::metadata(&path).map(|m| m.len()).unwrap_or(0);
        // обрыв: битая последняя строка не должна ронять чтение
        use std::io::Write;
        if let Ok(mut file) = std::fs::OpenOptions::new().append(true).open(&path) {
            let _ = writeln!(file, "{{\"task\": \"обрыв");
        }
        let read_after = herness_ui::cells::read_rows(&path).len();
        let record = serde_json::json!({
            "arm": "jsonl_rust",
            "rows": rows.len(),
            "write_ms": (write_ms * 100.0).round() / 100.0,
            "read_ms": (read_ms * 100.0).round() / 100.0,
            "bytes": size,
            "write_errors": write_errors,
            "rows_read": read.len(),
            "rows_after_corrupt_tail": read_after,
        });
        println!("{}", serde_json::to_string_pretty(&record).unwrap_or_default());
        return;
    }
    if let Some(task) = arg_value(tail, "--ask") {
        if let Err(err) = bridge::ensure_bridge(&root, &runtime) {
            eprintln!("мост не поднят: {err}");
            std::process::exit(1);
        }
        let check = room::check_room(&root, &runtime, false);
        if !check.ok {
            eprintln!("комната не готова:");
            for problem in &check.problems {
                eprintln!("  - {problem}");
            }
            for hint in &check.hints {
                eprintln!("  → {hint}");
            }
            std::process::exit(1);
        }
        let chat_path = root.join("intake").join("history.jsonl");
        match room::run_task(&root, &task, &chat_path, &runtime) {
            Ok(outcome) => {
                println!("{}", serde_json::to_string_pretty(&outcome.row).unwrap_or_default());
                if let Some(diag) = outcome.diagnostic {
                    eprintln!("замечание: {diag}");
                }
            }
            Err(err) => {
                eprintln!("прогон не удался: {err}");
                std::process::exit(1);
            }
        }
        return;
    }

    // по умолчанию --check: быстрый путь по валидному штампу readiness, иначе глубокая проверка.
    let force_fast = tail.iter().any(|a| a == "--fast");
    let force_deep = tail.iter().any(|a| a == "--deep");
    let data_dir = herness_ui::data_dir();
    let bridge_t0 = std::time::Instant::now();
    let bridge_ok = bridge::bridge_health();
    let bridge_ms = bridge_t0.elapsed().as_millis();
    let mut readiness_line = String::new();
    let check = if force_fast {
        let t0 = std::time::Instant::now();
        let cached = room::fast_readiness(&root, &data_dir);
        let ms = t0.elapsed().as_millis();
        match cached {
            Some(cache) => {
                readiness_line = format!(
                    "readiness: fast {} ms (cached, проверено {})",
                    ms, cache.checked_at
                );
                room::cache_to_check(&cache)
            }
            None => {
                println!("readiness: fast {} ms — валидного штампа нет (нужен --deep)", ms);
                std::process::exit(1);
            }
        }
    } else {
        let cached = if force_deep {
            None
        } else {
            let t0 = std::time::Instant::now();
            let c = room::fast_readiness(&root, &data_dir);
            let ms = t0.elapsed().as_millis();
            if let Some(cache) = &c {
                readiness_line = format!(
                    "readiness: fast {} ms (cached, проверено {})",
                    ms, cache.checked_at
                );
            }
            c
        };
        match cached {
            Some(cache) => room::cache_to_check(&cache),
            None => {
                let t0 = std::time::Instant::now();
                let check = room::check_room(&root, &runtime, true);
                let ms = t0.elapsed().as_millis();
                readiness_line = format!("readiness: deep {} ms (сохранён штамп)", ms);
                if check.ok {
                    let cache = room::ReadinessCache {
                        ok: true,
                        checked_at: room::now_local(),
                        checked_at_unix: std::time::SystemTime::now()
                            .duration_since(std::time::UNIX_EPOCH)
                            .map(|d| d.as_secs())
                            .unwrap_or(0),
                        fingerprint: room::readiness_fingerprint(&root),
                        problems: Vec::new(),
                        deep: true,
                        duration_ms: ms as u64,
                    };
                    if let Err(err) = room::save_readiness_cache(&data_dir, &cache) {
                        eprintln!("readiness: не сохранён штамп: {err}");
                    }
                } else {
                    room::clear_readiness_cache(&data_dir);
                }
                check
            }
        }
    };
    if readiness_line.is_empty() {
        readiness_line = "readiness: —".to_string();
    }
    println!("root: {}", root.display());
    println!("мост 8790: {}", if bridge_ok { "ok" } else { "off" });
    println!("комната: {}", if check.ok { "ok" } else { "НЕ ГОТОВА" });
    println!("{}", readiness_line);
    println!("timing: bridge_health {} ms", bridge_ms);
    for detail in &check.details {
        println!("  ✓ {detail}");
    }
    for problem in &check.problems {
        println!("  ✗ {problem}");
    }
    for hint in &check.hints {
        println!("  → {hint}");
    }
    if !check.ok || !bridge_ok {
        std::process::exit(1);
    }
}
