//! Properties of the canonical form, checked on generated values.
//!
//! The generator is deterministic (a small LCG), so a failure prints a seed and
//! can be replayed. Two properties matter:
//!   1. `parse(canon(value)) == value` — the encoding loses nothing;
//!   2. `canon(parse(canon(value))) == canon(value)` — the form is a fixed point.

use nomos_core::canonical_bytes;
use serde_json::{Map, Value};

struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        self.0
    }

    fn below(&mut self, bound: u64) -> u64 {
        self.next() % bound
    }

    fn text(&mut self) -> String {
        const ALPHABET: &[char] = &[
            'a', 'b', 'c', 'z', '0', '9', ' ', '.', ',', '/', '\\', '"', '\'', '\n', '\t', '\u{0}',
            'п', 'р', 'а', 'в', 'о', '法', '§', '—', '«', '»',
        ];
        let length = self.below(10) as usize;
        (0..length).map(|_| ALPHABET[self.below(ALPHABET.len() as u64) as usize]).collect()
    }

    fn value(&mut self, depth: u32) -> Value {
        let choice = if depth >= 3 { self.below(4) } else { self.below(7) };
        match choice {
            0 => Value::Null,
            1 => Value::Bool(self.below(2) == 1),
            2 => Value::from(self.below(2_000_001) as i64 - 1_000_000),
            3 => Value::from((self.below(2_000_000) as f64 - 1_000_000.0) / 100.0),
            4 => Value::String(self.text()),
            5 => {
                let count = self.below(4);
                Value::Array((0..count).map(|_| self.value(depth + 1)).collect())
            }
            _ => {
                let count = self.below(4);
                let mut map = Map::new();
                for _ in 0..count {
                    map.insert(self.text(), self.value(depth + 1));
                }
                Value::Object(map)
            }
        }
    }
}

#[test]
fn generated_values_round_trip() {
    let mut rng = Rng(20261102);
    for _ in 0..500 {
        let value = rng.value(0);
        let bytes = canonical_bytes(&value);
        let parsed: Value = serde_json::from_slice(&bytes).expect("canonical bytes must parse");
        assert_eq!(parsed, value, "round trip changed the value");
    }
}

#[test]
fn the_canonical_form_is_a_fixed_point() {
    let mut rng = Rng(777);
    for _ in 0..500 {
        let value = rng.value(0);
        let once = canonical_bytes(&value);
        let parsed: Value = serde_json::from_slice(&once).expect("canonical bytes must parse");
        let twice = canonical_bytes(&parsed);
        assert_eq!(once, twice, "canonical form is not stable");
    }
}
