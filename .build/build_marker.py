"""boot.img stock + marcador en default.prop, para saber si el flasheo persiste."""
import gzip, hashlib, io, struct, sys
sys.path.insert(0,'/workspace/project/.build')
from patch_ramdisk import read_image, parse_cpio, write_cpio, page_align

SRC='/tmp/boot.img'; OUT='/workspace/project/dist/boot-marker.img'
h,k,r,s,pg = read_image(SRC)
ents = parse_cpio(gzip.GzipFile(fileobj=io.BytesIO(r)).read())
dp = next(e for e in ents if e['name']=='default.prop')
print("default.prop original:\n" + dp['data'].decode(errors='replace'))
dp['data'] = dp['data'] + b"\nro.odin.test=WRITE_OK\n"
new_cpio = write_cpio(ents)
buf = io.BytesIO()
with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=9, mtime=0) as gz:
    gz.write(new_cpio)
nr = buf.getvalue()

hdr=bytearray(h)
struct.pack_into('<I', hdr, 16, len(nr))
hdr[576:596]=b'\0'*20
sha=hashlib.sha1()
sha.update(k + struct.pack('<I', len(k)))
sha.update(nr + struct.pack('<I', len(nr)))
hdr[576:596]=sha.digest()

out = bytes(hdr[:pg]) + k + b'\0'*(page_align(len(k),pg)-len(k))
out += nr + b'\0'*(page_align(len(nr),pg)-len(nr))
open(OUT,'wb').write(out)
print("ramdisk %d -> %d  total %d  sha256 %s" % (len(r), len(nr), len(out), hashlib.sha256(out).hexdigest()))
