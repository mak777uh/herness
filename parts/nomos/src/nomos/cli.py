"""Command line entry point. JSON on stdout, exit code as the verdict.

Exit codes: 0 = clean, 1 = findings, 2 = usage or I/O error. A crash is never
allowed to look like a refusal: every handled error prints a code from
``nomos.refusals`` and exits 2.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, applicability as applicability_mod, claims_lint, interop as interop_mod, readiness, asof, coverage as coverage_mod, audit as audit_mod, cellcheck, cells as cells_mod, claims as claims_mod, competence as competence_mod, docs as docs_mod, signing as signing_mod, status as status_mod, coexist, compat, compete, equivalence, extract, ingest, layers, library, pool, provenance, refusals, report, run as run_mod, selftest, store
from .anchors import check_anchor, normalize
from .canonical import sha256_hex
from .rating import rate
from . import stack as stack_mod
from .stack import StackError, check_stack, human_summary, load_stack, write_json


def _emit(payload: dict) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
    sys.stdout.write("\n")


def cmd_validate(args) -> int:
    registry = store.Registry.load()
    findings = list(registry.findings)
    payload = {
        "registry_digest": registry.digest,
        "modules": len(registry.modules),
        "sources": len(registry.sources),
        "atoms": sum(len(m.atoms) for m in registry.modules),
        "findings": findings,
        "ok": not findings,
    }
    if args.json:
        _emit(payload)
    else:
        print(f"modules {payload['modules']}  sources {payload['sources']}  atoms {payload['atoms']}")
        print(f"registry digest {registry.digest[:16]}")
        if not findings:
            print("clean")
        for f in findings:
            print(f"  [{f['code']}] {f['subject']}: {f['detail'] or f['observed']}")
    return 0 if not findings else 1


def cmd_registry(args) -> int:
    registry = store.Registry.load()
    index = store.build_index(registry)
    out = Path(args.out)
    if args.check:
        if not out.exists():
            print(f"missing generated index {out}", file=sys.stderr)
            return 1
        current = out.read_text(encoding="utf-8")
        wanted = json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if current != wanted:
            print(f"{out} is stale: run `nomos registry build`", file=sys.stderr)
            return 1
        print(f"{out} is current")
        return 0
    write_json(out, index)
    print(f"wrote {out} ({len(index['modules'])} modules)")
    return 0


def cmd_check(args) -> int:
    registry = store.Registry.load()
    raw = load_stack(args.path)
    report, lock = check_stack(raw, registry, strict=args.strict, include_inactive=args.include_inactive)
    if args.lock:
        write_json(args.lock, lock)
    if args.lock_check:
        findings = stack_mod.verify_lock(args.lock_check, lock)
        if args.json:
            _emit({"lock_findings": findings, "ok": not findings})
        else:
            for finding in findings:
                print(f"  [{finding['code']}] {finding['subject']}: {finding['expected']} -> {finding['observed']}")
            print("lock: current" if not findings else f"lock: {len(findings)} finding(s)")
        return 0 if not findings else 1
    if args.json:
        _emit({"report": report, "lock": lock})
    else:
        print(human_summary(report))
    return 0 if report["verdict"] == "COMPATIBLE" and report["assembly"] == "complete" else 1


def cmd_compat(args) -> int:
    registry = store.Registry.load()
    a, b = registry.get(args.a), registry.get(args.b)
    if a is None or b is None:
        missing = args.a if a is None else args.b
        _emit({"error": refusals.finding("C7_STACK_MODULE_UNKNOWN", missing, "a module in the registry", "absent")})
        return 2
    findings = []
    for atom_a in a.atoms:
        for atom_b in b.atoms:
            result = compat.check_pair(a, atom_a, b, atom_b)
            if result is not None:
                findings.append(result.as_dict())
    payload = {
        "a": a.id,
        "b": b.id,
        "same_action_class": sorted({x.action.action_class for x in a.atoms} & {y.action.action_class for y in b.atoms}),
        "findings": findings,
        "verdict": max((f["verdict"] for f in findings), key=lambda v: compat.VERDICT_ORDER[v], default="COMPATIBLE"),
        "not_claimed": [dict(x) for x in compat.NOT_CLAIMED],
    }
    if args.json:
        _emit(payload)
    else:
        print(f"{a.id} <-> {b.id}: {payload['verdict']}")
        for f in findings:
            print(f"  {f['verdict']} ({f['kind']}): {f['reason']}")
        if not findings:
            print("  no comparable pair: this is not a claim of compatibility")
    return 0 if payload["verdict"] == "COMPATIBLE" else 1


def cmd_rate(args) -> int:
    registry = store.Registry.load()
    if args.all:
        payload = {"ratings": [rate(m, registry) for m in registry.modules]}
        if args.json:
            _emit(payload)
        else:
            for r in payload["ratings"]:
                print(f"{r['module']:<40} {r['score']:>5} {r['band']}")
        return 0
    module = registry.get(args.module)
    if module is None:
        _emit({"error": refusals.finding("C7_STACK_MODULE_UNKNOWN", args.module, "a module in the registry", "absent")})
        return 2
    payload = rate(module, registry)
    if args.json:
        _emit(payload)
    else:
        print(f"{module.id}: {payload['score']} ({payload['band']}) via {payload['method']}")
        for name, dim in payload["dimensions"].items():
            print(f"  {name:<14} {dim['score']:>5}  w={dim['weight']}  {', '.join(dim['evidence'])}")
        print(f"  not claimed: {payload['not_claimed']}")
    return 0


def cmd_rank(args) -> int:
    registry = store.Registry.load()
    raw = load_stack(args.path)
    board = compete.leaderboard(raw, registry, limit=args.limit)
    if args.json:
        _emit(board)
        return 0
    b = board["baseline"]
    print(f"stack:   {board['stack']}  ({b['modules']} modules, {b['conflicts']} conflicts, {b['gaps']} gaps)")
    print(f"origin:  {board['origin'].get('policy')}  {board['origin'].get('precedence', [])}")
    print(f"slots:   {board['slots']}   candidates: {board['candidates']}   excluded: {len(board['excluded'])}")
    current = None
    for row in board["leaderboard"]:
        if row["slot"] != current:
            current = row["slot"]
            print(f"\n{current}")
            print(f"  {'score':>6} {'rating':>6} {'dConf':>6} {'dGaps':>6}  candidate")
        print(f"  {row['score']:>6} {row['rating']:>6} {row['conflicts_delta']:>6} {row['gaps_delta']:>6}  {row['candidate']}  [{row['candidate_jurisdiction']}]")
    print("\nnot claimed:")
    for nc in board["not_claimed"]:
        print(f"  {nc['code']}  {nc['text']}")
    return 0


def cmd_pool(args) -> int:
    registry = store.Registry.load()
    data = pool.report(registry)
    if args.json:
        _emit(data)
    else:
        print(pool.render(data))
    return 0


def cmd_ingest(args) -> int:
    if args.action == "propose":
        ref = args.ref
        if ref.startswith("repo:"):
            data = (store.ROOT / ref[len("repo:"):]).read_bytes()
        elif ref.startswith("http://") or ref.startswith("https://"):
            data = _fetch(ref)
        else:
            data = Path(ref).read_bytes()
        text = _decode(data)
        queue = ingest.build_queue(args.source, text, args.lang)
        out = Path(args.out or Path("ingest") / "queue" / f"{args.source}.json")
        ingest.write_json(out, queue)
        receipt = ingest.build_receipt(queue, source_bytes=len(data))
        ingest.write_json(Path(args.receipt or Path("ingest") / "runs" / f"{args.source}.json"), receipt)
        print(f"wrote {out}: {ingest.summarise(queue)}")
        if not queue["candidates"]:
            print("note: no deontic sentences found; try another source or language", file=sys.stderr)
        return 0

    if args.action == "list":
        queue = ingest.read_json(args.queue)
        print(ingest.summarise(queue))
        for candidate in queue["candidates"]:
            print(f"  {candidate['status']:<9} {candidate['id']}  {candidate['proposed_force']:<11} {candidate['locator']:<12} {candidate['quote'][:90]}")
        return 0

    if args.action == "decide":
        queue = ingest.read_json(args.queue)
        updated = ingest.decide(queue, args.candidate, args.decision, args.by, args.note)
        ingest.write_json(args.queue, updated)
        print(f"{args.decision} {args.candidate} by {args.by}; {ingest.summarise(updated)}")
        return 0

    return 2


def _secret(args) -> str:
    if args.key_file:
        return Path(args.key_file).read_text(encoding="utf-8").strip()
    return args.key or ""


def cmd_coverage(args) -> int:
    registry = store.Registry.load()
    if args.all:
        payload = coverage_mod.evaluate_all(registry)
        if args.json:
            _emit(payload)
        else:
            for row in payload["spheres"]:
                print(f"{row['uc']:<16} {row['covered']}/{row['questions']} covered "
                      f"({row['coverage']:.0%}), {row['redundant']}/{row['atoms']} atoms redundant")
                for missing in row["missing"]:
                    print(f"  gap  {missing}")
        return 0
    uc = coverage_mod.load_uc(Path(args.uc)) if args.uc else None
    report = coverage_mod.evaluate(registry, uc)
    if args.json:
        _emit(report)
    else:
        print(coverage_mod.render(report))
    return 0


def cmd_applicability(args) -> int:
    stack = load_stack(Path(args.stack))
    registry = store.Registry.load()
    modules = [registry.get(module_id) for module_id in stack["modules"]]
    modules = [module for module in modules if module is not None]
    origin = stack.get("origin") or {}
    pairs = []
    for left in modules:
        for right in modules:
            if left.id >= right.id or left.jurisdiction == right.jurisdiction:
                continue
            for a in left.atoms:
                for b in right.atoms:
                    if a.action.action_class != b.action.action_class:
                        continue
                    kind = compat._classify(a.deontic, b.deontic)
                    if kind in ("contradiction", "permission_conflict"):
                        pairs.append((left, a, right, b, kind))
    payload = applicability_mod.report(origin, modules, pairs)
    if args.json:
        _emit(payload)
    else:
        forum = payload["forum"] or "(none declared)"
        print(f"applicability: forum {forum}; path {' -> '.join(payload['path']) or '-'}")
        if payload["cycle"]:
            print(f"  referral cycle: {' -> '.join(payload['cycle'])}; fallback to the forum's own law")
        for row in payload["pairs"]:
            print(f"  {row['pair']}  [{row['kind']}]  {row['rule'] or 'not decided by the forum'}")
        print(f"resolved by the forum: {payload['resolved']} of {len(payload['pairs'])} cross-order pair(s)")
    return 0


def cmd_keygen(args) -> int:
    pair = signing_mod.keygen()
    if args.out:
        prefix = Path(args.out)
        prefix.with_suffix(".key").write_text(pair["private"] + "\n", encoding="utf-8")
        prefix.with_suffix(".pub").write_text(pair["public"] + "\n", encoding="utf-8")
        print(f"wrote {prefix.with_suffix('.key')} and {prefix.with_suffix('.pub')}")
    else:
        _emit(pair)
    return 0


def cmd_sign(args) -> int:
    registry = store.Registry.load()
    out = Path(args.out) if args.out else (store.ROOT / "registry" / "manifest.json")
    manifest = signing_mod.write_manifest(out, _secret(args), args.public, registry)
    print(f"manifest: {out} · digest {manifest['payload']['digest'][:12]} · {manifest['payload']['modules']} modules")
    return 0


def cmd_verify(args) -> int:
    manifest = signing_mod.load_manifest(Path(args.manifest) if args.manifest else None)
    result = signing_mod.verify_manifest(manifest)
    if args.json:
        _emit(result)
    else:
        print("verify: ok" if result["ok"] else f"verify: FAILED — {result['reason']}")
        if result["ok"]:
            print(f"  digest {result['digest'][:12]} · {result['modules']} modules")
    return 0 if result["ok"] else 1


def cmd_competence(args) -> int:
    registry = store.Registry.load()
    payload = competence_mod.evaluate(registry)
    if args.json:
        _emit(payload)
    else:
        print(competence_mod.render(payload))
    return 0


def cmd_interop(args) -> int:
    findings = interop_mod.check()
    if args.json:
        _emit({"findings": findings, "ok": not findings})
    else:
        print(interop_mod.render(findings))
    return 0 if not findings else 1


def cmd_claims_lint(args) -> int:
    findings = claims_lint.check()
    if args.json:
        _emit({"findings": findings, "ok": not findings})
    else:
        print(claims_lint.render(findings))
    return 0 if not findings else 1


def cmd_readiness(args) -> int:
    payload = readiness.evaluate()
    if args.json:
        _emit(payload)
    else:
        print(readiness.render(payload))
    return 0


def cmd_status(args) -> int:
    payload = status_mod.snapshot()
    if args.json:
        _emit(payload)
    else:
        print(f"nomos {__version__}")
        print(status_mod.render(payload))
    return 0


def cmd_docs(args) -> int:
    findings = docs_mod.check()
    if args.json:
        _emit({"findings": findings, "ok": not findings})
    else:
        for finding in findings:
            print(f"  [{finding['code']}] {finding['subject']}: {finding['expected']} -> {finding['observed']}")
        print("docs: clean" if not findings else f"docs: {len(findings)} finding(s)")
    return 0 if not findings else 1


def cmd_cells(args) -> int:
    registry = store.Registry.load()
    if args.check:
        stack_classes = set()
        for path in sorted((store.ROOT / 'stacks').glob('*.stack.json')):
            raw = load_stack(path)
            for module_id in raw['modules']:
                module = registry.get(module_id)
                if module is not None:
                    stack_classes.update(atom.action.action_class for atom in module.atoms)
        payload = {
            'relations': cellcheck.relations(registry),
            'findings': cellcheck.check(registry, stack_classes),
        }
        if args.json:
            _emit(payload)
        else:
            print(cellcheck.render(payload))
        return 0
    payload = cells_mod.report(registry, min_orders=args.min_orders, correlative=args.correlative)
    if args.core:
        payload = dict(payload, cells=cells_mod.core(payload))
    if args.json:
        _emit(payload)
    else:
        print(cells_mod.render(payload))
    return 0


def cmd_run(args) -> int:
    registry = store.Registry.load()
    module = registry.get(args.module)
    if module is None:
        print(f"unknown module {args.module}")
        return 1
    report = run_mod.run(module, args.fact or [])
    if args.json:
        _emit(report)
    else:
        print(run_mod.render(report))
    return 0


def cmd_claims(args) -> int:
    registry = store.Registry.load()
    payload = claims_mod.load_claims(args.path)
    report = claims_mod.evaluate(registry, load_stack(payload["stack"]), payload)
    if args.json:
        _emit(report)
    else:
        print(claims_mod.render(report))
    return 0


def cmd_provenance(args) -> int:
    registry = store.Registry.load()
    if args.check:
        findings = provenance.check(registry)
        if args.json:
            _emit({"findings": findings, "ok": not findings})
        else:
            for finding in findings:
                print(f"  [{finding['code']}] {finding['subject']}: {finding['expected']} -> {finding['observed']}")
            print("provenance: clean" if not findings else f"provenance: {len(findings)} finding(s)")
        return 0 if not findings else 1
    payload = provenance.graph(registry)
    if args.json:
        _emit(payload)
    else:
        print(provenance.render(payload))
    return 0


def cmd_extract(args) -> int:
    if args.action == "show":
        print(json.dumps(extract.propose(args.text), ensure_ascii=False, indent=2))
        return 0
    registry = store.Registry.load()
    payload = extract.evaluate_source(registry, args.source)
    if args.json:
        _emit(payload)
    else:
        print(extract.render(payload))
    return 0


def cmd_coexist(args) -> int:
    registry = store.Registry.load()
    payload = coexist.coexist(load_stack(args.a), load_stack(args.b), registry)
    if args.json:
        _emit(payload)
    else:
        print(coexist.render(payload))
    return 0 if payload["verdict"] == "COEXISTING" else 1


def cmd_versions(args) -> int:
    registry = store.Registry.load()
    editions = registry.for_work(args.work_id)
    if not editions:
        print(f"no module declares work_id {args.work_id}")
        return 1
    print(f"{args.work_id}: {len(editions)} edition(s)")
    for module in editions:
        print(f"  {module.id:<28} edition {str(module.edition or '-'):<12} "
              f"from {str(module.valid_from or '-'):<12} to {str(module.valid_to or '-'):<12} "
              f"uid {module.uid[:12]} digest {module.digest[:12]}")
    return 0


def cmd_asof(args) -> int:
    registry = store.Registry.load()
    raw = load_stack(args.path)
    payload = asof.check_as_of(raw, registry, args.date)
    if args.json:
        _emit(payload)
    else:
        print(asof.render(payload))
    return 0 if payload["verdict"] == "COMPATIBLE" else 1


def cmd_library(args) -> int:
    if args.action == "build":
        sources = library.load_sources()
        findings = library.validate(sources)
        built = library.build(sources)
        print(f"library: {len(sources)} sources, queue {len(built['queue']['items'])}; wrote REGISTRY.md and queue.json")
        for finding in findings:
            print(f"  [{finding['code']}] {finding['subject']}: {finding['detail'] or finding['observed']}")
        return 0 if not findings else 1

    if args.action == "check":
        findings = library.check()
        if args.json:
            _emit({"findings": findings, "ok": not findings})
        else:
            for finding in findings:
                print(f"  [{finding['code']}] {finding['subject']}: {finding['expected']} -> {finding['observed']}")
            print("library: clean" if not findings else f"library: {len(findings)} finding(s)")
        return 0 if not findings else 1

    if args.action == "stale":
        items = library.stale(library.load_sources())
        if args.json:
            _emit({"stale": items})
        else:
            print(f"claimed but not read: {len(items)}")
            for item in items:
                print(f"  {item['id']:<32} {item['relevance']:<10} {item['status']:<8} {item['claim'][:70]}")
        return 0

    if args.action == "questions":
        payload = library.questions(library.load_sources())
        if args.json:
            _emit(payload)
        else:
            for question, bucket in payload.items():
                decisions = ", ".join(f"{k} {v}" for k, v in bucket["by_decision"].items())
                print(f"{question:<4} {bucket['sources']:>3} source(s)  {decisions}")
        return 0

    sources = library.load_sources()
    if args.status:
        sources = [s for s in sources if s["status"] == args.status]
    if args.relevance:
        sources = [s for s in sources if s["relevance"] == args.relevance]

    if args.action == "next":
        items = library.queue(sources)["items"]
        if not items:
            print("queue is empty")
            return 0
        if len(items) > library.QUEUE_CAP:
            print(f"queue: {len(items)} pending, over the cap of {library.QUEUE_CAP}; read before adding")
        item = items[0]
        print(f"next: {item['id']}  [{item['relevance']}/{item['status']}]")
        print(f"claim: {item['claim']}")
        print(f"action: {item['next_action']}")
        return 0

    for entry in sorted(sources, key=lambda e: e["id"]):
        print(f"{entry['status']:<9} {entry['relevance']:<11} {entry['id']:<28} {entry['claim'][:90]}")
    return 0


def cmd_audit(args) -> int:
    registry = store.Registry.load()
    payload = audit_mod.audit(registry, k=args.k)
    if args.json:
        _emit(payload)
    else:
        print(audit_mod.render(payload))
    return 0 if payload["verdict"] == "PASS" else 1


def cmd_chain(args) -> int:
    registry = store.Registry.load()
    territories = layers.load_territories()
    if args.leaf not in territories:
        _emit({"error": refusals.finding("C7_STACK_MODULE_UNKNOWN", args.leaf, "a territory file", "absent")})
        return 2
    chain_report = layers.check_chain(args.leaf, territories, registry, load_stack)
    if args.json:
        _emit(chain_report)
    else:
        print(layers.render(chain_report))
    return 0 if chain_report["verdict"] == "COMPATIBLE" else 1


def cmd_report(args) -> int:
    registry = store.Registry.load()
    raw = load_stack(args.path)
    dossier = report.build(raw, registry, with_competition=not args.no_competition)
    text = report.render(dossier)
    if args.stdout:
        sys.stdout.write(text + "\n")
        return 0
    out = Path(args.out or Path("reports") / f"{raw['id']}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out}")
    return 0


def cmd_compare(args) -> int:
    registry = store.Registry.load()
    reference = load_stack(args.reference)
    candidate = load_stack(args.candidate)
    report = equivalence.compare(reference["modules"], candidate["modules"], registry, registry.crosswalk)
    if args.json:
        _emit(report)
    else:
        print(f"reference: {reference['id']}  candidate: {candidate['id']}")
        print(f"verdict:   {report['verdict']}")
        print("counts:    " + "  ".join(f"{k}={v}" for k, v in report["counts"].items() if v))
        for row in report["rows"]:
            left = row["reference"] or "-"
            right = row["candidate"] or "-"
            print(f"  {row['relation']:<8} {left:<32} {right:<32} {row['detail']}")
        print("not claimed:")
        for nc in report["not_claimed"]:
            print(f"  {nc['code']}  {nc['text']}")
    return 0 if report["verdict"] in ("EQUIVALENT", "EQUIVALENT_WITH_DEVIATIONS") else 1


def cmd_sources(args) -> int:
    registry = store.Registry.load()
    findings = []
    checked = 0
    for source in sorted(registry.sources.values(), key=lambda s: s.id):
        if args.offline:
            for m in registry.modules:
                if m.source != source.id:
                    continue
                for atom in m.atoms:
                    if atom.anchor is None:
                        continue
                    checked += 1
                    expected = sha256_hex(normalize(atom.anchor.quote).encode("utf-8"))
                    if atom.anchor.sha256 != expected:
                        findings.append(refusals.finding("C2_ANCHOR_HASH_MISMATCH", f"{m.id}#{atom.id}", expected, atom.anchor.sha256))
            continue

        texts: list[str] = []
        fetched = True
        for part in source.documents():
            try:
                body = _fetch(part.url)
            except Exception as exc:  # noqa: BLE001 - reported, never swallowed
                findings.append(refusals.finding("C4_SOURCE_UNREACHABLE", f"{source.id} {part.url}", "a fetchable source", str(exc)[:120]))
                fetched = False
                break
            checked += 1
            text = _decode(body)
            actual = sha256_hex(normalize(text).encode("utf-8"))
            if part.text_sha256 and actual != part.text_sha256:
                findings.append(refusals.finding("C4_SOURCE_CHANGED", f"{source.id} {part.url}", part.text_sha256, actual))
            texts.append(text)
        if not fetched:
            continue

        haystack = "\n".join(texts)
        for m in registry.modules:
            if m.source != source.id:
                continue
            for atom in m.atoms:
                if atom.anchor is None:
                    continue
                result = check_anchor(atom.anchor.quote, haystack, atom.anchor.prefix, atom.anchor.suffix)
                if result["status"] == "not_found":
                    findings.append(refusals.finding("C2_ANCHOR_NOT_FOUND", f"{m.id}#{atom.id}", "the quote in this revision", "absent"))
                elif result["status"] == "ambiguous":
                    findings.append(refusals.finding("C2_ANCHOR_AMBIGUOUS", f"{m.id}#{atom.id}", "one occurrence", str(result["occurrences"])))
    payload = {"sources": checked, "offline": bool(args.offline), "findings": findings, "ok": not findings}
    if args.json:
        _emit(payload)
    else:
        print(f"sources checked: {checked}{' (offline)' if args.offline else ''}")
        for f in findings:
            print(f"  [{f['code']}] {f['subject']}: {f['expected']} -> {f['observed']}")
        if not findings:
            print("clean")
    return 0 if not findings else 1


def _decode(body: bytes) -> str:
    """Decode a fetched document: UTF-8 when it is valid, Latin-1 otherwise.

    Official portals still publish legacy-encoded pages; replacing the undecodable
    bytes with U+FFFD would silently change every word containing them, and the
    quoted anchor would no longer be the quoted anchor.
    """
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        return body.decode("latin-1")


def _fetch(url: str) -> bytes:
    if url.startswith("repo:"):
        # An authored text lives in this repository and is pinned by the same digest rules.
        return (store.ROOT / url[len("repo:"):]).read_bytes()
    import urllib.request

    request = urllib.request.Request(url, headers={"User-Agent": "nomos/0.1 (+https://github.com/mak777uh)"})
    with urllib.request.urlopen(request, timeout=45) as response:  # noqa: S310 - fixed allowlist of sources
        return response.read()


def cmd_selftest(args) -> int:
    ok, results = selftest.summary()
    payload = {"ok": ok, "guards": results}
    if args.json:
        _emit(payload)
    else:
        for r in results:
            mark = "PASS" if r["fired"] else "MISS"
            print(f"  [{mark}] {r['guard']} (expected {r['expected']})")
        print("selftest:", "ok" if ok else "a guard did not fire")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nomos", description="A marketplace of law modules: compose, check, rate.")
    parser.add_argument("--version", action="version", version=f"nomos {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="validate the corpus")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("registry", help="build or check the generated registry index")
    p.add_argument("action", choices=["build"])
    p.add_argument("--out", default="registry/index.json")
    p.add_argument("--check", action="store_true")
    p.set_defaults(func=cmd_registry)

    p = sub.add_parser("check", help="check a stack")
    p.add_argument("path")
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true", help="treat resolutions as warnings")
    p.add_argument("--include-inactive", action="store_true", help="also check repealed and unknown modules")
    p.add_argument("--lock", default="")
    p.add_argument("--lock-check", default="", help="verify a committed lockfile against a rebuild")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("compat", help="explain the relation between two modules")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_compat)

    p = sub.add_parser("rate", help="rate a module, or all modules")
    p.add_argument("module", nargs="?")
    p.add_argument("--all", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_rate)

    p = sub.add_parser("rank", help="rank competing modules for the slots of a stack")
    p.add_argument("path")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_rank)

    p = sub.add_parser("pool", help="map what the pool covers: orders, action classes, thin spots")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_pool)

    p = sub.add_parser("ingest", help="propose candidates from a source, queue them, record human decisions")
    p.add_argument("action", choices=["propose", "list", "decide"])
    p.add_argument("ref", nargs="?", default="", help="path, repo: URI or https URL (propose)")
    p.add_argument("--source", default="unnamed", help="source id (propose)")
    p.add_argument("--lang", default="en", choices=["en", "ru"])
    p.add_argument("--out", default="")
    p.add_argument("--receipt", default="")
    p.add_argument("--queue", default="", help="queue path (list/decide)")
    p.add_argument("--candidate", default="", help="candidate id (decide)")
    p.add_argument("--decision", default="", choices=["accepted", "rejected"])
    p.add_argument("--by", default="", help="reviewer name (decide)")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("coverage", help="coverage and independence against a declared universe of cases")
    p.add_argument("--uc", help="universe file (default evaluation/uc/data-protection.json)")
    p.add_argument("--all", action="store_true", help="every declared universe, side by side")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_coverage)

    p = sub.add_parser("applicability", help="which order applies to a stack, and does the forum displace or block")
    p.add_argument("stack")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_applicability)

    p = sub.add_parser("keygen", help="generate an Ed25519 key pair (hex)")
    p.add_argument("--out", help="prefix: writes <prefix>.key and <prefix>.pub")
    p.set_defaults(func=cmd_keygen)

    p = sub.add_parser("sign", help="sign the current registry into a manifest")
    p.add_argument("--key", help="the seed in hex (prefer --key-file)")
    p.add_argument("--key-file", help="a file containing the seed in hex")
    p.add_argument("--public", required=True, help="the public key in hex")
    p.add_argument("--out", help="manifest path (default registry/manifest.json)")
    p.set_defaults(func=cmd_sign)

    p = sub.add_parser("verify", help="verify a signed manifest against the corpus, offline")
    p.add_argument("--manifest", help="manifest path (default registry/manifest.json)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("competence", help="was the enacting authority entitled to enact each module?")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_competence)

    p = sub.add_parser("interop", help="the interop notes: headers, direction, ledger")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_interop)

    p = sub.add_parser("claims-lint", help="a claim may not be worded more strongly than its evidence type")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_claims_lint)

    p = sub.add_parser("readiness", help="the tier the repository earns, from checks that either find evidence or score zero")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_readiness)

    p = sub.add_parser("status", help="one screen: corpus, cells, library, registry, validation")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("docs", help="check the numbers and claims in the documents")
    p.add_argument("action", choices=["check"])
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_docs)

    p = sub.add_parser("cells", help="the invariant units: archetypes across orders, variants as conditions")
    p.add_argument("--min-orders", type=int, default=2)
    p.add_argument("--core", action="store_true", help="only archetypes seen in two or more orders")
    p.add_argument("--check", action="store_true", help="typed cell relations, correlative gaps and dead cells")
    p.add_argument("--correlative", action="store_true", help="read rights from the side that owes, so correlatives merge")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_cells)

    p = sub.add_parser("run", help="execute a procedure module against facts; report the step trace")
    p.add_argument("module")
    p.add_argument("--fact", action="append", default=[])
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("claims", help="does a stack support a claim? supported, contradicted, undetermined, not mentioned")
    p.add_argument("path")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_claims)

    p = sub.add_parser("provenance", help="the provenance graph: entity, activity, agent; or check that no module is anonymous")
    p.add_argument("--check", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_provenance)

    p = sub.add_parser("extract", help="rules extraction baseline: propose an atom, or score the baseline against the gold corpus")
    p.add_argument("action", choices=["eval", "show"])
    p.add_argument("--source", default="ca-pipeda")
    p.add_argument("--text", default="")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_extract)

    p = sub.add_parser("coexist", help="two frameworks, each checked internally, divergences listed, no global verdict")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_coexist)

    p = sub.add_parser("versions", help="the edition chain of one provision")
    p.add_argument("work_id")
    p.set_defaults(func=cmd_versions)

    p = sub.add_parser("asof", help="check a stack as it stood on a date")
    p.add_argument("path")
    p.add_argument("--date", required=True, help="YYYY-MM-DD; the date of the facts")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_asof)

    p = sub.add_parser("library", help="source library: build the registry, check it, or show the queue")
    p.add_argument("action", choices=["build", "check", "list", "next", "questions", "stale"])
    p.add_argument("--status", choices=["read", "partial", "unread", "rejected"], default="")
    p.add_argument("--relevance", choices=["core", "useful", "peripheral", "rejected"], default="")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_library)

    p = sub.add_parser("audit", help="self-audit: outcome validity, planted defects, false completion, pass^k")
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("chain", help="check a territory chain: parent layers, tightening, delegations")
    p.add_argument("leaf")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_chain)

    p = sub.add_parser("report", help="write a territory dossier (markdown) for a stack")
    p.add_argument("path")
    p.add_argument("--out", default="")
    p.add_argument("--stdout", action="store_true")
    p.add_argument("--no-competition", action="store_true")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("compare", help="compare a candidate stack against a reference stack, atom by atom")
    p.add_argument("reference")
    p.add_argument("candidate")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("sources", help="verify official sources and anchors")
    p.add_argument("action", choices=["verify"])
    p.add_argument("--offline", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_sources)

    p = sub.add_parser("selftest", help="prove every guard can fail")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_selftest)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (StackError, store.RegistryError, OSError) as exc:
        code = getattr(exc, "code", "C1_SCHEMA_INVALID")
        print(json.dumps({"error": refusals.finding(code, "cli", "", str(exc)[:200])}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

