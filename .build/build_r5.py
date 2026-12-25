"""r5: kernel stock + ramdisk TWRP + cmdline vacio (igual que el stock).

Uso: python3 build_r5.py
"""
import hashlib
import struct
import sys

sys.path.insert(0, "/workspace/project/.build")
from patch_ramdisk import read_image, page_align

STOCK_REC = "/tmp/recovery.img"
TWRP_R3 = "/workspace/project/dist/recovery-TWRP-2.8.1.0-lt02wifi-r3.img"
OUT = "/workspace/project/dist/recovery-TWRP-2.8.1.0-lt02wifi-r5.img"

h_st, k_st, r_st, s_st, pg = read_image(STOCK_REC)
h_our, k_our, r_our, s_our, pg_our = read_image(TWRP_R3)

assert pg == pg_our == 2048
assert s_st == b"" and s_our == b""

hdr = bytearray(h_st)
struct.pack_into("<I", hdr, 16, len(r_our))
hdr[64:576] = b"\0" * 512
hdr[608:1632] = b"\0" * 1024
hdr[576:596] = b"\0" * 20

sha = hashlib.sha1()
sha.update(k_st + struct.pack("<I", len(k_st)))
sha.update(r_our + struct.pack("<I", len(r_our)))
hdr[576:596] = sha.digest()

out = bytes(hdr[:pg])
out += k_st + b"\0" * (page_align(len(k_st), pg) - len(k_st))
out += r_our + b"\0" * (page_align(len(r_our), pg) - len(r_our))
open(OUT, "wb").write(out)
print("kernel stock %d  ramdisk twrp %d  total %d" % (len(k_st), len(r_our), len(out)))
print("sha256 %s" % hashlib.sha256(out).hexdigest())
