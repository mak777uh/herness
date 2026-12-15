#!/usr/bin/env python3
"""E-M85 — the correspondence checker against the ten cases its page names.

`tools/fg_map.py` implements docs/28 and had never been run by anything: no harness, no CI step, no card.
This runs it ten times, each time on a document that plants one defect the page promises to refuse, and
compares the answer with the pre-registered row in `lab/experiments/E-M85-correspondence-checker.md`.

Every case names the code it expects, not just the verdict, so a checker that says INVALID to everything
fails eight or two of the ten rather than passing on the verdict alone.

    python lab/e-m85-run.py

Exit 0 only when all ten cases answer as pre-registered.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPPER = ROOT / "tools" / "fg_map.py"
BUNDLE = ROOT / "fixtures" / "sample-bundle"
TARGET = "flowguard-sample@2026-10-27"


def canon(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def address_of(doc) -> str:
    return hashlib.sha256(canon(doc)).hexdigest()


def inventory(enforcing=True):
    """Two paths, both writing through the same control point, so ENFORCES can be honest."""
    return {
        "target_lock": {"commit": TARGET},
        "paths": [
            {"path_id": "flow/transfer", "attribution": {"to": "fn:transfer" if enforcing else None}},
            {"path_id": "flow/refund", "attribution": {"to": "fn:transfer" if enforcing else None}},
        ],
        "completeness_claim": "partial",
        "blind_spots": ["scheduled jobs"],
    }


def base_mapping(inv, claim="ENFORCES", mechanical=True):
    return {
        "mapping_version": "1",
        "target_lock": {"commit": TARGET},
        "atom": {
            "atom_id": "lex-4.2",
            "corpus_id": "eu-payments",
            "revision": "2026-01",
            "span_sha256": "a" * 64,
            "action": "transfer funds only through the settlement function",
            "mechanical": mechanical,
        },
        "path": {"path_id": "flow/transfer", "inventory_address": address_of(inv)},
        "claim": claim,
        "basis": {
            "kind": "control_point_on_all_paths",
            "evidence": {
                "control_point": "fn:transfer",
                "checked_path_ids": ["flow/transfer", "flow/refund"],
            },
        },
        "not_claimed": ["a bypass elsewhere in the application is not excluded"],
    }


def cases():
    """(label, expected verdict, expected code or None, mapping, inventory, extra args)"""
    out = []

    inv = inventory()
    out.append(("accept: enforces", "ACCEPTED", None, base_mapping(inv), inv, {}))

    inv_u = inventory()
    m = base_mapping(inv_u, claim="UNDECIDED", mechanical=False)
    m["basis"] = {"kind": "no_mechanism"}
    # Pre-registered as ACCEPTED before the run; the checker had only two verdict words, so a fact about
    # the law ("this cannot be bound to code") came out as a refusal. The repair gave it the page's third
    # word, UNDECIDED, with the code carried in `results`. The substance is unchanged: not refused.
    out.append(("accept: undecided, atom not mechanical", "UNDECIDED", "MAP_ATOM_NOT_MECHANICAL", m, inv_u, {}))

    inv = inventory()
    m = base_mapping(inv)
    m["mapping_version"] = "0"
    out.append(("version from another checker", "INVALID", "MAP_VERSION", m, inv, {}))

    inv = inventory()
    m = base_mapping(inv)
    m["claim"] = "SUPPORTS"
    out.append(("claim word the page does not define", "INVALID", "MAP_CLAIM_UNSUPPORTED", m, inv, {}))

    inv = inventory()
    m = base_mapping(inv)
    del m["not_claimed"]
    out.append(("no boundary with the claim", "INVALID", "MAP_NOT_CLAIMED", m, inv, {}))

    inv = inventory()
    m = base_mapping(inv)
    m["atom"]["span_sha256"] = "a" * 12
    out.append(("atom anchored to twelve hex characters", "INVALID", "MAP_ATOM_UNANCHORED", m, inv, {}))

    inv = inventory()
    m = base_mapping(inv, mechanical=False)
    # two statements are true at once here, so the case names both codes: the fact and the defect
    out.append(("ENFORCES claimed for a non-mechanical atom", "INVALID",
                ("MAP_ATOM_NOT_MECHANICAL", "MAP_CLAIM_UNSUPPORTED"), m, inv, {}))

    inv = inventory()
    m = base_mapping(inv)
    m["path"]["inventory_address"] = "0" * 64
    out.append(("inventory address is a recollection", "INVALID", "MAP_PATH_UNKNOWN", m, inv, {}))

    inv = inventory()
    m = base_mapping(inv)
    m["target_lock"] = {"commit": "another-repository@2026-01-01"}
    out.append(("mapping and inventory describe different systems", "INVALID", "MAP_SCOPE_MISMATCH", m, inv, {}))

    inv = inventory()
    m = base_mapping(inv)
    m["basis"]["evidence"]["verdict_address"] = "1" * 64
    out.append(("basis cites a verdict the bundle no longer carries", "INVALID", "MAP_BASIS_STALE", m, inv,
                {"bundle": True}))

    # E-M87, open finding 3: the checker compared two hex strings and never asked the gate, so a mapping
    # rested on a bundle the bundle verifier itself refuses.
    inv = inventory()
    m = base_mapping(inv)
    m["basis"]["evidence"]["verdict_address"] = (BUNDLE / "manifest.sha256").read_text(encoding="ascii").strip()
    out.append(("basis bundle the gate refuses", "INVALID", "MAP_BASIS_STALE", m, inv, {"broken_bundle": True}))

    return out


def run(mapping, inv, extra):
    tmp = Path(tempfile.mkdtemp())
    try:
        mp, ip = tmp / "mapping.json", tmp / "inventory.json"
        mp.write_text(json.dumps(mapping, indent=1), encoding="utf-8")
        ip.write_text(json.dumps(inv, indent=1), encoding="utf-8")
        cmd = [sys.executable, str(MAPPER), "--mapping", str(mp), "--inventory", str(ip)]
        if extra.get("bundle"):
            cmd += ["--bundle", str(BUNDLE)]
        if extra.get("broken_bundle"):
            # a copy of the sample with one object corrupted: the gate refuses it, the mapping must not
            broken = tmp / "broken"
            shutil.copytree(BUNDLE, broken)
            victim = sorted((broken / "objects").glob("*"))[0]
            data = bytearray(victim.read_bytes())
            data[0] ^= 0xFF
            victim.write_bytes(bytes(data))
            cmd += ["--bundle", str(broken)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        try:
            doc = json.loads(r.stdout)
        except Exception:  # noqa: BLE001
            return None, None, r.returncode, (r.stdout + r.stderr)[:200]
        codes = [e.get("code") for e in (doc.get("errors") or []) + (doc.get("results") or [])]
        return doc.get("verdict"), codes, r.returncode, ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    rows, bad = [], 0
    print(f"{'case':50} {'expected':12} {'observed':12} {'code':26} ok")
    for label, want_verdict, want_code, mapping, inv, extra in cases():
        verdict, codes, rc, err = run(mapping, inv, extra)
        if verdict is None:
            print(f"{label:50} {want_verdict:12} {'NO-JSON':12} {'':26} False  rc={rc} {err}")
            bad += 1
            continue
        got_code = codes[0] if codes else None
        wanted = () if want_code is None else (want_code if isinstance(want_code, tuple) else (want_code,))
        ok = (verdict == want_verdict
              and all(c in codes for c in wanted)
              and rc == (1 if want_verdict == "INVALID" else 0))
        bad += 0 if ok else 1
        rows.append((label, want_verdict, verdict, got_code, ok))
        print(f"{label:50} {want_verdict:12} {verdict:12} {str(got_code):26} {ok}")
        if not ok:
            print(f"    expected code {want_code}, got {codes}")

    # the ceiling: the page says ENFORCES stops at SCOPED_ASSURANCE and there is no path to PROVEN
    verdict, codes, rc, err = run(base_mapping(inventory()), inventory(), {})
    tmp = Path(tempfile.mkdtemp())
    try:
        mp, ip = tmp / "m.json", tmp / "i.json"
        inv = inventory()
        mp.write_text(json.dumps(base_mapping(inv), indent=1), encoding="utf-8")
        ip.write_text(json.dumps(inv, indent=1), encoding="utf-8")
        r = subprocess.run([sys.executable, str(MAPPER), "--mapping", str(mp), "--inventory", str(ip)],
                           capture_output=True, text=True)
        ceiling = json.loads(r.stdout).get("ceiling")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ceiling_ok = ceiling == "SCOPED_ASSURANCE"
    print(f"\n{'ceiling of an ENFORCES mapping':50} {'SCOPED_ASSURANCE':12} {str(ceiling):12} {'':26} {ceiling_ok}")
    if not ceiling_ok:
        bad += 1

    print(f"\ncases: {len(rows) + 1}, mismatches: {bad}")
    print("RESULT:", "PASS" if not bad else "FAIL")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
