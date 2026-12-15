//! Deontic force derived from the Hohfeldian relation and the action polarity.
//!
//! Mirrors `Atom.deontic` in `src/nomos/model.py`:
//! duty -> O, forbidden duty -> F, privilege -> P, negated privilege -> P_NOT,
//! right -> O, no_right -> P_NOT, power/liability/immunity/disability -> NONE.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Deontic {
    Obligation,
    Forbidden,
    Permission,
    PermissionNot,
    None,
}

impl Deontic {
    pub fn code(self) -> &'static str {
        match self {
            Deontic::Obligation => "O",
            Deontic::Forbidden => "F",
            Deontic::Permission => "P",
            Deontic::PermissionNot => "P_NOT",
            Deontic::None => "NONE",
        }
    }

    pub fn from_code(code: &str) -> Option<Deontic> {
        match code {
            "O" => Some(Deontic::Obligation),
            "F" => Some(Deontic::Forbidden),
            "P" => Some(Deontic::Permission),
            "P_NOT" => Some(Deontic::PermissionNot),
            "NONE" => Some(Deontic::None),
            _ => None,
        }
    }
}

pub fn force(relation: &str, negated: bool) -> Deontic {
    match relation {
        "duty" => {
            if negated {
                Deontic::Forbidden
            } else {
                Deontic::Obligation
            }
        }
        "privilege" => {
            if negated {
                Deontic::PermissionNot
            } else {
                Deontic::Permission
            }
        }
        "right" => Deontic::Obligation,
        "no_right" => Deontic::PermissionNot,
        _ => Deontic::None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn duty_and_forbidden_duty() {
        assert_eq!(force("duty", false), Deontic::Obligation);
        assert_eq!(force("duty", true), Deontic::Forbidden);
    }

    #[test]
    fn powers_have_no_deontic_force() {
        for relation in ["power", "liability", "immunity", "disability"] {
            assert_eq!(force(relation, false), Deontic::None);
        }
    }

    #[test]
    fn codes_round_trip() {
        for deontic in [
            Deontic::Obligation,
            Deontic::Forbidden,
            Deontic::Permission,
            Deontic::PermissionNot,
            Deontic::None,
        ] {
            assert_eq!(Deontic::from_code(deontic.code()), Some(deontic));
        }
    }
}
