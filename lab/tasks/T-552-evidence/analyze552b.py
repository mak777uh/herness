b=open(r'C:\111\herness\lab\tasks\T-552-evidence\child.stdout.bin','rb').read()
print(len(b), b[:488])
# find transition: bytes valid utf8 until some point; try decode prefix in utf8 ascii-safe until first 0x00 odd?
for i in range(len(b)):
    if b[i]==0: print('first NUL at',i); break
# likely structure: prefix UTF-8 text "образ не смонтировался или хеши не снялись: " then WSL UTF-16LE error
# decode UTF-8 up to first non-utf8 sequence: iterate incrementally
n=0
while n<len(b):
    try: b[:n+1].decode('utf-8'); n+=1
    except UnicodeDecodeError: break
print('utf8 valid prefix len',n, repr(b[:n].decode('utf-8')))
rest=b[n:]
print('rest len',len(rest), rest[:60].hex(' '))
print('rest utf16le:', rest.decode('utf-16-le',errors='replace')[:500])
print('combined:', b[:n].decode('utf-8') + rest.decode('utf-16-le',errors='replace'))
