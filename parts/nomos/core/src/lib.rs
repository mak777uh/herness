//! Nomos core, second implementation.
//!
//! The Python package remains the reference and the only complete implementation.
//! This crate covers the parts where a second implementation is worth its cost:
//! canonical bytes, digests, deontic force and the compatibility matrix. The
//! invariant is narrow and testable: *same input, same digest, same verdict*.

#![forbid(unsafe_code)]

pub mod canonical;
pub mod compat;
pub mod deontic;
pub mod precedence;
pub mod sandbox;
pub mod signing;

pub use canonical::{canonical_bytes, digest};
pub use compat::{classify, Verdict};
pub use deontic::force;




