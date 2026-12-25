#!/system/bin/sh
echo "=== trozos de 1 MB de p10.img ==="
for i in 0 1 2 3 4 5 6; do
  dd if=/data/local/tmp/p10.img of=/data/local/tmp/chunk.bin bs=1048576 skip=$i count=1 2>/dev/null
  echo -n "trozo $i: "
  md5 /data/local/tmp/chunk.bin
done
echo "=== primera diferencia contra twrp.img ==="
cmp /data/local/tmp/p10.img /data/local/tmp/twrp.img && echo "IDENTICOS" || echo "(arriba el offset)"
echo "=== md5 de la relectura inmediata (p10head.bin) ==="
md5 /data/local/tmp/p10head.bin
echo "=== md5 globales ==="
md5 /data/local/tmp/p10.img
md5 /data/local/tmp/p10b.img 2>/dev/null
md5 /data/local/tmp/twrp.img
echo DONE
