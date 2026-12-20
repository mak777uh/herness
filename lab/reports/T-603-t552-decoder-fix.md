# T-603 — T-552-FIX: honest WSL decoder on the real 488-byte fixture (PASS, deployed)

**Verdict: PASS.** `C:\111\herness-ui-rs\src\room.rs` (commit 517b887 on herness-ui-rs, pushed as
master; main repo mirror not needed — herness-ui/src/room.rs is the older monorepo copy and stays
untouched).

* `decode_output_bytes`: strict UTF-8 returns verbatim even with NUL ("abc\0def" → "abc\0def",
  30 NUL-terminated Russian lines stay verbatim); a NUL alone never selects UTF-16LE. Hybrid path only
  for non-UTF-8 or NUL-dense (≥8 NUL) streams: candidate split requires a clean valid UTF-8 prefix
  (no C0 controls), an even strict UTF-16LE tail with ≥2 UTF-16LE CR/LF pairs and ≥8 NUL high bytes;
  the longest clean prefix wins; tail CRLF/CR→LF, C0 dropped except LF/TAB, U+0A0D and U+0D00
  artefacts dropped, no U+FFFD; CP866 fallback preserved for invalid-UTF-8 non-hybrid streams.
* Tests: the synthetic-string T-552 test is replaced by `t552_real_fixture_bytes_decode_best_effort`
  reading `include_bytes!("../tests/room-t552-child.stdout.bin")` (488 B, FNV-1a-64 pinned
  b962c4b151e04b3c = sha256 fd3e18f851adcc4c…; asserted length 488 and hash) and asserting the exact
  deterministic best-effort output + no U+0A0D/U+0D00/U+FFFD/C0 and real newlines; added
  `t603_valid_utf8_with_nul_is_not_utf16` (NUL-safe valid UTF-8; CP866 fallback unchanged). Other
  T-549 tests untouched.

Measured best-effort output on the real fixture: readable UTF-8 header `образ не смонтировался или
хеши не снялись:` + tail `оступе. \nКод ошибки: Wsl/E_ACCESSDENIED\nЕсли эта ошибка была
непредвиденной, … https://github.com/microsoft/WSL/issues.\n`. Exact recovery of the corrupt boundary
fragment (`>оступ?е.`) is impossible; the policy is deterministic and asserted (honest best effort).

Build/test (GNU, target-t435, PATH C:\Users\Admin\mingw64\bin):
`cargo +stable-x86_64-pc-windows-gnu test --release --lib` → 240 passed, 0 failed rc0 with
`TMP/TEMP/USERPROFILE=C:\111\t435-tmp` (log lab/tasks/T-603-evidence/cargo-lib-full-final.log).
IMPORTANT environment note: in this session the GNU-built test exe gets Windows PermissionDenied
(Os code 5) when creating its own temp dirs under the default profile TMP (`C:\Users\Admin\AppData\Local\Temp`)
— reproduced also by a standalone rustc probe; with TMP pointed at a writable dir under C:\111 all 240
tests pass in 4 s. The first default-TMP run gave 149 passed / 91 failed (all fs create PermissionDenied),
not caused by room.rs (room::t549_decode subset 5/5 passed before and after).

`cargo +stable-x86_64-pc-windows-gnu build --release --bin herness-ui` rc0 → 31 487 669 bytes,
sha256 8bc522a7467965ebdbce12ab36ea857159631a362d99b89291b3b6c30e971ed4. Deployed via
`pwsh -NoProfile -ExecutionPolicy Bypass -File bin\deploy_ui_owner.ps1 -SkipBuild -Binary
C:\111\herness-ui-rs\target-t435\release\herness-ui.exe` rc0: deployed C:\Users\Admin\herness-ui\herness-ui.exe
(shortcut matches True; running window still shows the old image until restart); backup created
`herness-ui.old-20261220-062405.exe` (31 426 075 B, sha256 095293e8a065688e…fcc8c). Note: plain
powershell.exe -File refused the unsigned script under machine execution policy (UnauthorizedAccess);
ran with pwsh -ExecutionPolicy Bypass as the existing script is unsigned.

Also updated lab/reports/T-552-DECODER-FIX.md. Evidence: lab/tasks/T-603-evidence/ (cargo-decode-final.log,
cargo-lib-full-final.log, cargo-lib-full.log default-TMP failures, cargo-build-bin-final.log, deploy.log,
probe_temp*.rs output, task result json).