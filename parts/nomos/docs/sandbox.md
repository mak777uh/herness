# Sandbox

Third-party rule code runs as a WebAssembly module with **no host functions**: an empty linker, no WASI,
no filesystem, no network, no clock. The module gets a fuel budget, a memory ceiling, and nothing else.

```bash
nomos-core wat examples/guest.wat examples/guest.wasm
nomos-core sandbox examples/guest.wasm 0 1
{"fuel":13,"verdict":"CONFLICT"}
```

## The ABI

```
evaluate(a: i32, b: i32) -> i32
```

* `a`, `b` are deontic codes: `0` obligation, `1` forbidden, `2` permission, `3` permission-not,
  `4` none.
* the result is a verdict code: `0` compatible, `1` resolved, `2` undetermined, `3` conflict.

Anything outside `0..=3` is treated as a violation of the ABI and the call fails. The host reports the
verdict **and the fuel consumed**, so the cost of a guest is visible rather than implied.

## What the boundary guarantees

| guarantee | mechanism | test |
|---|---|---|
| no host calls | `Linker` is empty; any import fails instantiation | `an_importer_is_refused` |
| no unbounded execution | fuel metering, 10 000 units | `an_infinite_loop_runs_out_of_fuel` |
| no unbounded memory | `StoreLimits` with a 1 MiB ceiling | configured in `Sandbox::run` |
| no garbage accepted as code | module validation before instantiation | `garbage_is_not_a_module` |
| no accidental success | the returned code must be inside the ABI | `a_guest_answers_inside_the_abi` |

This is a **boundary**, not an engine. The Python matrix remains the reference; a guest verdict is a claim
by the guest, reported with its cost. A guest that returns `CONFLICT` for everything is not wrong — it is
just useless, and the fuel and the differential report will show it.

## Why an interpreter, not a JIT

`wasmi` is a pure-Rust interpreter: no JIT, no executable memory, no platform-specific code generation.
That makes the sandbox deterministic in the dimension that matters here (same module, same input, same
verdict) and keeps the build portable. The cost is speed; the guest is not where the time goes.

## Limits

* **The ABI is numeric.** A guest cannot read a module, an atom or a JSON document yet; it decides on
  force codes. The JSON ABI is the next step, and it needs a memory allocator contract that this version
  deliberately avoids.
* **Fuel is not a fee.** The number is comparable across runs of the same build, not across `wasmi`
  versions; it is a budget, not a price.
* **No capabilities at all.** A guest that needs to read the corpus cannot; the host must pass everything
  through arguments. That is the point, but it also means useful guests need a richer ABI before they can
  do real work.
* **Not a signature.** A sandbox result says what the code returned, not who wrote the code; authorship is
  `nomos verify`'s job.
