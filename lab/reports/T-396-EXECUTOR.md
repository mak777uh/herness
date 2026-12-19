# T-396 — Security P1: head candidate dispatch branch + HSJ3 authenticity wording (slice 1)

**Verdict: PARTIAL** (herness commit `2cf362e2`, `bin/hsj2.py`). Done: HSJ3 honesty wording fixed — CRC-chain explicitly documented as corruption/integrity detection, NOT adversarial authenticity proof; authenticity is host anchor T-309; test asserting wording + CRC frame behavior (2/2). NOT done: `head` candidate dispatch branch in loopmod.py KNOWN_TOOLS/run_tool_g (`no dispatch branch` — sealed loopmod not touched per instruction, candidate status preserved); no activation.

## Implemented
- `bin/hsj2.py` module docstring extended: «HSJ3 CRC-chain — обнаружение порчи/случайных расхождений (integrity/corruption detection), а НЕ криптографическая защита от злонамеренной подделки (adversarial authenticity); CRC/SHA-256-префикс не является подписью; аутентичность хоста — отдельно T-309 (host anchor). Не заявлять HSJ3 как proof of authenticity.»
- Added `INTEGRITY_ONLY = True` constant documenting scope; frame/journal code unchanged.
- Tests `lab/tasks/T-396-evidence/test_t396_hsj3_honesty.py` — docstring contains T-309, «не», «обнаружение порчи», adversarial/злонамер; CRC frame corruption differs and format length = 20 bytes.

## Evidence (lab/tasks/T-396-evidence)
- `unittest-t396.log` — 2 passed rc0.
- `py_compile bin/hsj2.py` rc0.

## Limitations
- `head` candidate dispatch branch NOT implemented (loopmod sealed/not touched; KNOWN_TOOLS includes head but run_tool_g lacks branch — remains candidate, no activation, no new powers).
- No policy parity evidence for head dispatch.
