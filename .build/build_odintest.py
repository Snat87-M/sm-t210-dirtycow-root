"""boot.img (stock + marcador) + observables en init.rc que no dependen de properties."""
import gzip, hashlib, io, struct, sys
sys.path.insert(0,'/workspace/project/.build')
from patch_ramdisk import read_image, parse_cpio, write_cpio, page_align

SRC='/workspace/project/dist/boot-marker.img'
h,k,r,s,pg = read_image(SRC)
ents = parse_cpio(gzip.GzipFile(fileobj=io.BytesIO(r)).read())
irc = next(e for e in ents if e['name']=='init.rc')
add = b"\non boot\n    mkdir /dev/odintest 0777\n    write /proc/sys/kernel/hostname ODINTEST\n"
irc['data'] = irc['data'] + add
new_cpio = write_cpio(ents)
buf = io.BytesIO()
with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=9, mtime=0) as gz:
    gz.write(new_cpio)
nr = buf.getvalue()
hdr=bytearray(h); struct.pack_into('<I',hdr,16,len(nr)); hdr[576:596]=b'\0'*20
sha=hashlib.sha1(); sha.update(k+struct.pack('<I',len(k))); sha.update(nr+struct.pack('<I',len(nr)))
hdr[576:596]=sha.digest()
out = bytes(hdr[:pg]) + k + b'\0'*(page_align(len(k),pg)-len(k))
out += nr + b'\0'*(page_align(len(nr),pg)-len(nr))
open('/workspace/project/dist/boot-odintest.img','wb').write(out)
print("kernel sha1 %s" % hashlib.sha1(k).hexdigest())
print("ramdisk %d -> %d | total %d | sha256 %s" % (len(r),len(nr),len(out),hashlib.sha256(out).hexdigest()))
