//! A sandbox for third-party rule code.
//!
//! The boundary is capability-free: the guest module is instantiated with an empty
//! linker, so it has no host functions, no filesystem, no network, no clock. It gets
//! a fuel budget and nothing else. A module that asks for an import fails to
//! instantiate; a module that loops forever runs out of fuel.
//!
//! The ABI is deliberately tiny: `evaluate(a: i32, b: i32) -> i32`, where the
//! arguments are deontic codes (0 O, 1 F, 2 P, 3 P_NOT, 4 NONE) and the result is a
//! verdict code (0 COMPATIBLE, 1 RESOLVED, 2 UNDETERMINED, 3 CONFLICT).
//!
//! This is a boundary, not an engine: the Python matrix stays the reference, and a
//! sandbox result is a claim by the guest, reported with its fuel cost.

use wasmi::{Config, Engine, Linker, Module, Store, StoreLimits, StoreLimitsBuilder};

use crate::deontic::Deontic;

pub const FUEL: u64 = 10_000;

#[derive(Debug)]
pub enum SandboxError {
    Engine(String),
    InvalidModule(String),
    MissingExport(String),
    Trapped(String),
}

impl std::fmt::Display for SandboxError {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            SandboxError::Engine(message) => write!(formatter, "engine: {message}"),
            SandboxError::InvalidModule(message) => write!(formatter, "invalid module: {message}"),
            SandboxError::MissingExport(message) => write!(formatter, "missing export: {message}"),
            SandboxError::Trapped(message) => write!(formatter, "trapped: {message}"),
        }
    }
}

struct HostState {
    limits: StoreLimits,
}

pub struct Sandbox {
    engine: Engine,
    module: Module,
}

impl Sandbox {
    pub fn new(wasm: &[u8]) -> Result<Self, SandboxError> {
        let mut config = Config::default();
        config.consume_fuel(true);
        let engine = Engine::new(&config);
        let module = Module::new(&engine, wasm).map_err(|error| SandboxError::InvalidModule(error.to_string()))?;
        Ok(Sandbox { engine, module })
    }

    pub fn run(&self, left: Deontic, right: Deontic) -> Result<(u8, u64), SandboxError> {
        let limits = StoreLimitsBuilder::new().memory_size(1 << 20).build();
        let mut store = Store::new(&self.engine, HostState { limits });
        store.limiter(|state| &mut state.limits);
        store.add_fuel(FUEL).map_err(|error| SandboxError::Engine(error.to_string()))?;
        let linker = Linker::new(&self.engine);
        let instance = linker
            .instantiate(&mut store, &self.module)
            .map_err(|error| SandboxError::InvalidModule(error.to_string()))?
            .start(&mut store)
            .map_err(|error| SandboxError::Trapped(error.to_string()))?;
        let evaluate = instance
            .get_typed_func::<(i32, i32), i32>(&store, "evaluate")
            .map_err(|error| SandboxError::MissingExport(error.to_string()))?;
        let code = evaluate
            .call(&mut store, (code(left), code(right)))
            .map_err(|error| SandboxError::Trapped(error.to_string()))?;
        if !(0..=3).contains(&code) {
            return Err(SandboxError::Trapped(format!("the guest returned {code}, outside the ABI")));
        }
        let used = store.fuel_consumed().unwrap_or(0);
        Ok((code as u8, used))
    }
}

fn code(deontic: Deontic) -> i32 {
    match deontic {
        Deontic::Obligation => 0,
        Deontic::Forbidden => 1,
        Deontic::Permission => 2,
        Deontic::PermissionNot => 3,
        Deontic::None => 4,
    }
}

pub fn verdict_name(code: u8) -> &'static str {
    match code {
        0 => "COMPATIBLE",
        1 => "RESOLVED",
        2 => "UNDETERMINED",
        _ => "CONFLICT",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const GUEST: &str = r#"
        (module
          (func (export "evaluate") (param i32 i32) (result i32)
            local.get 0
            i32.const 0
            i32.eq
            local.get 1
            i32.const 1
            i32.eq
            i32.and
            if (result i32)
              i32.const 3
            else
              i32.const 0
            end))
    "#;

    const LOOP: &str = r#"
        (module
          (func (export "evaluate") (param i32 i32) (result i32)
            (loop $forever (br $forever))
            i32.const 0))
    "#;

    const IMPORTER: &str = r#"
        (module
          (import "env" "read" (func $read))
          (func (export "evaluate") (param i32 i32) (result i32)
            i32.const 0))
    "#;

    fn build(wat_text: &str) -> Vec<u8> {
        wat::parse_str(wat_text).expect("the test module must compile")
    }

    #[test]
    fn a_guest_answers_inside_the_abi() {
        let sandbox = Sandbox::new(&build(GUEST)).unwrap();
        let (code, fuel) = sandbox.run(Deontic::Obligation, Deontic::Forbidden).unwrap();
        assert_eq!(verdict_name(code), "CONFLICT");
        assert!(fuel < FUEL);
    }

    #[test]
    fn a_guest_cannot_import_host_functions() {
        let sandbox = Sandbox::new(&build(IMPORTER)).unwrap();
        assert!(sandbox.run(Deontic::Obligation, Deontic::Forbidden).is_err());
    }

    #[test]
    fn an_infinite_loop_runs_out_of_fuel() {
        let sandbox = Sandbox::new(&build(LOOP)).unwrap();
        match sandbox.run(Deontic::Obligation, Deontic::Forbidden) {
            Err(SandboxError::Trapped(_)) => {}
            other => panic!("expected a trap, got {other:?}"),
        }
    }

    #[test]
    fn garbage_is_not_a_module() {
        assert!(Sandbox::new(b"not wasm").is_err());
    }
}
