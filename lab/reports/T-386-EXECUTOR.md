# T-386 — UI P1: mass reply to open ask cards — one global action with count/preview, confirm, double-submit block, per-card results

**Status: PASS (tested local slice, herness-ui-rs commit `688ec76`).** No deploy to active prod/GUI/root; no keys/secrets; local commit only, not pushed. Touched only `herness-ui/src/app.rs` + `herness-ui/src/ask_user.rs`.

## Root cause (UI audit 4.2; F-70/F-28)
- ask_user cards each rendered a duplicate button «Ответить все открытые (пустые = пропуск)» with no count and no confirmation; clicking it looped `ask_submit_card` over all open cards at once, wrote per-card status in DIM 12px, and gave no preview of answered vs skipped cards — empty fields could be skipped without an explicit visible warning.
- `ask_user::submit_answer` accepted malformed answers: wrong answer count, unknown/custom text on non-custom options, answers for unknown questions, empty selection with `skipped=false` implicitly becoming skip, no duplicate answer check.

## Implemented (ask_user.rs)
- **Strict `submit_answer` validation before any write** (returns Err, file untouched): card without questions, question without id, duplicate question id, answers count != questions count, answer for unknown question, duplicate answers, empty & not-skipped answer, selected option not in list, multi-select with >1 selected, custom text when `allow_custom=false`. Valid answer / skip still accepted; `force_skip` path unchanged.
- **Batch contract**: `BatchPlanItem {card_id, call_id, answers, skipped}`, `BatchPlanSummary {open_cards, answered, skipped, answers, skipped_questions}`, `plan_batch_answers(cards, answers_for)` (only `state=="open"`, deterministic order, empty→skipped, **no writes** — used for preview), `summarize_batch`, `summarize_batch_text` («Будет ответов: X… пропусков: Y… Пустые поля уходят как пропуск — это не согласие. Целиком пропущены: …»), `submit_batch_item` (validates plan↔card card_id/call_id match, delegates to `submit_answer`).

## Implemented (app.rs)
- Removed the per-card «Ответить все открытые» button. One global control above the list (WARN frame): primary «Ответить на N открытых» + warning line «Пустые поля уходят как пропуск: K из N карточек… (пропуск — не согласие)».
- Preview state (`ASK_BATCH` thread-local): title «Предпросмотр массового ответа», summary text «ответов: X / пропусков: Y», per-card lines `call_id: A1 · пропуск`, buttons «Подтвердить и отправить» (primary) / «Отмена» (secondary; cancels without sending anything).
- Confirm (`ask_batch_confirm`): sets `submitting=true` for the whole pass (controls wrapped in `add_enabled_ui(!submitting)`, «Отправка…» notice — blocks double-submit), submits each plan item through `submit_batch_item`, clears draft of each sent card, records per-card status («отправлено: ответ владельца» / «отправлено: пропуск (не согласие)» / «не отправлено: …»), returns result head «Массовый ответ: карточек в плане N (ответов: X, пропусков: Y); отправлено … отклонено …» + per-card lines, shown under the list. Closed cards never re-planned (no duplicates on repeated confirm).
- Status text and empty=skip warning raised to **13px** and not color-only (explicit text «пропуск — не согласие»).

## Evidence (lab/tasks/T-386-evidence; rc/sha256 in result)
- `lib-t386.log` — `cargo test --lib t386_`: **2 passed** (`submit_answer` rejects wrong count/unknown id/empty/not-in-list/custom-disallowed/duplicate without writing; plan/preview writes nothing; 3 cards with 1 filled + 2 empty → 1 answer + 2 skips; re-plan on closed cards is empty → no dup answers).
- `lib-ask-user.log` — `cargo test --lib ask_user::`: **7 passed** (old 5 + new 2).
- `bin-t386-ui.log` — `cargo test --bin herness-ui t386`: **2 passed** — headless egui gate on painted shapes: initial frame has one «Ответить на 3 открытых», zero per-card mass buttons, skip warning present; preview frame lists 3 cards (A1, пропуск, пропуск), «ответов: 1» «пропусков: 2», confirm + cancel buttons; cancel writes 0 answers; confirm → exactly 3 answer events (1 answered / 2 skipped, consent_auto=false), per-card statuses set, summary painted; re-confirm on closed cards adds no duplicate; second test asserts «Отправка…» notice when submitting flag set.
- `bin-t391-reg.log`, `bin-t392-reg.log`, `bin-t393-reg.log` — earlier recovery gates still pass.
- `bin-ask-form.log` — old ask-form handlers 2 passed / 2 failed (pre-existing epaint `Dropped TexturesDelta`); full `cargo test --bin herness-ui` (`bin-full.log`) **26 passed / 2 failed** (same pre-existing t170 epaint failures; t386 passes in full run after serializing with shared ask lock).
- `lib-full.log` — **216 passed / 1 failed** (pre-existing `t176_modal…` epaint).
- `build-bins.log` — `cargo build --bins` rc 0.

## Limitations
- No live GUI/CUA screenshot (same environment issue as earlier UI tasks); UI verified via headless egui painted-shape gates and real `ask_user::submit_answer` writes on a temp root.
- Coordination with T-418 (Python QuestionCardStore validation) not changed here; this slice is Rust UI/submit side only.
- Submitting flag is synchronous around the per-card loop (single-threaded UI): the guard prevents re-entrant clicks; there is no async worker.
- Tests ran with `TEMP/TMP=target	mp	391` (sandbox error 5 on default temp).
- Prior T-392/T-393 commits' reports show earlier short hashes; final history: T-391 095cb13, T-393 86c0608→(re-committed with T-392) 844e2da, T-392 8c234d1, T-435 844e2da (other executor), T-386 688ec76.
