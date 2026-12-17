use std::time::Instant;

use e013_search_bench::{corpus, queries, ITERS};
use opencode_search::path_index::PathIndex;

fn main() {
    let rows = corpus(10_000);
    let started = Instant::now();
    let index = PathIndex::new(rows.into_iter());
    let build_ms = started.elapsed().as_secs_f64() * 1000.0;
    let mut total_us = 0.0f64;
    let mut calls = 0usize;
    let mut nonempty = 0usize;
    let mut sample = Vec::new();
    for q in queries() {
        let started = Instant::now();
        let mut last = Vec::new();
        for _ in 0..ITERS {
            last = index.query(q, 5);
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
        "arm": "opencode_search_path_index",
        "rows": index.len(),
        "build_ms": (build_ms * 100.0).round() / 100.0,
        "avg_query_us": (total_us / calls as f64 * 10.0).round() / 10.0,
        "queries": calls,
        "nonempty_queries": nonempty,
        "estimated_bytes": index.estimated_bytes(),
        "sample_first_query_top5": sample,
    });
    println!("{}", serde_json::to_string_pretty(&record).unwrap_or_default());
}
