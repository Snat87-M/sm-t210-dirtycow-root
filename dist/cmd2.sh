#!/system/bin/sh
exec > /data/local/tmp/cmd2.out 2>&1
echo "== identidad =="; id; cat /proc/self/attr/current; echo
echo "== md5 de la relectura inmediata anterior =="
md5 /data/local/tmp/p10head.bin
echo "== estado inicial de p10 (primera pagina) =="
dd if=/dev/block/mmcblk0p10 of=/data/local/tmp/before.bin bs=4096 count=1
md5 /data/local/tmp/before.bin
echo "== escritura de twrp.img en p10 =="
dd if=/data/local/tmp/twrp.img of=/dev/block/mmcblk0p10 bs=4096
sync
echo "== vaciado de cache del kernel =="
echo 3 > /proc/sys/vm/drop_caches
echo "== relectura DESDE LA MEMORIA (tras drop_caches) =="
dd if=/dev/block/mmcblk0p10 of=/data/local/tmp/after.bin bs=4096 count=1
md5 /data/local/tmp/after.bin
dd if=/dev/block/mmcblk0p10 of=/data/local/tmp/p10b.img bs=4096 count=1781
md5 /data/local/tmp/p10b.img
chmod 666 /data/local/tmp/p10b.img /data/local/tmp/before.bin /data/local/tmp/after.bin /data/local/tmp/cmd2.out
ls -l /data/local/tmp
echo DONE
