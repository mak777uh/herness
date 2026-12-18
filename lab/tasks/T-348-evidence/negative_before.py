"""Negative control for F-AUD-1: install the pre-T-348 blocklist in this throwaway process and probe families."""
import ctypes, os, sys

libc = ctypes.CDLL(None, use_errno=True)
ARCH = 0xc000003e
ALLOW = 0x7fff0000
ERR = 0x00050000
EACCES = 13
SYS_socket = 41
AF_UNIX, AF_INET, AF_INET6 = 1, 2, 10
AF_PACKET, AF_NETLINK, AF_ALG, AF_VSOCK, AF_KEY = 17, 16, 38, 40, 15
SOCK_STREAM, SOCK_DGRAM, SOCK_RAW, SOCK_SEQPACKET = 1, 2, 3, 5
SOCK_TYPE_MASK, SOCK_CLOEXEC = 0xF, 0x80000

class F(ctypes.Structure):
    _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint)]

class P(ctypes.Structure):
    _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.POINTER(F))]

# Old blocklist program copied from git HEAD:core-rs/src/sandbox.rs.
old = [
    (0x20,0,0,4), (0x15,1,0,ARCH), (0x06,0,0,ERR|38),
    (0x20,0,0,0), (0x15,0,9,SYS_socket),
    (0x20,0,0,16), (0x15,1,0,AF_INET), (0x15,0,6,AF_INET6),
    (0x20,0,0,24), (0x54,0,0,SOCK_TYPE_MASK), (0x15,0,1,SOCK_DGRAM),
    (0x06,0,0,ERR|EACCES), (0x15,0,1,SOCK_RAW), (0x06,0,0,ERR|EACCES),
    (0x06,0,0,ALLOW),
]
filters = (F * len(old))(*[F(*x) for x in old])
prog = P(len(old), filters)
if libc.prctl(38, 1, 0, 0, 0) != 0:
    raise OSError(ctypes.get_errno(), "PR_SET_NO_NEW_PRIVS")
# PR_SET_SECCOMP=22, SECCOMP_MODE_FILTER=2
rc = libc.prctl(22, 2, ctypes.byref(prog), 0, 0)
if rc != 0:
    print("old seccomp install failed errno", ctypes.get_errno()); sys.exit(1)

def probe(domain, kind, proto=0):
    ctypes.set_errno(0)
    fd = libc.socket(domain, kind, proto)
    if fd >= 0:
        libc.close(fd)
        return "fd-ok"
    return "errno=" + str(ctypes.get_errno())

print("old blocklist program:")
for name, d, k, p in [
    ("AF_UNIX STREAM", AF_UNIX, SOCK_STREAM, 0),
    ("AF_INET STREAM", AF_INET, SOCK_STREAM, 0),
    ("AF_INET6 STREAM", AF_INET6, SOCK_STREAM, 0),
    ("AF_INET SOCK_DGRAM", AF_INET, SOCK_DGRAM, 0),
    ("AF_INET SOCK_RAW", AF_INET, SOCK_RAW, 0),
    ("AF_PACKET SOCK_RAW", AF_PACKET, SOCK_RAW, 0),
    ("AF_NETLINK SOCK_RAW", AF_NETLINK, SOCK_RAW, 0),
    ("AF_ALG SOCK_SEQPACKET", AF_ALG, SOCK_SEQPACKET, 0),
    ("AF_VSOCK SOCK_STREAM", AF_VSOCK, SOCK_STREAM, 0),
    ("AF_KEY SOCK_RAW", AF_KEY, SOCK_RAW, 0),
    ("unknown family STREAM", 0x7fff, SOCK_STREAM, 0),
]:
    print(f"{name}: {probe(d,k,p)}")
