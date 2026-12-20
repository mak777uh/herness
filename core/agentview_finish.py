"""T-572 AV-R3-02 — Independent Finish Gate for a temp CSV→XLSX fixture pass.

Pure stdlib (zipfile + ElementTree).  Read-only: re-reads the artifact from disk and
checks it structurally.  Never trusts an executor's self-report: a self-claim without
independently collected evidence is refused.  Nothing here executes office software,
clicks, captures or touches the network.

``verify_goal(gcs, artifact_path, evidence)`` evaluates a list of goal/check dicts
(agentview.task.v1 style requirements or simple {"id","predicate","target","value",
"required"} dicts) against the artifact on disk and returns a receipt-like result
``{"verdict": PASS|CONTRADICTED|UNKNOWN|PARTIAL, "checks": [...], ...}``.
"""
from __future__ import annotations

import hashlib
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Iterable

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
VERDICTS = ("PASS", "CONTRADICTED", "UNKNOWN", "PARTIAL")
CHECK_PREDICATES = ("artifact.exists", "artifact.path", "artifact.sha256", "artifact.unchanged",
                    "artifact.format", "sheet.has", "cell.value", "cell.formula", "cell.cached",
                    "cell.formula_equals", "forbidden_side_effect")


class FinishError(ValueError):
    """Typed invalid verifier input."""

    code = "FINISH_INPUT_INVALID"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    p = Path(path)
    return sha256_bytes(p.read_bytes())


# ---------------------------------------------------------------------------
# XLSX structural reader (zip + xml; read-only)
# ---------------------------------------------------------------------------
_XLSX_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _cell_ref_to_rc(ref: str) -> tuple[int, int]:
    m = re.match(r"^([A-Z]+)(\d+)$", ref)
    if not m:
        raise FinishError(f"bad cell ref {ref!r}")
    col = 0
    for ch in m.group(1):
        col = col * 26 + (ord(ch) - 64)
    return int(m.group(2)), col


def read_xlsx_structure(path: str | Path) -> dict[str, Any]:
    """Return {'sheets': {name: {'cells': {ref: {'value': .., 'formula': .., 'type': ..}}}},
    'shared_strings': [...], 'formula_count': n, 'sha256': ...} using zipfile+ElementTree only.

    Values are the *cached* displayed values stored in the file; formulas are the raw
    formula text without the leading '='.  A missing cached value or a missing formula
    is represented as None (never fabricated).  The sheet name mapping comes from
    xl/workbook.xml + workbook.xml.rels (sheet1.xml is fallback name 'Sheet1').
    """
    p = Path(path)
    data = p.read_bytes()
    out: dict[str, Any] = {"sheets": {}, "shared_strings": [], "formula_count": 0, "sha256": hashlib.sha256(data).hexdigest()}
    try:
        zf = zipfile.ZipFile(p)
    except (zipfile.BadZipFile, OSError) as exc:
        raise FinishError(f"not a readable xlsx zip: {exc}") from exc
    with zf:
        names = set(zf.namelist())
        if "xl/workbook.xml" not in names:
            raise FinishError("xlsx has no xl/workbook.xml")
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", _XLSX_NS):
                parts = [t.text or "" for t in si.iter(f"{NS}t")]
                shared.append("".join(parts))
        out["shared_strings"] = shared
        # sheet name -> target
        rels: dict[str, str] = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rr = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in rr:
                rels[rel.get("Id", "")] = rel.get("Target", "")
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet_entries: list[tuple[str, str]] = []
        for sh in wb.iter(f"{NS}sheet"):
            rid = sh.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            target = rels.get(rid or "", "")
            target = target.lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            sheet_entries.append((sh.get("name", "Sheet1"), target))
        if not sheet_entries:
            sheet_entries = [("Sheet1", "xl/worksheets/sheet1.xml")]
        for sheet_name, target in sheet_entries:
            if target not in names:
                out["sheets"][sheet_name] = {"cells": {}, "missing": True}
                continue
            root = ET.fromstring(zf.read(target))
            cells: dict[str, dict[str, Any]] = {}
            for c in root.iter(f"{NS}c"):
                ref = c.get("r")
                if not ref:
                    continue
                ctype = c.get("t", "n")
                f_el = c.find("m:f", _XLSX_NS)
                v_el = c.find("m:v", _XLSX_NS)
                if ctype == "inlineStr":
                    is_el = c.find("m:is", _XLSX_NS)
                    val = "".join(t.text or "" for t in is_el.iter(f"{NS}t")) if is_el is not None else None
                elif v_el is None or v_el.text is None:
                    val = None
                elif ctype == "s":
                    try:
                        val = shared[int(v_el.text)]
                    except (ValueError, IndexError):
                        val = None
                elif ctype == "b":
                    val = v_el.text == "1"
                elif ctype in ("str", "e"):
                    val = v_el.text
                else:
                    try:
                        num = float(v_el.text)
                        val = int(num) if num.is_integer() else num
                    except ValueError:
                        val = v_el.text
                formula = f_el.text if f_el is not None else None
                if formula is not None:
                    out["formula_count"] += 1
                cells[ref] = {"value": val, "formula": formula, "type": ctype}
            out["sheets"][sheet_name] = {"cells": cells, "missing": False}
    return out


def _cell_value(structure: dict[str, Any], sheet: str, ref: str) -> Any:
    sh = structure["sheets"].get(sheet)
    if sh is None or sh.get("missing"):
        return ("__missing__", None)
    cell = sh["cells"].get(ref)
    if cell is None:
        return ("__missing__", None)
    return cell


# ---------------------------------------------------------------------------
# Check evaluation
# ---------------------------------------------------------------------------
def _check(predicate: str, target: str, value: Any, structure: dict[str, Any] | None, artifact: Path, evidence: dict[str, Any]) -> tuple[str, str, Any]:
    """Return (state, detail, actual)."""
    exist = artifact.exists()
    if predicate == "artifact.exists":
        actual = exist
        ok = actual == bool(value) if isinstance(value, bool) else bool(actual) is bool(value)
        return ("verified" if ok else "contradicted", "artifact exists" if exist else "artifact missing", actual)
    if not exist:
        return ("unknown", "artifact not present; cannot check", None)
    if structure is None:
        return ("unknown", "artifact is not a readable xlsx structure", None)
    if predicate == "artifact.path":
        actual = str(artifact.resolve())
        want = str(Path(str(value)).resolve()) if not isinstance(value, bool) else value
        return ("verified" if actual == want else "contradicted", f"path actual={actual}", actual)
    if predicate == "artifact.sha256":
        actual = structure["sha256"]
        return ("verified" if actual == value else "contradicted", "sha256 comparison", actual)
    if predicate == "artifact.unchanged":
        ref = evidence.get("unchanged_path") or target
        ref_sha = evidence.get("sha256", {})
        if ref not in ref_sha:
            return ("unknown", f"no independent baseline sha256 for {ref!r}", None)
        actual = sha256_file(ref)
        ok = actual == ref_sha[ref]
        return ("verified" if ok else "contradicted", f"source {Path(ref).name} {'unchanged' if ok else 'changed'}", actual)
    if predicate == "artifact.format":
        actual = "xlsx" if structure["sheets"] else "unknown"
        return ("verified" if str(value).lower() == actual else "contradicted", "format sniffed from zip/xml", actual)
    if predicate == "sheet.has":
        present = isinstance(value, str) and value in structure["sheets"] and not structure["sheets"].get(value, {}).get("missing")
        return ("verified" if present else "contradicted", f"sheet {value!r} {'present' if present else 'missing'}", present)
    if predicate == "forbidden_side_effect":
        # e.g. value False: forbidden side effect must be absent; evidence says whether observed
        observed = bool(evidence.get("forbidden_observed") or evidence.get("forbidden_present"))
        want_absent = value is False or value is None
        ok = (not observed) if want_absent else observed
        return ("verified" if ok else "contradicted", "forbidden side effect observed" if observed else "no forbidden side effect observed", observed)
    if predicate in ("cell.value", "cell.formula", "cell.cached", "cell.formula_equals"):
        sheet, ref = target.split("!", 1) if "!" in target else ("Sheet1", target)
        cell = _cell_value(structure, sheet, ref)
        if isinstance(cell, tuple):
            return ("contradicted", f"cell {sheet}!{ref} missing", None)
        if predicate == "cell.value":
            actual = cell["value"]
            if actual is None and cell["formula"] is not None:
                # formula without cached result: displayed value unknown -> cannot prove goal
                return ("unknown", f"cell {sheet}!{ref} has formula but no cached value", None)
            return ("verified" if _values_equal(actual, value) else "contradicted", f"cached value {actual!r}", actual)
        if predicate == "cell.cached":
            actual = cell["value"]
            return ("verified" if _values_equal(actual, value) else "contradicted", f"cached {actual!r}", actual)
        if predicate == "cell.formula":
            actual = cell["formula"]
            if actual is None:
                return ("contradicted", f"cell {sheet}!{ref} has no formula", None)
            return ("verified" if _formula_equal(actual, str(value)) else "contradicted", f"formula {actual!r}", actual)
        if predicate == "cell.formula_equals":
            actual = cell["formula"]
            want_formula, want_value = value if isinstance(value, (list, tuple)) and len(value) == 2 else (value, None)
            if actual is None:
                return ("contradicted", f"cell {sheet}!{ref} has no formula", None)
            if not _formula_equal(actual, str(want_formula)):
                return ("contradicted", f"formula {actual!r} != {want_formula!r}", actual)
            if want_value is not None and not _values_equal(cell["value"], want_value):
                return ("contradicted", f"cached {cell['value']!r} != {want_value!r}", actual)
            return ("verified", "formula and cached value match", actual)
    return ("unknown", f"unsupported predicate {predicate!r}", None)


def _values_equal(actual: Any, expected: Any) -> bool:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return actual == expected and isinstance(actual, bool) == isinstance(expected, bool)
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return abs(float(actual) - float(expected)) <= 1e-9
    return actual == expected


def _formula_equal(actual: str, expected: str) -> bool:
    return re.sub(r"\s+", "", actual.lstrip("=")).upper() == re.sub(r"\s+", "", expected.lstrip("=")).upper()


def verify_goal(gcs: Iterable[dict[str, Any]], artifact_path: str | Path, evidence: dict[str, Any] | None = None, *,
                at: str = "") -> dict[str, Any]:
    """Independent read-only verification of goal/check dicts against the artifact on disk.

    ``gcs``: list of {"id","predicate","target","value","required"(default True)}.
    ``artifact_path``: the path the contract expects (must exist and be a readable xlsx).
    ``evidence``: caller-supplied independent evidence, e.g. {"sha256": {path: baseline}}
    for unchanged-source invariants, {"forbidden_observed": bool}.  Executor self-report
    is never taken from here; if gcs contains only claims like {"id":"claim","predicate":
    "executor.report","value":"PASS"} it is refused (unknown predicate -> UNKNOWN).
    """
    evidence = dict(evidence or {})
    artifact = Path(artifact_path)
    structure: dict[str, Any] | None = None
    load_error = ""
    if artifact.exists() and artifact.is_file():
        try:
            structure = read_xlsx_structure(artifact)
        except FinishError as exc:
            load_error = str(exc)
    checks: list[dict[str, Any]] = []
    bad = unknown = not_verified = 0
    for i, g in enumerate(gcs):
        if not isinstance(g, dict):
            raise FinishError("each goal/check must be a dict")
        gid = str(g.get("id", f"g{i + 1}"))
        predicate = g.get("predicate")
        target = str(g.get("target", ""))
        value = g.get("value")
        required = g.get("required", True)
        if predicate not in CHECK_PREDICATES:
            state, detail, actual = "unknown", f"unsupported or self-claim predicate {predicate!r}", None
        else:
            state, detail, actual = _check(predicate, target, value, structure, artifact, evidence)
        checks.append({"id": gid, "predicate": predicate, "target": target, "value": value, "required": bool(required),
                       "state": state, "actual": actual, "detail": detail})
        if required:
            if state in ("contradicted", "invalidated"):
                bad += 1
            elif state == "unknown":
                unknown += 1
            elif state != "verified":
                not_verified += 1
    req_total = sum(1 for c in checks if c["required"])
    usable = sum(1 for c in checks if c["required"] and c["state"] in ("verified", "contradicted", "invalidated"))
    if bad:
        verdict = "CONTRADICTED"
    elif req_total and all(c["state"] == "verified" for c in checks if c["required"]):
        verdict = "PASS"
    elif not checks or usable == 0:
        # nothing could be independently checked (no evidence / no readable artifact): UNKNOWN, never PASS/PARTIAL
        verdict = "UNKNOWN"
    elif unknown == req_total:
        verdict = "UNKNOWN"
    else:
        verdict = "PARTIAL"
    body = {"verdict": verdict, "artifact": str(artifact), "at": at, "checks": checks,
            "artifact_readable": structure is not None, "error": load_error,
            "unknowns": [c["id"] for c in checks if c["state"] == "unknown"]}
    body["sha256"] = sha256_bytes(_canon(body).encode("utf-8"))
    return body


def _canon(obj: Any) -> str:
    import json
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def receipt_ref(result: dict[str, Any]) -> str:
    """Stable receipt reference for a verify_goal/finish_gate result: 'receipt:<task/pref>:<sha12>'."""
    h = result.get("sha256") or result.get("receipt", {}).get("sha256", "")
    return "receipt:" + str(h)[:12]
