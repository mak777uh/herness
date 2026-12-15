//! Сериализованный воркер прогонов комнаты (одна комната → одна задача за раз).

use std::path::PathBuf;
use std::sync::mpsc::{Receiver, Sender};
use std::sync::Arc;
use std::thread;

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
    pub chat_path: PathBuf,
}

#[derive(Clone, Debug)]
pub enum WorkerEvent {
    Started {
        cell_id: String,
        task: String,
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
            let result = match crate::bridge::ensure_bridge(&root, &runtime) {
                Ok(_) => room::run_task_ex(
                    &root,
                    &full_task,
                    job.display.clone(),
                    job.files.clone(),
                    &job.chat_path,
                    &runtime,
                ),
                Err(err) => Err(format!("мост не поднят: {err}")),
            };
            // Шкалы комнаты: сейчас есть только elapsed (usage/токены — после task-25); не выдумываем.
            if let Ok(outcome) = &result {
                let window = crate::metrics::context_window_for(&data_dir, crate::bridge::MODEL);
                let row = crate::metrics::MetricRow::build(
                    "room",
                    &job.cell_id,
                    &job.session_id,
                    Some(crate::bridge::MODEL),
                    None,
                    Some((outcome.row.seconds * 1000.0).round() as u64),
                    None,
                    None,
                    window,
                    Some("usage комнаты — после task-25 (canonical metrics); сейчас только elapsed"),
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
