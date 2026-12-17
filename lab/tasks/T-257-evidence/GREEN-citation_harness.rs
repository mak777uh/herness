/// Цитата-тройка из DONE: путь, строка, точная подстрока (CLAIM-REPLAY-R1, E-0126).
#[derive(Debug, Clone, PartialEq, Eq)]
struct Citation {
    path: String,
    line: usize,
    quote: String,
}

/// Кавычки-ёлочки «…» в строке ответа: содержимое пар, незакрытая — не цитата.
fn guillemet_quotes(line: &str) -> Vec<&str> {
    let mut out = Vec::new();
    let mut start: Option<usize> = None;
    for (index, ch) in line.char_indices() {
        if ch == '«' {
            if start.is_none() {
                start = Some(index);
            }
        } else if ch == '»' {
            if let Some(begin) = start.take() {
                out.push(&line[begin + '«'.len_utf8()..index]);
            }
        }
    }
    out
}

/// Кандидаты цитат из ответа: ссылка «путь:строка» И цитата «…» в той же строке ответа.
///
/// Ссылка разбирается как в referenced_anchor (очистка края, путь ≥ 3, строка — цифры),
/// цитата — содержимое кавычек-ёлок в той же строке. Путь без строки и строка без
/// цитаты кандидатом не являются: опора без адресуемой подстроки не сверяется.
fn parse_citations(final_text: &str) -> Vec<Citation> {
    let mut out = Vec::new();
    for line in final_text.lines() {
        let quotes: Vec<String> = guillemet_quotes(line)
            .into_iter()
            .map(|quote| quote.trim().to_string())
            .filter(|quote| quote.chars().count() >= 3)
            .collect();
        if quotes.is_empty() {
            continue;
        }
        for part in line.split_whitespace() {
            let cleaned = part.trim_matches(|c: char| !(c.is_alphanumeric() || "/._:-".contains(c)));
            let Some((path, line_no)) = cleaned.rsplit_once(':') else { continue };
            if path.len() < 3 || line_no.is_empty() || !line_no.chars().all(|c| c.is_ascii_digit()) {
                continue;
            }
            let name = path.rsplit('/').next().unwrap_or(path);
            if name.len() < 3 {
                continue;
            }
            let Ok(number) = line_no.parse::<usize>() else { continue };
            if number == 0 {
                continue;
            }
            for quote in &quotes {
                out.push(Citation {
                    path: path.to_string(),
                    line: number,
                    quote: quote.clone(),
                });
            }
        }
    }
    out
}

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


fn pairs(items: &[(&str, &str)]) -> Vec<(String, String)> {
    items.iter().map(|(a,b)| (a.to_string(),b.to_string())).collect()
}
fn show_outcome(o: Option<CiteOutcome>) -> String {
    match o {
        None => "None".to_string(),
        Some(CiteOutcome::Verified { detail, partial }) => format!("Verified|partial={}|detail={}", partial, detail),
        Some(CiteOutcome::Misquoted(d)) => format!("Misquoted|detail={}", d),
        Some(CiteOutcome::Unanchored(d)) => format!("Unanchored|detail={}", d),
        Some(CiteOutcome::Ambiguous(d)) => format!("Ambiguous|detail={}", d),
        Some(CiteOutcome::WrongSource(d)) => format!("WrongSource|detail={}", d),
    }
}
fn show_case(name: &str, text: &str, ps: &[(&str,&str)]) {
    let checks = claim_citations(text, &pairs(ps));
    let per: Vec<String> = checks.iter().map(|c| match &c.outcome {
        CiteOutcome::Verified { partial, .. } => format!("verified(partial={})", partial),
        CiteOutcome::Misquoted(_) => "misquoted".to_string(),
        CiteOutcome::Unanchored(_) => "unanchored".to_string(),
        CiteOutcome::Ambiguous(_) => "ambiguous".to_string(),
        CiteOutcome::WrongSource(_) => "wrong_source".to_string(),
    }).collect();
    let out = claim_citation(text, &pairs(ps));
    println!("CASE\t{}\tTEXT\t{}\tPER\t{}\tOUTCOME\t{}", name, text.replace('\n', "\\n"), per.join(","), show_outcome(out));
}
fn main() {
    let one = [("read /mnt/a/report.md", "1: real text")];
    show_case("01_unique_exact_abs", "/mnt/a/report.md:1 «real text»", &one);
    show_case("02_unique_relative", "a/report.md:1 «real text»", &one);
    show_case("03_unique_bare_md", "report.md:1 «real text»", &one);
    show_case("04_wrong_extension_txt", "a/report.txt:1 «real text»", &one);
    show_case("05_wrong_dir_b", "b/report.md:1 «real text»", &one);
    show_case("06_other_md", "other.md:1 «real text»", &one);
    show_case("07_bare_stem_alias", "report:1 «real text»", &one);
    let two = [("read /mnt/a/report.md", "1: real text"), ("read /mnt/b/report.md", "1: other text")];
    show_case("08_ambiguous_bare_md", "report.md:1 «real text»", &two);
    show_case("09_ambiguous_explicit_b_quote_from_a", "b/report.md:1 «real text»", &two);
    show_case("10_ambiguous_explicit_b_correct_quote", "b/report.md:1 «other text»", &two);
    show_case("11_true_then_unanchored", "a/report.md:1 «real text»\nother.md:1 «real text»", &one);
    show_case("12_unanchored_then_true", "other.md:1 «real text»\na/report.md:1 «real text»", &one);
    show_case("13_true_and_misquoted_same_path", "a/report.md:1 «real text»\na/report.md:1 «wrong quote»", &one);
    show_case("14_wrong_ext_then_misquoted", "a/report.txt:1 «real text»\na/report.md:1 «wrong quote»", &one);
    show_case("15_search_wrong_extension", "b/report.txt:1 «real text»", &[("search /mnt report.md", "/mnt/a/report.md:1: real text")]);
    show_case("16_two_exact_sources", "a/report.md:1 «real text»\nb/report.md:1 «other text»", &one);
}
