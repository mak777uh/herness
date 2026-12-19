p=r'C:\111\herness\bin\hsj2.py'
s=open(p,encoding='utf-8').read()
old='''    prev_crc первой записи — 4 нулевых байта (цепочка записей).
"""'''
assert s.count(old)==1
new='''    prev_crc первой записи — 4 нулевых байта (цепочка записей).

T-396 (H-018): HSJ3 CRC-chain — это **обнаружение порчи/случайных расхождений**
(integrity/corruption detection), а НЕ криптографическая защита от злонамеренной
подделки (adversarial authenticity): CRC/SHA-256-префикс не является подписью,
цепочка не защищена секретом и не доказывает авторство. Аутентичность хоста —
отдельная задача T-309 (host anchor). Не заявлять HSJ3 как proof of authenticity.
"""'''
s=s.replace(old,new)
# add explicit constant after ZERO_CRC
old2='ZERO_CRC = b"\\x00\\x00\\x00\\x00"'
assert s.count(old2)==1
s=s.replace(old2,old2+'\n# T-396: HSJ3 CRC-chain = corruption/integrity detection only; NOT adversarial authenticity proof.\nINTEGRITY_ONLY = True  # authenticity is host anchor (T-309), not HSJ3')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('patched hsj2')
