#!/system/bin/sh
exec > /data/local/tmp/diag.out 2>&1
echo "== identidad =="; id; cat /proc/self/attr/current; echo
echo "== errores de memoria en dmesg =="
dmesg | grep -i -E "mmc|I/O error|timeout|retry|read-only|write protect" | tail -45
echo "== respaldo EFS (p6) =="
dd if=/dev/block/mmcblk0p6 of=/data/local/tmp/efs.img bs=4096
md5 /data/local/tmp/efs.img
echo "== respaldo NVM (p12) =="
dd if=/dev/block/mmcblk0p12 of=/data/local/tmp/nvm.img bs=4096
md5 /data/local/tmp/nvm.img
echo "== prueba de escritura en /data y relectura =="
dd if=/dev/zero of=/data/local/tmp/wtest.bin bs=4096 count=64
md5 /data/local/tmp/wtest.bin
chmod 666 /data/local/tmp/efs.img /data/local/tmp/nvm.img /data/local/tmp/diag.out
ls -l /data/local/tmp
echo DONE
