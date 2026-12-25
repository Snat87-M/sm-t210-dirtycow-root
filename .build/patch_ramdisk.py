"""Parchea el ramdisk de un recovery.img (cambia entradas de fstab) y reconstruye la imagen.

Uso: python3 patch_ramdisk.py entrada.img salida.img fstab.txt
"""
import gzip
import hashlib
import io
import struct
import sys


def page_align(n, page):
    return (n + page - 1) // page * page


def read_image(path):
    data = open(path, "rb").read()
    assert data[:8] == b"ANDROID!"
    (ksize, kaddr, rsize, raddr, ssize, saddr, taddr, page, dt) = struct.unpack("<9I", data[8:44])
    off = page_align(1608, page)
    kernel = data[off:off + ksize]
    off += page_align(ksize, page)
    ramdisk = data[off:off + rsize]
    off += page_align(rsize, page)
    second = data[off:off + ssize]
    return data[:page], kernel, ramdisk, second, page


def parse_cpio(buf):
    entries, off = [], 0
    while off < len(buf):
        magic = buf[off:off + 6]
        if magic not in (b"070701", b"070702"):
            break
        f = [int(buf[off + 6 + i * 8:off + 14 + i * 8], 16) for i in range(13)]
        name = buf[off + 110:off + 110 + f[11] - 1].decode()
        start = (off + 110 + f[11] + 3) & ~3
        entries.append({
            "ino": f[0], "mode": f[1], "uid": f[2], "gid": f[3], "nlink": f[4],
            "mtime": f[5], "devmajor": f[8], "devminor": f[9],
            "rdevmajor": f[10], "rdevminor": f[11],
            "name": name, "data": buf[start:start + f[6]],
        })
        off = (start + f[6] + 3) & ~3
        if name == "TRAILER!!!":
            break
    return entries


def write_cpio(entries):
    out = bytearray()
    for e in entries:
        name = e["name"].encode() + b"\0"
        data = e["data"]
        out += b"070701" + b"".join(b"%08X" % v for v in (
            e["ino"], e["mode"], e["uid"], e["gid"], e["nlink"], e["mtime"],
            len(data), e["devmajor"], e["devminor"], e["rdevmajor"], e["rdevminor"],
            len(name), 0))
        out += name
        out += b"\0" * ((4 - len(out) % 4) % 4)
        out += data
        out += b"\0" * ((4 - len(out) % 4) % 4)
    return bytes(out)


def main():
    src, dst, fstab_file = sys.argv[1:4]
    header, kernel, ramdisk_gz, second, page = read_image(src)
    cpio = gzip.GzipFile(fileobj=io.BytesIO(ramdisk_gz)).read()
    entries = parse_cpio(cpio)

    new_fstab = open(fstab_file, "rb").read()
    patched = 0
    for e in entries:
        if e["name"] in ("etc/recovery.fstab", "etc/twrp.fstab", "fstab.pxa988"):
            e["data"] = new_fstab
            patched += 1
    assert patched >= 2, "no encontre los fstab en el ramdisk (%d)" % patched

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
    open(dst, "wb").write(out)
    print("kernel %d  ramdisk %d -> %d  total %d (page %d)" % (
        len(kernel), len(ramdisk_gz), len(new_ramdisk), len(out), page))


if __name__ == "__main__":
    main()
