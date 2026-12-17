use std::time::Instant;

use e013_search_bench::{corpus, queries, ITERS};

fn main() {
    let rows = corpus(10_000);
    // «свой линейный поиск»: предпосчитать lower-копии (индекс), затем скан contains.
    let started = Instant::now();
    let lower: Vec<String> = rows.iter().map(|r| r.to_lowercase()).collect();
    let build_ms = started.elapsed().as_secs_f64() * 1000.0;
    let mut total_us = 0.0f64;
    let mut calls = 0usize;
    let mut nonempty = 0usize;
    let mut sample: Vec<String> = Vec::new();
    for q in queries() {
        let needle = q.to_lowercase();
        let started = Instant::now();
        let mut last: Vec<String> = Vec::new();
        for _ in 0..ITERS {
            last.clear();
            for (i, l) in lower.iter().enumerate() {
                if l.contains(&needle) {
                    last.push(rows[i].clone());
                    if last.len() >= 5 {
                        break;
                    }
                }
            }
        }
        let per = started.elapsed().as_secs_f64() * 1_000_000.0 / ITERS as f64;
        total_us += per;
        calls += 1;
        if !last.is_empty() {
            nonempty += 1;
        }
        if sample.is_empty() {
            sample = last;
        }
    }
    let record = serde_json::json!({
        "arm": "own_linear_contains",
        "rows": rows.len(),
        "build_ms": (build_ms * 100.0).round() / 100.0,
        "avg_query_us": (total_us / calls as f64 * 10.0).round() / 10.0,
        "queries": calls,
        "nonempty_queries": nonempty,
        "sample_first_query_top5": sample,
    });
    println!("{}", serde_json::to_string_pretty(&record).unwrap_or_default());
}
