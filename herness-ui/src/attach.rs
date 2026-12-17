//! Вложения (E-004): текстовые файлы — в задачу с явной границей; картинки — фоллбэк
//! vision-пробой Alibaba (пока комнатный hs-core текстовый, task-7).

use std::fs;
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};

use crate::cells::{Attachment, AttachmentKind};

pub const MAX_TEXT_BYTES: usize = 32 * 1024;
pub const MAX_TOTAL_TEXT: usize = 64 * 1024;
pub const MAX_FILES: usize = 8;
pub const MAX_IMAGE_BYTES: u64 = 8 * 1024 * 1024;

const IMAGE_EXT: &[&str] = &["png", "jpg", "jpeg", "webp", "gif", "bmp"];

pub fn classify(path: &Path) -> AttachmentKind {
    let ext = path
        .extension()
        .and_then(|e| e.to_str())
        .map(|e| e.to_lowercase())
        .unwrap_or_default();
    if IMAGE_EXT.contains(&ext.as_str()) {
        AttachmentKind::Image
    } else {
        AttachmentKind::Text
    }
}

pub fn load_attachment(path: &Path) -> Result<Attachment, String> {
    let meta = fs::metadata(path).map_err(|e| format!("{}: {e}", path.display()))?;
    if !meta.is_file() {
        return Err(format!("{}: не файл", path.display()));
    }
    let name = path
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("файл")
        .to_string();
    let kind = classify(path);
    match kind {
        AttachmentKind::Image => {
            if meta.len() > MAX_IMAGE_BYTES {
                return Err(format!(
                    "{name}: картинка больше {} МБ",
                    MAX_IMAGE_BYTES / (1024 * 1024)
                ));
            }
            Ok(Attachment {
                path: path.to_path_buf(),
                name,
                kind,
                size: meta.len(),
                text: None,
                truncated: false,
            })
        }
        AttachmentKind::Text => {
            let bytes = fs::read(path).map_err(|e| format!("{name}: {e}"))?;
            let truncated = bytes.len() > MAX_TEXT_BYTES;
            let slice = if truncated { &bytes[..MAX_TEXT_BYTES] } else { &bytes[..] };
            let mut text = String::from_utf8_lossy(slice).to_string();
            if truncated {
                text.push_str("\n…[обрезано: файл больше 32 КБ]");
            }
            Ok(Attachment {
                path: path.to_path_buf(),
                name,
                kind,
                size: meta.len() as u64,
                text: Some(text),
                truncated,
            })
        }
    }
}

/// Добавить файлы к вложениям ячейки (drag&drop / диалог), с лимитами.
pub fn add_files(attachments: &mut Vec<Attachment>, paths: &[PathBuf]) -> Vec<String> {
    let mut errors = Vec::new();
    for path in paths {
        if attachments.len() >= MAX_FILES {
            errors.push(format!("не больше {MAX_FILES} вложений"));
            break;
        }
        let duplicate = attachments.iter().any(|a| a.path == *path);
        if duplicate {
            continue;
        }
        match load_attachment(path) {
            Ok(item) => {
                let total: usize = attachments
                    .iter()
                    .filter_map(|a| a.text.as_ref().map(|t| t.len()))
                    .sum();
                if item.kind == AttachmentKind::Text && total + item.text.as_ref().map(|t| t.len()).unwrap_or(0) > MAX_TOTAL_TEXT {
                    errors.push(format!("{}: суммарный текст вложений больше 64 КБ — не добавлен", item.name));
                    continue;
                }
                attachments.push(item);
            }
            Err(err) => errors.push(err),
        }
    }
    errors
}

/// Собрать итоговый текст задачи: базовый текст + текстовые вложения + vision-блоки картинок.
pub fn compose_task(
    base: &str,
    attachments: &[Attachment],
    vision_blocks: &[(String, String)],
) -> String {
    let mut task = base.trim().to_string();
    if task.is_empty() && (!attachments.is_empty() || !vision_blocks.is_empty()) {
        task = "Проанализируй вложения и ответь по существу.".to_string();
    }
    for att in attachments {
        if let Some(text) = &att.text {
            task.push_str(&format!(
                "\n\n[Вложение: {} ({} байт){}{}]\n{}\n[/Вложение]\n",
                att.name,
                att.size,
                if att.truncated { ", обрезано до 32 КБ" } else { "" },
                "",
                text
            ));
        }
    }
    for (name, block) in vision_blocks {
        task.push_str(&format!("\n\n[Анализ изображения {name} (vision-проба Alibaba)]\n{block}\n[/Анализ]\n"));
    }
    task
}

/// Фоллбэк-анализ картинки: python-helper `runtime/vision_probe.py` → Alibaba chat/completions
/// (image_url data URL), модель — из настроек клиента. Ключ читается из key-file, не печатается.
pub struct VisionProbe {
    /// Текст для задачи (с пометкой модели).
    pub text: String,
    pub model: Option<String>,
    /// Нормализованный usage (input — только некэш; output включает reasoning) — task-26.
    pub usage: Option<crate::metrics::TokenUsage>,
    pub wall_ms: u64,
}

pub fn vision_probe(
    image: &Path,
    prompt: &str,
    model: &str,
    key_file: &Path,
    runtime: &Path,
) -> Result<VisionProbe, String> {
    let started = std::time::Instant::now();
    let python = crate::room::find_python().ok_or_else(|| "python.exe не найден".to_string())?;
    let _ = crate::ensure_runtime(runtime);
    let script = runtime.join("vision_probe.py");
    if !script.is_file() {
        return Err(format!("нет {}", script.display()));
    }
    let prompt_short: String = prompt.chars().take(4000).collect();
    let mut cmd = std::process::Command::new(&python);
    cmd.args([
        script.to_str().unwrap_or_default(),
        "--image",
        image.to_str().unwrap_or_default(),
        "--prompt",
        &prompt_short,
        "--model",
        model,
        "--key-file",
        key_file.to_str().unwrap_or_default(),
    ])
    .env("PATH", crate::room::child_path_env(runtime))
    .stdin(std::process::Stdio::null())
    .stdout(std::process::Stdio::piped())
    .stderr(std::process::Stdio::piped())
    .creation_flags(crate::room::CREATE_NO_WINDOW);
    let output = cmd
        .output()
        .map_err(|e| format!("не запустить vision-пробу: {e}"))?;
    let stdout = String::from_utf8_lossy(&output.stdout).to_string();
    let stderr = String::from_utf8_lossy(&output.stderr).to_string();
    let line = stdout.lines().rev().find(|l| l.trim_start().starts_with('{'));
    let Some(line) = line else {
        return Err(format!(
            "vision-проба без ответа: {}",
            crate::room::tail_text(&format!("{stdout} {stderr}"), 300)
        ));
    };
    let value: serde_json::Value =
        serde_json::from_str(line).map_err(|e| format!("vision-проба: не JSON: {e}"))?;
    if value.get("ok").and_then(|v| v.as_bool()) == Some(true) {
        let text = value
            .get("text")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .trim()
            .to_string();
        if text.is_empty() {
            return Err("vision-проба вернула пустой текст".to_string());
        }
        let model_echo = value.get("model").and_then(|v| v.as_str()).unwrap_or(model);
        // Alibaba — OpenAI-compatible: prompt_tokens включает кэш → input = prompt - cached;
        // reasoning входит в completion (не прибавлять); неизвестное — None, не 0.
        let usage = value.get("usage").and_then(|u| {
            let prompt_tokens = u.get("prompt_tokens").and_then(|v| v.as_u64());
            let completion_tokens = u.get("completion_tokens").and_then(|v| v.as_u64());
            let (Some(p), Some(c)) = (prompt_tokens, completion_tokens) else {
                return None;
            };
            let total = u.get("total_tokens").and_then(|v| v.as_u64());
            let cached = u
                .pointer("/prompt_tokens_details/cached_tokens")
                .and_then(|v| v.as_u64());
            let reasoning = u
                .pointer("/completion_tokens_details/reasoning_tokens")
                .and_then(|v| v.as_u64());
            Some(crate::metrics::TokenUsage::from_openai_like(
                p, c, total, cached, reasoning,
            ))
        });
        Ok(VisionProbe {
            text: format!("(модель {model_echo}) {text}"),
            model: Some(model_echo.to_string()),
            usage,
            wall_ms: started.elapsed().as_millis() as u64,
        })
    } else {
        Err(value
            .get("error")
            .and_then(|v| v.as_str())
            .unwrap_or("неизвестная ошибка")
            .to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn compose_adds_text_block_with_boundaries() {
        let att = Attachment {
            path: PathBuf::from("note.txt"),
            name: "note.txt".to_string(),
            kind: AttachmentKind::Text,
            size: 12,
            text: Some("строка 42".to_string()),
            truncated: false,
        };
        let task = compose_task("Сколько?", &[att], &[("pic.png".to_string(), "на картинке 42".to_string())]);
        assert!(task.contains("[Вложение: note.txt"));
        assert!(task.contains("строка 42"));
        assert!(task.contains("[/Вложение]"));
        assert!(task.contains("[Анализ изображения pic.png"));
        assert!(task.contains("на картинке 42"));
        assert!(task.ends_with("[/Анализ]\n"));
    }

    #[test]
    fn load_text_truncates_and_limits() {
        let dir = std::env::temp_dir().join(format!("herness-ui-attach-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("big.txt");
        fs::write(&path, vec![b'a'; MAX_TEXT_BYTES + 100]).unwrap();
        let att = load_attachment(&path).unwrap();
        assert!(att.truncated);
        assert!(att.text.as_ref().unwrap().contains("обрезано"));
        let mut list = Vec::new();
        for i in 0..12 {
            let p = dir.join(format!("f{i}.txt"));
            fs::write(&p, "x").unwrap();
            list.push(p);
        }
        let mut many = Vec::new();
        let errs = add_files(&mut many, &list);
        assert_eq!(many.len(), MAX_FILES);
        assert!(!errs.is_empty());
        let _ = fs::remove_dir_all(&dir);
    }
}
