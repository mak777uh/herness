p=r'C:\111\herness\core\canonical_bytes.py'
s=open(p,encoding='utf-8').read()
old='''def digest_transport_bytes(data: bytes) -> str:
    """Digest a JSON file whose EOL may be CRLF (transport) — canonicalizes first."""
    return "sha256:" + hashlib.sha256(normalize_lf_bytes(data)).hexdigest()'''
assert s.count(old)==1
new='''def digest_transport_bytes(data: bytes) -> str:
    """Digest a JSON file whose EOL may be CRLF (transport) — normalize EOL then re-serialize
    canonically so transport whitespace/EOL does not change the seal digest."""
    try:
        value = json.loads(normalize_lf_bytes(data).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        # non-JSON transport bytes: fall back to EOL-normalized bytes
        return "sha256:" + hashlib.sha256(normalize_lf_bytes(data)).hexdigest()
    return seal_digest(value)'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
