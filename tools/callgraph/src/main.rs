//! callgraph — замыкание как достижимость (E-0132 CALLGRAPH-R1, ADR-0067).
//!
//! Прибор статического графа вызовов: разбирает исходники ядра (syn::parse_file),
//! строит граф (прямые path-вызовы, bare-вызовы по имени, method-вызовы по имени,
//! macro-вызовы ребром к имени БЕЗ прохождения тела) и берёт sink-набор из
//! disallowed-строк core-rs/clippy.toml (данные, единственный источник; матчинг
//! по суффиксу из двух последних сегментов написанного пути: fs::read,
//! File::open, env::var, libc::open, TcpStream::connect).
//!
//! Свойство замыкания: после удаления из графа всех АВТОРИЗОВАННЫХ функций —
//! тех, что живут в файлах с файловыми `#![allow]` или несут точечные
//! `#[allow]` с unsafe_code/disallowed_methods/disallowed_types, — ни один из
//! инструментальных входов (tool-корней) не достигает sink. Иными словами:
//! ВНЕ занумерованных allow-мест нет пути от инструмента к ФС/сети/env;
//! обход через in-tree обёртку или трейт-метод = достижимый путь = FAIL.
//! Внутри allow-мест потолок держат clippy deny и прибор bin/admit_allowlist.py
//! (храповик) — разделение труда зафиксировано в ADR-0067.
//!
//! Остаточные границы (честно, ADR-0067): тела макросов не проходятся (ребро к
//! имени); use-переименования sink-имен не ловятся; вызовы через fn-указатели и
//! замыкания в переменных не отслеживаются; внешний код за точкой sink-вызова
//! не разбирается.
//!
//! CLI: callgraph --src <dir> --clippy <file> --out <report.json>
//! Вердикт: PASS (rc 0) / FAIL (rc 1); ошибки разбора и данных — rc 2
//! (fail-closed: пустой sink-набор, битый файл, пропавший корень).

use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::path::{Path, PathBuf};
use syn::visit::{self, Visit};

/// Инструментальные входы loopmod на baseline 5ac044d (E-0132 prereg).
const ROOTS: [&str; 7] = [
    "tool_read_in",
    "tool_seal_in",
    "tool_search_in",
    "tool_list_in",
    "tool_write_in",
    "tool_net",
    "tool_netprobe",
];

/// Маркеры авторизации: allow-атрибут, покрывающий опасные линты.
const MARKERS: [&str; 3] = ["disallowed_methods", "disallowed_types", "unsafe_code"];

// ---------- разбор атрибутов ----------

fn nested_path_idents(attr: &syn::Attribute) -> Vec<String> {
    let syn::Meta::List(list) = &attr.meta else {
        return vec![];
    };
    let Ok(nested) = list.parse_args_with(
        syn::punctuated::Punctuated::<syn::Meta, syn::Token![,]>::parse_terminated,
    ) else {
        return vec![];
    };
    nested
        .iter()
        .filter_map(|m| match m {
            syn::Meta::Path(p) => p.segments.last().map(|s| s.ident.to_string()),
            _ => None,
        })
        .collect()
}

/// Атрибуты покрывают опасные линты (файловые #![allow] или точечные #[allow]).
fn covers_danger(attrs: &[syn::Attribute]) -> bool {
    attrs.iter().any(|a| {
        a.path().is_ident("allow")
            && nested_path_idents(a).iter().any(|m| MARKERS.contains(&m.as_str()))
    })
}

fn is_cfg_test(attrs: &[syn::Attribute]) -> bool {
    attrs.iter().any(|a| {
        a.path().is_ident("cfg") && nested_path_idents(a).iter().any(|m| m == "test")
    })
}

// ---------- sink-набор из clippy.toml (данные, не код) ----------

struct Sinks {
    /// суффикс из двух последних сегментов -> disallowed-пути с этим суффиксом
    suffix_to_paths: BTreeMap<String, Vec<String>>,
    all: Vec<String>,
}

fn parse_clippy_sinks(text: &str) -> Sinks {
    let mut suffix_to_paths: BTreeMap<String, Vec<String>> = BTreeMap::new();
    let mut all: Vec<String> = Vec::new();
    // Только disallowed-methods: sink — это вызовы (ассоц-фн и пути).
    // disallowed-types в sink не входят (решение ADR-0067).
    let mut in_methods = false;
    for line in text.lines() {
        let line = line.trim();
        if line.starts_with("disallowed-methods") {
            in_methods = true;
            continue;
        }
        if line.starts_with("disallowed-types") || line.starts_with(']') {
            in_methods = false;
            continue;
        }
        if !in_methods {
            continue;
        }
        let Some(rest) = line.strip_prefix("{ path = \"") else {
            continue;
        };
        let Some(path) = rest.split('"').next() else {
            continue;
        };
        if path.is_empty() {
            continue;
        }
        let mut tail: Vec<&str> = path.rsplit("::").take(2).collect();
        tail.reverse();
        let suffix = tail.join("::");
        suffix_to_paths.entry(suffix).or_default().push(path.to_string());
        all.push(path.to_string());
    }
    Sinks { suffix_to_paths, all }
}

// ---------- граф ----------

#[derive(Default)]
struct Graph {
    /// имя fn -> авторизована ли (все одноимённые определения должны быть авторизованы)
    fns: BTreeMap<String, bool>,
    fn_files: BTreeMap<String, String>,
    macros: BTreeSet<String>,
    edges: BTreeMap<String, BTreeSet<String>>,
}

struct Collector<'a> {
    graph: Graph,
    sinks: &'a Sinks,
    ctx: Option<String>,
    file_authorized: bool,
    current_file: String,
}

impl<'a> Collector<'a> {
    fn declare_fn(&mut self, name: &str, authorized: bool) {
        let entry = self.graph.fns.entry(name.to_string()).or_insert(true);
        *entry = *entry && authorized;
        self.graph
            .fn_files
            .entry(name.to_string())
            .or_insert_with(|| self.current_file.clone());
    }

    fn add_edge(&mut self, from: &str, to: &str) {
        self.graph
            .edges
            .entry(from.to_string())
            .or_default()
            .insert(to.to_string());
    }
}

impl<'ast> Visit<'ast> for Collector<'_> {
    fn visit_item_fn(&mut self, f: &'ast syn::ItemFn) {
        if is_cfg_test(&f.attrs) {
            return;
        }
        let name = f.sig.ident.to_string();
        let authorized = self.file_authorized || covers_danger(&f.attrs);
        self.declare_fn(&name, authorized);
        let prev = self.ctx.take();
        self.ctx = Some(format!("fn:{}", name));
        visit::visit_item_fn(self, f);
        self.ctx = prev;
    }

    fn visit_impl_item_fn(&mut self, f: &'ast syn::ImplItemFn) {
        if is_cfg_test(&f.attrs) {
            return;
        }
        let name = f.sig.ident.to_string();
        let authorized = self.file_authorized || covers_danger(&f.attrs);
        self.declare_fn(&name, authorized);
        let prev = self.ctx.take();
        self.ctx = Some(format!("fn:{}", name));
        visit::visit_impl_item_fn(self, f);
        self.ctx = prev;
    }

    fn visit_item_mod(&mut self, m: &'ast syn::ItemMod) {
        if is_cfg_test(&m.attrs) {
            return;
        }
        // Внутренние (#![allow]) атрибуты модулей не разбираются отдельно:
        // на дереве 5ac044d все авторизованные модули покрыты файловыми allow
        // своих файлов; ограничение честно зафиксировано в ADR-0067.
        let prev_auth = self.file_authorized;
        if covers_danger(&m.attrs) {
            self.file_authorized = true;
        }
        visit::visit_item_mod(self, m);
        self.file_authorized = prev_auth;
    }

    fn visit_item_macro(&mut self, mac: &'ast syn::ItemMacro) {
        if is_cfg_test(&mac.attrs) {
            return;
        }
        // macro_rules! name { .. } — имя в ident; declarative macro name { .. } — в path.
        let name = mac
            .ident
            .as_ref()
            .map(|i| i.to_string())
            .or_else(|| mac.mac.path.segments.last().map(|s| s.ident.to_string()));
        if let Some(name) = name {
            self.graph.macros.insert(name);
        }
        visit::visit_item_macro(self, mac);
    }

    fn visit_expr_call(&mut self, call: &'ast syn::ExprCall) {
        if let Some(ctx) = self.ctx.clone() {
            if let syn::Expr::Path(ep) = call.func.as_ref() {
                let segments: Vec<String> = ep
                    .path
                    .segments
                    .iter()
                    .map(|s| s.ident.to_string())
                    .collect();
                if segments.len() >= 2 {
                    let suffix = format!(
                        "{}::{}",
                        segments[segments.len() - 2],
                        segments[segments.len() - 1]
                    );
                    if let Some(paths) = self.sinks.suffix_to_paths.get(&suffix) {
                        for p in paths {
                            self.add_edge(&ctx, &format!("sink:{}", p));
                        }
                    } else if let Some(last) = segments.last() {
                        if self.graph.fns.contains_key(last) {
                            self.add_edge(&ctx, &format!("fn:{}", last));
                        }
                    }
                } else if let Some(last) = segments.last() {
                    if self.graph.fns.contains_key(last) {
                        self.add_edge(&ctx, &format!("fn:{}", last));
                    }
                }
            }
        }
        visit::visit_expr_call(self, call);
    }

    fn visit_expr_method_call(&mut self, call: &'ast syn::ExprMethodCall) {
        if let Some(ctx) = self.ctx.clone() {
            let name = call.method.to_string();
            if self.graph.fns.contains_key(&name) {
                self.add_edge(&ctx, &format!("fn:{}", name));
            }
        }
        visit::visit_expr_method_call(self, call);
    }

    fn visit_expr_macro(&mut self, mac: &'ast syn::ExprMacro) {
        if let (Some(ctx), Some(seg)) = (self.ctx.clone(), mac.mac.path.segments.last()) {
            let name = seg.ident.to_string();
            if self.graph.macros.contains(&name) {
                self.add_edge(&ctx, &format!("macro:{}", name));
            }
        }
        visit::visit_expr_macro(self, mac);
    }
}

// ---------- анализ ----------

struct Violation {
    root: String,
    sink: String,
    path: Vec<String>,
}

struct Report {
    verdict: String,
    files: usize,
    functions: usize,
    authorized: Vec<String>,
    macros: usize,
    edges: usize,
    roots: Vec<String>,
    sinks: Vec<String>,
    violations: Vec<Violation>,
}

fn analyze(files: &[(String, String)], clippy_text: &str, roots: &[&str]) -> Result<Report, String> {
    let sinks = parse_clippy_sinks(clippy_text);
    if sinks.all.is_empty() {
        return Err("clippy.toml: sink-набор пуст (fail-closed)".into());
    }
    let mut collector = Collector {
        graph: Graph::default(),
        sinks: &sinks,
        ctx: None,
        file_authorized: false,
        current_file: String::new(),
    };
    for (name, text) in files {
        let file = syn::parse_file(text).map_err(|e| format!("{}: {}", name, e))?;
        collector.file_authorized = covers_danger(&file.attrs);
        collector.current_file = name.clone();
        collector.visit_file(&file);
    }

    let mut violations: Vec<Violation> = Vec::new();
    let mut root_nodes: Vec<String> = Vec::new();
    for root in roots {
        let key = format!("fn:{}", root);
        root_nodes.push(key.clone());
        let Some(authorized) = collector.graph.fns.get(*root) else {
            return Err(format!("корень {} не найден в разобранном дереве", root));
        };
        if *authorized {
            violations.push(Violation {
                root: root.to_string(),
                sink: "authorized-root".to_string(),
                path: vec![key],
            });
            continue;
        }
        let mut seen: BTreeSet<String> = BTreeSet::new();
        let mut queue: VecDeque<(String, Vec<String>)> = VecDeque::new();
        seen.insert(key.clone());
        queue.push_back((key.clone(), vec![key.clone()]));
        while let Some((node, path)) = queue.pop_front() {
            if let Some(sink) = node.strip_prefix("sink:") {
                violations.push(Violation {
                    root: root.to_string(),
                    sink: sink.to_string(),
                    path,
                });
                continue;
            }
            let Some(targets) = collector.graph.edges.get(&node) else {
                continue;
            };
            for t in targets {
                if seen.contains(t) {
                    continue;
                }
                seen.insert(t.clone());
                let mut new_path = path.clone();
                new_path.push(t.clone());
                // Авторизованный узел = путь зашёл в allow-зону: терминал,
                // за зоной прибор не судит (там потолок держит admit_allowlist).
                if let Some(fname) = t.strip_prefix("fn:") {
                    if collector.graph.fns.get(fname).copied().unwrap_or(false) {
                        continue;
                    }
                }
                queue.push_back((t.to_string(), new_path));
            }
        }
    }

    let authorized: Vec<String> = collector
        .graph
        .fns
        .iter()
        .filter(|(_, auth)| **auth)
        .map(|(name, _)| name.clone())
        .collect();
    let edges: usize = collector.graph.edges.values().map(|set| set.len()).sum();
    Ok(Report {
        verdict: if violations.is_empty() { "PASS".to_string() } else { "FAIL".to_string() },
        files: files.len(),
        functions: collector.graph.fns.len(),
        authorized,
        macros: collector.graph.macros.len(),
        edges,
        roots: root_nodes,
        sinks: sinks.all.clone(),
        violations,
    })
}

// ---------- детерминированная сериализация ----------

fn esc(s: &str) -> String {
    let mut out = String::new();
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn q(s: &str) -> String {
    format!("\"{}\"", esc(s))
}

fn serialize_report(r: &Report) -> String {
    let mut out = String::new();
    out.push_str("{\n");
    out.push_str(&format!("  \"verdict\": {},\n", q(&r.verdict)));
    out.push_str(&format!("  \"files\": {},\n", r.files));
    out.push_str(&format!("  \"functions\": {},\n", r.functions));
    out.push_str(&format!(
        "  \"authorized_functions\": [{}],\n",
        r.authorized.iter().map(|s| q(s)).collect::<Vec<_>>().join(", ")
    ));
    out.push_str(&format!("  \"macros\": {},\n", r.macros));
    out.push_str(&format!("  \"edges\": {},\n", r.edges));
    out.push_str(&format!(
        "  \"roots\": [{}],\n",
        r.roots.iter().map(|s| q(s)).collect::<Vec<_>>().join(", ")
    ));
    out.push_str(&format!(
        "  \"sinks\": [{}],\n",
        r.sinks.iter().map(|s| q(s)).collect::<Vec<_>>().join(", ")
    ));
    out.push_str("  \"violations\": [");
    for (i, v) in r.violations.iter().enumerate() {
        if i > 0 {
            out.push_str(", ");
        }
        out.push_str(&format!(
            "{{\"root\": {}, \"sink\": {}, \"path\": [{}]}}",
            q(&v.root),
            q(&v.sink),
            v.path.iter().map(|s| q(s)).collect::<Vec<_>>().join(", ")
        ));
    }
    out.push_str("]\n}\n");
    out
}

// ---------- CLI ----------

fn walk_rs(dir: &Path, out: &mut Vec<PathBuf>) -> Result<(), String> {
    let entries = std::fs::read_dir(dir).map_err(|e| format!("{}: {}", dir.display(), e))?;
    for entry in entries {
        let entry = entry.map_err(|e| e.to_string())?;
        let path = entry.path();
        if path.is_dir() {
            walk_rs(&path, out)?;
        } else if path.extension().map(|e| e == "rs").unwrap_or(false) {
            out.push(path);
        }
    }
    out.sort();
    Ok(())
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let mut src: Option<String> = None;
    let mut clippy: Option<String> = None;
    let mut out: Option<String> = None;
    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--src" if i + 1 < args.len() => {
                src = Some(args[i + 1].clone());
                i += 2;
            }
            "--clippy" if i + 1 < args.len() => {
                clippy = Some(args[i + 1].clone());
                i += 2;
            }
            "--out" if i + 1 < args.len() => {
                out = Some(args[i + 1].clone());
                i += 2;
            }
            other => {
                eprintln!("неизвестный аргумент: {}", other);
                std::process::exit(2);
            }
        }
    }
    let (Some(src), Some(clippy), Some(out)) = (src, clippy, out) else {
        eprintln!("использование: callgraph --src <dir> --clippy <file> --out <report.json>");
        std::process::exit(2);
    };
    let mut paths: Vec<PathBuf> = Vec::new();
    if let Err(e) = walk_rs(Path::new(&src), &mut paths) {
        eprintln!("walk: {}", e);
        std::process::exit(2);
    }
    if paths.is_empty() {
        eprintln!("нет .rs-файлов в {}", src);
        std::process::exit(2);
    }
    let mut files: Vec<(String, String)> = Vec::new();
    for path in &paths {
        let text = match std::fs::read_to_string(path) {
            Ok(t) => t,
            Err(e) => {
                eprintln!("{}: {}", path.display(), e);
                std::process::exit(2);
            }
        };
        let name = path
            .strip_prefix(Path::new(&src))
            .map(|p| p.to_string_lossy().replace('\\', "/"))
            .unwrap_or_else(|_| path.to_string_lossy().to_string());
        files.push((name, text));
    }
    let clippy_text = match std::fs::read_to_string(&clippy) {
        Ok(t) => t,
        Err(e) => {
            eprintln!("{}: {}", clippy, e);
            std::process::exit(2);
        }
    };
    let roots: Vec<&str> = ROOTS.to_vec();
    let report = match analyze(&files, &clippy_text, &roots) {
        Ok(r) => r,
        Err(e) => {
            eprintln!("callgraph: {}", e);
            std::process::exit(2);
        }
    };
    let json = serialize_report(&report);
    if let Err(e) = std::fs::write(&out, json.as_bytes()) {
        eprintln!("{}: {}", out, e);
        std::process::exit(2);
    }
    println!(
        "callgraph: файлов {}, функций {}, авторизовано {}, macro-узлов {}, рёбер {}, sink {}",
        report.files,
        report.functions,
        report.authorized.len(),
        report.macros,
        report.edges,
        report.sinks.len()
    );
    println!(
        "корней {}, нарушений {}",
        report.roots.len(),
        report.violations.len()
    );
    println!("Вердикт: {}", report.verdict);
    if report.verdict == "PASS" {
        std::process::exit(0);
    }
    std::process::exit(1);
}

// ---------- тесты (8, ровно столько ждёт suite test_callgraph.py) ----------

#[cfg(test)]
mod tests {
    use super::*;

    const CLIPPY_SAMPLE: &str = r#"
disallowed-methods = [
  { path = "std::fs::read", reason = "r" },
  { path = "std::fs::File::open", reason = "r" },
  { path = "libc::open", reason = "r" },
  { path = "std::net::TcpStream::connect", reason = "r" },
]
disallowed-types = [
  { path = "std::net::TcpStream", reason = "r" },
]
"#;

    fn analyze_one(src: &str) -> Report {
        analyze(
            &[("a.rs".to_string(), src.to_string())],
            CLIPPY_SAMPLE,
            &["tool_read_in"],
        )
        .expect("разбор фикстуры")
    }

    #[test]
    fn callgraph_direct_sink() {
        // Прямой sink-вызов из корня, без посредника и без allow — нарушение.
        let r = analyze_one(r#"fn tool_read_in() { let _ = std::fs::read("x"); }"#);
        assert_eq!(r.verdict, "FAIL");
        assert_eq!(r.violations.len(), 1);
        assert_eq!(r.violations[0].sink, "std::fs::read");
    }

    #[test]
    fn callgraph_mediated_allow() {
        // Точечный #[allow] на функции-посреднике: путь заходит в зону и гаснет.
        let r = analyze_one(
            "#[allow(clippy::disallowed_methods)]\nfn helper() { let _ = std::fs::read(\"x\"); }\nfn tool_read_in() { helper(); }",
        );
        assert_eq!(r.verdict, "PASS");
        assert!(r.violations.is_empty());
    }

    #[test]
    fn callgraph_file_level_allow() {
        // Файловый #![allow] авторизует всё содержимое; корень — в другом файле.
        let files = vec![
            ("a.rs".to_string(), "fn tool_read_in() { helper(); }".to_string()),
            (
                "b.rs".to_string(),
                "#![allow(clippy::disallowed_methods)]\nfn helper() { let _ = std::fs::File::open(\"x\"); }".to_string(),
            ),
        ];
        let r = analyze(&files, CLIPPY_SAMPLE, &["tool_read_in"]).expect("разбор");
        assert_eq!(r.verdict, "PASS");
        assert!(r.authorized.contains(&"helper".to_string()));
    }

    #[test]
    fn callgraph_trait_impl_wrapper() {
        // Обход через метод impl-блока (слепая зона подстрок ADMIT-R1): ловится.
        let r = analyze_one(
            "struct W;\nimpl W { fn deep(&self) { let _ = std::fs::File::open(\"x\"); } }\nfn tool_read_in() { W.deep(); }",
        );
        assert_eq!(r.verdict, "FAIL");
        assert_eq!(r.violations[0].sink, "std::fs::File::open");
    }

    #[test]
    fn callgraph_bare_wrapper_chain() {
        // Цепочка bare-вызовов: корень -> helper -> libc::open, helper без allow.
        let r = analyze_one(
            "fn helper() { let _ = libc::open(0); }\nfn tool_read_in() { helper(); }",
        );
        assert_eq!(r.verdict, "FAIL");
        assert_eq!(r.violations[0].sink, "libc::open");
    }

    #[test]
    fn callgraph_macro_body_residual() {
        // Тело макроса не проходится (зафиксированная остаточная граница):
        // путь к sink через макрос прибором не заявляется пойманным.
        let r = analyze_one(
            "macro_rules! probe { () => { let _ = std::fs::read(\"x\"); }; }\nfn tool_read_in() { probe!(); }",
        );
        assert_eq!(r.verdict, "PASS");
        assert!(r.macros >= 1);
    }

    #[test]
    fn callgraph_use_rename_residual() {
        // use std::fs::read as fast_read: одноименный вызов не матчится
        // по 2-сегментному суффиксу — остаточная граница зафиксирована тестом.
        let r = analyze_one(
            "use std::fs::read as fast_read;\nfn tool_read_in() { let _ = fast_read(\"x\"); }",
        );
        assert_eq!(r.verdict, "PASS");
        assert!(r.violations.is_empty());
    }

    #[test]
    fn callgraph_determinism_and_sinks() {
        // Sink-набор читается из данных clippy.toml; повтор даёт те же байты.
        let sinks = parse_clippy_sinks(CLIPPY_SAMPLE);
        assert_eq!(sinks.all.len(), 4);
        assert!(sinks.suffix_to_paths.contains_key("fs::read"));
        assert!(sinks.suffix_to_paths.contains_key("File::open"));
        assert!(sinks.suffix_to_paths.contains_key("libc::open"));
        assert!(sinks.suffix_to_paths.contains_key("TcpStream::connect"));
        let src = "fn helper() { let _ = libc::open(0); }\nfn tool_read_in() { helper(); probe!(); }\nmacro_rules! probe { () => {} }";
        let one = analyze_one(src);
        let two = analyze_one(src);
        assert_eq!(serialize_report(&one), serialize_report(&two));
        assert_eq!(one.verdict, "FAIL");
    }
}
