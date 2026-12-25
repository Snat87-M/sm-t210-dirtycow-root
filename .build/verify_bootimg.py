"""Parsea un boot/recovery image de Android (formato ANDROID!) y extrae el ramdisk.

Uso: python3 verify_bootimg.py <recovery.img> [dir_salida]
"""
import gzip
import io
import os
import struct
import sys


def page_align(n, page):
    return (n + page - 1) // page * page


def parse(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"ANDROID!":
        raise SystemExit("No es un boot image Android: %r" % data[:8])
    (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size,
     second_addr, tags_addr, page_size, dt_size) = struct.unpack("<9I", data[8:44])
    name = data[48:64].rstrip(b"\0").decode(errors="replace")
    cmdline = data[64:576].rstrip(b"\0").decode(errors="replace")
    extra = data[584:1608].rstrip(b"\0").decode(errors="replace")
    info = {
        "file": path,
        "total_size": len(data),
        "kernel_size": kernel_size, "kernel_addr": hex(kernel_addr),
        "ramdisk_size": ramdisk_size, "ramdisk_addr": hex(ramdisk_addr),
        "second_size": second_size, "tags_addr": hex(tags_addr),
        "page_size": page_size, "dt_size": dt_size,
        "name": name, "cmdline": cmdline, "extra_cmdline": extra,
    }
    off = page_align(1608, page_size)
    kernel = data[off:off + kernel_size]
    off += page_align(kernel_size, page_size)
    ramdisk = data[off:off + ramdisk_size]
    off += page_align(ramdisk_size, page_size)
    second = data[off:off + second_size]
    return info, kernel, ramdisk, second


def main():
    img = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else "/tmp/bootimg_out"
    info, kernel, ramdisk, second = parse(img)
    for k, v in info.items():
        print("%-14s %s" % (k, v))
    print("kernel_magic  %r" % kernel[:8])
    print("ramdisk_magic %r" % ramdisk[:4])
    print("second_size   %d" % len(second))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "kernel"), "wb") as f:
        f.write(kernel)
    try:
        raw = gzip.GzipFile(fileobj=io.BytesIO(ramdisk)).read()
        with open(os.path.join(outdir, "ramdisk.cpio"), "wb") as f:
            f.write(raw)
        print("ramdisk descomprimido: %d bytes -> %s/ramdisk.cpio" % (len(raw), outdir))
    except OSError as e:
        print("ramdisk no es gzip (%s); guardado tal cual" % e)
        with open(os.path.join(outdir, "ramdisk.raw"), "wb") as f:
            f.write(ramdisk)


if __name__ == "__main__":
    main()
