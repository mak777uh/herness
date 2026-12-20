"""Normalize final native metadata source to plain C# statements; does not execute native APIs itself."""
from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tools/av_dxgi_metadata.ps1'
s=p.read_text(encoding='utf8');before=s
s=s.replace('var gg=F<VtInt>(um,37);hr=gg(um,out int no);if(hr==0)d["mouse_update_notifications_requested"]=no;','int no=0;var gg=F<VtInt>(um,37);hr=gg(um,out no);if(hr==0)d["mouse_update_notifications_requested"]=no;')
s=s.replace('hr=grave(dup,tmp,(uint)(ds/16),out uint got);','uint got=0;hr=grave(dup,tmp,(uint)(ds/16),out got);')
s=s.replace('hr=gm(dup,tmp,(uint)(ms/32),out uint got);','uint got=0;hr=gm(dup,tmp,(uint)(ms/32),out got);')
s=s.replace('var en=F<Enumerate>(fac,12);int a=0;','var en=F<Enumerate>(fac,12);int a=0;')
if before!=s:p.write_text(s,encoding='utf8');print('statement-normalized native source')
