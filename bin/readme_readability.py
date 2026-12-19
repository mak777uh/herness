#!/usr/bin/env python3
"""T-475 readme_readability: scan README.md main prose for unexplained lab jargon.

The check is intentionally conservative and deterministic: it reports IDs/codes and
some lab terms found in visible prose (outside fenced code, tables, comments, links
URLs and HTML badges) so a writer can rewrite them. It does not fail on legitimate
commands or on the protected numbers block. Exit code 1 if findings (use --warn for 0).

Usage:
  python bin/readme_readability.py [--root <dir>] [--warn]
"""
from __future__ import annotations
import argparse, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    (re.compile(r'\b(?:T-\d{2,4}|D-\d{2,3}|F-\d{2,4}|NC-\d{2,3}|OPT-\d+)\b'), 'internal-id'),
    (re.compile(r'\b(?:QF|QO|QC|QE|QL|GAS|GOS|GUS|LKG|R0|R1|R2|R3|R4|R5)\b'), 'abbreviation'),
    (re.compile(r'(?:морфогенез|ρ[- ]|adaptation-per-lifetime|life-lens|loopmod|self-maintenance|meta-repair|boundary-ownership|closure price|sober read-only|owner-accepted|workbench|evidence atoms?|capability-ratchet|taint)', re.I), 'lab-term'),
]
HTML = re.compile(r'<[^>]+>')
LINK = re.compile(r'\[([^\]]+)\]\([^)]+\)')

def scan(text: str):
    findings = []
    fenced = False
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith('```') or s.startswith('~~~'):
            fenced = not fenced
            continue
        if fenced or not s or s.startswith(('#', '>', '<!--', '|', '[!', '![', '```')):
            continue
        if 'numbers:begin' in s or 'numbers:end' in s:
            continue
        # strip markdown links URL part and badges/HTML plus inline code
        clean = HTML.sub('', line)
        clean = LINK.sub(r'\1', clean)
        clean = re.sub(r'`[^`]*`', '', clean)
        for rx, kind in PATTERNS:
            for m in rx.finditer(clean):
                findings.append({'line': i, 'kind': kind, 'token': m.group(0)})
    return findings

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=str(ROOT)); ap.add_argument('--warn', action='store_true')
    a = ap.parse_args(argv)
    p = Path(a.root) / 'README.md'
    if not p.is_file():
        print('README.md not found:', p); return 2
    findings = scan(p.read_text(encoding='utf-8'))
    seen = set(); uniq = []
    for f in findings:
        key = (f['token'].lower(), f['kind'])
        if key not in seen: seen.add(key); uniq.append(f)
    if not uniq:
        print('readme_readability: OK (no unexplained jargon patterns in visible prose)'); return 0
    for f in uniq:
        print(f"line {f['line']}: {f['kind']}: {f['token']}")
    print(f'readme_readability: {len(uniq)} suspicious tokens (heuristic; rewrite in plain language or explain on first use)')
    return 0 if a.warn else 1

if __name__ == '__main__':
    sys.exit(main())
