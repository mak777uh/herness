"""T610 table derived from completed saved OCR outputs; no capture/OCR/edits of observations."""
import json
from pathlib import Path
r=Path(__file__).resolve().parent;d=json.loads((r/'measured/robust-summary.json').read_text(encoding='utf8'))
assert d['status']=='RECORDED_SIX_OWN_CAPTURES' and len(d['cases'])==6
out=['| Own capture (same pixels each repeat) | Tk size | PSM | Raw OCR distinct strings (newline notation) | Exact Save (CRLF-stripped only) | Wilson 95% | Raw CER median | Native ms median [min,max] |','|---|---:|---:|---|---:|---|---:|---|']
for c in d['cases']:
    for g in c['groups']:
        st=' / '.join(sorted({repr(x['raw_stdout']) for x in g['runs']})).replace('|','\\|')
        ci=g['wilson_95'];out.append(f'| {c["font"]} {c["theme"]} | {g["size_Tk_points"]} | {g["PSM"]} | `{st}` | {g["successes"]}/{g["N"]} ({g["exact_rate"]:.1%}) | [{ci["lower"]:.3f}, {ci["upper"]:.3f}] | {g["median_raw_cer"]:.3f} | {g["median_ms"]:.2f} [{g["min_ms"]:.2f},{g["max_ms"]:.2f}] |')
(r/'table.md').write_text('\n'.join(out)+'\n',encoding='utf8');print('\n'.join(out));print('pooled',d['pooled_by_size_PSM']);print('PNGS',[(c['id'],c['pixels_distinct'],c['png_sha256']) for c in d['cases']])
