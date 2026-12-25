#!/sbin/sh
# Desactiva la restauracion del recovery stock en el primer arranque de TWRP.
SYS=/dev/block/mmcblk0p14
LOG=/tmp/twrp-fixrestore.log

i=0
while [ ! -b "$SYS" ] && [ "$i" -lt 10 ]; do
    /sbin/sleep 0.5
    i=$((i+1))
done
[ -b "$SYS" ] || exit 0

/sbin/mkdir -p /system
/sbin/mount -t ext4 -o ro "$SYS" /system >>$LOG 2>&1 || exit 0

if [ -f /system/recovery-from-boot.p ] || [ -f /system/etc/install-recovery.sh ]; then
    if /sbin/mount -o remount,rw /system >>$LOG 2>&1; then
        [ -f /system/recovery-from-boot.p ] && \
            /sbin/mv /system/recovery-from-boot.p /system/recovery-from-boot.p.bak >>$LOG 2>&1
        [ -f /system/etc/install-recovery.sh ] && \
            /sbin/mv /system/etc/install-recovery.sh /system/etc/install-recovery.sh.bak >>$LOG 2>&1
        /sbin/sync
        echo "restore stock desactivado" >>$LOG
    fi
fi

/sbin/umount /system >>$LOG 2>&1
exit 0
