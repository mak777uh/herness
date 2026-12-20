"""T-600 evidence processing. Reads measured artifacts and executes additional OCR repeats on exact hash-pinned matrix PNGs."""
from pathlib import Path
import hashlib,json,subprocess,time,statistics,os
ROOT=Path(__file__).resolve().parents[3]
out=Path(__file__).resolve().parent/'repeat';out.mkdir(exist_ok=True)
matrix=Path(__file__).resolve().parent/'matrix'/'ocr-scale-results.json'
d=json.loads(matrix.read_text(encoding='utf-8'))
assert d['status']=='MATRIX_RECORDED' and len(d['cases'])==36 and not d['errors']
engine=Path(os.environ['TEMP'])/'dsh-t592-ocr'/'portable'/'tesseract.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert d['environment']['native_sha256']==sha(engine)
timings=[];raw=[]
lang_digests={language:sha(engine.parent/'tessdata'/f'{language}.traineddata') for language in ('eng','rus')}
for case in d['cases']:
    p=matrix.parent/case['output']['png']; digest=sha(p); assert digest==case['output']['sha256']; assert set(case['ocr_lang'].split('+'))<=set(d['environment']['available_langs']); assert all(lang_digests[language]==d['environment']['tessdata_sha256'][language] for language in case['ocr_lang'].split('+'))
    repetitions=[]
    for i in range(3):
        t=time.perf_counter_ns()
        with subprocess.Popen([str(engine),str(p),'stdout','-l',case['ocr_lang'],'--oem','3','--psm','3'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as r:
            b,e=r.communicate(timeout=45)
        ms=(time.perf_counter_ns()-t)/1e6
        assert not r.returncode and sha(p)==digest
        s=b.decode('utf-8','replace');repetitions.append({'repeat':i+1,'ms':ms,'raw_stdout':s,'stdout_sha256':hashlib.sha256(b).hexdigest()})
    times=[x['ms'] for x in repetitions];assert len(set(x['raw_stdout'] for x in repetitions))==1
    for i,b in enumerate(repetitions,1):params=case['summary']['n']
    timings.append({'key':case['key'],'png_sha256':digest,'min_ms':min(times),'median_ms':statistics.median(times),'max_ms':max(times),'repetitions':repetitions})
(out/'repeat-timings.json').write_text(json.dumps(timings,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# table: full raw client output scores, no stripping/changing char/word recall. Separate inline view only where stated.
lines=['| Font | Tk size | Background | lang | Tesseract recognized text (literal visible lines/button) | Raw label CER | Raw label char / word recall | Whole raw output button CER | ms median |','|---|---:|---|---|---|---:|---|---:|---:|']
for c,r in zip(d['cases'],timings):
    raw=c['samples'][0]['raw_stdout']; l=c['samples'][0]['views']['raw_whole_client_vs_component']['label'];b=c['samples'][0]['views']['raw_whole_client_vs_component']['button'];
    # Text is an actual decoded output (shown to reviewer inline; save original escaped bytes in JSON).
    assert r['repetitions'][0]['raw_stdout']==raw
    raw_label_cer=l['cer'];raw_btn=b['cer']; assert r['median_ms']>0
    # Use displayed two text lines only when preserved one-run stdout contains no extra nonwhitespace chars.
    t=' / '.join(x.strip() for x in raw.splitlines() if x.strip())
    lines.append(f'| {c["family"]} | {c["size"]} | {c["theme"]} | {c["ocr_lang"]} | `{t}` | {raw_label_cer:.3f} | {l["character_bag_recall"]:.3f} / {l["whitespace_word_bag_recall"]:.3f} | {raw_btn:.3f} | {r["median_ms"]:.1f} |')
(Path(__file__).resolve().parent/'table.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
for c,r in zip(d['cases'],timings):
    x=c['samples'][0];l=x['views']['raw_whole_client_vs_component']['label'];b=x['views']['raw_whole_client_vs_component']['button'];inl=x['views']['inline_view']['label'];
    print(c['key'],repr(x['raw_stdout']),f'label byteschar={l["character_bag_recall"]:.3f} rawword={l["whitespace_word_bag_recall"]:.3f} rawblockCER={l["cer"]:.3f} btnCER={b["cer"]:.3f} inlineCER={inl["cer"]:.3f} ms={r["median_ms"]:.1f}')
print('stats', len(timings), 'label raw recall!=1',sum(c['samples'][0]['views']['raw_whole_client_vs_component']['label']['whitespace_word_bag_recall']!=1 for c in d['cases']),'button exact',sum(c['samples'][0]['views']['raw_whole_client_vs_component']['button']['cer']==0 for c in d['cases']))
