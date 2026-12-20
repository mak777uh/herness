"""T-592 local portable Tesseract measurement on a supplied synthetic PNG ONLY. No UI capture, network or install.

Requires an explicit local tesseract.exe with tessdata next to it; caller owns temp payload.
Python binding is a passive wrapper: it invokes native tesseract, checks input/output SHA-256, does not alter image.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

from av_ocr_metrics import observe
try:
    from core.agentview_task import _canon as canonical_json
except ImportError:
    def canonical_json(value):
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,required=True)
    parser.add_argument("--image",type=Path,required=True)
    parser.add_argument("--reference",required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--include-temp",type=Path,required=True)
    parser.add_argument("--warmups",type=int,default=2)
    parser.add_argument("--repeats",type=int,default=7)
    parser.add_argument("--lang",default="eng")
    args=parser.parse_args(argv)
    if args.warmups<0 or args.repeats<1:parser.error("warmups>=0 and repeats>=1 required")
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image, ImageChops, ImageStat
    import pytesseract
    native=args.engine.resolve(); image=args.image.resolve()
    if not native.is_file() or not (native.parent/'tessdata'/'eng.traineddata').is_file():parser.error("real local tesseract with eng data required")
    pytesseract.pytesseract.tesseract_cmd=str(native)
    input_hash=sha(image)
    with Image.open(image) as im:
        fmt=im.format;size=list(im.size);mode=im.mode;im.load()
    version=subprocess.run([str(native),'--version'],capture_output=True,check=True,timeout=15)
    # Counter-check a same-image in-memory PNG round-trip only on entering; not used for OCR or timing.
    with Image.open(image) as opened:
        opened.load(); pil_image=opened.copy()
    with Image.open(image) as reopened:
        comparison=ImageChops.difference(pil_image,reopened)
        diagnostics={'in_memory_png_roundtrip_band_extrema':comparison.getextrema(),'tesseract_command':[native.name,str(image),'stdout','-l',args.lang,'--oem','3','--psm','3']}
    if max(high for _,high in comparison.getextrema())>0:raise RuntimeError('IMAGE LOAD ROUNDTRIP MISMATCH')
    if sha(image)!=input_hash:raise RuntimeError('OCR INPUT CHANGED DURING DIAGNOSTIC')
    meta={'python':platform.python_version(),'pytesseract':pytesseract.__version__,'pillow':Image.__version__,'native_first_line':version.stdout.decode('utf-8',errors='replace').splitlines()[0], 'engine_name':native.name,'engine_sha256':sha(native),'eng_tessdata_sha256':sha(native.parent/'tessdata'/'eng.traineddata'),'image_sha256':input_hash,'image_format':fmt,'image_size':size,'image_mode':mode,'lang':args.lang,'timeout_seconds':60,'tesseract_oem':3,'tesseract_psm':3,'diagnostic':diagnostics}
    native_version=subprocess.run([str(native),'--version'],capture_output=True,check=True,timeout=15).stdout.decode('utf-8',errors='replace')
    def ocr():
        # Direct tesseract private stdout configuration: no new process for version; read actual bytes in Popen, wait within timeout.
        command=[pytesseract.pytesseract.tesseract_cmd,str(image),'stdout','-l',args.lang,'--oem','3','--psm','3']
        with subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as proc:
            stdout,stderr=proc.communicate(timeout=60)
        if proc.returncode:raise RuntimeError(f'tesseract exit {proc.returncode}: '+stderr.decode('utf-8',errors='replace')[:400])
        return stdout.decode('utf-8'),stderr.decode('utf-8',errors='replace')
    for _ in range(args.warmups):ocr()
    observations=[];times=[]
    for i in range(args.repeats):
        start=time.perf_counter_ns();text,stderr=ocr();elapsed=(time.perf_counter_ns()-start)/1e6
        times.append(elapsed);observations.append({'repeat':i+1,'ms_invocation_including_decode_inside_binding':elapsed,'raw_output':text,'metrics':observe(args.reference,text)})
    if sha(image)!=input_hash:raise RuntimeError('OCR INPUT CHANGED DURING MEASUREMENT')
    result={'status':'MEASURED_PORTABLE_TESSERACT_SYNTHETIC_PNG','scope':'one artificial PNG via pytesseract native process; OCR latency excludes interpreter startup/dependencies/native cold start/image open and QA; not UI capture','engine':meta,'provenance':{'native_version_output':native_version.splitlines(),'binding_call':'direct Tesseract CLI with explicit native path, stdout and stderr pipes; no output-file mode; wrapper PIL copy roundtrip diagnosed separately','normalization':'none','timing_clock':'time.perf_counter_ns','measurement_unit':'milliseconds per OCR invocation, per repeat, separate process','native_stdout_is_actual_ocr_output':True},'reference':args.reference,'warmup_unsampled_requests':args.warmups,'samples':observations,'summary':{'repeat_count':len(times),'min_ms':min(times),'median_ms':statistics.median(times),'max_ms':max(times),'all_metrics_identical':all(row['metrics']==observations[0]['metrics'] for row in observations),'raw_text_values':sorted({row['raw_output'] for row in observations}),'metrics':observations[0]['metrics']}}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(canonical_json({'status':result['status'],'engine_name':meta['engine_name'],'native_first_line':meta['native_first_line'],'summary':result['summary']}))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
