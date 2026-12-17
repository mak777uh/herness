#!/usr/bin/env python3
"""T-269 mock block: local fixed provider + bridge on host LAN IP:8790 + temp e2e.
No real provider key/network; active bridge on 127.0.0.1:8790 is untouched.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(r'C:\111\herness')
EV = ROOT / 'lab/tasks/T-269-evidence'
TOKEN_FILE = Path(r'C:\111\env\bridge-token.txt')
PY = sys.executable
FIXED = 'Привет! Вот короткий стих: Осень. Листья в лужах тают, дождь стучит по крыше.'


class Upstream(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        length = int(self.headers.get('Content-Length', '0'))
        self.rfile.read(length)
        body = {
            'id': 'mock-t269', 'object': 'chat.completion', 'created': int(time.time()),
            'model': 'deepseek-v4.1-flash',
            'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': FIXED}, 'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 16, 'completion_tokens': 18, 'total_tokens': 34},
        }
        payload = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        pass


def wait_port(host: str, port: int, timeout: float = 20.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mock-host', required=True)
    ap.add_argument('--outdir', default=str(EV / 'raw' / 'mock'))
    args = ap.parse_args()
    outdir = Path(args.outdir); outdir.mkdir(parents=True, exist_ok=True)
    upstream = ThreadingHTTPServer(('127.0.0.1', 8795), Upstream)
    t = threading.Thread(target=upstream.serve_forever, daemon=True); t.start()
    bridge_log = EV / 'mock-bridge.log'
    bridge_err = EV / 'mock-bridge.err.txt'
    env = os.environ.copy(); env['HS_BRIDGE_KEY'] = 'mock-local-only'
    bridge_cmd = [PY, str(ROOT / 'bin/bridge.py'), '--bind', args.mock_host, '--port', '8790',
                  '--allow-remote', '--allow-loopback-http',
                  '--upstream', 'http://127.0.0.1:8795/v1/chat/completions',
                  '--token-file', str(TOKEN_FILE), '--log', str(bridge_log)]
    bridge_out = open(bridge_err, 'wb')
    bridge = subprocess.Popen(bridge_cmd, cwd=str(ROOT), env=env, stdout=bridge_out, stderr=subprocess.STDOUT)
    try:
        if not wait_port(args.mock_host, 8790):
            print('mock bridge did not listen', file=sys.stderr); print(bridge_err.read_text(errors='replace')[-2000:], file=sys.stderr)
            return 2
        e2e = EV / 'e2e-mock-headless.ps1'; bank = EV / 'm1-direct-questions.json'
        run_env = os.environ.copy(); run_env['HERNESS_ACCEPT_PROFILE'] = '1'
        cmd = ['pwsh', '-NoProfile', '-File', str(e2e), '-Port', '8792', '-WarmPort', '8797',
               '-TimeoutSec', '180', '-OutDir', str(outdir), '-Suite', 'm1-direct',
               '-QuestionsPath', str(bank), '-MockBridgeHost', args.mock_host]
        p = subprocess.run(cmd, cwd=str(ROOT), env=run_env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        (EV / 'mock-e2e.out.txt').write_text(p.stdout, encoding='utf-8')
        (EV / 'mock-e2e.err.txt').write_text(p.stderr, encoding='utf-8')
        print('mock e2e rc', p.returncode, 'host', args.mock_host)
        print((p.stdout or '')[-1000:])
        return p.returncode
    finally:
        try:
            bridge.terminate(); bridge.wait(timeout=10)
        except Exception:
            try: bridge.kill()
            except Exception: pass
        bridge_out.close(); upstream.shutdown(); upstream.server_close()


if __name__ == '__main__':
    raise SystemExit(main())
