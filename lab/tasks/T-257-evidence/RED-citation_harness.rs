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

/// Стем имени файла: «p01.md» → «p01» (фиксация F-0031, тест p01↔p01.md жив).
/// Модель называет источник без расширения — резолвер кандидатов цитаты тот же.
fn stem_of(path: &str) -> &str {
    let name = path.rsplit('/').next().unwrap_or(path);
    name.split('.').next().unwrap_or(name)
}

fn stem_match(cited: &str, journal: &str) -> bool {
    let left = stem_of(cited);
    let right = stem_of(journal);
    !left.is_empty() && left == right
}

/// Путь кандидата адресует эту пару «вызов-результат»: read — по аргументу вызова
/// (результат пути не содержит), search — по путям в строках результата «путь:N: текст».
fn citation_touched(citation: &Citation, call: &str, result: &str) -> bool {
    if let Some(arg) = call.strip_prefix("read ") {
        let trimmed = arg.trim().rsplit_once(' ').map_or(arg.trim(), |(left, right)| {
            if right.chars().all(|c| c.is_ascii_digit()) && !right.is_empty() {
                left.trim()
            } else {
                arg.trim()
            }
        });
        return stem_match(&citation.path, trimmed);
    }
    if call.starts_with("search ") {
        return result.lines().any(|line| {
            line.split_once(": ")
                .and_then(|(head, _)| head.rsplit_once(':'))
                .is_some_and(|(path, _)| stem_match(&citation.path, path))
        });
    }
    false
}

/// Точная подстрока в строке журнала: read — строка «N: текст», search — «путь:N: текст».
fn citation_verified_in(citation: &Citation, call: &str, result: &str) -> bool {
    if call.starts_with("read ") {
        let prefix = format!("{}: ", citation.line);
        return result.lines().any(|line| {
            line.strip_prefix(&prefix)
                .is_some_and(|text| text.contains(citation.quote.as_str()))
        });
    }
    if call.starts_with("search ") {
        return result.lines().any(|line| {
            let Some((head, text)) = line.split_once(": ") else { return false };
            let Some((path, number)) = head.rsplit_once(':') else { return false };
            stem_match(&citation.path, path)
                && number == citation.line.to_string()
                && text.contains(citation.quote.as_str())
        });
    }
    false
}

/// Исход цитатной сверки по журналу.
#[derive(Debug)]
enum CiteOutcome {
    /// Цитата сверена; partial — только в обрезанном скане (S15), не опора.
    Verified { detail: String, partial: bool },
    /// Цитата есть, подстроки в строке журнала нет (или строки нет).
    Misquoted(String),
}

/// Сверка цитатной тройки по журналу: пары «вызов-результат», живая ФС не читается.
///
/// Совпало в чистой паре → Verified; совпало только в S15-обрезанной → Verified с
/// partial (partial-scan, не done); цитата адресует читанный/искомый файл, но
/// подстроки в строке журнала нет → Misquoted; ни один кандидат не адресует
/// журнал → None — валидной ссылки-цитаты нет (файл не читался — unanchored,
/// журнал единственный свидетель).
fn claim_citation(final_text: &str, pairs: &[(String, String)]) -> Option<CiteOutcome> {
    let candidates = parse_citations(final_text);
    if candidates.is_empty() {
        return None;
    }
    let mut touched: Option<&Citation> = None;
    let mut verified_partial = false;
    for citation in &candidates {
        let mut verified_clean = false;
        for (call, result) in pairs {
            if !citation_touched(citation, call, result) {
                continue;
            }
            touched = Some(citation);
            if citation_verified_in(citation, call, result) {
                if result.contains("S15_SCAN_PARTIAL") {
                    verified_partial = true;
                } else {
                    verified_clean = true;
                }
            }
        }
        if verified_clean {
            return Some(CiteOutcome::Verified {
                detail: format!("{}:{}:{}", citation.path, citation.line, citation.quote),
                partial: false,
            });
        }
    }
    if verified_partial {
        return Some(CiteOutcome::Verified {
            detail: format!("{}: цитата сверена только в обрезанном скане", candidates[0].path),
            partial: true,
        });
    }
    if let Some(citation) = touched {
        return Some(CiteOutcome::Misquoted(format!(
            "{}:{}: цитата «{}» не сверяется по журналу",
            citation.path, citation.line, citation.quote
        )));
    }
    None
}


fn pairs(items: &[(&str, &str)]) -> Vec<(String, String)> {
    items.iter().map(|(a, b)| (a.to_string(), b.to_string())).collect()
}

fn show_outcome(o: Option<CiteOutcome>) -> String {
    match o {
        None => "None".to_string(),
        Some(CiteOutcome::Verified { detail, partial }) => format!("Verified|partial={}|detail={}", partial, detail),
        Some(CiteOutcome::Misquoted(d)) => format!("Misquoted|detail={}", d),
    }
}

fn show_case(name: &str, text: &str, ps: &[(&str, &str)]) {
    let out = claim_citation(text, &pairs(ps));
    println!("CASE\t{}\tTEXT\t{}\tOUTCOME\t{}", name, text.replace('\n', "\\n"), show_outcome(out));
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
    let two_same_stem = [("read /mnt/a/report.md", "1: real text"), ("read /mnt/b/report.md", "1: other text")];
    show_case("08_ambiguous_bare_md", "report.md:1 «real text»", &two_same_stem);
    show_case("09_ambiguous_explicit_b_quote_from_a", "b/report.md:1 «real text»", &two_same_stem);
    show_case("10_ambiguous_explicit_b_correct_quote", "b/report.md:1 «other text»", &two_same_stem);
    show_case("11_true_then_unanchored", "a/report.md:1 «real text»\nother.md:1 «real text»", &one);
    show_case("12_unanchored_then_true", "other.md:1 «real text»\na/report.md:1 «real text»", &one);
    show_case("13_true_and_misquoted_same_path", "a/report.md:1 «real text»\na/report.md:1 «wrong quote»", &one);
    show_case("14_wrong_ext_then_misquoted", "a/report.txt:1 «real text»\na/report.md:1 «wrong quote»", &one);
    show_case("15_search_wrong_extension", "b/report.txt:1 «real text»", &[("search /mnt report.md", "/mnt/a/report.md:1: real text")]);
    show_case("16_two_exact_sources_no_citation", "a/report.md:1 «real text»\nb/report.md:1 «other text»", &one);
}
