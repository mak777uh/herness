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
    /// T-435: assigned by UI enqueue (monotonic), carried back in Finished.
    pub job_id: Option<u64>,
    /// T-363: durable pre-LLM raw capture receipt carried to the room.
    pub source_message_id: Option<String>,
    pub raw_id: Option<String>,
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
        source_message_id: Option<String>,
        raw_id: Option<String>,
        job_id: Option<u64>,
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
                Ok(_) => room::run_task_ex_with_capture(
                    &root,
                    &full_task,
                    job.display.clone(),
                    job.files.clone(),
                    &job.chat_path,
                    &runtime,
                    &job.effort,
                    job.source_message_id.as_deref(),
                    job.raw_id.as_deref(),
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
                source_message_id: job.source_message_id,
                raw_id: job.raw_id,
                job_id: job.job_id,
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
    thread::spawn(move || {
        let path: PathBuf = stream_override
            .unwrap_or_else(|| root.join("runs").join("accept").join("stream.jsonl"));
        let mut offset: u64 = std::fs::metadata(&path).map(|m| m.len()).unwrap_or(0);
        let mut live = crate::stream::LiveRun::default();
        let mut first_logged = false;
        while !stop.load(Ordering::Relaxed) {
            let tail = crate::stream::tail_events(&path, offset);
            if tail.reset {
                live = crate::stream::LiveRun::default();
            }
            offset = tail.new_offset;
            if !tail.events.is_empty() {
                for event in &tail.events {
                    crate::stream::apply_event(&mut live, event);
                }
                if !first_logged {
                    crate::log_line(&format!(
                        "stream: события пошли ({}), events={} phase={:?}",
                        path.display(),
                        live.events,
                        live.phase
                    ));
                    first_logged = true;
                }
                let _ = tx.send(WorkerEvent::Live {
                    cell_id: cell_id.clone(),
                    live: live.clone(),
                });
                wake();
            }
            thread::sleep(Duration::from_millis(120));
        }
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
}
