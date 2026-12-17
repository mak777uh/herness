//! D-83/task-59 slice: safe-mode hook для UI.
//!
//! Флаг пишет `rescue safe-mode --on` в `data/safe-mode` (домашний каталог UI).
//! UI применяет его **на старте**: не грузит UI-модули, отменяет AUTO_ASK, не
//! запускает continuous/авто-раунд цели/авто-разбор доски и показывает баннер.
//! Это не owner-auth и не откат; сам root rescue не меняет.

use std::path::{Path, PathBuf};

pub fn flag_path(data_dir: &Path) -> PathBuf {
    data_dir.join("safe-mode")
}

pub fn is_active(data_dir: &Path) -> bool {
    flag_path(data_dir).is_file()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn safe_mode_flag_activates_and_disappears() {
        let dir = std::env::temp_dir().join(format!("herness-ui-safe-{}", crate::room::rand_hex(6)));
        assert!(!is_active(&dir));
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(flag_path(&dir), "{}").unwrap();
        assert!(is_active(&dir));
        std::fs::remove_file(flag_path(&dir)).unwrap();
        assert!(!is_active(&dir));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
