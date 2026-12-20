from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tools/av_token_cost.py'
s=p.read_text(encoding='utf-8')
def r(a,b):
    global s
    assert s.count(a)==1,(a[:80],s.count(a));s=s.replace(a,b)
r("""        if not self.tool_calls >= 0 or type(self.tool_calls) is not int:
            raise ValueError("tool_calls must be non-negative integer")""", """        for k in ("tool_calls", "resync_each"):
            v = getattr(self, k)
            if v is not None and (type(v) is not int or v < 0):
                raise ValueError(f"{k} must be non-negative integer")
        if self.resync_each is not None and self.resync_each < 0:
            raise ValueError("resync_each must be non-negative integer")""")
r("""        if self.resync_each is not None and (type(self.resync_each) is not int or self.resync_each < 0):
            raise ValueError("resync_each must be non-negative integer or null")\n","")
r("""    @property
    def view_tokens(self) -> int:
        self.verify()
        if self.resync_count and self.resync_each is None:""", """    @property
    def view_tokens(self) -> int:
        self.verify()
        if self.resync_count and self.resync_each is None:""")
# optional positive vision inputs: zero is a valid explicit caller assumption, not UNKNOWN.
p.write_text(s,encoding='utf-8',newline='\n')
print('Input validation bool and optional resync fixed')
