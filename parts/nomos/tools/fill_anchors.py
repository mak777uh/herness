"""Fill anchor quotes from a pinned source document.

The corpus stores, per atom, a ``span.start`` (and optionally ``span.end``)
marker instead of a hand-copied quote. This tool extracts the quote from the
*actual* normalized source, so a typo cannot enter the corpus, then computes the
anchor digest and drops the span markers.

Usage::

    python tools/fill_anchors.py            # uses .cache/, downloads if missing
    python tools/fill_anchors.py --check    # verify only, never writes

The source document digest is written into ``_source.json``. A changed official
text therefore shows up as ``C4_SOURCE_CHANGED`` on the next verification run.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"
CACHE = ROOT / ".cache"

sys.path.insert(0, str(ROOT / "src"))
from nomos.anchors import normalize, occurrences  # noqa: E402
from nomos.canonical import sha256_hex  # noqa: E402


def fetch(url: str, cache: Path) -> bytes:
    if url.startswith("repo:"):
        return (ROOT / url[len("repo:"):]).read_bytes()
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists():
        return cache.read_bytes()
    request = urllib.request.Request(url, headers={"User-Agent": "nomos/0.1 (+https://github.com/mak777uh)"})
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310 - fixed sources
        body = response.read()
    cache.write_bytes(body)
    return body


def extract(text: str, span: dict) -> tuple[str, str]:
    start = normalize(span["start"])
    end = normalize(span.get("end", "")) if span.get("end") else ""
    i = text.find(start)
    if i < 0:
        return "", "start marker not found"
    if not end:
        return text[i:i + len(start)], ""
    j = text.find(end, i)
    if j < 0:
        return "", "end marker not found after start"
    return text[i:j + len(end)], ""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    changed = 0
    failed = 0
    for source_file in sorted(CORPUS.rglob("_source.json")):
        source = json.loads(source_file.read_text(encoding="utf-8"))
        if source.get("parts"):
            documents = source["parts"]
        else:
            documents = [{"url": source["url"]}]
        texts = []
        for index, part in enumerate(documents):
            doc = fetch(part["url"], CACHE / f"{source['id']}-{index}.xml")
            texts.append(normalize(doc.decode("utf-8", errors="replace")))
            part["text_sha256"] = sha256_hex(texts[-1].encode("utf-8"))
        text = "\n".join(texts)

        for module_file in sorted(source_file.parent.glob("*.json")):
            if module_file.name == "_source.json":
                continue
            module = json.loads(module_file.read_text(encoding="utf-8"))
            touched = False
            for atom in module.get("atoms", []):
                anchor = atom.get("anchor") or {}
                span = anchor.get("span")
                if not span:
                    continue
                quote, error = extract(text, span)
                if error:
                    print(f"FAIL {module['id']}#{atom['id']}: {error}", file=sys.stderr)
                    failed += 1
                    continue
                hits = occurrences(text, quote)
                if len(hits) > 1:
                    # widen with context until the span is unique
                    for pad in (40, 80, 120):
                        i = hits[0]
                        anchor["prefix"] = text[max(0, i - pad):i]
                        anchor["suffix"] = text[i + len(quote):i + len(quote) + pad]
                        if len(occurrences(text, anchor["prefix"] + quote + anchor["suffix"])) == 1:
                            break
                    if len(occurrences(text, anchor["prefix"] + quote + anchor["suffix"])) != 1:
                        print(f"FAIL {module['id']}#{atom['id']}: ambiguous even with context", file=sys.stderr)
                        failed += 1
                        continue
                    print(f"note {module['id']}#{atom['id']}: disambiguated with context")
                anchor["quote"] = quote
                anchor["sha256"] = sha256_hex(normalize(quote).encode("utf-8"))
                anchor.pop("span", None)
                touched = True
                changed += 1

            if touched and not args.check:
                module_file.write_text(json.dumps(module, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        if source.get("parts"):
            if not args.check:
                source_file.write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            text_digest = sha256_hex(text.encode("utf-8"))
            if source.get("text_sha256") != text_digest:
                source["text_sha256"] = text_digest
                if not args.check:
                    source_file.write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"anchors filled: {changed}, failures: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
