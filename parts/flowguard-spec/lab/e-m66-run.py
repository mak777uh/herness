#!/usr/bin/env python3
"""E-M66 — differential: the Rust core against the Python core on the same questions.

Two implementations of one written contract, in two languages, by the same author. That is weaker than the
third-party verifier (which had never seen the code) and stronger than either alone on the classes where a
language hides a mistake: canonicalisation, number formatting, key ordering, enum strictness.

The harness compares **verdict strings, not booleans**. It compared booleans until 2026-11-02, and that hid a
real divergence: on any refusal the Rust core said `REFUSED` and the Python tool said `INVALID`, which is the
same decision in two vocabularies. A boolean cannot see that; a string can. `docs/37-REFUSAL-CODES.md` is now
the closed list, and this harness is what keeps the two cores inside it.

It also asks the *same* question of both sides. Until 2026-11-02 the Python side was called with
`--expect-target` and the Rust side was not, so the two commands were not comparable: one asked "signed and
anchored", the other "signed".

    python lab/e-m66-run.py

Exit 0 only when the baseline agrees and every mutation and every anchor case agrees. A missing toolchain or a
missing binary is exit 1 with the reason printed — never a pass by absence.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "fixtures" / "sample-bundle"
RUST_DIR = ROOT / "core-rs" / "target" / "debug"
# The binary name differs by platform: fg-core.exe on Windows, fg-core on Linux CI. Hardcoding the .exe made
# this harness unable to run anywhere the ritual is actually green.
RUST = RUST_DIR / ("fg-core.exe" if (RUST_DIR / "fg-core.exe").exists() else "fg-core")
PYCORE = ROOT / "tools" / "fg_bundle.py"
TRUSTED = [BUNDLE / "signatures" / "demo.pub", BUNDLE / "signatures" / "owner.pub"]
TARGET = "flowguard-sample@2026-10-27"
ADDRESS = (BUNDLE / "manifest.sha256").read_text(encoding="utf-8").strip()


def _verdict(stdout: str):
    try:
        return json.loads(stdout)["verdict"]
    except Exception:  # noqa: BLE001
        return None


def _codes(stdout: str):
    """The refusal codes, so a case can assert *why* and not only *that*."""
    try:
        return [e.get("code") for e in (json.loads(stdout).get("errors") or [])]
    except Exception:  # noqa: BLE001
        return []


def run_python(path: Path, target=TARGET, address=None, as_of=None):
    cmd = [sys.executable, str(PYCORE), "verify", "--bundle", str(path),
           "--trusted-keys", *[str(t) for t in TRUSTED]]
    if target:
        cmd += ["--expect-target", target]
    if address:
        cmd += ["--expect-address", address]
    if as_of:
        cmd += ["--as-of", as_of]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return _verdict(r.stdout), _codes(r.stdout)


def run_rust(path: Path, target=TARGET, address=None, as_of=None):
    if not RUST.exists():
        return None
    cmd = [str(RUST), "verify", "--bundle", str(path), "--trusted-keys", *[str(t) for t in TRUSTED]]
    if target:
        cmd += ["--expect-target", target]
    if address:
        cmd += ["--expect-address", address]
    if as_of:
        cmd += ["--as-of", as_of]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return _verdict(r.stdout), _codes(r.stdout)


def mutations():
    m = []

    def flip(d):
        obj = sorted((d / "objects").glob("*"))[0]
        data = bytearray(obj.read_bytes())
        data[0] ^= 0xFF
        obj.write_bytes(bytes(data))
    m.append(("object byte flipped", flip))

    def edit_role(d):
        p = d / "signatures" / "owner.role"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["statement"] = "withdrawn"
        p.write_text(json.dumps(doc), encoding="utf-8")
    m.append(("role statement edited", edit_role))

    def edit_scope(d):
        p = d / "signatures" / "owner.role"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["accepted_scope"] = "0" * 64
        p.write_text(json.dumps(doc), encoding="utf-8")
    m.append(("accepted_scope rewritten", edit_scope))

    def reformat(d):
        p = d / "bundle.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        p.write_text(json.dumps(doc, indent=4, sort_keys=True), encoding="utf-8")
    m.append(("bundle.json reformatted (must stay valid)", reformat))

    def no_lf(d):
        p = d / "manifest.sha256"
        p.write_text(p.read_text().strip())
    m.append(("manifest without LF", no_lf))

    def crlf(d):
        p = d / "manifest.sha256"
        p.write_bytes(p.read_text().encode() + b"\r\n")
    m.append(("manifest with CRLF", crlf))

    def bump(d):
        p = d / "bundle.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["bundle_version"] = "fg-bundle/9"
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    m.append(("bundle_version bumped", bump))

    def unicode(d):
        p = d / "bundle.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["claim"]["note_unicode"] = "поток"
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    m.append(("non-ASCII string added (address changes)", unicode))

    return m


ANCHORS = [
    ("anchored to the right target and artifact", dict(target=TARGET, address=ADDRESS)),
    ("anchored to another target", dict(target="someone-else@2026-01-01")),
    ("anchored to another artifact", dict(address="0" * 64)),
    ("anchored to neither", dict(target=None)),
    # the acceptance's expiry: only consulted when the caller names the date they rely on, so that a verdict
    # does not change with the calendar (M10)
    ("relied on before the acceptance expires", dict(target=TARGET, as_of="2026-06-01")),
    ("relied on after the acceptance expires", dict(target=TARGET, as_of="2030-01-01")),
]


def row(label, py, rs):
    agree = py == rs
    print(f"{label:46} {str(py):22} {str(rs):22} {agree}")
    return agree


def main() -> int:
    if not RUST.exists():
        print(f"the Rust core is not built at {RUST}: run `cargo build` in core-rs/")
        print("RESULT: FAIL (the differential cannot be skipped into a pass)")
        return 1

    py_base, rs_base = run_python(BUNDLE)[0], run_rust(BUNDLE)[0]
    print(f"baseline: python={py_base} rust={rs_base}")
    if "SIGNED_AND_CONSISTENT" not in (py_base, rs_base):
        print("the baseline is not accepted by both cores; nothing below is meaningful")
        print("RESULT: FAIL")
        return 1

    bad = 0
    print(f"\n{'mutation':46} {'python':22} {'rust':22} agree")
    for name, fn in mutations():
        tmp = Path(tempfile.mkdtemp())
        try:
            d = tmp / "b"
            shutil.copytree(BUNDLE, d)
            fn(d)
            py, rs = run_python(d)[0], run_rust(d)[0]
            agree = row(name, py, rs)
            bad += 0 if agree else 1
            if not agree:
                print(f"  DISAGREE {name}: python={py} rust={rs}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n{'anchor':46} {'python':22} {'rust':22} agree")
    for name, anchors in ANCHORS:
        (py, py_codes), (rs, rs_codes) = run_python(BUNDLE, **anchors), run_rust(BUNDLE, **anchors)
        agree = row(name, py, rs) and py_codes == rs_codes
        bad += 0 if agree else 1
        if not agree:
            print(f"  DISAGREE {name}: python={py} {py_codes} rust={rs} {rs_codes}")

    # the codes, not only the verdicts: an anchor that refuses for the wrong reason is not an anchor
    for name, anchors, code in (
        ("anchored to another target", dict(target="someone-else@2026-01-01"), "TARGET_MISMATCH"),
        ("anchored to another artifact", dict(address="0" * 64), "ADDRESS_MISMATCH"),
        ("relied on after the acceptance expires", dict(target=TARGET, as_of="2030-01-01"), "ACCEPTANCE_EXPIRED"),
    ):
        rs_codes = run_rust(BUNDLE, **anchors)[1]
        if code not in rs_codes:
            print(f"  {name}: the Rust core refused without {code} (got {rs_codes})")
            bad += 1

    # An anchor that changes nothing is not an anchor. Two of the four cases above must refuse: if the two
    # cores agree on accepting a wrongly anchored question, they agree on the wrong answer.
    if run_rust(BUNDLE, target="someone-else@2026-01-01")[0] == "SIGNED_AND_CONSISTENT":
        print("  the target anchor does not bite: a wrong target was accepted")
        bad += 1
    if run_rust(BUNDLE, address="0" * 64)[0] == "SIGNED_AND_CONSISTENT":
        print("  the address anchor does not bite: a wrong artifact was accepted")
        bad += 1

    print(f"\ncases: {len(mutations()) + len(ANCHORS)}, disagreements: {bad}")
    print("RESULT:", "PASS" if not bad else "FAIL")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
