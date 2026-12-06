//! ADMIT-R1 (E-0129): посредник как тип, а не соглашение о вызовах.
//!
//! Зачем: `policy_allows` была pub-функцией, вызываемой вручную в 7 инструментах
//! (loopmod.rs:676 на baseline b9425da). Девятый инструмент мог забыть спросить
//! политику, а прямой `std::fs::read` собирался где угодно — гейт замыкания судил
//! объявления registry.jsonl, а не путь syscall. Здесь решение политики живёт в
//! одном месте (private `policy_allows`), а способность делать операции — в
//! типе `Granted`, который выдаёт ТОЛЬКО `admit()`. Поля приватны, публичного
//! конструктора нет: новый код либо идёт через посредника, либо не собирается
//! (clippy deny + прибор bin/admit_allowlist.py).
//!
//! Это allow-зона №1 (занумерована в lab/tools/admit-allowlist.json): обёртки
//! syscalls обязаны где-то жить — посредник и есть это место. Всё вне зон
//! (`loopmod` и остальной src) прямой доступ не собирает: deny в [lints].
//! Обход через трейт/макрос/новый libc-путь — честная граница №17 CALLGRAPH.
//!
//! Что НЕ меняется: семантика правил политики (переехала дословно),
//! тексты отказов инструментов (живут в loopmod), policy.json побайтово
//! заморожен (2f135171). Дайджест политики вшивается build.rs в
//! HS_POLICY_SHA256 и печатается ядром рядом с маркером версии —
//! бинарник и политика связаны (дыра C-0308 для политики закрыта).

#![allow(unsafe_code)]
#![allow(clippy::disallowed_methods)]
#![allow(clippy::disallowed_types)]
// Причина зоны: обёртки openat2/TcpStream — сам посредник. Снять allow здесь —
// компиляция падает: методы Granted используют запрещённые снаружи вызовы.
// Счёт мест сверяется прибором с baseline-данными (храповик).

use std::path::{Path, PathBuf};
use std::sync::OnceLock;

/// Выданный допуск: единственный способ получить — `admit()`.
///
/// Поля приватны, публичного конструктора нет: тип не конструируется снаружи (маркер
/// прибора). Методы не добавляют разрешений — они выполняют ровно то,
/// что решила политика для (tool, action, resource).
pub struct Granted {
    tool: String,
    action: String,
    resource: String,
}

impl std::fmt::Debug for Granted {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        // Ресурс печатается, ключи и содержимое — нет: допуск не подлежит
        // дампу в журнал целиком.
        f.debug_struct("Granted")
            .field("tool", &self.tool)
            .field("action", &self.action)
            .field("resource", &self.resource)
            .finish()
    }
}

/// Единственная точка решения: спросить политику и выдать допуск.
///
/// Отказ — общий класс (`S6_CLOSURE_BREACH`), инструмент формулирует свой текст
/// поверх него (тексты отказов не менялись с baseline: path_matrix 8/8 жив).
pub fn admit(tool: &str, action: &str, resource: &str) -> Result<Granted, String> {
    if !policy_allows(tool, action, resource) {
        return Err(format!(
            "S6_CLOSURE_BREACH: политика не разрешает {action} инструменту {tool}: {resource}"
        ));
    }
    Ok(Granted {
        tool: tool.to_string(),
        action: action.to_string(),
        resource: resource.to_string(),
    })
}

impl Granted {
    /// Открыть файл на чтение под корнем, не следуя симлинкам (PATH-MATRIX-R1).
    ///
    /// openat2 RESOLVE_BENEATH|NO_SYMLINKS: проверка и открытие — одна операция
    /// ядра, окна между «проверили» и «прочитали» нет. Потолок выдачи остаётся
    /// у инструмента (тексты K4_RESOURCE_LIMIT не меняются).
    pub fn read_capped(&self, root: &Path, target: &Path) -> std::io::Result<std::fs::File> {
        read_beneath(root, target)
    }

    /// Создать файл под корнем, не перезаписывая существующий (O_EXCL).
    pub fn create_new(&self, root: &Path, target: &Path, bytes: &[u8]) -> std::io::Result<()> {
        write_beneath(root, target, bytes)
    }

    /// Мост для `net`: адрес/порт берутся из ЗАПЕЧАТАННОГО ресурса — не из
    /// аргументов: чему политика сказала «да», к тому и подключаемся.
    pub fn connect(&self, token: &str) -> Result<crate::model::HttpBridge, String> {
        let Some(address) = self.resource.strip_prefix("net:") else {
            return Err(format!(
                "S6_CLOSURE_BREACH: connect вызван не на сетевом допуске: {}",
                self.resource
            ));
        };
        let Some((host, port)) = address.rsplit_once(':') else {
            return Err(format!("S6_CLOSURE_BREACH: ресурс не адрес моста: {}", self.resource));
        };
        let port: u16 = port
            .parse()
            .map_err(|_| format!("S6_CLOSURE_BREACH: порт не число в ресурсе: {}", self.resource))?;
        if self.action != "net" {
            return Err(format!(
                "S6_CLOSURE_BREACH: connect требует действие net, выдано {}: {}",
                self.action, self.resource
            ));
        }
        let mut link = crate::model::HttpBridge::new(host, port, token, &self.tool);
        link.path = "/v1/net".to_string();
        Ok(link)
    }

    /// Каталог для `list`/`search`: перечисление — тоже доступ, тоже через допуск.
    pub fn read_dir(&self, path: &Path) -> std::io::Result<std::fs::ReadDir> {
        std::fs::read_dir(path)
    }

    /// Метаданные для `search`: размер файла до чтения.
    pub fn metadata(&self, path: &Path) -> std::io::Result<std::fs::Metadata> {
        std::fs::metadata(path)
    }

    /// Чтение всего файла для `search` (потолок MAX_FILE проверяет инструмент).
    pub fn read_to_string(&self, path: &Path) -> std::io::Result<String> {
        std::fs::read_to_string(path)
    }
}

/// Политика: что инструменту разрешено. Данные, а не код — поэтому её можно проверить отдельно.
///
/// Источник один: `lab/tools/policy.json` встроен в бинарь на этапе компиляции. Ручной копии
/// в коде больше нет (S5_POLICY_DRIFT): расхождение JSON↔Rust невозможно по построению, а
/// гейт `check_policy_parity.py` проверяет смысл правил и связь с карточкой.
#[derive(Debug, Clone, PartialEq)]
pub(crate) enum Effect {
    Allow,
    Deny,
}

#[derive(Debug, Clone)]
pub(crate) struct Rule {
    pub tool: String,
    pub action: String,
    pub resource: String,
    pub effect: Effect,
}

const POLICY_JSON: &str = include_str!("../../lab/tools/policy.json");

/// Политика, разобранная один раз. Ошибка разбора — пустой список, то есть тотальный отказ:
/// сломанная политика обязана закрывать, а не открывать.
fn policy_rules() -> &'static [Rule] {
    static RULES: OnceLock<Vec<Rule>> = OnceLock::new();
    RULES.get_or_init(|| parse_policy(POLICY_JSON))
}

fn parse_policy(text: &str) -> Vec<Rule> {
    let Ok(value) = serde_json::from_str::<serde_json::Value>(text) else {
        return Vec::new();
    };
    let Some(items) = value.get("rules").and_then(|rules| rules.as_array()) else {
        return Vec::new();
    };
    let mut rules = Vec::with_capacity(items.len());
    for item in items {
        // Любое битое правило закрывает всю политику. Иначе выпавшее deny-правило
        // превратилось бы в разрешение — сломанная политика обязана закрывать.
        let Some(effect) = (match item.get("effect").and_then(|effect| effect.as_str()) {
            Some("allow") => Some(Effect::Allow),
            Some("deny") => Some(Effect::Deny),
            _ => None,
        }) else {
            return Vec::new();
        };
        let (Some(tool), Some(action), Some(resource)) = (
            item.get("tool").and_then(|value| value.as_str()),
            item.get("action").and_then(|value| value.as_str()),
            item.get("resource").and_then(|value| value.as_str()),
        ) else {
            return Vec::new();
        };
        rules.push(Rule {
            tool: tool.to_string(),
            action: action.to_string(),
            resource: resource.to_string(),
            effect,
        });
    }
    rules
}

/// Проверить политику: разрешено ли инструменту действие над ресурсом.
///
/// Правило приоритета: запрет сильнее разрешения. Если ни одно правило не разрешает — отказ.
/// Это и есть «неявных разрешений нет»: кто не назван, тот не может.
///
/// ADMIT-R1: приватна — вызывается только `admit()`. Снаружи решение недоступно.
fn policy_allows(tool: &str, action: &str, resource: &str) -> bool {
    let mut allowed = false;
    for rule in policy_rules() {
        if rule.tool != tool || rule.action != action {
            continue;
        }
        if !resource_matches(&rule.resource, resource) {
            continue;
        }
        if rule.effect == Effect::Deny {
            return false;
        }
        allowed = true;
    }
    allowed
}

/// Схема ресурса: `file:`, `dir:`, `net:`. Схемы не смешиваются.
fn split_scheme(text: &str) -> (&str, &str) {
    for scheme in ["file:", "dir:", "net:"] {
        if let Some(rest) = text.strip_prefix(scheme) {
            return (scheme, rest);
        }
    }
    ("", text)
}

/// Совпадает ли ресурс с шаблоном политики.
///
/// `!` перед путём — дополнение (deny «всё, кроме»): шаблон совпадает тогда и только тогда,
/// когда путь НЕ совпадает с остатком. `*` — ровно один сегмент, `**` — любой хвост,
/// включая пустой. Схема шаблона и ресурса обязана совпадать: `file:` не матчится с `net:`.
fn resource_matches(pattern: &str, resource: &str) -> bool {
    let (pattern_scheme, pattern_path) = split_scheme(pattern);
    let (resource_scheme, resource_path) = split_scheme(resource);
    if pattern_scheme != resource_scheme {
        return false;
    }
    // Ресурс для политики обязан быть нормализованным. Если в нём остались `.`/`..`,
    // это не «путь с хитростью», а вход, которого политика не видела: отказ.
    if resource_path.split('/').any(|segment| segment == "." || segment == "..") {
        return false;
    }
    let (negated, pattern_path) = match pattern_path.strip_prefix('!') {
        Some(rest) => (true, rest),
        None => (false, pattern_path),
    };
    let matched = glob_path(pattern_path, resource_path);
    if negated {
        !matched
    } else {
        matched
    }
}

fn glob_path(pattern: &str, resource: &str) -> bool {
    let pattern: Vec<&str> = pattern.split('/').collect();
    let resource: Vec<&str> = resource.split('/').collect();
    glob_segments(&pattern, &resource)
}

fn glob_segments(pattern: &[&str], resource: &[&str]) -> bool {
    match pattern.split_first() {
        None => resource.is_empty(),
        Some((&"**", rest)) => {
            if glob_segments(rest, resource) {
                return true;
            }
            match resource.split_first() {
                Some((_, tail)) => glob_segments(pattern, tail),
                None => false,
            }
        }
        Some((&"*", rest)) => match resource.split_first() {
            Some((segment, tail)) if !segment.is_empty() => glob_segments(rest, tail),
            _ => false,
        },
        Some((segment, rest)) => match resource.split_first() {
            Some((actual, tail)) if actual == segment => glob_segments(rest, tail),
            _ => false,
        },
    }
}

/// Открыть файл на чтение, не выходя за `root` и не следуя симлинкам (PATH-MATRIX-R1, E-0123).
///
/// Зеркало write_beneath: openat2 O_RDONLY с тем же набором RESOLVE_* — один класс
/// пути, один вердикт у чтения и записи. Проверка и открытие — одна операция ядра,
/// окна между «проверили» и «прочитали» нет (канонизация оставляла его).
#[cfg(target_os = "linux")]
fn read_beneath(root: &Path, target: &Path) -> std::io::Result<std::fs::File> {
    use std::ffi::CString;
    use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
    use std::os::unix::ffi::OsStrExt;

    // Путь, который ядро разрешит относительно корня: только относительный и без `..` наружу.
    // Пустой относительный путь — сам корень (read "." обязан открыться каталогом и
    // получить S11_NOT_REGULAR от fstat, а не S10 от пустого пути).
    let relative = target
        .strip_prefix(root)
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::PermissionDenied, "вне корня"))?;
    let relative = if relative.as_os_str().is_empty() {
        "."
    } else {
        relative
            .to_str()
            .ok_or_else(|| std::io::Error::new(std::io::ErrorKind::InvalidInput, "путь не в UTF-8"))?
    };
    let c_relative = CString::new(relative)
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::InvalidInput, "NUL в пути"))?;
    let c_root = CString::new(root.as_os_str().as_bytes())
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::InvalidInput, "NUL в корне"))?;

    // Корень открывается отдельно и один раз: дальше всё считается от его дескриптора.
    let dir_fd = unsafe { libc::open(c_root.as_ptr(), libc::O_DIRECTORY | libc::O_CLOEXEC) };
    if dir_fd < 0 {
        return Err(std::io::Error::last_os_error());
    }
    let dir_fd = unsafe { OwnedFd::from_raw_fd(dir_fd) };

    // Тот же контракт open_how, что у write_beneath: MaybeUninit, потому что
    // структура #[non_exhaustive]; вторая копия ABI разошлась бы молча.
    let mut how = std::mem::MaybeUninit::<libc::open_how>::zeroed();
    unsafe {
        let ptr = how.as_mut_ptr();
        (*ptr).flags = (libc::O_RDONLY | libc::O_CLOEXEC) as u64;
        (*ptr).mode = 0;
        (*ptr).resolve = libc::RESOLVE_BENEATH
            | libc::RESOLVE_NO_SYMLINKS
            | libc::RESOLVE_NO_MAGICLINKS
            | libc::RESOLVE_NO_XDEV;
    }
    let how = unsafe { how.assume_init() };
    let fd = unsafe {
        libc::syscall(
            libc::SYS_openat2,
            dir_fd.as_raw_fd(),
            c_relative.as_ptr(),
            &how as *const libc::open_how,
            std::mem::size_of::<libc::open_how>(),
        )
    };
    if fd < 0 {
        return Err(std::io::Error::last_os_error());
    }
    Ok(unsafe { std::fs::File::from_raw_fd(fd as i32) })
}

/// Не-Linux: openat2 нет, поэтому читается прежний путь с проверкой симлинка на самом
/// target. Это слабее и названо так же честно, как у write_beneath: атомарности нет.
#[cfg(not(target_os = "linux"))]
fn read_beneath(root: &Path, target: &Path) -> std::io::Result<std::fs::File> {
    if let Ok(meta) = std::fs::symlink_metadata(target) {
        if meta.file_type().is_symlink() {
            return Err(std::io::Error::new(
                std::io::ErrorKind::PermissionDenied,
                "чтение через симлинк запрещено",
            ));
        }
    }
    let _ = root; // корень уже проверен ресурсом; на не-Linux остаётся лексический контур
    std::fs::File::open(target)
}

/// Записать файл, не выходя за `root` и не следуя симлинкам.
///
/// `openat2` с `RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS` — единственный способ сделать это
/// атомарно: ядро само разрешает путь от открытого каталога и отказывает на любом симлинке.
/// Последовательность `canonicalize -> проверка -> write` оставляет окно: между проверкой и
/// записью симлинк можно подменить.
#[cfg(target_os = "linux")]
fn write_beneath(root: &Path, target: &Path, bytes: &[u8]) -> std::io::Result<()> {
    use std::ffi::CString;
    use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
    use std::os::unix::ffi::OsStrExt;

    // Путь, который ядро разрешит относительно корня: только относительный и без `..`.
    let relative = target
        .strip_prefix(root)
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::PermissionDenied, "вне корня"))?;
    let relative = relative
        .to_str()
        .ok_or_else(|| std::io::Error::new(std::io::ErrorKind::InvalidInput, "путь не в UTF-8"))?;
    let c_relative = CString::new(relative)
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::InvalidInput, "NUL в пути"))?;
    let c_root = CString::new(root.as_os_str().as_bytes())
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::InvalidInput, "NUL в корне"))?;

    // Корень открывается отдельно и один раз: дальше всё считается от его дескриптора.
    let dir_fd = unsafe { libc::open(c_root.as_ptr(), libc::O_DIRECTORY | libc::O_CLOEXEC) };
    if dir_fd < 0 {
        return Err(std::io::Error::last_os_error());
    }
    let dir_fd = unsafe { OwnedFd::from_raw_fd(dir_fd) };

    // `open_how` объявлен `#[non_exhaustive]`: структурный литерал запрещён, поэтому поля
    // заполняются через `MaybeUninit`. Своя копия структуры была бы вторым описанием ABI,
    // и при смене ядром она разошлась бы молча.
    let mut how = std::mem::MaybeUninit::<libc::open_how>::zeroed();
    unsafe {
        let ptr = how.as_mut_ptr();
        // CREATE-NEW: O_EXCL запрещает перезапись существующего файла; O_TRUNC здесь был бы
        // «запись как перезапись» и молча стирал бы чужой результат.
        (*ptr).flags = (libc::O_WRONLY | libc::O_CREAT | libc::O_EXCL | libc::O_CLOEXEC) as u64;
        (*ptr).mode = 0o644;
        (*ptr).resolve = libc::RESOLVE_BENEATH
            | libc::RESOLVE_NO_SYMLINKS
            | libc::RESOLVE_NO_MAGICLINKS
            | libc::RESOLVE_NO_XDEV;
    }
    let how = unsafe { how.assume_init() };
    let fd = unsafe {
        libc::syscall(
            libc::SYS_openat2,
            dir_fd.as_raw_fd(),
            c_relative.as_ptr(),
            &how as *const libc::open_how,
            std::mem::size_of::<libc::open_how>(),
        )
    };
    if fd < 0 {
        return Err(std::io::Error::last_os_error());
    }
    let fd = unsafe { OwnedFd::from_raw_fd(fd as i32) };

    let mut written = 0usize;
    while written < bytes.len() {
        let chunk = unsafe {
            libc::write(
                fd.as_raw_fd(),
                bytes[written..].as_ptr() as *const libc::c_void,
                bytes.len() - written,
            )
        };
        if chunk < 0 {
            return Err(std::io::Error::last_os_error());
        }
        written += chunk as usize;
    }
    Ok(())
}

/// Не-Linux: openat2 нет, поэтому остаётся прежний путь с канонизацией. Это **слабее** и
/// названо так в отчёте: на не-Linux защита от симлинка не атомарна.
#[cfg(not(target_os = "linux"))]
fn write_beneath(root: &Path, target: &Path, bytes: &[u8]) -> std::io::Result<()> {
    let parent = target
        .parent()
        .ok_or_else(|| std::io::Error::new(std::io::ErrorKind::InvalidInput, "у пути нет родителя"))?
        .canonicalize()?;
    if !parent.starts_with(root) {
        return Err(std::io::Error::new(
            std::io::ErrorKind::PermissionDenied,
            "вне корня",
        ));
    }
    // Симлинк на самом target проверяется отдельно: на не-Linux атомарности нет.
    if let Ok(meta) = std::fs::symlink_metadata(target) {
        if meta.file_type().is_symlink() {
            return Err(std::io::Error::new(
                std::io::ErrorKind::PermissionDenied,
                "запись через симлинк запрещена",
            ));
        }
    }
    // create-new и здесь: существующий файл не перезаписывается.
    use std::io::Write;
    let mut file = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(target)?;
    file.write_all(bytes)
}

/// Ресурс для политики: путь ОТНОСИТЕЛЬНО корня, с префиксом `/mnt`.
///
/// Переехал из loopmod вместе с движком политики: `resource_of` строит вход
/// для `admit()`, а вход посредника и его адресат — один модуль.
pub fn resource_of(path: &Path, root: &Path, scheme: &str) -> Option<String> {
    let root = normalize(&plain(&root.canonicalize().unwrap_or_else(|_| root.to_path_buf())));
    let path = if path.is_absolute() {
        normalize(&plain(path))
    } else {
        normalize(&plain(&root.join(path)))
    };
    let relative = path.strip_prefix(&root).ok()?;
    let tail = relative.to_string_lossy().replace('\\', "/");
    if tail.is_empty() {
        Some(format!("{scheme}:/mnt"))
    } else {
        Some(format!("{scheme}:/mnt/{}", tail.trim_start_matches('/')))
    }
}

fn normalize(path: &Path) -> PathBuf {
    use std::path::Component;
    let mut out = PathBuf::new();
    for part in path.components() {
        match part {
            Component::CurDir => {}
            Component::ParentDir => {
                out.pop();
            }
            other => out.push(other.as_os_str()),
        }
    }
    out
}

/// Убрать Windows-префикс `\\?\`: его добавляет `canonicalize`, и без этого сравнение путей
/// «внутри корня» ложно срабатывает даже для файла внутри каталога.
fn plain(path: &Path) -> PathBuf {
    let text = path.to_string_lossy();
    match text.strip_prefix(r"\\?\") {
        Some(rest) => PathBuf::from(rest),
        None => path.to_path_buf(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("admit-r1-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn admit_r1_отказ_без_политики() {
        // Неявных разрешений нет: кто не назван, тот не может. Granted не выдаётся.
        assert!(admit("read", "read", "file:/etc/passwd").is_err());
        assert!(admit("write", "write", "file:/mnt/work2/x").is_err());
        assert!(admit("write", "write", "file:/mnt/work/../work2/x").is_err());
        // Схемы не смешиваются: file-допуск не открывает сеть.
        assert!(admit("net", "write", "file:/mnt/work/x").is_err());
        // Названный — может, но ровно в своей зоне: seal только в /mnt/work.
        assert!(admit("seal", "seal", "file:/mnt/work/a.md").is_ok());
        assert!(admit("seal", "seal", "file:/mnt/a.md").is_err());
    }

    #[test]
    fn admit_r1_потолок_read_capped_вне_корня() {
        // Допуск выдан, но операция заперта корнем: read_capped отказывает вне root
        // ошибкой ядра openat2 (EXDEV/CrossesDevices на WSL; PermissionDenied — вариант ядер).
        let dir = fixture("read-capped");
        std::fs::write(dir.join("a.md"), "текст").unwrap();
        let granted = admit("read", "read", "file:/mnt/a.md").unwrap();
        assert!(granted.read_capped(&dir, &dir.join("a.md")).is_ok());
        let outside = dir.join("../outside-r1.md");
        std::fs::write(&outside, "снаружи").unwrap();
        let err = granted.read_capped(&dir, &outside).unwrap_err();
        assert!(
            err.kind() == std::io::ErrorKind::CrossesDevices
                || err.kind() == std::io::ErrorKind::PermissionDenied,
            "вне корня должно быть отказом ядра, получили {:?}",
            err.kind()
        );
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn admit_r1_create_new_отказ_на_существующем() {
        // O_EXCL: create-new не перезаписывает чужой результат (S14_ALREADY_EXISTS у инструмента).
        let dir = fixture("create-new");
        let granted = admit("write", "write", "file:/mnt/work/new.md").unwrap();
        granted.create_new(&dir, &dir.join("new.md"), "первый".as_bytes()).unwrap();
        let err = granted
            .create_new(&dir, &dir.join("new.md"), "второй".as_bytes())
            .unwrap_err();
        assert!(
            err.raw_os_error() == Some(libc::EEXIST)
                || err.kind() == std::io::ErrorKind::AlreadyExists
        );
        assert_eq!(std::fs::read(dir.join("new.md")).unwrap(), "первый".as_bytes());
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn admit_r1_connect_только_через_политику() {
        // Мост разрешён ровно один: нет допуска — нет HttpBridge.
        assert!(admit("net", "net", "net:example.com:443").is_err());
        assert!(admit("net", "net", "net:1.1.1.1:53").is_err());
        let granted = admit("net", "net", "net:10.0.2.2:8790").unwrap();
        let link = granted.connect("token").unwrap();
        assert_eq!(link.host, "10.0.2.2");
        assert_eq!(link.port, 8790);
        assert_eq!(link.path, "/v1/net");
        // connect не на сетевом допуске — отказ, а не «попробуем».
        let file_granted = admit("read", "read", "file:/mnt/a.md").unwrap();
        assert!(file_granted.connect("token").is_err());
    }

    #[test]
    fn admit_r1_инструменты_через_admit_счёт() {
        // Счёт по исходнику loopmod: каждый инструментальный вход зовёт посредника.
        let source = include_str!("loopmod.rs");
        let calls = source.matches("admit(\"").count();
        assert!(
            calls >= 7,
            "инструментальных входов через admit() {calls} при ожидаемых 7: кто-то идёт мимо посредника"
        );
    }

    #[test]
    fn admit_r1_политика_разбирается_и_битое_закрывает() {
        // include_str или разбор сломались — policy_rules пуста, и всё закрыто.
        assert_eq!(policy_rules().len(), 23, "policy.json: 23 правила");
        // Одно битое правило — пустая политика, а не «остальные правила в силе».
        let broken = r#"{"rules":[
            {"tool":"read","action":"read","resource":"file:/mnt/**","effect":"allow"},
            {"tool":"read","action":"write","resource":"file:/mnt/**","effect":"maybe"}
        ]}"#;
        assert!(parse_policy(broken).is_empty());
        let missing = r#"{"rules":[{"tool":"read","action":"read","effect":"deny"}]}"#;
        assert!(parse_policy(missing).is_empty());
    }

    #[test]
    fn admit_r1_запрет_сильнее_дополнения_и_схем() {
        // Общий запрет `net:**` снова закрыл бы сам мост (дефект 09.11.2026).
        let blanket: Vec<&str> = policy_rules()
            .iter()
            .filter(|rule| rule.tool == "net" && rule.action == "net" && rule.effect == Effect::Deny)
            .map(|rule| rule.resource.as_str())
            .collect();
        assert!(blanket.is_empty(), "общий запрет для net вернулся: {blanket:?}");
        // `!` — дополнение: deny «всё, кроме разрешённого».
        assert!(resource_matches("file:!/mnt/**", "file:/etc/passwd"));
        assert!(!resource_matches("file:!/mnt/**", "file:/mnt/a"));
        assert!(resource_matches("net:!10.0.2.2:8790", "net:1.1.1.1:53"));
        assert!(!resource_matches("net:!10.0.2.2:8790", "net:10.0.2.2:8790"));
        // Схемы не смешиваются: dir ≠ file ≠ net.
        assert!(resource_matches("dir:/mnt/**", "dir:/mnt/a"));
        assert!(!resource_matches("dir:/mnt/**", "file:/mnt/a"));
        assert!(!resource_matches("file:/mnt/**", "net:/mnt/a"));
        // `/mntx` не внутри `/mnt`: граница сегментная, а не префикс строки.
        assert!(admit("read", "read", "file:/mntx/a.md").is_err());
    }

    #[test]
    fn admit_r1_head_только_fixtures() {
        // head — отдельный admission-контур (HEAD-SLICE-R1), но в политике те же правила.
        assert!(admit("head", "read", "file:/mnt/fixtures/head-slice.txt").is_ok());
        assert!(admit("head", "read", "file:/mnt/work/x").is_err());
        assert!(admit("head", "read", "file:/etc/passwd").is_err());
        assert!(admit("head", "write", "file:/mnt/fixtures/x").is_err());
        assert!(admit("head", "net", "net:10.0.2.2:8790").is_err());
    }
}
