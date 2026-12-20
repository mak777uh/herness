#!/usr/bin/env python
"""T-572 AV-R3-02 — temp fixture-app for ONE reproducible CSV→XLSX→verify pass.

Pure stdlib (csv, zipfile, ElementTree, hashlib).  Creates a disposable working
directory (temp only) with:
  * ``input/sales.csv``         three columns (region, amount, qty) with 6 rows (synthetic
                                values, no real data),
  * ``input/expected.json``     expected aggregates (sum of amount, sum of qty, row count)
                                computed independently from the CSV by this script,
  * ``work/report.xlsx``        a minimal valid workbook written with stdlib zipfile+xml:
                                one sheet "Summary" with A1.. titles, B-column formulas
                                (=SUM(...), =COUNT(...), =B2*B3 style) and their cached values
                                that match the expected aggregates.
Nothing is installed, no office app / GUI / network is used.  The script also offers
``--materialise <dir>`` to create the same fixture in a caller-chosen temp dir, and
``inventory()`` listing every produced file with sha256 (exact inventory, for a receipt).

Negative controls live in the tests: they mutate copies of the xlsx (wrong formula with a
correct cached value, missing formula, wrong path, changed source, missing file) and
expect the independent Finish Gate (core/agentview_finish.py) to refuse.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"

ROWS = [
    ("north", 1200, 10),
    ("north", 800, 5),
    ("south", 1500, 12),
    ("south", 2000, 8),
    ("west", 950, 7),
    ("east", 1350, 9),
]


def expected_aggregates(rows: list[tuple[str, int, int]]) -> dict[str, int]:
    return {"amount_sum": sum(r[1] for r in rows), "qty_sum": sum(r[2] for r in rows), "row_count": len(rows)}


def _xml_header() -> str:
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'


def _col_letter(col: int) -> str:
    out = ""
    while col:
        col, rem = divmod(col - 1, 26)
        out = chr(65 + rem) + out
    return out


def build_xlsx_bytes(sheet_name: str, cells: list[dict[str, Any]]) -> bytes:
    """Build a minimal xlsx.  ``cells``: list of dicts with ``ref`` ('A1'), ``value`` (cached),
    optional ``formula`` (raw text without '='), ``kind`` ('n'|'str'|'s'|'inline').  Strings
    are written inline (t="inlineStr") so no sharedStrings is required; numbers are t="n".
    """
    rows: dict[int, list[dict[str, Any]]] = {}
    for c in cells:
        ref = c["ref"]
        digits = "".join(ch for ch in ref if ch.isdigit())
        rows.setdefault(int(digits), []).append(c)
    sheet_rows = []
    for rownum in sorted(rows):
        row_cells = []
        for c in sorted(rows[rownum], key=lambda x: (len(x["ref"]), x["ref"])):
            attrs = f' r="{c["ref"]}"'
            kind = c.get("kind", "n")
            if kind == "inline":
                attrs += ' t="inlineStr"'
                text = escape(str(c.get("value", "")))
                row_cells.append(f"<c{attrs}><is><t>{text}</t></is></c>")
            elif kind == "str":
                attrs += ' t="str"'
                inner = ""
                if c.get("formula"):
                    inner += f"<f>{escape(c['formula'])}</f>"
                if c.get("value") is not None:
                    inner += f"<v>{escape(str(c['value']))}</v>"
                row_cells.append(f"<c{attrs}>{inner}</c>")
            else:
                inner = ""
                if c.get("formula"):
                    inner += f"<f>{escape(c['formula'])}</f>"
                if c.get("value") is not None:
                    inner += f"<v>{escape(str(c['value']))}</v>"
                row_cells.append(f"<c{attrs}>{inner}</c>")
        sheet_rows.append(f'<row r="{rownum}">' + "".join(row_cells) + "</row>")
    dim = "A1:C10"
    sheet_xml = (_xml_header() +
                 f'<worksheet xmlns="{NS_MAIN}"><dimension ref="{dim}"/><sheetData>' +
                 "".join(sheet_rows) + "</sheetData></worksheet>")
    wb_xml = (_xml_header() +
              f'<workbook xmlns="{NS_MAIN}" xmlns:r="{NS_REL}"><sheets>' +
              f'<sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets></workbook>')
    rels_xml = (_xml_header() +
                f'<Relationships xmlns="{NS_PKG_REL}">' +
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>' +
                "</Relationships>")
    root_rels = (_xml_header() +
                 f'<Relationships xmlns="{NS_PKG_REL}">' +
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>' +
                 "</Relationships>")
    content_types = (_xml_header() +
                     f'<Types xmlns="{NS_CT}">' +
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
                     '<Default Extension="xml" ContentType="application/xml"/>' +
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>' +
                     '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' +
                     "</Types>")
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def build_good_cells(rows: list[tuple[str, int, int]]) -> list[dict[str, Any]]:
    """The correct summary sheet: titles + structural formulas with matching cached values.

    Layout (sheet 'Summary'):
      A1 'Region summary' (inline)          B1 'Total'
      A2 'Amount sum'                       B2 =SUM(B4:B9)  cached amount_sum
      A3 'Qty sum'                          B3 =SUM(C4:C9)  cached qty_sum
      A4 'Row count'                        B4 =COUNT(A4:A9)? -> put count formula in B4 =COUNT(B5:B9)
      rows 5..10 the raw data (region, amount, qty) as plain values
      B11 =B2*B3 product (cached amount_sum*qty_sum) for a composite check
    """
    agg = expected_aggregates(rows)
    cells: list[dict[str, Any]] = [
        {"ref": "A1", "kind": "inline", "value": "Region summary"},
        {"ref": "B1", "kind": "inline", "value": "Total"},
        {"ref": "A2", "kind": "inline", "value": "Amount sum"},
        {"ref": "B2", "kind": "n", "formula": "SUM(B5:B10)", "value": agg["amount_sum"]},
        {"ref": "A3", "kind": "inline", "value": "Qty sum"},
        {"ref": "B3", "kind": "n", "formula": "SUM(C5:C10)", "value": agg["qty_sum"]},
        {"ref": "A4", "kind": "inline", "value": "Row count"},
        {"ref": "B4", "kind": "n", "formula": "COUNT(A5:A10)", "value": agg["row_count"]},
        {"ref": "B11", "kind": "n", "formula": "B2*B3", "value": agg["amount_sum"] * agg["qty_sum"]},
    ]
    for i, (region, amount, qty) in enumerate(rows, start=5):
        cells.append({"ref": f"A{i}", "kind": "inline", "value": region})
        cells.append({"ref": f"B{i}", "kind": "n", "value": amount})
        cells.append({"ref": f"C{i}", "kind": "n", "value": qty})
    return cells


def write_csv(path: Path, rows: list[tuple[str, int, int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["region", "amount", "qty"])
        for r in rows:
            w.writerow(list(r))


def materialise(workdir: str | Path, rows: list[tuple[str, int, int]] | None = None) -> dict[str, Any]:
    """Create input/sales.csv, input/expected.json, work/report.xlsx inside ``workdir`` (must be temp)."""
    rows = list(ROWS if rows is None else rows)
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    inp = wd / "input" / "sales.csv"
    write_csv(inp, rows)
    agg = expected_aggregates(rows)
    # cross-check the aggregates by reading back the CSV
    with inp.open(encoding="utf-8", newline="") as fh:
        rd = list(csv.DictReader(fh))
    assert len(rd) == agg["row_count"] and sum(int(r["amount"]) for r in rd) == agg["amount_sum"] and sum(int(r["qty"]) for r in rd) == agg["qty_sum"]
    expected_path = wd / "input" / "expected.json"
    expected_path.write_text(json.dumps({"rows": rows, "aggregates": agg}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    xlsx = wd / "work" / "report.xlsx"
    xlsx.parent.mkdir(parents=True, exist_ok=True)
    xlsx.write_bytes(build_xlsx_bytes("Summary", build_good_cells(rows)))
    return {"workdir": str(wd), "csv": str(inp), "expected": str(expected_path), "xlsx": str(xlsx), "aggregates": agg}


def inventory(workdir: str | Path) -> dict[str, str]:
    wd = Path(workdir)
    return {str(p.relative_to(wd)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(wd.rglob("*")) if p.is_file()}


def temp_workdir(prefix: str = "av-r3-") -> tempfile.TemporaryDirectory:
    """Own disposable temp dir (never the repository, never the owner's documents)."""
    return tempfile.TemporaryDirectory(prefix=prefix)


def goal_checks(fx: dict[str, Any]) -> list[dict[str, Any]]:
    """Independent Finish Gate checks for the good fixture (structural, not self-report)."""
    agg = fx["aggregates"]
    return [
        {"id": "g_exists", "predicate": "artifact.exists", "target": "report", "value": True},
        {"id": "g_path", "predicate": "artifact.path", "target": "report", "value": fx["xlsx"]},
        {"id": "g_format", "predicate": "artifact.format", "target": "report", "value": "xlsx"},
        {"id": "g_sheet", "predicate": "sheet.has", "target": "report", "value": "Summary"},
        {"id": "g_sum_formula", "predicate": "cell.formula", "target": "Summary!B2", "value": "SUM(B5:B10)"},
        {"id": "g_sum_value", "predicate": "cell.value", "target": "Summary!B2", "value": agg["amount_sum"]},
        {"id": "g_qty_formula", "predicate": "cell.formula", "target": "Summary!B3", "value": "SUM(C5:C10)"},
        {"id": "g_qty_value", "predicate": "cell.value", "target": "Summary!B3", "value": agg["qty_sum"]},
        {"id": "g_count_formula", "predicate": "cell.formula", "target": "Summary!B4", "value": "COUNT(A5:A10)"},
        {"id": "g_count_value", "predicate": "cell.value", "target": "Summary!B4", "value": agg["row_count"]},
        {"id": "g_product", "predicate": "cell.formula_equals", "target": "Summary!B11", "value": ["B2*B3", agg["amount_sum"] * agg["qty_sum"]]},
        {"id": "i_source_unchanged", "predicate": "artifact.unchanged", "target": fx["csv"], "value": True},
        {"id": "c_forbidden", "predicate": "forbidden_side_effect", "target": "external_send", "value": False},
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="AV-R3-02 temp CSV->XLSX fixture (stdlib only, temp dirs)")
    ap.add_argument("--materialise", default=None, help="temp dir to write input/sales.csv + work/report.xlsx into")
    args = ap.parse_args(argv)
    if not args.materialise:
        print("use --materialise <temp dir>")
        return 2
    td_root = tempfile.gettempdir()
    target = Path(args.materialise)
    if not str(target.resolve()).lower().startswith(str(Path(td_root).resolve()).lower()):
        print("refusing: target must be inside the system temp directory")
        return 2
    fx = materialise(target)
    print(json.dumps({"fx": fx, "inventory": inventory(target)}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
