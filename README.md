# SM-T210 (lt02wifi) — root real en Android 4.4.2 BPA1 sin flashear nada

Registro técnico de una sesión de trabajo sobre una **Samsung Galaxy Tab 3 7.0 WiFi
(SM-T210, lt02wifi)**, Android 4.4.2 `KOT49H.T210XXBPA1`, kernel
`3.4.5-6996401` (`user_low_ship`, SELinux *Enforcing*, sin root).

## Resultado

| Objetivo | Estado |
|---|---|
Recovery TWRP 2.8.1.0 compilado y empaquetado | ✅ `dist/recovery-TWRP-2.8.1.0-lt02wifi-r5.img` |
Root `uid=0` en dominio `u:r:init:s0` sin Odin ni recovery | ✅ verificado |
Diagnóstico de la eMMC | ✅ agotada (`PERM_WRITE_PROTECT=1`), nada persiste |
Instalar TWRP/CM11 | ❌ imposible por hardware |

## Cadena de escalada (probada en el equipo)

1. **`dirtycow3`** — CVE-2016-5195 con la carrera real de dos hilos
   (`madvise(MADV_DONTNEED)` + `write()` a `/proc/self/mem`) y verificación por
   relectura. La variante de un solo hilo no funciona; con la carrera gana en ~1 s.
2. **Objetivo**: `/system/bin/dumpstate` (50.516 B, 0755 `root:shell`, binario real).
3. **Disparador**: `setprop ctl.start dumpstate`. La tabla `control_perms` del
   binario `init` permite a **AID_SHELL** controlar `dumpstate` y `ril-daemon`.
4. **Por qué da root**: `service dumpstate` no declara `user` (root) y **no existe
   `type_transition init -> dumpstate_exec`**, así que el proceso se queda en
   `u:r:init:s0`, incluido en `unconfineddomain`, que tiene
   `allow unconfineddomain dev_type:blk_file write` (la eMMC es
   `type block_device, dev_type`).

Todo vive en RAM: el primer reinicio devuelve `dumpstate` a su estado original.

## Vectores descartados (con el dato que lo demuestra)

| Vector | Por qué no |
|---|---|
`persist.sys.*` / `ro.*` vía `setprop` | Tabla `property_perms` del init exige AID_SYSTEM (`persist.sys.`) o es inmutable (`ro.`) |
`service.adb.root` → `restart adbd` | El trigger solo existe en `init_charging.rc` y `lpm.rc`, no importados en arranque normal |
`/sbin/adbd` (servicio root, `class core`) | `ls /sbin` da *Permission denied*; no se puede `mmap` |
`core_pattern` | Vale `core`, no `|/system/bin/debuggerd`, así que el kernel no ejecuta nada como root |
`/data/local.prop` | El binario `init` no contiene esa cadena |
`run-as` | `-rwxr-x--- root shell`, **sin setuid** |
`service console /system/bin/sh` | Depende de `ro.debuggable=1` (propiedad `ro.`) |
`/system/bin/umount` (`exec` desde init) | Es symlink a `toolbox`; sobrescribirlo rompe todos los applets |
`mainlog`/`radiolog` (`logcat`) | Corren como `user radio`, sin acceso a dispositivos de bloque |
`fsck_msdos` vía tarjeta SD | Requiere microSD |

## Diagnóstico de la eMMC

- CSD `d02701320f5903fff6dbffef8e406000`: byte 14 = `0x60` → bit 13
  (`PERM_WRITE_PROTECT`) en 1 (una CSD sana lleva byte 14 = `0x40`).
- Odin reporta `RES OK` + `succeed 1` al escribir p9/p10 y el contenido no cambia
  (probado con `boot.img` con marcadores: `ro.odin.test`, `mkdir /dev/odintest`,
  `write /proc/sys/kernel/hostname` — ninguno apareció).
- `dd` desde root a `/dev/block/mmcblk0p10`: escribe 7.294.976 B y el MD5 de la
  relectura inmediata **no coincide ni con la imagen ni con el recovery stock**, y
  cambia entre intentos. Releer 4 KB tarda 21 ms (195 KB/s) frente a 33 MB/s de
  escritura → reintentos del driver MMC.
- Todo `/data` se pierde en cada reinicio.

Conclusión: solo cambio de eMMC (reballing) o de placa base. Los respaldos que
importan son `efs.img` (p6) y `nvm.img` (p12), y se pierden en el primer reinicio.

## Estructura

- `dist/` — artefactos: `dirtycow3_arm`, `root_exec`, `root_payload{,2}`, `setprop2`,
  `su_payload`, `cmd.sh`, `cmd2.sh`, `chunks.sh`, `SHA256SUMS.txt`, imagen TWRP r5.
- `.build/` — fuentes y scripts: `dirtycow3.c`, `root_exec.c`, `root_payload2.c`,
  `setprop2.c`, `patch_ramdisk.py` (parseo/reescritura de cpio newc y del
  boot image), `build_r5.py`, `build_marker.py`, `build_odintest.py`.
- `AGENTS.md` — notas internas de las revisiones y del diagnóstico.

## Aviso

Documentación de un trabajo sobre un equipo propio, con fines de diagnóstico y
recuperación. El material de respaldo de identidad (`efs.img`, `nvm.img`) no se
incluye nunca en el repositorio.
