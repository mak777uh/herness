import json
from pathlib import Path

src_path = Path(r'C:\111\herness-lab\e2e-headless.ps1')
src = src_path.read_text(encoding='utf-8')
needle = "    [string]$ReasoningEffort = ''"
assert needle in src, 'param anchor missing'
src = src.replace(needle, needle + ",\n    [string]$MockBridgeHost = ''", 1)
anchor = "    Copy-Item (Join-Path $musl 'hs-core') $muslDst -Force"
assert anchor in src, 'copy anchor missing'
patch = """
    # T-269 mock block: temp-only warm_room bridge host override; no repo/active changes.
    if ($MockBridgeHost) {
        $wr = Join-Path $temp 'bin\\warm_room.py'
        $wrt = Get-Content $wr -Raw -Encoding UTF8
        $oldHost = '"HS_BRIDGE_HOST": "10.0.2.2"'
        if (-not $wrt.Contains($oldHost)) { throw 'mock: warm_room bridge host anchor not found' }
        $wrt = $wrt.Replace($oldHost, ('"HS_BRIDGE_HOST": "' + $MockBridgeHost + '"'))
        Set-Content -Path $wr -Value $wrt -Encoding UTF8
    }
"""
src = src.replace(anchor, anchor + patch, 1)
out = Path(__file__).with_name('e2e-mock-headless.ps1')
out.write_text(src, encoding='utf-8')
bank = {
    'schema': 't269-m1-direct-v1', 'created': '2026-12-17',
    'note': 'T-269 controlled M1: same two direct prompts, two cycles (M then R)',
    'questions': [
        {'id': 'm1-direct-1', 'suite': 'm1-direct', 'prompt': 'привеь'},
        {'id': 'm1-direct-2', 'suite': 'm1-direct', 'prompt': 'расскажи стих'},
        {'id': 'm1-direct-3', 'suite': 'm1-direct', 'prompt': 'привеь'},
        {'id': 'm1-direct-4', 'suite': 'm1-direct', 'prompt': 'расскажи стих'},
    ],
}
Path(__file__).with_name('m1-direct-questions.json').write_text(json.dumps(bank, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('written', out, 'bank')
