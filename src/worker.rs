//! Сериализованный воркер прогонов комнаты (одна комната → одна задача за раз).

use std::path::PathBuf;
use std::sync::mpsc::{Receiver, Sender};
use std::sync::Arc;
use std::thread;

use crate::room::{self, RunOutcome};

#[derive(Clone, Debug)]
pub struct RunJob {
    pub cell_id: String,
    pub task: String,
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
        task: String,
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
            wake();
            let result = match crate::bridge::ensure_bridge(&root, &runtime) {
                Ok(_) => room::run_task(&root, &job.task, &job.chat_path, &runtime),
                Err(err) => Err(format!("мост не поднят: {err}")),
            };
            let _ = tx.send(WorkerEvent::Finished {
                cell_id: job.cell_id,
                task: job.task,
                result,
            });
            wake();
        }
    })
}
