//! The compatibility matrix and the verdict lattice.
//!
//! Mirrors `_classify` and the verdict order in `src/nomos/compat.py`. The rules
//! of precedence are deliberately not ported yet: they need the instrument
//! hierarchy and the declared territory, and a half-ported rule would be worse
//! than an absent one.

use crate::deontic::Deontic;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Verdict {
    Compatible,
    Resolved,
    Undetermined,
    Conflict,
}

impl Verdict {
    pub fn code(self) -> &'static str {
        match self {
            Verdict::Compatible => "COMPATIBLE",
            Verdict::Resolved => "RESOLVED",
            Verdict::Undetermined => "UNDETERMINED",
            Verdict::Conflict => "CONFLICT",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Contradiction,
    PermissionConflict,
    DuplicateBasis,
    CumulativeObligation,
    StandardUnresolved,
}

impl Kind {
    pub fn code(self) -> &'static str {
        match self {
            Kind::Contradiction => "contradiction",
            Kind::PermissionConflict => "permission_conflict",
            Kind::DuplicateBasis => "duplicate_basis",
            Kind::CumulativeObligation => "cumulative_obligation",
            Kind::StandardUnresolved => "standard_unresolved",
        }
    }
}

/// Returns the kind of relation between two forces, or `None` when they do not meet.
pub fn classify(left: Deontic, right: Deontic) -> Option<Kind> {
    if left == Deontic::None || right == Deontic::None {
        return None;
    }
    let pair = unordered(left, right);
    match pair {
        (Deontic::Obligation, Deontic::Forbidden) => Some(Kind::Contradiction),
        (Deontic::Obligation, Deontic::PermissionNot) => Some(Kind::Contradiction),
        (Deontic::Forbidden, Deontic::Permission) => Some(Kind::PermissionConflict),
        (Deontic::Permission, Deontic::Permission) => Some(Kind::DuplicateBasis),
        (Deontic::Obligation, Deontic::Obligation) => Some(Kind::CumulativeObligation),
        _ => None,
    }
}

fn unordered(left: Deontic, right: Deontic) -> (Deontic, Deontic) {
    // A small canonical order, so the match below is exhaustive over sets.
    let rank = |value: Deontic| match value {
        Deontic::Obligation => 0,
        Deontic::Forbidden => 1,
        Deontic::Permission => 2,
        Deontic::PermissionNot => 3,
        Deontic::None => 4,
    };
    if rank(left) <= rank(right) {
        (left, right)
    } else {
        (right, left)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn obligation_against_forbidden_is_a_contradiction() {
        assert_eq!(classify(Deontic::Obligation, Deontic::Forbidden), Some(Kind::Contradiction));
        assert_eq!(classify(Deontic::Forbidden, Deontic::Obligation), Some(Kind::Contradiction));
    }

    #[test]
    fn obligation_against_negative_permission_is_a_contradiction() {
        assert_eq!(classify(Deontic::Obligation, Deontic::PermissionNot), Some(Kind::Contradiction));
    }

    #[test]
    fn forbidden_against_permission_is_a_permission_conflict() {
        assert_eq!(classify(Deontic::Forbidden, Deontic::Permission), Some(Kind::PermissionConflict));
    }

    #[test]
    fn two_permissions_are_a_duplicate_basis() {
        assert_eq!(classify(Deontic::Permission, Deontic::Permission), Some(Kind::DuplicateBasis));
    }

    #[test]
    fn two_obligations_are_cumulative() {
        assert_eq!(classify(Deontic::Obligation, Deontic::Obligation), Some(Kind::CumulativeObligation));
    }

    #[test]
    fn none_never_meets_anything() {
        assert_eq!(classify(Deontic::None, Deontic::Obligation), None);
    }

    #[test]
    fn the_lattice_is_ordered() {
        assert!(Verdict::Compatible < Verdict::Resolved);
        assert!(Verdict::Resolved < Verdict::Undetermined);
        assert!(Verdict::Undetermined < Verdict::Conflict);
    }
}
