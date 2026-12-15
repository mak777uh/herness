# Pool coverage

`nomos pool` answers the question a territory asks before it drafts anything: **what is actually in the
marketplace, and where is it thin?**

```
order  modules  atoms  classes  sources       authored  mean rating
CA     7        7      6        official      0         87.0
INT    1        2      2        authored      1         63.3
RU     8        8      5        consolidated  0         88.8
UK     11       11     6        official      0         89.1

coverage by action class (modules per order):
action class                CA   INT    RU    UK
access_personal_data         2     .     .     .
collect_personal_data        1     .     .     .
erase_personal_data          .     .     .     2
process_personal_data        1     1     4     5
```

## What the map is for

1. **Density.** Competition (`nomos rank`) needs several candidates per slot. The map shows which
   slots have them. Today only `process_personal_data` is covered by more than one order, so most slots
   have no competition at all — that is a fact about the pool, not about the engine.
2. **Thin spots.** A class covered by a single order is a single point of failure: if that module is
   weak, the territory has no alternative. The report lists these classes explicitly.
3. **Source strength and quality per order.** `RU` rests on a commercial consolidation
   (`consolidated`), `INT` on an authored text; the mean rating reflects that and nothing else.

## What it deliberately does not say

* A cell with `.` does not mean "this order does not regulate the act". It means "this corpus has no
  encoded module for it". Legal completeness is not claimed (`NC-12`).
* The mean rating is a mean of component quality, not a judgement of the legal order.
* The map does not weight by importance: a thin class may be thin because the subject is narrow.

## Reading it as a roadmap

The first column that is nearly empty is the next corpus task. Right now the pool has breadth in
*orders* and almost none in *depth per slot*: one erasure right, one access right, one breach
notification. A marketplace becomes useful when a territory can choose between two erasure rights with
different costs — which is a corpus problem (more orders, more provisions), not a code problem.
