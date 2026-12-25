"""Lista (y opcionalmente extrae) un cpio newc/crc. Uso: python3 cpio_list.py <file.cpio> [patron]"""
import sys


def entries(data):
    off = 0
    while True:
        if data[off:off + 6] not in (b"070701", b"070702"):
            return
        hdr = data[off:off + 110]
        fields = [int(hdr[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        mode, filesize, namesize = fields[1], fields[6], fields[11]
        name = data[off + 110:off + 110 + namesize - 1].decode(errors="replace")
        foff = off + 110 + namesize
        foff = (foff + 3) & ~3
        yield name, mode, data[foff:foff + filesize]
        off = (foff + filesize + 3) & ~3
        if name == "TRAILER!!!":
            return


def main():
    path = sys.argv[1]
    pattern = sys.argv[2] if len(sys.argv) > 2 else None
    data = open(path, "rb").read()
    for name, mode, body in entries(data):
        if pattern is None:
            print("%-60s %7d %o" % (name, len(body), mode))
        elif pattern in name:
            print("=" * 70)
            print("### %s (%d bytes, mode %o)" % (name, len(body), mode))
            try:
                print(body.decode())
            except UnicodeDecodeError:
                print("<binario>")


if __name__ == "__main__":
    main()
