/// Canonical room-relative path for citation matching (T-257/E-0198).
/// `/mnt/a/report.md` and `a/report.md` normalize to the same room path;
/// non-/mnt absolute paths keep their leading `/`; `..` is resolved lexically.
fn normalize_citation_path(raw: &str) -> String {
    let s = raw.trim().replace('\\', "/");
    let (body, absolute) = if s == "/mnt" {
        ("", false)
    } else if s.starts_with("/mnt/") {
        (&s[5..], false)
    } else {
        (s.as_str(), s.starts_with('/'))
    };
    let mut parts: Vec<&str> = Vec::new();
    for part in body.split('/') {
        match part {
            "" | "." => {}
            ".." => {
                if let Some(last) = parts.last() {
                    if *last != ".." {
                        parts.pop();
                    } else if !absolute {
                        parts.push("..");
                    }
                } else if !absolute {
                    parts.push("..");
                }
            }
            other => parts.push(other),
        }
    }
    let joined = parts.join("/");
    if absolute { format!("/{joined}") } else { joined }
}

fn citation_path_name(path: &str) -> &str {
    path.rsplit('/').next().unwrap_or(path)
}

fn citation_path_dir(path: &str) -> &str {
    path.rsplit_once('/').map(|(dir, _)| dir).unwrap_or("")
}

/// Exact full normalized path when the citation has a directory or explicit
/// extension; bare basename/stem (p01↔p01.md) only as a unique abbreviation.
fn citation_path_matches(cited_norm: &str, canonical: &str) -> bool {
    if cited_norm.is_empty() || canonical.is_empty() {
        return false;
    }
    let cited_dir = citation_path_dir(cited_norm);
    let canonical_dir = citation_path_dir(canonical);
    if !cited_dir.is_empty() && cited_dir != canonical_dir {
        return false;
    }
    let cited_name = citation_path_name(cited_norm);
    let canonical_name = citation_path_name(canonical);
    if cited_name.contains('.') {
        return cited_name == canonical_name;
    }
    let cited_stem = cited_name.split('.').next().unwrap_or(cited_name);
    let canonical_stem = canonical_name.split('.').next().unwrap_or(canonical_name);
    !cited_stem.is_empty() && cited_stem == canonical_stem
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct CitationSource {
    canonical: String,
    result: String,
    search_path: Option<String>,
}

#[derive(Debug, Clone)]
struct CitationCheck {
    citation: Citation,
    outcome: CiteOutcome,
}

/// Canonical sources from operation results/normalized calls. Read has no path
/// in its result text: its canonical path is the normalized call argument.
/// Search lines carry their own path; both are normalized under the room root.
fn citation_sources(pairs: &[(String, String)]) -> Vec<CitationSource> {
    let mut out = Vec::new();
    for (call, result) in pairs {
        if let Some(arg) = call.strip_prefix("read ") {
            let trimmed = arg.trim().rsplit_once(' ').map_or(arg.trim(), |(left, right)| {
                if !right.is_empty() && right.chars().all(|c| c.is_ascii_digit()) {
                    left.trim()
                } else {
                    arg.trim()
                }
            });
            let canonical = normalize_citation_path(trimmed);
            if !canonical.is_empty() {
                out.push(CitationSource { canonical, result: result.clone(), search_path: None });
            }
            continue;
        }
        if call.starts_with("search ") {
            for line in result.lines() {
                let Some((head, _text)) = line.split_once(": ") else { continue };
                let Some((path, _number)) = head.rsplit_once(':') else { continue };
                let canonical = normalize_citation_path(path);
                if !canonical.is_empty() {
                    out.push(CitationSource {
                        canonical, result: result.clone(), search_path: Some(path.to_string()),
                    });
                }
            }
        }
    }
    out
}

fn citation_source_line_text<'a>(source: &'a CitationSource, line: usize) -> Option<&'a str> {
    if source.search_path.is_some() {
        for item in source.result.lines() {
            let Some((head, text)) = item.split_once(": ") else { continue };
            let Some((path, number)) = head.rsplit_once(':') else { continue };
            if number == line.to_string()
                && normalize_citation_path(path) == source.canonical
            {
                return Some(text);
            }
        }
        return None;
    }
    let prefix = format!("{line}: ");
    source.result.lines().find_map(|item| item.strip_prefix(&prefix))
}

fn citation_quote_elsewhere(
    citation: &Citation,
    sources: &[CitationSource],
    skip_canonical: Option<&str>,
) -> bool {
    sources.iter().any(|source| {
        if skip_canonical.is_some_and(|canonical| canonical == source.canonical) {
            return false;
        }
        citation_source_line_text(source, citation.line)
            .is_some_and(|text| text.contains(citation.quote.as_str()))
    })
}

fn evaluate_citation(citation: &Citation, sources: &[CitationSource]) -> CiteOutcome {
    let cited_norm = normalize_citation_path(&citation.path);
    let mut matched: Vec<String> = sources
        .iter()
        .filter(|source| citation_path_matches(&cited_norm, &source.canonical))
        .map(|source| source.canonical.clone())
        .collect();
    matched.sort();
    matched.dedup();

    if matched.len() > 1 {
        return CiteOutcome::Ambiguous(format!(
            "{}:{}: несколько canonical источников: {}",
            citation.path, citation.line, matched.join(", ")
        ));
    }
    if let Some(canonical) = matched.first() {
        let relevant: Vec<&CitationSource> = sources
            .iter()
            .filter(|source| source.canonical == *canonical)
            .collect();
        let mut clean = false;
        let mut partial = false;
        for source in &relevant {
            if citation_source_line_text(source, citation.line)
                .is_some_and(|text| text.contains(citation.quote.as_str()))
            {
                if source.result.contains("S15_SCAN_PARTIAL") {
                    partial = true;
                } else {
                    clean = true;
                }
            }
        }
        if clean {
            return CiteOutcome::Verified {
                detail: format!("{}:{}:{}", canonical, citation.line, citation.quote),
                partial: false,
            };
        }
        if partial {
            return CiteOutcome::Verified {
                detail: format!("{}:{}:{}", canonical, citation.line, citation.quote),
                partial: true,
            };
        }
        if citation_quote_elsewhere(citation, sources, Some(canonical.as_str())) {
            return CiteOutcome::WrongSource(format!(
                "{}:{}: цитата относится к другому canonical источнику",
                citation.path, citation.line
            ));
        }
        return CiteOutcome::Misquoted(format!(
            "{}:{}: цитата «{}» не сверяется по журналу",
            canonical, citation.line, citation.quote
        ));
    }

    // No canonical path match. If a same-stem source holds this exact quote at
    // this line, it is an explicit wrong-source conflict; otherwise unanchored.
    let cited_name = citation_path_name(&cited_norm);
    let cited_stem = cited_name.split('.').next().unwrap_or(cited_name);
    let same_stem_source = !cited_stem.is_empty()
        && sources.iter().any(|source| {
            let name = citation_path_name(&source.canonical);
            let stem = name.split('.').next().unwrap_or(name);
            stem == cited_stem
        });
    if same_stem_source && citation_quote_elsewhere(citation, sources, None) {
        return CiteOutcome::WrongSource(format!(
            "{}:{}: путь не совпадает с canonical источником",
            citation.path, citation.line
        ));
    }
    CiteOutcome::Unanchored(format!(
        "{}:{}: источник не читался или не найден",
        citation.path, citation.line
    ))
}

/// One outcome per citation, in answer order. No first-match shortcut.
fn claim_citations(final_text: &str, pairs: &[(String, String)]) -> Vec<CitationCheck> {
    let candidates = parse_citations(final_text);
    if candidates.is_empty() {
        return Vec::new();
    }
    let sources = citation_sources(pairs);
    candidates
        .into_iter()
        .map(|citation| {
            let outcome = evaluate_citation(&citation, &sources);
            CitationCheck { citation, outcome }
        })
        .collect()
}

/// Исход цитатной сверки по журналу.
#[derive(Debug, Clone, PartialEq, Eq)]
enum CiteOutcome {
    /// Цитата сверена; partial — только в обрезанном скане (S15), не опора.
    Verified { detail: String, partial: bool },
    /// Цитата есть, подстроки в строке журнала нет (или строки нет).
    Misquoted(String),
    /// Ни один canonical источник не соответствует ссылке.
    Unanchored(String),
    /// Несколько canonical источников подходят под сокращённую ссылку.
    Ambiguous(String),
    /// Явный путь/расширение конфликтует с canonical источником.
    WrongSource(String),
}

/// Legacy single-result wrapper (kept for old callers/tests). Returns Verified
/// only when every citation is verified; mixed true+unanchored is None, and
/// misquoted/ambiguous/wrong-source remain visible as Some(non-Verified).
fn claim_citation(final_text: &str, pairs: &[(String, String)]) -> Option<CiteOutcome> {
    let checks = claim_citations(final_text, pairs);
    if checks.is_empty() {
        return None;
    }
    let all_verified = checks
        .iter()
        .all(|check| matches!(check.outcome, CiteOutcome::Verified { .. }));
    if all_verified {
        let mut detail = Vec::new();
        let mut partial = false;
        for check in &checks {
            if let CiteOutcome::Verified { detail: d, partial: p } = &check.outcome {
                detail.push(d.clone());
                partial |= *p;
            }
        }
        return Some(CiteOutcome::Verified { detail: detail.join("; "), partial });
    }
    checks.iter().find_map(|check| match &check.outcome {
        CiteOutcome::Verified { .. } | CiteOutcome::Unanchored(_) => None,
        other => Some(other.clone()),
    })
}

/// Вердикт опоры DONE (CLAIM-REPLAY-R1, E-0126; T-257/E-0198): цитата-тройка,
/// не токен. DONE возможен только когда ВСЕ найденные ссылки дали clean Verified;
/// partial S15 и любой unanchored/misquoted/ambiguous/wrong_source блокируют done.
#[derive(Debug)]
enum DoneSupport {
    Anchored(String),
    PartialScan,
    Misquoted(String),
    Unanchored,
}

fn done_verdict(
    final_text: &str,
    pairs: &[(String, String)],
    tool_results: &[String],
) -> DoneSupport {
    let checks = claim_citations(final_text, pairs);
    if !checks.is_empty() {
        let mut details = Vec::new();
        let mut any_partial = false;
        let mut any_unanchored = false;
        let mut blocking: Option<DoneSupport> = None;
        for check in &checks {
            match &check.outcome {
                CiteOutcome::Verified { detail, partial } => {
                    details.push(detail.clone());
                    any_partial |= *partial;
                }
                CiteOutcome::Ambiguous(message)
                | CiteOutcome::WrongSource(message)
                | CiteOutcome::Misquoted(message) => {
                    if blocking.is_none() {
                        blocking = Some(DoneSupport::Misquoted(message.clone()));
                    }
                }
                CiteOutcome::Unanchored(_) => any_unanchored = true,
            }
        }
        if let Some(blocking) = blocking {
            return blocking;
        }
        if any_unanchored {
            return DoneSupport::Unanchored;
        }
        if any_partial {
            return DoneSupport::PartialScan;
        }
        return DoneSupport::Anchored(details.join("; "));
    }
    let (_, partial_only) = claim_verdict(final_text, tool_results);
    if partial_only {
        return DoneSupport::PartialScan;
    }
    DoneSupport::Unanchored
}

