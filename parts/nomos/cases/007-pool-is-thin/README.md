# 007 — The pool is broad in orders and thin in slots

**Claim.** A coverage map over the pool shows that only one action class
(`process_personal_data`) is covered by more than one legal order. Every other class — erasure,
access, breach notification, sanctions, procedures — is covered by a single order, so the competition
leaderboard has no alternative to offer for those slots.

**Evidence.**

* `python -m nomos pool` — 4 orders (UK, RU, CA, INT), 27 modules, 16 action classes.
* `process_personal_data`: UK 5, RU 4, CA 1, INT 1.
* `erase_personal_data`: UK 2, others `.`; `access_personal_data`: CA 2, others `.`;
  `notify_processing`: RU 1; `publish_privacy_policy`: RU 1; `impose_fine`: UK 1.
* `python -m nomos rank stacks/planetary-demo.stack.json` — 6 slots, 4 candidates in total, all in one
  slot.
* `tests/test_pool.py` — 6 tests: orders listed, totals agree with the registry, `missing_in`
  partitions the orders, determinism, boundary code `NC-12`.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos pool
python -m nomos rank stacks/planetary-demo.stack.json
```

**Verdict.** Confirmed for the encoded corpus. The interesting result is about the market, not the
engine: a marketplace with one module per slot has no competition, and no amount of scoring makes it
competitive.

**Limits.** `.` means "not encoded", not "not regulated" (`NC-12`). The map counts modules, so a single
long article and a single short clause weigh the same. It says nothing about which class matters for a
given territory.
