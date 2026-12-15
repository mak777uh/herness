//! Intra-order precedence: exception, hierarchy, specificity, recency.
//!
//! Mirrors `resolve` in `src/nomos/precedence.py`. The order matters and is the
//! point: an explicit exception beats hierarchy, hierarchy beats specificity,
//! specificity beats recency. If nothing applies the answer is `None`, and the
//! caller keeps the conflict.
//!
//! Not ported here: `weak_permission` and the declared-territory precedence,
//! which live in `compat.py` and depend on the crosswalk.

use serde_json::Value;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Side {
    pub module: String,
    pub jurisdiction: String,
    pub instrument: String,
    pub valid_from: String,
    pub atom: String,
    pub conditions: usize,
    pub params: usize,
    pub excepts: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Resolution {
    pub rule: &'static str,
    pub winner: &'static str,
    pub basis: String,
}

pub fn instrument_rank(instrument: &str) -> u8 {
    match instrument {
        "constitution" => 5,
        "treaty" => 4,
        "statute" | "case_law" => 3,
        "regulation" => 2,
        "model_law" => 1,
        "guidance" => 0,
        _ => 0,
    }
}

fn specificity(side: &Side) -> (usize, usize) {
    (side.conditions, side.params)
}

fn excepts(holder: &Side, other: &Side) -> bool {
    let markers = [other.module.clone(), format!("{}#{}", other.module, other.atom), other.atom.clone()];
    markers.iter().any(|marker| holder.excepts.iter().any(|item| item == marker))
}

pub fn resolve(a: &Side, b: &Side) -> Option<Resolution> {
    if a.jurisdiction != b.jurisdiction {
        return None;
    }

    if excepts(a, b) {
        return Some(Resolution {
            rule: "lex_specialis_exception",
            winner: "b",
            basis: format!("{}#{} is the declared exception to {}#{}", b.module, b.atom, a.module, a.atom),
        });
    }
    if excepts(b, a) {
        return Some(Resolution {
            rule: "lex_specialis_exception",
            winner: "a",
            basis: format!("{}#{} is the declared exception to {}#{}", a.module, a.atom, b.module, b.atom),
        });
    }

    let (ra, rb) = (instrument_rank(&a.instrument), instrument_rank(&b.instrument));
    if ra != rb {
        let winner = if ra > rb { "a" } else { "b" };
        let (high, low) = if winner == "a" { (a, b) } else { (b, a) };
        return Some(Resolution {
            rule: "lex_superior",
            winner,
            basis: format!("{}({}) > {}({})", high.instrument, instrument_rank(&high.instrument), low.instrument, instrument_rank(&low.instrument)),
        });
    }

    let (sa, sb) = (specificity(a), specificity(b));
    if sa != sb {
        let winner = if sa > sb { "a" } else { "b" };
        return Some(Resolution {
            rule: "lex_specialis",
            winner,
            basis: format!("conditions/params {:?} vs {:?}", sa, sb),
        });
    }

    if !a.valid_from.is_empty() && !b.valid_from.is_empty() && a.valid_from != b.valid_from {
        let winner = if a.valid_from > b.valid_from { "a" } else { "b" };
        return Some(Resolution {
            rule: "lex_posterior",
            winner,
            basis: format!("valid_from {} vs {}", a.valid_from, b.valid_from),
        });
    }

    None
}

pub fn side_from_json(value: &Value) -> Option<Side> {
    Some(Side {
        module: value.get("module")?.as_str()?.to_string(),
        jurisdiction: value.get("jurisdiction")?.as_str()?.to_string(),
        instrument: value.get("instrument")?.as_str()?.to_string(),
        valid_from: value.get("valid_from").and_then(|v| v.as_str()).unwrap_or("").to_string(),
        atom: value.get("atom")?.as_str()?.to_string(),
        conditions: value.get("conditions").and_then(|v| v.as_u64()).unwrap_or(0) as usize,
        params: value.get("params").and_then(|v| v.as_u64()).unwrap_or(0) as usize,
        excepts: value
            .get("excepts")
            .and_then(|v| v.as_array())
            .map(|items| items.iter().filter_map(|item| item.as_str().map(str::to_string)).collect())
            .unwrap_or_default(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn side(module: &str, instrument: &str, conditions: usize) -> Side {
        Side {
            module: module.into(),
            jurisdiction: "UK".into(),
            instrument: instrument.into(),
            valid_from: "2020-01-01".into(),
            atom: "a1".into(),
            conditions,
            params: 0,
            excepts: vec![],
        }
    }

    #[test]
    fn an_explicit_exception_beats_hierarchy() {
        let mut low = side("low", "guidance", 0);
        low.excepts = vec!["high#a1".into()];
        let high = side("high", "statute", 0);
        let resolution = resolve(&low, &high).unwrap();
        assert_eq!(resolution.rule, "lex_specialis_exception");
        assert_eq!(resolution.winner, "b");
    }

    #[test]
    fn hierarchy_beats_specificity() {
        let statute = side("statute", "statute", 0);
        let regulation = side("regulation", "regulation", 5);
        assert_eq!(resolve(&statute, &regulation).unwrap().rule, "lex_superior");
        assert_eq!(resolve(&statute, &regulation).unwrap().winner, "a");
    }

    #[test]
    fn specificity_breaks_a_tie_in_rank() {
        let general = side("general", "statute", 1);
        let specific = side("specific", "statute", 3);
        let resolution = resolve(&general, &specific).unwrap();
        assert_eq!(resolution.rule, "lex_specialis");
        assert_eq!(resolution.winner, "b");
    }

    #[test]
    fn parameters_break_a_tie_in_conditions() {
        let mut left = side("left", "statute", 2);
        let mut right = side("right", "statute", 2);
        left.params = 0;
        right.params = 2;
        assert_eq!(resolve(&left, &right).unwrap().winner, "b");
    }

    #[test]
    fn recency_breaks_the_last_tie() {
        let mut old = side("old", "statute", 1);
        let mut new = side("new", "statute", 1);
        old.valid_from = "2020-01-01".into();
        new.valid_from = "2024-01-01".into();
        let resolution = resolve(&old, &new).unwrap();
        assert_eq!(resolution.rule, "lex_posterior");
        assert_eq!(resolution.winner, "b");
    }

    #[test]
    fn a_full_tie_stays_a_conflict() {
        assert_eq!(resolve(&side("a", "statute", 1), &side("b", "statute", 1)), None);
    }

    #[test]
    fn different_orders_are_not_resolved_here() {
        let mut other = side("b", "statute", 1);
        other.jurisdiction = "RU".into();
        assert_eq!(resolve(&side("a", "statute", 1), &other), None);
    }
}
