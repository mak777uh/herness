from pathlib import Path
p = Path(r"C:\111\herness\core\workspace_write.py")
s = p.read_text(encoding="utf-8")
old = '        data = bytes(content)\n        data.decode("utf-8")  # ENCODING для бинарного контента в R0'
new = '        data = bytes(content)\n        try:\n            data.decode("utf-8")  # ENCODING для бинарного контента в R0\n        except UnicodeDecodeError as exc:\n            raise FileWriteError("ENCODING", f"content is not UTF-8: {exc}", path=rel) from None'
assert old in s
p.write_text(s.replace(old, new), encoding="utf-8")
print("encoding fix applied")
