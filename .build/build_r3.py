"""Construye la revision 3: agrega el script anti-restauracion al ramdisk de TWRP.

Uso: python3 build_r3.py entrada.img salida.img
"""
import gzip
import hashlib
import io
import struct
import sys

sys.path.insert(0, "/workspace/project/.build")
from patch_ramdisk import read_image, parse_cpio, write_cpio, page_align  # noqa: E402

SERVICE_BLOCK = """
service fixrestore /sbin/sh /sbin/twrp-fix-restore.sh
    class default
    oneshot
"""

SRC, DST = sys.argv[1:3]

header, kernel, ramdisk_gz, second, page = read_image(SRC)
entries = parse_cpio(gzip.GzipFile(fileobj=io.BytesIO(ramdisk_gz)).read())

# 1) registrar el servicio en init.rc
init_rc = next(e for e in entries if e["name"] == "init.rc")
text = init_rc["data"].decode()
assert "fixrestore" not in text, "ya estaba parcheado"
init_rc["data"] = (text.rstrip("\n") + "\n" + SERVICE_BLOCK).encode()

# 2) agregar el script antes del TRAILER
next_ino = max(e["ino"] for e in entries) + 1
script = {
    "ino": next_ino, "mode": 0o100750, "uid": 0, "gid": 0, "nlink": 1,
    "mtime": 1735000000, "devmajor": 0, "devminor": 0, "rdevmajor": 0, "rdevminor": 0,
    "name": "sbin/twrp-fix-restore.sh",
    "data": open("/workspace/project/.build/twrp-fix-restore.sh", "rb").read(),
}
idx = next(i for i, e in enumerate(entries) if e["name"] == "TRAILER!!!")
entries.insert(idx, script)

new_cpio = write_cpio(entries)
buf = io.BytesIO()
with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=9, mtime=0) as gz:
    gz.write(new_cpio)
new_ramdisk = buf.getvalue()

hdr = bytearray(header)
struct.pack_into("<I", hdr, 16, len(new_ramdisk))
sha = hashlib.sha1()
sha.update(kernel + struct.pack("<I", len(kernel)))
sha.update(new_ramdisk + struct.pack("<I", len(new_ramdisk)))
sha.update(second + struct.pack("<I", len(second)))
hdr[576:584] = b"\0" * 8
hdr[576:596] = sha.digest()

out = bytes(hdr) + kernel + b"\0" * (page_align(len(kernel), page) - len(kernel))
out += new_ramdisk + b"\0" * (page_align(len(new_ramdisk), page) - len(new_ramdisk))
out += second
open(DST, "wb").write(out)
print("entradas %d  ramdisk %d -> %d  total %d" % (
    len(entries), len(ramdisk_gz), len(new_ramdisk), len(out)))
