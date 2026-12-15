//! E-013: общий корпус и запросы для сравнения opencode-search и своего линейного поиска.

pub fn corpus(n: usize) -> Vec<String> {
    let mut rows = Vec::with_capacity(n);
    let roots = ["src", "docs", "crates", "tests", "lab", "research", "core-rs", "bin"];
    let stems = [
        "module", "file", "search", "index", "path", "readme", "report", "notes", "claim",
        "refusal", "journal", "policy", "room", "bridge", "cell", "timer", "goal", "attach",
    ];
    let exts = ["rs", "md", "json", "py", "ps1", "txt", "toml", "yml"];
    let cyr = ["раздел", "файл", "заметка", "отчёт", "правило", "журнал", "поиск", "ячейка"];
    for i in 0..n {
        let root = roots[i % roots.len()];
        let stem = stems[(i / 3) % stems.len()];
        let ext = exts[i % exts.len()];
        let row = if i % 5 == 0 {
            format!("{root}/цикл_{}/{} ({}).{ext}", i % 37, cyr[i % cyr.len()], i)
        } else if i % 7 == 0 {
            format!("{root}/NOT-CLAIMED/{stem}_{i}.{ext}")
        } else {
            format!("{root}/{}/{}_v{}.{ext}", stems[(i / 5) % stems.len()], stem, i % 11)
        };
        rows.push(row);
    }
    rows
}

pub fn queries() -> Vec<&'static str> {
    vec![
        "module_1",
        "search",
        "NOT-CLAIMED",
        "раздел",
        "файл",
        "journal",
        "src/module",
        "policy",
        "таймер",
        "index_v7",
    ]
}

pub const ITERS: usize = 200;
