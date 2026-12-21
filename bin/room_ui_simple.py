"""Простой интерфейс Харнеса: проверка композиции через check_chain.py."""
import argparse, json, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>herness — chain checker</title>
<style>body{font-family:sans-serif;margin:20px;}textarea{width:100%;height:120px;}pre{background:#f4f4f4;padding:10px;}</style>
</head><body>
<h1>herness — проверка композиции</h1>
<form id="f">
<textarea id="q" placeholder='{"adjacent":{"proven":true,"dest":"a"},"downstream":[],"steps":[]}'></textarea><br>
<button type="submit">Проверить</button>
</form>
<pre id="out"></pre>
<script>
document.getElementById('f').onsubmit=async e=>{
  e.preventDefault();
  const q=document.getElementById('q').value;
  const r=await fetch('/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({chain:q})});
  const d=await r.json();
  document.getElementById('out').textContent=JSON.stringify(d,null,2);
};
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers()
        self.wfile.write(HTML.encode("utf-8"))
    def do_POST(self):
        if self.path != "/check":
            self.send_response(404); self.end_headers(); return
        length = int(self.headers.get("Content-Length","0"))
        raw = self.rfile.read(length).decode("utf-8","replace")
        try:
            data = json.loads(raw)
            chain = json.loads(data.get("chain","{}"))
        except Exception as e:
            self.send_response(400); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(json.dumps({"error":str(e)}).encode()); return
        tmp = ROOT / "tests" / "_chain_tmp_ui.json"
        tmp.write_text(json.dumps(chain, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run([PY, str(ROOT/"bin"/"check_chain.py"), "--input", str(tmp)],
                             capture_output=True, text=True, encoding="utf-8")
        tmp.unlink(missing_ok=True)
        out = proc.stdout.strip() or proc.stderr.strip()
        try:
            res = json.loads(out)
        except Exception:
            res = {"raw": out, "rc": proc.returncode}
        self.send_response(200); self.send_header("Content-Type","application/json; charset=utf-8"); self.end_headers()
        self.wfile.write(json.dumps(res, ensure_ascii=False).encode("utf-8"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8792)
    args = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), H)
    print(f"room_ui_simple: http://127.0.0.1:{args.port}")
    srv.serve_forever()

if __name__ == "__main__":
    main()
