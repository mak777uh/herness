# METRICS — every number carries its command and its log

**Status:** contract in force. The row count, and the count of rows whose run was never captured, are printed
by `lab/check-metric-digests.py` — not typed here, because a typed count rots. The first measurement in this
repository was `E-M11`, the grant enumerator against eight planted bypasses.

## The rule

A number enters this file with the command that produced it and the commit it was measured at. Where a log was
captured, the row carries its sha256; where it was not, the row says `no-log`.

`no-log` is a disclosure, not a waiver: the guard refuses a digest that resolves to no file, refuses one digest
shared by two different experiments, and prints how many rows carry `no-log` so the size of the gap is visible
on every run. A row marked `no-log` may not be cited by a claim of evidence type `proof` or `test`.

Until 2026-10-31 this page said "a number without a log is not published", and 49 of 109 rows carried one and the
same digest. That digest was real — it belonged to `E-M30` — and forty-seven rows had copied it. They now say
`no-log`, and `E-M30` keeps its evidence.

The logs themselves were restored on the same day from the original working copies, byte for byte: the committed
versions hashed differently from the digests that cite them, because the digests had been computed over CRLF
bytes and git stored LF. `lab/logs/**` is `-text` in `.gitattributes` now, so the bytes a digest names are the
bytes git keeps. Before that, every digest on this page resolved to nothing in a clean clone.

Why so strict: a number in a document rots on every cycle. One sibling repository learned this the hard way — its
metrics document still described a run from twelve cards ago, because the number was typed and the runs were not.
The fix there was the same: make the header generated from the carrier, not written by a person.

## Table

| # | metric | value | command | log sha256 | commit | measured |
|---|---|---|---|---|---|---|
| 1 | `E-M11` recall on planted bypasses | **8 / 8** | `python lab/e-m11-run.py --psql <conda>/Library/bin/psql.exe --port 54329` | `7df2c03adb50229d04b9e5ae5a6fe67167d8c66f9a91952649a5a92d5b388fa7` | 2026-10-27 tree | 2026-10-27 |
| 2 | `E-M11` row precision (true writers / rows) | **11 / 12** | `python lab/e-m11-run.py --psql <conda>/Library/bin/psql.exe --port 54329` (same invocation; the false positive is a function whose string literal contains the table name) | `21a30af4…` | 2026-10-27 tree | 2026-10-27 |
| 3 | `E-M12` acceptance scenarios passed | **10 / 10** | `python lab/e-m12-run.py` | `eda90a18973a8639a902632d6fe498ec69a8baf7b7ead40cf3a7dedad0128f6d` | 2026-10-27 tree | 2026-10-27 |
| 4 | `E-M12` end-to-end: claimed vs recomputed coverage | **0.9 claimed / 0.0 recomputed -> lowered** | `python enumerators/grants-pg/fg_enum_grants.py ... && python tools/merge_inventory.py ... && python tools/fg_verify.py --claim ... --inventory ...` | `eda90a18973a8639a902632d6fe498ec69a8baf7b7ead40cf3a7dedad0128f6d` | 2026-10-27 tree | 2026-10-27 |

## What will fill it

| source card | metrics it will produce |
|---|---|
| `E-M9` | 6 substitutions: rejected / accepted, and the reason string for each |
| `E-M10` | detection per mutation class, false-rejection on valid bundles, corpus sha256 |
| first real pilot | assessor minutes per finding, findings per engagement, reproducible share |

## The generator, when it exists

The intended shape, so that the contract is not retrofitted after the first hand-typed number:

```
lab/metrics.py --card E-M10 --log lab/logs/e-m10-<timestamp>.log --write docs/METRICS.md
```

It reads the log, extracts counts, verifies the log's sha256 against the recorded one, and fails if a printed
number cannot be recomputed from the tree. The script does not exist yet; every row here was entered by hand and names its command — an empty table is
honest, a filled one without logs is the failure mode the whole repository is built against.

## What this file does NOT do

- It does not record numbers quoted from other projects; those live in `docs/CLAIMS.md` with their artifact.
- It does not store the logs themselves — logs are artifacts, this is the index with digests.
- It does not claim coverage of anything. A row without a command is not a measurement, not zero risk.
| 5 | `E-M13` attribution on legitimate callers / false attribution | **2 / 2** and **0 / 9** | `python lab/e-m13-run.py --psql <conda>/Library/bin/psql.exe --port 54329` (decoy `transfer_fast` not attributed) | `c19388a2bb41b914d107e636f377752c175736082422deaec7f627aa6ba707fe` | 2026-10-27 tree | 2026-10-27 |
| 6 | `E-M13` coverage after attribution | **0.133** (2 of 15 paths), was 0.000 | `python tools/merge_inventory.py s-grants.json s-calls.json --out m.json && python tools/fg_verify.py --claim c.json --inventory m.json` | `c19388a2bb41b914d107e636f377752c175736082422deaec7f627aa6ba707fe` | 2026-10-27 tree | 2026-10-27 |
| 7 | `E-M9` substitution, run 1 without anchors | **3 / 6** (refutes) | `python lab/e-m9-run.py --no-anchors` | `-` | 2026-10-27 tree | 2026-10-27 |
| 8 | `E-M9b` substitution with two external anchors | **6 / 6** | `python lab/e-m9-run.py` | `918b5cafed2f0ec66f03d3e638588a3f0f3d5cd4df319ef033904d36a1c59943` | 2026-10-27 tree | 2026-10-27 |
| 9 | `E-M10` D-1 detection on 68 generated mutants | **1.000** | `python lab/e-m10-run.py` | `8ae1cc011b64e48843e78e8d98c5fc00eb09ac83227dd52ccd4ba43f9e8a605b` | 2026-10-27 tree | 2026-10-27 |
| 10 | `E-M10` D-2 detection on 34 generated mutants | **1.000** | `python lab/e-m10-run.py` | `8ae1cc011b64e48843e78e8d98c5fc00eb09ac83227dd52ccd4ba43f9e8a605b` | 2026-10-27 tree | 2026-10-27 |
| 11 | `E-M10` false rejection on 30 valid bundles | **0.000** | `python lab/e-m10-run.py` | `8ae1cc011b64e48843e78e8d98c5fc00eb09ac83227dd52ccd4ba43f9e8a605b` | 2026-10-27 tree | 2026-10-27 |
| 12 | `E-M14` acceptance scenarios after exclusion binding | **12 / 12** | `python lab/e-m12-run.py` | `06b7bbceb1c767bd2847c8c9a7010d1560c64e5d7c973eb5d854e773b94dce06` | 2026-10-27 tree | 2026-10-27 |
| 13 | `E-M14` claims that passed before binding and must not | **2** (invented exclusion, core path excluded) | `python lab/e-m12-run.py` (T11 and T12) | `06b7bbceb1c767bd2847c8c9a7010d1560c64e5d7c973eb5d854e773b94dce06` | 2026-10-27 tree | 2026-10-27 |
| 14 | `E-M15` acceptance scenarios with the not_claimed vocabulary | **14 / 14** | `python lab/e-m12-run.py` | `6af1f48e20bf399f7a1165380f6fb9ddfd718492afd1789aaa64486afade415a` | 2026-10-27 tree | 2026-10-27 |
| 15 | `E-M16` acceptance scenarios with weighted perimeter | **17 / 17** | `python lab/e-m12-run.py` | `edfe264ee531c5b92a4319c51fc3c7a94edbba1ebb9f474d0607327a13929d8b` | 2026-10-27 tree | 2026-10-27 |
| 16 | `E-M16` outside weighted risk on the fixture | **1.000** (67/67 weights) | `python tools/fg_perimeter.py --inventory tools/_tmp/m3.json` | `edfe264ee531c5b92a4319c51fc3c7a94edbba1ebb9f474d0607327a13929d8b` | 2026-10-27 tree | 2026-10-27 |
| 17 | `E-M17` runtime source: direct writes observed vs function-mediated | **3 / 3** and **0 / 2** (declared under-count) | `python enumerators/runtime-pg/fg_enum_runtime.py ... --workload fixtures/pg-bypass/02-workload.sql` | `6475c8e84df2c6ea2b46f17ffd8eebb74f060821de1e07018bcc0c2caba81bc6` | 2026-10-27 tree | 2026-10-27 |
| 18 | `E-M17` paths after merging three sources | **18** (15 catalogue + 3 observed) | `python tools/merge_inventory.py s1.json s2.json s3.json --out m.json` | `6475c8e84df2c6ea2b46f17ffd8eebb74f060821de1e07018bcc0c2caba81bc6` | 2026-10-27 tree | 2026-10-27 |
| 19 | `E-M18` acceptance scenarios with the coverage basis | **19 / 19** | `python lab/e-m12-run.py` | `da38bfd071941a70c97636d96909b35a312ad9a6aabe708ef17015556c7122b8` | 2026-10-27 tree | 2026-10-27 |
| 20 | `E-M18` readiness P2 on an unfilled M8 template | **0 points** (placeholder or too short) | `python tools/fg_readiness.py` | `da38bfd071941a70c97636d96909b35a312ad9a6aabe708ef17015556c7122b8` | 2026-10-27 tree | 2026-10-27 |
| 21 | `E-M19` perimeter delta after one new writer | **+1 new, -0 vanished, growth true** | `python tools/merge_inventory.py after.json cafter.json --previous m-before.json --out m-after.json` | `c4595701d4fa9f431c7e0b3b4f1534187f1800751bbfff650311a8d22705cf07` | 2026-10-27 tree | 2026-10-27 |
| 22 | `E-M19` upgrade after perimeter growth | **level_upgrade_allowed = false** | `python tools/fg_verify.py --claim claim19.json --inventory m-after.json` | `c4595701d4fa9f431c7e0b3b4f1534187f1800751bbfff650311a8d22705cf07` | 2026-10-27 tree | 2026-10-27 |
| 23 | `E-M20` endpoints kept vs excluded | **4 / 3** of seven | `python enumerators/routes-json/fg_enum_routes.py --manifest fixtures/http-routes/routes.json --schema bank --table accounts --control transfer` | `c57af71d6f476a5b885338e7508c2f59804be68433724e31045f2afd64c10a91` | 2026-10-27 tree | 2026-10-27 |
| 24 | `E-M20` endpoints attributed to the control point | **2 / 2** (one direct, one transitive), 0 false | `python tools/merge_inventory.py s-routes.json g20.json c20.json` | `c57af71d6f476a5b885338e7508c2f59804be68433724e31045f2afd64c10a91` | 2026-10-27 tree | 2026-10-27 |
| 25 | `E-M21` real schema: paths reported for public.payment | **2**, both true on inspection | `python enumerators/grants-pg/fg_enum_grants.py --db fgpagila --schema public --table payment` | `dc6f60dd0e00612549f68d068804b41559f734732906d2aca0a805168bbf666e` | 2026-10-28 Pagila v2.1.0 | 2026-10-28 |
| 26 | `E-M21` run time on a foreign schema | **0.4 s**, exit 0 | `python enumerators/grants-pg/fg_enum_grants.py --db fgpagila --schema public --table payment` (timed) | `dc6f60dd0e00612549f68d068804b41559f734732906d2aca0a805168bbf666e` | 2026-10-28 Pagila v2.1.0 | 2026-10-28 |
| 27 | `E-M22` claim rows whose wording is checked against their evidence type | **18 / 18** | `python lab/check-claims.py` | `89b42bab0e5cfa5f2e585d40649ce7789578505869c312874b7003c4bdadd7cd` | 2026-10-28 tree | 2026-10-28 |
| 28 | `E-M22` negative controls for every guard | **7 / 7** | `bash lab/selftest-guards.sh` | `89b42bab0e5cfa5f2e585d40649ce7789578505869c312874b7003c4bdadd7cd` | 2026-10-28 tree | 2026-10-28 |
| 29 | `E-M23` acceptance scenarios with three-state coverage | **21 / 21** | `python lab/e-m12-run.py` | `300c88a52863270876825f4bd6c60e2457a151e3ef831ebda2a90bbc977dabeb` | 2026-10-28 tree | 2026-10-28 |
| 30 | `E-M23` observed-but-not-enumerated verbs on the fixture | **1** (DELETE), upgrade blocked | `python tools/fg_verify.py --claim claim23.json --inventory m23.json` | `300c88a52863270876825f4bd6c60e2457a151e3ef831ebda2a90bbc977dabeb` | 2026-10-28 tree | 2026-10-28 |
| 31 | `E-M25` ambiguity detection on an overloaded control point | **1 / 1**, attribution withdrawn | `python lab/e-m25-run.py --psql <psql> --port 54329` | `1889c75a949bc817e6c0b36f0e98f5b505495abdcb461cae8c7e789c1185cd09` | 2026-10-28 tree | 2026-10-28 |
| 32 | `E-M25` upgrade after an ambiguous attribution | **blocked** | `python lab/e-m25-run.py --psql <psql> --port 54329` | `1889c75a949bc817e6c0b36f0e98f5b505495abdcb461cae8c7e789c1185cd09` | 2026-10-28 tree | 2026-10-28 |
| 33 | `E-M26` delta classification: add then remove a writer | **additive 1 / subtractive 1**, growth only on the addition | `python lab/e-m26-run.py --psql <psql> --port 54329` | `9ab2d7753c7554736f402593e0af771c9322f37e111655b2650ce46c0aa88daa` | 2026-10-28 tree | 2026-10-28 |
| 34 | `E-M27` acceptance scenarios with typed exclusion reasons | **23 / 23** | `python lab/e-m12-run.py` | `b323be8b120b99e41edc13716805e2ca8287ee90a577c228e597d9f30db343ba` | 2026-10-28 tree | 2026-10-28 |
| 35 | `E-M28` signature role cases (unknown, incomplete, SoD, contract-as-role, valid) | **5 / 5** | `python lab/e-m28-run.py` | `506bc4f090ca0e01f4c498c8d9a76abcbbdc8e62f944908970ea9691b806c6d0` | 2026-10-28 tree | 2026-10-28 |
| 36 | `E-M29` acceptance scenarios with the evidence tier | **25 / 25** | `python lab/e-m12-run.py` | `ba021051fc9fcb7a814442552d8c8f0a911d3cfa3154a7b06d94eb21284ded9e` | 2026-10-28 tree | 2026-10-28 |
| 37 | `E-M30` foreign schemas loaded and measured | **4 / 5** (adventureworks needs an extension) | `python lab/e-m30-run.py --psql <psql> --port 54329 --schemas <dir> --pagila <file>` | `2ad5b2c63a4c7c7a33642e3774313d373d0c4ac247e2cd8584f1b88bbb3bc10c` | 2026-10-28, five public schemas | 2026-10-28 |
| 38 | `E-M30` paths reported across the foreign schemas | **4 total**: 2 + 2 in two dumps of one model, 0 + 0 where no functions exist | `python lab/e-m30-run.py --psql <psql> --port 54329 --schemas <dir> --pagila <file>` | `2ad5b2c63a4c7c7a33642e3774313d373d0c4ac247e2cd8584f1b88bbb3bc10c` | 2026-10-28, five public schemas | 2026-10-28 |
| 39 | `AUDIT` cards linked to their log file | **22 / 22** (was 1 of 22 before the audit) | `python tools/fg_repo_audit.py` | `8ae1cc011b64e48843e78e8d98c5fc00eb09ac83227dd52ccd4ba43f9e8a605b` | 2026-10-28 tree | 2026-10-28 |
| 40 | `AUDIT` claims citing artifacts that do not exist | **0** (was 15) | `python lab/check-claims.py` | `815ee86ee2acba56be5bdb4931140068ad2f3e979c76079b8f08faea460d5fa5` | 2026-10-28 tree | 2026-10-28 |
| 41 | `E-M31` determinism of the bundle address | **2 / 2 builds identical** | `python lab/e-m31-run.py` | `815ee86ee2acba56be5bdb4931140068ad2f3e979c76079b8f08faea460d5fa5` | 2026-10-28 tree | 2026-10-28 |
| 42 | `E-M32` confirmation records refused for missing fields | **5 of 5** named | `python tools/fg_confirm.py --record record.json --check` | `e03e4c2eaf0b22ae921650e4c9874828c07905e8ff0ed6ad342f63df71618752` | 2026-10-28 tree | 2026-10-28 |
| 43 | `E-M32` a complete record raises the supported tier | **1 → 2** | `python tools/fg_confirm.py --record record.json --inventory m.json --out m2.json` | `e03e4c2eaf0b22ae921650e4c9874828c07905e8ff0ed6ad342f63df71618752` | 2026-10-28 tree | 2026-10-28 |
| 44 | `E-M33` malformed inputs handled as verdicts, not crashes | **17 / 17** (was 12 of 17, one silently accepted) | `python lab/e-m33-run.py` | `1befaf7f8e3289b8e89889a06ca19c41168d651e1a78aafde183ce809a611c50` | 2026-10-28 tree | 2026-10-28 |
| 45 | `E-M34` paths and runtime on a 400-function schema | **480 paths in 0.4 s**, 320 of 320 writers found | `python lab/e-m34-run.py --psql <psql> --port 54329` | `1cc08484d4b13ef3ade45df5a6833b15ecb6aaa05bdff4db12378577089f82a7` | 2026-10-28 generated schema | 2026-10-28 |
| 46 | `E-M34` output readable at scale (<=120 paths or a summary) | **summary present**, list 480 | `python lab/e-m34-run.py --psql <psql> --port 54329` | `1cc08484d4b13ef3ade45df5a6833b15ecb6aaa05bdff4db12378577089f82a7` | 2026-10-28 generated schema | 2026-10-28 |
| 47 | `E-M35` truncated inventory refused as a coverage denominator | **refused** (kept 100 of 480) | `python lab/e-m35-run.py --psql <psql> --port 54329` | `badcef9ce832456d99ae6fb6cbd1efdfeb50b8323c4a10fd6691001346e86b73` | 2026-10-28 generated schema | 2026-10-28 |
| 48 | `E-M35` summary counts match the published list | **True** (was 350 functions beside 100 paths) | `python lab/e-m35-run.py --psql <psql> --port 54329` | `badcef9ce832456d99ae6fb6cbd1efdfeb50b8323c4a10fd6691001346e86b73` | 2026-10-28 generated schema | 2026-10-28 |
| 49 | `E-M36` attacks on the verdict gate blocked | **8 / 8** (was 4 of 8; four reached PROVEN) | `python lab/e-m36-run.py` | `342c72f86615288308a5c782c31261b9a56834dabbdc4cd710211638dd81a1ac` | 2026-10-28 tree | 2026-10-28 |
| 50 | `E-M37` paths on GitLab production schema (1436 tables, 558 functions) | **10 on projects, 0 on three other tables**, 0.4 s each | `python enumerators/grants-pg/fg_enum_grants.py --db fg_gitlab --schema public --table projects` | `00b163a4f958b7fda479ac90a52b5af1e2ee87f42a5c9ae80b129de94ff1937a` | 2026-10-28 GitLab structure.sql | 2026-10-28 |
| 51 | `E-M37` functions with write statements in GitLab schema | **36 of 558** | `psql -d fg_gitlab -c "select count(*) from pg_proc where prosrc ~* '(update\|insert into\|delete from)'"` | `00b163a4f958b7fda479ac90a52b5af1e2ee87f42a5c9ae80b129de94ff1937a` | 2026-10-28 GitLab structure.sql | 2026-10-28 |
| 52 | `E-M39` independent rebuild: address and signatures | **agreed**, first computation, no fitting | `python tools/fg_bundle.py verify --bundle fixtures/sample-bundle --trusted-keys <both .pub> --expect-target flowguard-sample@2026-10-27` | `c48f654c457a6733e17eb3a45eff6422979f3f815bdb8b34ea0e47e81a1390b4` | 2026-10-28 sample bundle | 2026-10-28 |
| 53 | `E-M39` factual errors found in the format description | **2** (file endings claimed LF, sort order claimed untestable) | `python tools/fg_bundle.py verify --bundle fixtures/sample-bundle --trusted-keys <both .pub> --expect-target flowguard-sample@2026-10-27` | `c48f654c457a6733e17eb3a45eff6422979f3f815bdb8b34ea0e47e81a1390b4` | 2026-10-28 sample bundle | 2026-10-28 |
| 54 | `E-M40` db_logic_density across three systems | **0.812 / 0.100 / 0.005** | `python enumerators/grants-pg/fg_enum_grants.py --db <db> --schema public --table <t>` | `e30dc94502c77f474c5f702555606f666a2167f3e8550516ca379f1f3dfa5fb7` | 2026-10-28 tree | 2026-10-28 |
| 55 | `E-M40` strong level refused on a thin-database system | **THIN_DB_LOGIC_COVERAGE**, verdict capped; not fired at 0.812 | `python tools/fg_verify.py --claim claim40.json --inventory mgl.json` | `e30dc94502c77f474c5f702555606f666a2167f3e8550516ca379f1f3dfa5fb7` | 2026-10-28 tree | 2026-10-28 |
| 56 | `E-M41` independent oracle vs enumerator on GitLab `projects` | **0 disagreements** (2/2 cascades, 3/3 writers, 7/7 trigger chains) | `python lab/e-m41-run.py --db fg_gitlab --schema public --table projects` | `a5fef60438339aa68b39a642c49ce83c42dea3d383a8600624ff100474f0b6a5` | 2026-10-28 GitLab structure.sql | 2026-10-28 |
| 57 | `E-M41` false negatives found before the fix | **2** (cascade keys `namespaces -> projects`, `organizations -> projects`) | `python lab/e-m41-run.py --db fg_gitlab --schema public --table projects` (before fk_cascade existed) | `a5fef60438339aa68b39a642c49ce83c42dea3d383a8600624ff100474f0b6a5` | 2026-10-28 GitLab structure.sql | 2026-10-28 |
| 58 | `E-M42` independent adversarial breaks of the verdict gate | **11 found, 11 closed** | `python lab/e-m42-run.py` | `55ca75309b913524b4e3dd2b41e85797dd16fc87b8b92d6528bd6771be19f10d` | 2026-10-28 tree | 2026-10-28 |
| 59 | `E-M42` attack suite as a permanent regression | **13 cases, 0 still breaking** | `python lab/e-m42-run.py` | `55ca75309b913524b4e3dd2b41e85797dd16fc87b8b92d6528bd6771be19f10d` | 2026-10-28 tree | 2026-10-28 |
| 60 | `E-M43` hostile documentation review: findings fixed | **11 of 21** (see the card for the open ten) | `python tools/fg_readiness.py` after the T4 attack | `-` (run not captured) | 2026-10-28 tree | 2026-10-28 |
| 61 | `E-M43` T4 reachable by typing, before the fix | **yes** (one card line + one role file + invented M8 fields) | `python tools/fg_readiness.py` in a scratch copy | `-` (run not captured) | 2026-10-28 tree | 2026-10-28 |
| 62 | `E-M44` open findings closed after the hostile review | **8 of 10** | `python lab/round-check.sh` | `dc6f60dd0e00612549f68d068804b41559f734732906d2aca0a805168bbf666e` | 2026-10-28 tree | 2026-10-28 |
| 63 | `E-M45` metric digests that resolve to a captured log | **0 unresolved** (was 14 across 8 rows) | `python lab/check-metric-digests.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 64 | `E-M46` card digests that resolve to a captured log | **0 unresolved** (was 3) | `python lab/check-metric-digests.py --cards` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 65 | `E-M47` second independent adversarial round: breaks found | **14, all blocked** (3 created by E-M42 fixes) | `python tools/fg_verify.py --claim <attack2 case> --inventory <attack2 case>` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 66 | `E-M48` report contradicting the inventory blocks a verdict | **REPORT_BUNDLE_INCONSISTENT** (was ignored) | `python tools/fg_verify.py --claim b7-report-claim.json --inventory b7-report-inv.json --report fixtures/attack/a12-report.json` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 67 | `E-M48` tracebacks on malformed policy | **0** (was 3) | `python lab/e-m48-run.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 68 | `E-M49` negative controls in the guard self-test | **8/8** (was 7; the eighth proves the attack suite can fail) | `bash lab/selftest-guards.sh` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 69 | `E-M50` third independent adversarial round: breaks found | **9, all blocked** (2 reopened, 3 in the harness) | `python tools/fg_verify.py --claim <attack3 case> --inventory <attack3 case>` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 70 | `E-M50` duplicate path_id treated as one finding | **INVALID** (was PROVEN with eight kind labels) | ` python tools/fg_verify.py --claim <attack3 same-id claim> --inventory <attack3 same-id inventory> ` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 71 | `E-M51` unsigned role in a bundle | **INVALID / SIGNATURE_ROLE_UNKNOWN** (was SIGNED_AND_CONSISTENT) | `python tools/fg_bundle.py verify --bundle <copy with an unsigned .role> --trusted-keys ...` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 72 | `E-M52` role-binding implementation attempts that held | **0 of 2** (reverted) | `python tools/fg_bundle.py create ... && python tools/fg_bundle.py verify ...` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 73 | `E-M53` acceptance terms covered by the signature | **yes**: genuine verifies, tampered refused | `python lab/e-m53-run.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 74 | `E-M54` independent rebuild of the role-bound bundle | **agreed** (address 27a4c397…, 2 signatures, 5/5 objects) and **8 description defects found** | `spawn a rebuilder with the bundle and README only, no source access` | `no-log` | 2026-10-28 sample bundle v2 | 2026-10-28 |
| 75 | `E-M55` third rebuild: artifact reproduced, description defects | **agreed** + 5 defects (mandated codes withheld) all fixed | `spawn a rebuilder with the bundle and README only, no source access` | `no-log` | 2026-10-28 sample bundle v3 | 2026-10-28 |
| 76 | `E-M56` a stranger wrote a conforming verifier from the page | **17 cases, 0 mismatches, 5/5 tamperings caught** | `spawn an agent with the bundle and README only; it writes its own verifier` | `no-log` | 2026-10-28 sample bundle v3 | 2026-10-28 |
| 77 | `E-M56` defects the verifier-writer found in the page | **4** (1 literally false equality, 3 uncoded mandates) | `spawn an agent with the bundle and README only; it writes its own verifier` | `no-log` | 2026-10-28 sample bundle v3 | 2026-10-28 |
| 78 | `E-M57` differential: ours vs a stranger-written verifier | **10/10 mutations agree** (1 disagreement found and fixed) | `python lab/e-m57-run.py` | `no-log` | 2026-10-28 sample bundle v3 | 2026-10-28 |
| 79 | `E-M58` differential over 44 systematic mutations | **0 unexplained divergences** (1 known, theirs is wrong) | `python lab/e-m57-run.py` | `no-log` | 2026-10-28 sample bundle v3 | 2026-10-28 |
| 80 | `E-M59` closing assessment produced against a stated threshold | **4/4 objectives answered with commands** | `python tools/fg_audit.py && python tools/fg_readiness.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 81 | `E-M60` cross-family attack: six breaks reproduced and fixed | **6/6** (from 4 of 5 families) | `python lab/e-m60-run.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 82 | `E-M61` cross-family attack cadence keyed to gate changes | **due only after a change**, 1 run recorded | `python lab/cross-family-due.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 83 | `E-M62` v2 envelope adopted, dictionary inside the bundle | **sample 5336c02a…, v1 still verifies** | `python tools/fg_bundle.py verify --bundle fixtures/sample-bundle ...` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 84 | `E-M63` claims whose wording outruns their evidence | **0 of 18** (was 3, all withdrawn) | `python lab/claims-map.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 85 | `E-M64` one command from schema dump to verdict | **7 steps, no manual step** | `python tools/fg_init.py --psql <psql> --port 54329 --db fg_try --dump <dump> --schema bank --table accounts --control function:bank.transfer` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 86 | `E-M65` Rust core built and reproducing the sample | **no — linker failure** (decision made, execution blocked) | `cargo build --offline` in `core-rs/` | `no-log` | 2026-10-28 Windows | 2026-10-28 |
| 87 | `E-M66` Rust core: unit tests and agreement with Python, verdict strings and both anchors | **16/16 tests, 14/14 cases agree** | `cd core-rs && cargo test --locked && cd .. && python lab/e-m66-run.py` | `423815040284aed64f480473a3693b99c9d0a9c744d369abe398306ae07558ae` | 2026-11-03 Windows | 2026-11-03 |
| 88 | `E-M67` Rust unit tests over the claim arithmetic | **15/15 pass** (9 named after the attacks they prevent) | `cd core-rs && cargo test --offline` | `no-log` | 2026-10-28 Windows | 2026-10-28 |
| 89 | `E-M67` Rust arithmetic vs Python on the six cross-family cases | **6/6 agree** | `python lab/e-m67-run.py` | `no-log` | 2026-10-28 Windows | 2026-10-28 |
| 90 | `E-M68` the two claim verifiers: verdicts **and** refusal codes, on ten synthetic cases and one real corpus | **11/11 agree** (the code set, not only the verdict; three port gaps closed) | `python lab/e-m68-run.py` | `1b45fdb4cfce4e0bd19814168469d606683b795376e1c8d10b08c9ad6ba6dcdd` | 2026-11-03 Windows | 2026-11-03 |
| 91 | `E-M69` cross-family attack on two cores: divergences found | **4 closed, 1 resolved as a document question** | `python lab/e-m69-run.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 92 | `E-M69` vacuity rule in both cores | **empty coverage cannot carry a level** | `python lab/e-m69-run.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 93 | `E-M70` migrations enumerator on a real corpus | **6 paths from 5 files, both cores accept** | `python enumerators/migrations/fg_enum_migrations.py --dir inbox/ironclaw-migrations --schema public --control function:public.audit_write --out inbox/ironclaw-migrations.json --target-lock ironclaw@2026-10-28` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 94 | `E-M71` canonical form identical across two projects | **14/14 documents** | `python lab/xrepo-canonical.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 95 | `E-M71` address independence from the serialising language | **6 of 10 floats differ** (Python vs JS) | `python lab/xrepo-floats.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 96 | `E-M72` mapping checker: ten cases against the page's thresholds | **10/10, ceiling ENFORCES = SCOPED** | `python lab/e-m72-run.py` | `no-log` | 2026-10-28 tree | 2026-10-28 |
| 97 | `E-M73` paired eval: does our artifact improve an agent's recall | **no - arm A found the same three bypasses; threshold not met** | `python lab/paired-eval.py --dry-run`, then both arms through the session | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 98 | `E-M73` what arm B added: every bypass carries a path_id and a coverage number | **5/5 answers auditable vs 0/3** | `python lab/paired-eval.py --dry-run` (then both arms) | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 99 | `E-M74` hidden bypass (grant on a view) surfaced with the table as target | **yes, after 3 fixes** | `python enumerators/migrations/fg_enum_migrations.py --dir fixtures/hidden-bypass --schema sample2 --control function:sample2.review_transfer --out inbox/hidden.json --target-lock hidden@1` | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 100 | `E-M74` regression: the earlier corpus and both cores | **unchanged, E-M70 passes** | `python lab/e-m70-run.py` | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 101 | `E-M75` paired eval on a schema where the bypass is hidden | **refuted again: arm A found both bypasses** | `python lab/paired-eval.py --dry-run`, then both arms on `fixtures/hidden-bypass` | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 102 | `E-M76` external audit reproduced line by line | **5 of 6 fixed, 1 refuted** | `bash lab/selftest-guards.sh && python lab/check-interop.py --repo .` | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 103 | `E-M76` negative controls for the guards | **8 -> 11, all passing** | `bash lab/selftest-guards.sh` | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 104 | `E-M77` negative controls that are red because of their plant | **11 of 11, one false pass found and fixed** | `bash lab/selftest-guards.sh` on a clean tree | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 105 | `E-M78` a cross-audit finding about README parity, closed by a guard | **mirror is a subset of the canon: 0 contradictions** | `python lab/check-readme-parity.py` | `no-log` | 2026-10-29 tree | 2026-10-29 |
| 106 | `E-M80` work queue taken from the PutnamBench harness | **claim/release/reap/requeue, 6 targets seeded** | `python lab/queue.py --file lab/state/audit-queue.tsv status` | `no-log` | 2026-10-30 tree | 2026-10-30 |
| 107 | `E-M81` the verifier counts the denominator itself | **3/3 cases** (undercount refused, complete passes, unreadable source refused) | `python lab/e-m81-run.py` | `no-log` | 2026-10-30 tree | 2026-10-30 |
| 108 | `E-M82` a claimant's text decomposed into checkable units | **5/5 cases** (absolute refused, action measured, policy, assumption, nothing dropped) | `python lab/e-m82-run.py` | `no-log` | 2026-10-30 tree | 2026-10-30 |
| 109 | `E-M83` report generator in Rust vs Python: eight facts | **8/8 agree, both pages self-contained** | `cd core-rs; cargo build --offline; python lab/e-m83-run.py` | `no-log` | 2026-10-31 tree | 2026-10-31 |
| 110 | `E-M85` the correspondence checker against the cases its page names, plus a basis bundle the gate refuses | **12/12** (11 cases and the ceiling), two real defects found and repaired | `python lab/e-m85-run.py` | `9961d53c1db2bf2e0d3379c8b20263476f377ba1e27f5b99924253e5916a1d32` | 2026-11-04 Windows | 2026-11-04 |
| 111 | `E-M86` the fixture page against both cores: four rules the page promised and the code did not check | **6/6** (control accepted, four defects refused with their codes in both cores) | `python lab/e-m86-run.py` | `f361ca7c00a791b75a9f8628a368bf431e2bd1e329f6ec5a9e2e39acb0fc1ea7` | 2026-11-02 Windows | 2026-11-02 |
| 112 | `E-M87` third cross-family attack: five families, 20 claimed findings, 16 distinct, all reproduced | **9 closed, 7 open with reproductions** | `workflow: agent(prompt,{model}) x claude-haiku-5-5, gpt-6-luna, mimo-v2.6-flash, qwen3.8-flash, glm-5.3-flash; then lab/repro-*.py and lab/e-m68-run.py` | `no-log` (a model run, not a local command; the reproductions are the evidence and they are in the suite) | 2026-11-03 Windows | 2026-11-03 |
