"""T-529 offline unittest discovery over the T-449..T-523 pure-web helper suites.

Standalone by design (``python -B -I tests/run_web_helpers_unittest.py``).
Each named module runs in its own ``python -m unittest`` child, without a shared
import cache or current-working-directory assumptions. PYTHONPATH is repo/src,
and children execute from repo; caller PYTHONPATH is not inherited. This is a
manual runner, not a test claim for live providers, runtime integration or
unrelated failures such as tests.test_web_search_r0. No runtime imports.
"""
from __future__ import annotations
import argparse
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'core'
TARGETS = (('T-449', 'test_t449_web_result_normalize'), ('T-450', 'test_web_cache_compact'), ('T-451', 'test_t451_web_content_extract'), ('T-452', 'test_t452_web_call_budget'), ('T-453', 'test_t453_web_query_plan'), ('T-454', 'test_t454_web_eval_metrics'), ('T-455', 'test_t455_web_egress_policy'), ('T-457', 'test_t457_web_search_pipeline'), ('T-458', 'test_t458_web_privacy'), ('T-459', 'test_t459_web_provenance'), ('T-460', 'test_web_live_gating'), ('T-461', 'test_t461_web_tool_lease'), ('T-465', 'test_t465_tool_cells_f5'), ('T-467', 'test_t467_browser_owner'), ('T-476', 'test_t476_provider_errors'), ('T-477', 'test_t477_agent_tool_call_hooks'), ('T-478', 'test_t478_telemetry_opt_in'), ('T-480', 'test_t480_tool_cell_manifest'), ('T-481', 'test_t481_bounded_write_queue'), ('T-482', 'test_t482_process_containment'), ('T-483', 'test_t483_lease_consent'), ('T-484', 'test_t484_network_bridge'), ('T-485', 'test_t485_browser_owner_adapter'), ('T-486', 'test_t486_tool_fetch_policy'), ('T-488', 'test_t488_browser_challenge_refusal'), ('T-489', 'test_t489_call_budget_conservative'), ('T-490', 'test_t490_lease_grant'), ('T-491', 'test_t491_egress_gateway_policy'), ('T-500', 'test_t500_tool_policy'), ('T-502', 'test_t502_web_cache_core'), ('T-511a', 'test_t511_web_policy_matrix'), ('T-511b', 'test_t511_weight_preflight'), ('T-512', 'test_t512_search_fanout'), ('T-517', 'test_t517_web_helpers_compose'), ('T-518', 'test_t518_egress_canary'), ('T-520', 'test_t520_web_search_facade'), ('T-521', 'test_network_bridge_cli'), ('T-522', 'test_browser_owner_session'), ('T-523', 'test_t523_cache_retention'))
_RESULT = re.compile('^Ran ([1-9][0-9]*|0) tests? in ', re.MULTILINE)
_SKIPPED = re.compile('^OK(?: \\(skipped=([1-9][0-9]*)\\))?\\s*$', re.MULTILINE)
_FAILURES = re.compile('^FAILED \\(([^\\n)]+)\\)\\s*$', re.MULTILINE)
_OUTCOME = re.compile('^(?:(failures|errors|skipped|expected failures|unexpected successes)=([1-9][0-9]*)(?:, )?)+$')

def child_env() -> dict[str, str]:
    """Start from OS settings except user Python options/PYTHONPATH (and its aliases)."""
    env = {key: value for key, value in os.environ.items() if key.upper() not in {'PYTHONPATH', 'PYTHONSAFEPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'PYTHONUSERBASE', 'PYTHONNOUSERSITE'}}
    env.update({'PYTHONPATH': os.pathsep.join((str(ROOT), str(SOURCE))), 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'})
    return env

def parse_result(text: str, *, command: str) -> dict:
    """Read only unittest's summary or a direct import exception, never test output guesses."""
    ran = _RESULT.findall(text)
    if not ran:
        missing = [line.strip() for line in text.splitlines() if re.match('^ERROR:\\s+\\S+\\s+\\(unittest\\.loader\\._FailedTest\\)\\s*$', line)]
        return {'ran': 0, 'passed': 0, 'failed': 0, 'errors': len(missing), 'skipped': 0, 'rc': None, 'status': 'IMPORT/CONFIG ERROR' if missing else 'NO/INCOMPLETE RESULT', 'clean': False, 'command': command}
    if len(ran) != 1:
        return {'ran': 0, 'passed': 0, 'failed': 0, 'errors': len(ran), 'skipped': 0, 'rc': None, 'status': 'AMBIGUOUS RESULTS', 'clean': False, 'command': command}
    ran = int(ran[0])
    skipped = _SKIPPED.findall(text)
    failed = _FAILURES.findall(text)
    outcomes = failed + skipped if bool(failed) != bool(skipped) else []
    if len(outcomes) != 1 or ran == 0:
        return {'ran': ran, 'passed': 0, 'failed': 0, 'errors': ran, 'skipped': 0, 'rc': None, 'status': 'NO/UNPARSED FINAL SUMMARY', 'clean': False, 'command': command}
    counts = {'failures': 0, 'errors': 0, 'skipped': 0, 'expected failures': 0, 'unexpected successes': 0}
    try:
        if failed and 'FAILED' not in text:
            raise ValueError('missing FAILED marker')
        if skipped and 'OK' not in text:
            raise ValueError('missing OK marker')
        if failed or skipped[0]:
            if skipped and not failed:
                counts['skipped'] = int(skipped[0])
            else:
                fields = [field.strip() for field in outcomes[0].split(',')]
                if not all((_OUTCOME.fullmatch(field) for field in fields)):
                    raise ValueError('unparsed result fields')
                for field in fields:
                    key, count = field.split('=', 1)
                    counts[key] = int(count)
    except ValueError:
        return {'ran': ran, 'passed': 0, 'failed': 0, 'errors': 1, 'skipped': 0, 'rc': None, 'status': 'UNPARSED FINAL SUMMARY', 'clean': False, 'command': command}
    passed = ran - sum(counts.values())
    bad = counts['failures'] + counts['errors'] + counts['unexpected successes']
    status = ('FAIL' if bad else 'OK') + (f" (skipped={counts['skipped']})" if counts['skipped'] else '')
    if passed < 0:
        status = 'COUNTS EXCEED RAN'
        bad = 1
        passed = 0
    return {'ran': ran, 'passed': passed, 'failed': counts['failures'] + counts['unexpected successes'], 'errors': counts['errors'], 'skipped': counts['skipped'], 'rc': None, 'status': status, 'clean': bad == 0, 'command': command}

def module_imports_wanted_module(stem: str) -> bool:
    """Refuse a same-named file that does not import its expected core helper."""
    path = ROOT / 'tests' / f'{stem}.py'
    if path.resolve() != (ROOT / 'tests' / f'{stem}.py').absolute():
        return False
    try:
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    except (OSError, UnicodeError, SyntaxError):
        return False
    # T-529 lead fix: exact expected module imports (previously t489/t490 derived non-existent
    # names and browser session wanted wrong modules, so valid tests were rejected before launch).
    wanted: set[str]
    if stem == 'test_t489_call_budget_conservative':
        wanted = {'core.web_call_budget'}
    elif stem == 'test_t490_lease_grant':
        wanted = {'core.web_tool_lease'}
    elif stem == 'test_network_bridge_cli':
        # test uses "from bin import network_bridge_cli" (ImportFrom module=='bin', alias name)
        wanted = {'bin'}; alias_wanted = {'network_bridge_cli'}
    elif stem == 'test_browser_owner_session':
        wanted = {'core.browser_owner.session', 'core.browser_owner.adapter'}
    elif stem.startswith('test_browser_owner_'):
        wanted = {'core.browser_owner_adapter'}
    else:
        return True
    for node in ast.walk(tree):
        if stem == 'test_network_bridge_cli' and isinstance(node, ast.ImportFrom) and node.module == 'bin' and any(a.name == 'network_bridge_cli' for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module and node.module in wanted:
            return True
        elif isinstance(node, ast.Import) and any((alias.name in wanted for alias in node.names)):
            return True
    return False

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--issue', action='append', default=[], metavar='ID', help='optional issue filter (repeatable)')
    parser.add_argument('--out', type=Path, help='also write stdout UTF-8 log; refuses paths inside repository')
    parser.add_argument('--timeout', type=float, default=120.0, help='per-module seconds (default: 120)')
    args = parser.parse_args(argv)
    if not args.timeout > 0 or args.timeout == float('inf') or args.timeout != args.timeout:
        parser.error('--timeout must be finite and positive')
    selected = [row for row in TARGETS if not args.issue or row[0] in args.issue]
    if not selected or (args.issue and set(args.issue) - {r[0] for r in TARGETS}):
        parser.error('--issue requires one or more known target IDs: ' + ', '.join((r[0] for r in TARGETS)))
    if args.out is not None:
        out = args.out.resolve()
        if out.is_relative_to(Path(__file__).resolve().parent):
            parser.error('--out must not be inside the tests directory (use lab/tasks/T-529-evidence or a temp path)')
        if not out.parent.is_dir():
            parser.error('--out parent directory must already exist')
    rows = []
    for issue, stem in selected:
        module = f'tests.{stem}'
        command = [sys.executable, '-B', '-m', 'unittest', module, '-v']
        try:
            if not module_imports_wanted_module(stem):
                raise FileNotFoundError(f'unexpected or missing test module {stem}.py')
            proc = subprocess.run(command, cwd=ROOT, env=child_env(), capture_output=True, encoding='utf-8', errors='replace', timeout=args.timeout, check=False)
            output = (f'[stdout]\n{proc.stdout}\n' if proc.stdout else '') + f'[stderr]\n{proc.stderr}'
            parsed = parse_result(output, command=' '.join(command))
            rc = proc.returncode
            if not parsed['clean'] and rc == 0:
                parsed['status'] += ' (unexpected child rc=0)'
                rc = 1
        except subprocess.TimeoutExpired:
            output, rc = ('', None)
            parsed = {'ran': 0, 'passed': 0, 'failed': 0, 'errors': 1, 'skipped': 0, 'status': 'TIMEOUT', 'clean': False, 'command': ' '.join(command)}
        except OSError as exc:
            output, rc = ('', None)
            parsed = {'ran': 0, 'passed': 0, 'failed': 0, 'errors': 1, 'skipped': 0, 'status': 'LAUNCH ERROR', 'clean': False, 'command': ' '.join(command), 'reason': type(exc).__name__}
            output = f'{type(exc).__name__}: {exc}\n'
        parsed.update(rc=rc, issue=issue, module=module, output=output)
        rows.append(parsed)
    suites_ok = sum((bool(row['clean'] and row['rc'] == 0) for row in rows))
    total = {name: sum((row[name] for row in rows)) for name in ('ran', 'passed', 'failed', 'errors', 'skipped')}
    ok = suites_ok == len(rows)
    counts = ' '.join((f'{name}={value}' for name, value in total.items()))
    lines = [f"suite: {row['status']}; rc={row['rc']} -- {row['module']}" for row in rows]
    lines.append(f"SUMMARY suite_count={len(rows)} suites_ok={suites_ok} suites_failed={len(rows) - suites_ok} {counts} ok={('true' if ok else 'false')}")
    if not ok:
        lines.append('FAILURES: ' + ', '.join((row['module'] for row in rows if not row['clean'] or row['rc'] != 0)))
    text = '\n'.join(lines) + '\n'
    if args.out is not None:
        args.out.write_text(text, encoding='utf-8')
    sys.stdout.write(text)
    return 0 if ok else 1
if __name__ == '__main__':
    raise SystemExit(main())
