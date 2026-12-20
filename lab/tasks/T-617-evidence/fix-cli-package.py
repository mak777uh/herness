from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_screen_shell_mock.py';s=p.read_text(encoding='utf8');a='from tools.av_shell_mock_pipeline import changed_tiles, merge_rois, InvalidInput, OCR as SOURCE, ORACLE, SCHEMA\n';assert s.count(a)==1
head='''if __name__ in ('__main__', 'av_screen_shell_mock'):
    if str(Path(__file__).resolve().parents[1]) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.av_shell_mock_pipeline import changed_tiles, merge_rois, InvalidInput, OCR as SOURCE, ORACLE, SCHEMA
''';p.write_text(s.replace(a,head),encoding='utf8');print('script import path corrected')
