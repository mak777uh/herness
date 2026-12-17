//! Сериализованный воркер прогонов комнаты (одна комната → одна задача за раз).

use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, Sender};
use std::sync::Arc;
use std::thread;
use std::time::Duration;

use crate::room::{self, RunOutcome};

#[derive(Clone, Debug)]
pub struct RunJob {
    pub cell_id: String,
    pub session_id: String,
    /// Запущен автоматически (Continuous/goal-раунд/доска/расписание) — для счётчиков и лимитов.
    pub auto: bool,
    /// id задачи доски (task-14), если прогон запущен по задаче.
    pub task_id: Option<String>,
    /// Базовый текст задачи (то, что видит пользователь в ленте).
    pub task: String,
    pub display: Option<String>,
    pub files: Vec<String>,
    /// Текстовые вложения: (имя, содержимое) — вставляются в задачу с явной границей.
    pub text_blocks: Vec<(String, String)>,
    /// Картинки: анализируются vision-пробой Alibaba (фоллбэк, пока комната текстовая).
    pub images: Vec<PathBuf>,
    pub model: String,
    /// D-96: выбранное усилие (low/medium/high) — пробрасывается в accept-run/warm.
    pub effort: String,
    pub chat_path: PathBuf,
}

#[derive(Clone, Debug)]
pub enum WorkerEvent {
    Started {
        cell_id: String,
        task: String,
    },
    /// Живое состояние прогона из stream.jsonl (task-37, UI-стриминг/TTFT).
    Live {
        cell_id: String,
        live: crate::stream::LiveRun,
    },
    Finished {
        cell_id: String,
        session_id: String,
        task_id: Option<String>,
        task: String,
        chat_path: PathBuf,
        result: Result<RunOutcome, String>,
    },
}

/// Запустить поток-воркер. Перед прогоном гарантирует мост (если 8790 не отвечает — поднимает).
/// `wake` вызывается после каждого события (в GUI — `ctx.request_repaint()`).
pub fn spawn_worker(
    root: PathBuf,
    runtime: PathBuf,
    rx: Receiver<RunJob>,
    tx: Sender<WorkerEvent>,
    wake: Arc<dyn Fn() + Send + Sync>,
) -> thread::JoinHandle<()> {
    thread::spawn(move || {
        while let Ok(job) = rx.recv() {
            crate::log_line(&format!(
                "worker: задача для {} len={}",
                job.cell_id,
                job.task.chars().count()
            ));
            let _ = tx.send(WorkerEvent::Started {
                cell_id: job.cell_id.clone(),
                task: job.task.clone(),
            });
            let task_id = job.task_id.clone();
            wake();
            // 1) картинки — фоллбэк vision-пробой Alibaba; 2) компоновка задачи; 3) комната.
            let mut vision_blocks: Vec<(String, String)> = Vec::new();
            let mut attachment_objs = Vec::new();
            let data_dir = crate::data_dir();
            let _ = crate::metrics::ensure_models_file(&data_dir);
            for (name, text) in &job.text_blocks {
                attachment_objs.push(crate::cells::Attachment {
                    path: PathBuf::from(name),
                    name: name.clone(),
                    kind: crate::cells::AttachmentKind::Text,
                    size: text.len() as u64,
                    text: Some(text.clone()),
                    truncated: false,
                });
            }
            for image in &job.images {
                let name = image
                    .file_name()
                    .and_then(|n| n.to_str())
                    .unwrap_or("картинка")
                    .to_string();
                let block = match crate::attach::vision_probe(
                    image,
                    &job.task,
                    &job.model,
                    &crate::bridge::key_file(),
                    &runtime,
                ) {
                    Ok(probe) => {
                        // Шкалы расхода (task-26): метрика vision-пробы — usage Alibaba + wall.
                        let window = probe
                            .model
                            .as_deref()
                            .and_then(|m| crate::metrics::context_window_for(&data_dir, m));
                        let row = crate::metrics::MetricRow::build(
                            "vision",
                            &job.cell_id,
                            &job.session_id,
                            probe.model.as_deref(),
                            probe.usage.clone(),
                            Some(probe.wall_ms),
                            None,
                            None,
                            window,
                            Some("vision-проба Alibaba (фоллбэк вложения-картинки)"),
                        );
                        if let Err(err) = crate::metrics::append_row(&data_dir, &row) {
                            crate::log_line(&format!("metrics: не записано: {err}"));
                        }
                        probe.text
                    }
                    Err(err) => format!("не удалось проанализировать: {err}"),
                };
                vision_blocks.push((name, block));
            }
            let full_task = crate::attach::compose_task(&job.task, &attachment_objs, &vision_blocks);
            // task-37: монитор stream.jsonl (UI-стриминг/TTFT); при отсутствии файла — no-op.
            let stream_stop = Arc::new(AtomicBool::new(false));
            let stream_override = std::env::var_os("HERNESS_STREAM_FILE").map(|v| {
                let p = PathBuf::from(v);
                if p.is_absolute() {
                    p
                } else {
                    root.join(p)
                }
            });
            let monitor = spawn_stream_monitor(
                root.clone(),
                stream_override,
                job.cell_id.clone(),
                tx.clone(),
                wake.clone(),
                stream_stop.clone(),
            );
            let result = match crate::bridge::ensure_bridge(&root, &runtime) {
                Ok(_) => room::run_task_ex(
                    &root,
                    &full_task,
                    job.display.clone(),
                    job.files.clone(),
                    &job.chat_path,
                    &runtime,
                    &job.effort,
                ),
                Err(err) => Err(format!("мост не поднят: {err}")),
            };
            stream_stop.store(true, Ordering::Relaxed);
            let _ = monitor.join();
            // Шкалы комнаты: usage/TTFT из журнала (task-25 canonical; ttft_ms — после task-37),
            // fallback — elapsed; не выдумываем.
            if let Ok(outcome) = &result {
                let ru = crate::room::journal_usage(&root);
                let usage = ru.as_ref().and_then(|r| r.usage.clone());
                let model = ru
                    .as_ref()
                    .and_then(|r| r.model.clone())
                    .unwrap_or_else(|| crate::bridge::MODEL.to_string());
                let window = ru
                    .as_ref()
                    .and_then(|r| r.context_window)
                    .or_else(|| crate::metrics::context_window_for(&data_dir, &model));
                let row = crate::metrics::MetricRow::build(
                    "room",
                    &job.cell_id,
                    &job.session_id,
                    Some(&model),
                    usage,
                    Some((outcome.row.seconds * 1000.0).round() as u64),
                    ru.as_ref().and_then(|r| r.gen_ms),
                    ru.as_ref().and_then(|r| r.ttft_ms),
                    window,
                    Some("usage/TTFT из журнала комнаты (task-25 canonical; ttft_ms — после task-37)"),
                );
                if let Err(err) = crate::metrics::append_row(&data_dir, &row) {
                    crate::log_line(&format!("metrics: не записано: {err}"));
                }
            }
            let _ = tx.send(WorkerEvent::Finished {
                cell_id: job.cell_id,
                session_id: job.session_id,
                task_id,
                task: job.display.unwrap_or(job.task),
                chat_path: job.chat_path,
                result,
            });
            wake();
        }
    })
}

/// Монитор `<root>/runs/accept/stream.jsonl` (override `HERNESS_STREAM_FILE`) на время прогона:
/// читает новые полные JSONL-строки, применяет к `stream::LiveRun`, шлёт снапшот в UI при
/// изменениях. При отсутствии файла — тихий no-op (старый fallback «выполняю…»).
fn spawn_stream_monitor(
    root: PathBuf,
    stream_override: Option<PathBuf>,
    cell_id: String,
    tx: Sender<WorkerEvent>,
    wake: Arc<dyn Fn() + Send + Sync>,
    stop: Arc<AtomicBool>,
) -> thread::JoinHandle<()> {
    let path: PathBuf = stream_override
        .unwrap_or_else(|| root.join("runs").join("accept").join("stream.jsonl"));
    // T-260: capture the old file/offset synchronously before the run can
    // rewrite stream.jsonl (and before this thread is scheduled).
    let mut tail_state = crate::stream::StreamTailState::at_end(&path);
    thread::spawn(move || {
        let mut live = crate::stream::LiveRun::default();
        let mut first_logged = false;
        let mut poll_once = |live: &mut crate::stream::LiveRun,
                             first_logged: &mut bool| {
            let tail = crate::stream::tail_events_tracked(&path, &mut tail_state);
            if tail.reset {
                *live = crate::stream::LiveRun::default();
            }
            if !tail.events.is_empty() {
                for event in &tail.events {
                    crate::stream::apply_event(live, event);
                }
                if !*first_logged {
                    crate::log_line(&format!(
                        "stream: события пошли ({}), events={} phase={:?}",
                        path.display(),
                        live.events,
                        live.phase
                    ));
                    *first_logged = true;
                }
                let _ = tx.send(WorkerEvent::Live {
                    cell_id: cell_id.clone(),
                    live: live.clone(),
                });
                wake();
            }
        };
        while !stop.load(Ordering::Relaxed) {
            poll_once(&mut live, &mut first_logged);
            thread::sleep(Duration::from_millis(120));
        }
        // T-260: guaranteed final drain after stop; worker joins this monitor
        // before it sends Finished, so a terminal done is never lost.
        poll_once(&mut live, &mut first_logged);
    })
}

// Импорт Path используется в справке/контракте сигнатур; подавляем возможный warning в сборках
// без stream-монитора.
#[allow(dead_code)]
fn _stream_path_hint(root: &Path) -> PathBuf {
    root.join("runs").join("accept").join("stream.jsonl")
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    /// task-37: монитор stream.jsonl отдаёт Live-снапшоты (фазы/TTFT/дельты/done) в UI-канал
    /// без комнаты и без `/ask`.
    #[test]
    fn stream_monitor_emits_live_snapshots_without_room() {
        let dir = std::env::temp_dir().join(format!(
            "herness-worker-stream-test-{}-{}",
            std::process::id(),
            chrono::Local::now().timestamp_millis()
        ));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        let stream = runs.join("stream.jsonl");
        fs::write(&stream, "").unwrap();
        let (tx, rx) = std::sync::mpsc::channel();
        let stop = Arc::new(AtomicBool::new(false));
        let wake: Arc<dyn Fn() + Send + Sync> = Arc::new(|| {});
        let handle = spawn_stream_monitor(
            dir.clone(),
            Some(stream.clone()),
            "main".to_string(),
            tx,
            wake,
            stop.clone(),
        );
        std::thread::sleep(Duration::from_millis(160));
        {
            use std::io::Write;
            let mut f = fs::OpenOptions::new().append(true).open(&stream).unwrap();
            writeln!(f, "{{\"type\":\"run_start\",\"id\":\"T-1\"}}").unwrap();
            writeln!(f, "{{\"type\":\"llm_start\",\"call\":1}}").unwrap();
            writeln!(f, "{{\"type\":\"ttft\",\"call\":1,\"ttft_ms\":840}}").unwrap();
            writeln!(f, "{{\"type\":\"delta\",\"text\":\"Привет\"}}").unwrap();
            writeln!(f, "{{\"type\":\"done\",\"verdict\":\"PASS\",\"seconds\":3.2}}").unwrap();
        }
        let mut last: Option<crate::stream::LiveRun> = None;
        let deadline = std::time::Instant::now() + Duration::from_secs(3);
        while std::time::Instant::now() < deadline {
            match rx.recv_timeout(Duration::from_millis(100)) {
                Ok(WorkerEvent::Live { cell_id, live }) => {
                    assert_eq!(cell_id, "main");
                    if live.done {
                        last = Some(live);
                        break;
                    }
                }
                Ok(_) => {}
                Err(_) => {}
            }
        }
        stop.store(true, Ordering::Relaxed);
        let _ = handle.join();
        let live = last.expect("Live-снапшот с done");
        assert_eq!(live.phase, crate::stream::Phase::Done);
        assert_eq!(live.verdict.as_deref(), Some("PASS"));
        assert_eq!(live.ttft_ms, Some(840));
        assert_eq!(live.text, "Привет");
        assert_eq!(live.llm_calls, 1);
        let _ = fs::remove_dir_all(&dir);
    }

    fn unique_stream_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-worker-{tag}-{}-{}",
            std::process::id(),
            chrono::Local::now().timestamp_nanos_opt().unwrap_or(0)
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(dir.join("runs").join("accept")).unwrap();
        dir
    }

    fn start_test_monitor(
        dir: &Path,
        stream: &Path,
    ) -> (
        Arc<AtomicBool>,
        std::sync::mpsc::Receiver<WorkerEvent>,
        thread::JoinHandle<()>,
    ) {
        let (tx, rx) = std::sync::mpsc::channel();
        let stop = Arc::new(AtomicBool::new(false));
        let wake: Arc<dyn Fn() + Send + Sync> = Arc::new(|| {});
        let handle = spawn_stream_monitor(
            dir.to_path_buf(),
            Some(stream.to_path_buf()),
            "main".to_string(),
            tx,
            wake,
            stop.clone(),
        );
        (stop, rx, handle)
    }

    fn wait_for_live(
        rx: &std::sync::mpsc::Receiver<WorkerEvent>,
        pred: impl Fn(&crate::stream::LiveRun) -> bool,
        timeout: Duration,
    ) -> Option<crate::stream::LiveRun> {
        let deadline = std::time::Instant::now() + timeout;
        while std::time::Instant::now() < deadline {
            match rx.recv_timeout(Duration::from_millis(50)) {
                Ok(WorkerEvent::Live { live, .. }) if pred(&live) => return Some(live),
                _ => {}
            }
        }
        None
    }

    /// T-260: новый прогон может перезаписать stream.jsonl той же длины.
    /// Монитор обязан увидеть новый run_start (и не остаться на старом offset).
    #[test]
    fn stream_monitor_detects_equal_length_overwrite() {
        let dir = unique_stream_dir("equal");
        let stream = dir.join("runs").join("accept").join("stream.jsonl");
        let old = "{\"type\":\"run_start\",\"id\":\"OLD-1\"}\n{\"type\":\"done\",\"verdict\":\"PASS\"}\n";
        let new = "{\"type\":\"run_start\",\"id\":\"NEW-1\"}\n{\"type\":\"done\",\"verdict\":\"FAIL\"}\n";
        assert_eq!(old.len(), new.len(), "test fixture must be equal length");
        fs::write(&stream, old).unwrap();
        let (stop, rx, handle) = start_test_monitor(&dir, &stream);
        std::thread::sleep(Duration::from_millis(220));
        fs::write(&stream, new).unwrap();
        let live = wait_for_live(
            &rx,
            |l| l.run_id.as_deref() == Some("NEW-1") && l.done,
            Duration::from_millis(1800),
        );
        stop.store(true, Ordering::Relaxed);
        let _ = handle.join();
        let _ = fs::remove_dir_all(&dir);
        let live = live.expect("equal-length overwrite: new run must be observed");
        assert_eq!(live.phase, crate::stream::Phase::Done);
        assert_eq!(live.verdict.as_deref(), Some("FAIL"));
    }

    /// T-260: новый поток длиннее старого offset — старый код читал с середины
    /// и терял run_start/начало; монитор должен сброситься на новый заголовок.
    #[test]
    fn stream_monitor_detects_longer_overwrite_from_start() {
        let dir = unique_stream_dir("longer");
        let stream = dir.join("runs").join("accept").join("stream.jsonl");
        let old = "{\"type\":\"run_start\",\"id\":\"OLD-1\"}\n{\"type\":\"done\",\"verdict\":\"PASS\"}\n";
        let new = concat!(
            "{\"type\":\"run_start\",\"id\":\"NEW-LONG\"}\n",
            "{\"type\":\"phase\",\"phase\":\"thinking\"}\n",
            "{\"type\":\"llm_start\",\"call\":1,\"model\":\"deepseek-v4.1-flash\"}\n",
            "{\"type\":\"delta\",\"text\":\"Новый ответ\"}\n",
            "{\"type\":\"done\",\"verdict\":\"PASS\",\"seconds\":1.2}\n"
        );
        assert!(new.len() > old.len(), "test fixture must be longer");
        fs::write(&stream, old).unwrap();
        let (stop, rx, handle) = start_test_monitor(&dir, &stream);
        std::thread::sleep(Duration::from_millis(220));
        fs::write(&stream, new).unwrap();
        let live = wait_for_live(
            &rx,
            |l| l.run_id.as_deref() == Some("NEW-LONG") && l.done,
            Duration::from_millis(1800),
        );
        stop.store(true, Ordering::Relaxed);
        let _ = handle.join();
        let _ = fs::remove_dir_all(&dir);
        let live = live.expect("longer overwrite: full new run from run_start must be observed");
        assert_eq!(live.phase, crate::stream::Phase::Done);
        assert_eq!(live.llm_calls, 1);
        assert_eq!(live.text, "Новый ответ");
        assert_eq!(live.verdict.as_deref(), Some("PASS"));
    }

    /// T-260: done записан непосредственно перед stop — воркер обязан сделать
    /// финальный drain после stop, иначе UI получает Finished без терминального Live.
    #[test]
    fn stream_monitor_final_drain_delivers_done_before_stop() {
        let dir = unique_stream_dir("drain");
        let stream = dir.join("runs").join("accept").join("stream.jsonl");
        fs::write(&stream, "").unwrap();
        let (stop, rx, handle) = start_test_monitor(&dir, &stream);
        std::thread::sleep(Duration::from_millis(220));
        fs::write(
            &stream,
            concat!(
                "{\"type\":\"run_start\",\"id\":\"T-STOP\"}\n",
                "{\"type\":\"phase\",\"phase\":\"writing\"}\n",
                "{\"type\":\"delta\",\"text\":\"Готово\"}\n",
                "{\"type\":\"done\",\"verdict\":\"PASS\",\"seconds\":2.1}\n"
            ),
        )
        .unwrap();
        stop.store(true, Ordering::Relaxed);
        let _ = handle.join();
        let lives: Vec<crate::stream::LiveRun> = rx
            .try_iter()
            .filter_map(|event| match event {
                WorkerEvent::Live { live, .. } => Some(live),
                _ => None,
            })
            .collect();
        let _ = fs::remove_dir_all(&dir);
        let live = lives
            .iter()
            .find(|l| l.run_id.as_deref() == Some("T-STOP") && l.done)
            .expect("final drain after stop must deliver terminal Live done");
        assert_eq!(live.phase, crate::stream::Phase::Done);
        assert_eq!(live.verdict.as_deref(), Some("PASS"));
        assert_eq!(live.text, "Готово");
        assert_eq!(live.seconds, Some(2.1));
    }
}
