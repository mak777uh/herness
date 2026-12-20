# T-552 — WSL/python output decoder fix (updated by T-603)

**Verdict after T-603: PASS (decoder fixed on the real 488-byte fixture; see T-603).**

The WIP hybrid decoder (NUL-triggered) was replaced in `herness-ui-rs/src/room.rs`:
* strict UTF-8 is returned verbatim, including embedded NUL (`abc\0def`);
* the hybrid UTF-8-header + UTF-16LE-tail path only applies when the stream is not valid UTF-8 or is
  NUL-dense (>=8 NULs) with a real strict UTF-16LE tail (>=2 UTF-16LE CR/LF pairs, >=8 NUL high bytes,
  string-takes 10..), a clean UTF-8 prefix (no C0 controls) and the longest clean prefix wins;
* the tail is normalised (CRLF/CR → LF, C0 controls other than LF/TAB dropped, U+0A0D/U+0D00 artefacts
  dropped), everything else kept verbatim, no U+FFFD inserted for the tail;
* CP866 fallback remains for invalid-UTF-8 non-hybrid streams.

Real fixture (tests/room-t552-child.stdout.bin, 488 B, sha256 fd3e18f851adcc4c…, FNV-1a 64
b962c4b151e04b3c) is now read by the test (`include_bytes!`): best-effort output
`образ не смонтировался или хеши не снялись:оступе. \nКод ошибки: Wsl/E_ACCESSDENIED\nЕсли эта
ошибка была непредвиденной, … https://github.com/microsoft/WSL/issues.\n` — readable UTF-8 header + WSL
error lines with real newlines; no U+0A0D/U+0D00/U+FFFD/C0 controls remain. The boundary bytes
(`>оступ?е.` interleaved fragment) are decoded as-is — the boundary is heuristic, exact recovery of the
corrupt interchange is impossible; this is a deterministic best-effort policy, asserted in the test.
Valid UTF-8 with NUL (`abc\0def`, 30×NUL Russian lines) stays verbatim; native STATIC/CP866 tests unchanged.

Verification: `cargo +stable-x86_64-pc-windows-gnu test --release --lib` with writable TMP
(`TMP/TEMP/USERPROFILE=C:\111\t435-tmp`, `CARGO_TARGET_DIR=target-t435`, PATH mingw64) → **240 passed,
0 failed** (`lab/tasks/T-603-evidence/cargo-lib-full-final.log`). (With the default profile TMP the
crate's own temp-dir tests get Windows PermissionDenied — environment issue, see T-603 notes.)
`cargo build --release --bin herness-ui` rc0 → deployed via bin/deploy_ui_owner.ps1 -SkipBuild -Binary
target-t435\release\herness-ui.exe: sha256 8bc522a7467965eb…971ed4 (31 487 669 B), backup
`herness-ui.old-20261220-062405.exe` (sha256 095293e8…fcc8c); deploy log in T-603 evidence.

Limitations: the hybrid split boundary is heuristic (interleaved ASCII fragment at the boundary not
recovered); Tk widget text is still not readable through Win32 (T-597/T-604) — OCR only; this fix
covers only the room.rs WSL output decoder.
