# 013 — The reading queue: three sources, three adoptions, one honest status

**Claim.** The source library applies the `herness` rule — a source is read only when a reading is
recorded — and processing the top of its queue produced three concrete adoptions in one pass: Work-level
identity, strong/weak permission, and activation conditions versus execution constraints. Entries that
were only available as excerpts stay `partial` and stay in the queue.

**Evidence.**

* `nomos library build` — 39 sources, queue of 33 pending items, `REGISTRY.md` and `queue.json`
  regenerated.
* `nomos library check` — clean: every `read` entry has a `read_note`, every adoption names an existing
  repository path (`L1…L8` are the refusals that enforce this).
* `nomos library next` — after the three decisions the top of the queue moved on to `berkowitz-2003`,
  which is the intended behaviour: processed items leave, unread items stay.
* Adoptions, each with tests:
  * `work_id` (`test_identity.py`): a provision renumbered from `Art. 17(1)` to `Art. 17(1a)` keeps its
    `uid` and changes only its `digest`;
  * `strength` (`test_compat.py`): a weak permission loses to a prohibition as `weak_permission`, a
    strong permission is a real conflict;
  * `constraints` (`test_compat.py` round-trip): execution constraints are stored and **not** compared.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos library build && python -m nomos library check
python -m nomos library next
python -m unittest tests.test_identity tests.test_compat -v
```

**Verdict.** Confirmed for the mechanics: the library validates its own claims, the queue advances only
on a recorded decision, and the three adoptions are covered by tests.

**Limits.** `partial` means excerpts were read from the owner's review, not the full text. The registry
therefore overstates nothing but also proves nothing about coverage: 39 sources is a reading queue, not
a systematic review. The three adoptions are schema-level; whether they improve real comparisons is
untested — that needs the corpus to grow.
