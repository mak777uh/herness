// Read-only replica of herness-ui/src/room.rs::readiness_fingerprint (temp fixture only).
use std::collections::hash_map::DefaultHasher;
use std::fs;
use std::hash::{Hash, Hasher};
use std::path::Path;
use std::time::UNIX_EPOCH;

fn sig_line(out: &mut Vec<String>, root: &Path, rel: &str) {
    let path = root.join(rel);
    match fs::metadata(&path) {
        Ok(meta) => {
            let mtime = meta.modified().ok()
                .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
                .map(|d| d.as_millis()).unwrap_or(0);
            out.push(format!("{rel}:{}:{mtime}", meta.len()));
        }
        Err(_) => out.push(format!("{rel}:missing")),
    }
}

fn collect_dir_sigs(out: &mut Vec<String>, root: &Path, rel_dir: &str, depth: usize) {
    if depth == 0 { return; }
    let Ok(entries) = fs::read_dir(root.join(rel_dir)) else { return; };
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        let rel = format!("{rel_dir}/{name}");
        if entry.path().is_dir() {
            collect_dir_sigs(out, root, &rel, depth - 1);
        } else {
            sig_line(out, root, &rel);
        }
    }
}

fn content_hash(path: &Path) -> Option<String> {
    let bytes = fs::read(path).ok()?;
    let mut hash: u64 = 0xcbf2_9ce4_8422_2325;
    for byte in bytes {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    Some(format!("{hash:016x}"))
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let root = Path::new(&args[1]);
    let mut lines: Vec<String> = Vec::new();
    for rel in [
        "lab/room.json", "core-rs/acc.img", "core-rs/hs-core",
        "core-rs/boot/vmlinuz-own-hardened2", "core-rs/boot/initramfs.cpio.gz",
        "README.md", "CLAIMS.md", "NOT-CLAIMED.md",
    ] {
        sig_line(&mut lines, root, rel);
    }
    let manifest_rel = "lab/room.json";
    lines.push(format!("{manifest_rel}:content:{}",
        content_hash(&root.join(manifest_rel)).unwrap_or_else(|| "none".to_string())));
    if let Ok(entries) = fs::read_dir(root.join("core-rs").join("boot")) {
        for entry in entries.flatten() {
            let name = entry.file_name().to_string_lossy().to_string();
            if name.starts_with("vmlinuz") || name.starts_with("initramfs") {
                sig_line(&mut lines, root, &format!("core-rs/boot/{name}"));
            }
        }
    }
    collect_dir_sigs(&mut lines, root, "docs", 3);
    collect_dir_sigs(&mut lines, root, "bin", 1);
    lines.sort();
    lines.dedup();
    let mut hasher = DefaultHasher::new();
    for line in &lines { line.hash(&mut hasher); }
    print!("{:016x}", hasher.finish());
}
