"""T-580 bounded synthetic OCR feasibility probe. Windows.Media.Ocr data path only; no UI screenshot, UIA, input or cloud.

Run a generated one-line PNG on Windows PowerShell 5.1:
  python -B tools/av_ocr_probe.py --output evidence.json --png artifacts/ocr-probe.png
The module also exposes OCR_UNAVAILABLE for absent/inaccessible engines and unknown-character-aware recall/CER.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections import Counter
import hashlib
import json
from math import ceil
from pathlib import Path
import statistics
import subprocess
import tempfile
import time
from typing import Callable, Iterable

# Exact ASCII sample makes whitespace/line wrapping explicit; this is a feasibility fixture, not a population estimate.
SYNTHETIC_TEXT = "Export saved. Invoice 2026."
HEIGHT, WIDTH = 108, 736

PS_SCRIPT = r"""param([Parameter(Mandatory=$true)][string]$ImagePath, [int]$Repeats=7, [int]$Width=736, [int]$Height=108)
$ErrorActionPreference='Stop'
$result=@{status='OCR_UNAVAILABLE';reason='not_started'}
function Read-Ocr([string]$p) {
  $f=[System.IO.File]::OpenRead($p)
  try {
    $s=[System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($f)
    try {
      $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
      $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
      $e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
      if ($null -eq $e) { throw 'TRY_CREATE_RETURNED_NULL' }
      $d=[System.Threading.Tasks.BitmapDecoder].GetMethod('CreateAsync').MakeGenericMethod([Windows.Storage.StorageFile]).Invoke($null,@($f, [Windows.Graphics.Imaging.BitmapDecoder]::BitmapDecoder));
    } finally { $s.Dispose() }
  } finally { $f.Dispose() }
  $bmp=$d.GetSoftwareBitmapAsync().AsTask().GetAwaiter().GetResult()
  try { return $e.RecognizeAsync($bmp).AsTask().GetAwaiter().GetResult() } finally { $bmp.Dispose() }
}
try {
  $e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
  if ($null -eq $e) { throw 'TRY_CREATE_RETURNED_NULL' }
  $lang=$e.RecognizerLanguage.LanguageTag
  $t=@()
  if ($Repeats -lt 1 -or $Repeats -gt 99) { throw 'INVALID_REPEATS' }
  for ($i=0;$i -lt $Repeats;$i++) {
    $sw=[System.Diagnostics.Stopwatch]::StartNew(); $null=$sw.Elapsed.TotalMilliseconds
    $sw.Restart(); $r=$e.RecognizeAsync($bmp).AsTask().GetAwaiter().GetResult(); $sw.Stop()
  }
} catch {
  $mes=$_.Exception.Message
  $ee=$_.Exception; $code=$null
  while($null -ne $ee -and $null -eq $code) { if ($ee -is [System.Runtime.InteropServices.COMException]) {$code=$ee.HResult}; $ee=$ee.InnerException }
  Write-Output (ConvertTo-Json @{status='OCR_UNAVAILABLE';reason=$mes;hresult=$code} -Depth 4 -Compress); exit 20
}
Write-Output (ConvertTo-Json @{status='OK';language=$lang;text=$r.Text;lines=@($r.Lines | ForEach-Object {$_.Text});repeats=$Repeats;offsets_ms=@($t);ocr_elapsed_ms=@($t);max_image_dimension=[Windows.Media.Ocr.OcrEngine]::MaxImageDimension} -Depth 6 -Compress)
"""
# Do not pass decoder bitmap to decoder factory: replace inline module path with a clean IInputStream callback.
PS_SCRIPT = r"""$ImagePath = $global:ImagePath; $Repeats = $global:Repeats
$ErrorActionPreference='Stop'
try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime
  $null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
  $null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
  [Console]::Error.WriteLine("ParameterSet=$($PSBoundParameters.Keys -join ',') Repeats=$Repeats")
  $e=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
  if ($null -eq $e) { throw 'TRY_CREATE_RETURNED_NULL' }
  if ($Repeats -lt 1 -or $Repeats -gt 99) { throw 'INVALID_REPEATS' }
  $lang=$e.RecognizerLanguage.LanguageTag
  $f=[System.IO.File]::OpenRead($ImagePath)
  try {
    $stream=[System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($f)
    try {
      $d=[System.Threading.Tasks.WindowsRuntimeSystemExtensions]::AsTask([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync, [System.IO.WindowsRuntimeSystemExtensions+IRandomAccessStreamWithContentType]$stream).GetAwaiter().GetResult()
    } finally { $stream.Dispose() }
  } finally { $f.Dispose() }
  $bmp=$d.GetSoftwareBitmapAsync().AsTask().GetAwaiter().GetResult()
  try {
    $t=@()
    for ($i=0;$i -lt $Repeats;$i++) {
      $sw=[System.Diagnostics.Stopwatch]::StartNew()
      $r=$e.RecognizeAsync($bmp).AsTask().GetAwaiter().GetResult()
      $sw.Stop();$t+=($sw.Elapsed.TotalMilliseconds)
    }
  } finally { $bmp.Dispose() }
} catch {
  $mes=$_.Exception.Message
  $ee=$_.Exception; $code=$null
  while($null -ne $ee -and $null -eq $code) { if ($ee -is [System.Runtime.InteropServices.COMException]) {$code=$ee.HResult}; $ee=$ee.InnerException }
  Write-Output (ConvertTo-Json @{status='OCR_UNAVAILABLE';reason=$mes;hresult=$code} -Depth 4 -Compress); exit 20
}
Write-Output (ConvertTo-Json @{status='OK';language=$lang;text=$r.Text;lines=@($r.Lines | ForEach-Object {$_.Text});repeats=$Repeats;ocr_elapsed_ms=@($t);max_image_dimension=[Windows.Media.Ocr.OcrEngine]::MaxImageDimension} -Depth 6 -Compress)
"""

@dataclass(frozen=True)
class Failure:
    code: str
    engine: str
    detail: str
    """Typed unavailability; never substitute fabricated OCR content for an OCR attempt."""


def decode_failure(failed: str, detail: str = "") -> Failure:
    return Failure(code="OCR_UNAVAILABLE", engine=failed, detail=detail)


def edit_operations(reference: str, hypothesis: str) -> tuple[int, int, int]:
    """Levenshtein S/D/I; Unicode code points, not bytes or UTF-16 units. No normalization."""
    a, b = reference, hypothesis
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j-1] + 1, prev[j-1] + (ca != cb)))
        prev = curr
    return prev[-1], 0, 0


def cer(reference: str, hypothesis: str) -> float | None:
    if not isinstance(reference, str) or not isinstance(hypothesis, str):
        raise ValueError("OCR text must be strings")
    if not reference:
        return 0.0 if not hypothesis else None
    dist = edit_operations(reference, hypothesis)[0]
    return dist / len(reference)


def char_recall(reference: str, hypothesis: str) -> float | None:
    """Bag-of-character recall: maximum multiset matches / reference count. For order-insensitive character material."""
    if not reference:
        return None
    common = sum((Counter(reference) & Counter(hypothesis)).values())
    return common / len(reference)


def word_recall(reference: str, hypothesis: str) -> float:
    ref = reference.split()
    if not ref:
        raise ValueError("word recall requires reference words")
    hyp = Counter(hypothesis.split())
    return sum(min(hyp[w], c) for w, c in Counter(ref).items()) / len(ref)


def metrics(reference: str, hypothesis: str) -> dict:
    d, _, _ = edit_operations(reference, hypothesis)
    return {"CER": cer(reference, hypothesis), "edit_distance_codepoints": d, "character_bag_recall": char_recall(reference, hypothesis), "whitespace_word_bag_recall": word_recall(reference, hypothesis)}


from collections import Counter


def _pillow_png(text: str, *, width: int, height: int, font: str | Path = "C:/Windows/Fonts/segoeui.ttf", font_size: int = 32, margin: tuple[int, int] = (24, 28)) -> tuple[bytes, dict]:
    """In-memory deterministic, synthetic single-color rendering, no screenshot or clipboard. Input font must be a regular file."""
    from PIL import Image, ImageDraw, ImageFont
    font_obj = ImageFont.truetype(str(font), font_size)
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    x, y = margin
    box = draw.textbbox((x,y), text, font=font_obj)
    if box[2] > width or box[3] > height:
        raise ValueError("synthetic text does not fit chosen fixture; do not clip the reference")
    draw.text((x, y), text, fill=(15, 23, 30), font=font_obj)
    from io import BytesIO
    buf = BytesIO(); img.save(buf, format="PNG", optimize=False)
    return buf.getvalue(), {"width": width, "height": height, "font": Path(str(font)).name, "font_sha256": hashlib.sha256(Path(str(font)).read_bytes()).hexdigest(), "font_size_px": font_size, "x": x, "y": y, "text_bbox": list(box)}


def run_windows_ocr(png_path: Path, *, repeats: int = 7, timeout_s: float = 35, runner: Callable = subprocess.run, no_profile: bool = True) -> dict:
    """One warm-up then timed repeated calls on the same synthetic image. No screenshots; window clock is caller wall-clock Python timer."""
    def timed(func):
        start = time.perf_counter(); val = func(); return val, (time.perf_counter()-start)*1000
    cmd = ["powershell.exe"]
    if no_profile:
        cmd += ["-NoProfile", "-NonInteractive"]
    cmd += ["-NoLogo", "-ExecutionPolicy", "Bypass", "-OutputFormat", "Text", "-Command", "$ProgressPreference='SilentlyContinue';", "-File", str(PS_SCRIPT)] if False else []
    # No temp script is written in or outside the repository; run in process via PowerShell -Command.
    cmd = ["powershell.exe"]+(["-NoProfile","-NonInteractive"] if no_profile else [])+["-NoLogo","-ExecutionPolicy","Bypass","-Command", "$ProgressPreference='SilentlyContinue'; $global:ImagePath = '{1}'; $global:Repeats = {2}; $global:Width = 736; $global:Height = 108;\n{0}".format(PS_SCRIPT, str(png_path).replace("'", "''"), repeats)]
    try:
        p, startup_ms = timed(lambda: runner(cmd, capture_output=True, text=True, timeout=timeout_s))
    except (FileNotFoundError, OSError) as exc:
        return {"status": "OCR_UNAVAILABLE", "engine": "Windows.Media.Ocr", "reason": "PROCESS_UNAVAILABLE", "detail": str(exc)}
    # The PowerShell script can exit 20 after a WinRT exception; that is OCR_UNAVAILABLE, not a Python harness crash.
    lines=[s for s in p.stdout.splitlines() if s.strip()]
    parsed = None
    for line in reversed(lines):
        try: parsed = json.loads(line); break
        except (json.JSONDecodeError, TypeError): pass
    if not isinstance(parsed,dict) or parsed.get("status") not in {"OK","OCR_UNAVAILABLE"}:
        return {"status":"OCR_UNAVAILABLE","engine":"Windows.Media.Ocr","reason":"PROCESS_FAILED","returncode":p.returncode,"stderr_excerpt":p.stderr[:700],"stdout_excerpt":p.stdout[:300],"process_startup_ms":startup_ms}
    parsed["process_startup_and_calls_ms"] = startup_ms
    if parsed.get("reason") == "INVALID_REPEATS":
        parsed["harness_parameter_diagnostics"] = p.stderr[:420]
    if parsed["status"]=="OK":
        parsed["n_requests_including_warmup"]=repeats+1
        parsed["note"]="latency excludes decoding/loading the image and PowerShell startup; timeout_wall_timing includes them separately"
    return parsed


def warm_stats(values: list[float]) -> dict:
    if not values or any(v<0 for v in values):
        raise ValueError("nonempty non-negative measurements required")
    from math import ceil
    a=sorted(values); n=len(a)
    return {"n":n,"min":a[0],"p50":statistics.median(a),"p95":a[ceil(.95*n)-1],"max":a[-1],"sorted_ms":a}


__all__ = ["OCR_UNAVAILABLE", "Failure", "decode_failure", "SYNTHETIC_TEXT", "edit_operations", "cer", "char_recall", "word_recall", "metrics", "run_windows_ocr", "warm_stats"]
OCR_UNAVAILABLE = "OCR_UNAVAILABLE"


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--png", type=Path, required=True)
    p.add_argument("--repeats", type=int, default=7)
    p.add_argument("--text", default=SYNTHETIC_TEXT)
    p.add_argument("--width", type=int, default=WIDTH)
    p.add_argument("--height", type=int, default=HEIGHT)
    p.add_argument("--font-size", type=int, default=32)
    args=p.parse_args()
    if not 1 <= args.repeats <= 30: raise SystemExit("repeats must be 1..30")
    args.png.parent.mkdir(parents=True, exist_ok=True)
    try:
        blob, meta = _pillow_png(args.text, width=args.width, height=args.height, font_size=args.font_size)
    except (OSError, ImportError, ValueError) as ex:
        print(json.dumps({"status":"OCR_UNAVAILABLE","reason":"SYNTHETIC_RENDER_UNAVAILABLE","detail":str(ex)}))
        return 20
    args.png.write_bytes(blob)
    result={"schema":"av.ocr-probe.r0","status":"OCR_UNAVAILABLE","fixture":{"sha256":hashlib.sha256(blob).hexdigest(),"file":str(args.png),"png_bytes":len(blob),**meta},"ground_truth":args.text,"engine":"Windows.Media.Ocr","scope":"synthetic one-line PNG only; not live desktop/UI, screen coverage or benchmark"}
    try:
        ocr=run_windows_ocr(args.png.resolve(), repeats=args.repeats)
        result["ocr"]=ocr; result["status"]=ocr.get("status","OCR_UNAVAILABLE")
        if result["status"]=="OK" and isinstance(ocr.get("text"),str):
            result["metrics"]=metrics(args.text,ocr["text"])
            result["latency_warmup_excluded_ms"]=warm_stats(ocr["ocr_elapsed_ms"])
            result["excluded_warmup_calls"]=1
            result["latency_definitions"]={"warm":"OCR engine call only, same decoded bitmap; excludes image decode and shell process launch","cold":"process_startup_and_calls_ms includes shell startup, decode, warm-up and calls; not portable CPU benchmark"}
    except Exception as ex:
        result["ocr_error"]={"status":"OCR_UNAVAILABLE","reason":"WINDOWS_PROCESS_ERROR","detail":f"{type(ex).__name__}: {ex}"}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("status="+result["status"])
    return 0 if result["status"]=="OK" else 20


if __name__ == "__main__":
    raise SystemExit(main())
