b=open(r'C:\111\herness\lab\tasks\T-552-evidence\child.stdout.bin','rb').read()
for i in range(60,120):
    c=b[i]
    if c==0 or (i%2==1 and b[i]==0): pass
print([ (i, hex(b[i]), chr(b[i]) if 32<=b[i]<127 else '.') for i in range(78,112)])
# check for UTF-16LE sequence start: ' 0x3e 0x04' etc; find first occurrence of b'\x3e\x04A\x04' 
j=b.find(b'\x3e\x04A\x04'); print('utf16 start at', j)
print('prefix utf8 repr:', repr(b[:j].decode('utf-8')))
print('tail utf16 repr:', repr(b[j:].decode('utf-16-le',errors='replace')))
