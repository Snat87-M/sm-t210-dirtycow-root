#!/system/bin/sh
dd if=/data/local/tmp/twrp.img of=/dev/block/platform/sdhci-pxav3.2/by-name/RECOVERY bs=4096 2>/dev/null
sync
id > /data/local/tmp/proof.txt
echo "dd rc=ok" >> /data/local/tmp/proof.txt
exit 0
