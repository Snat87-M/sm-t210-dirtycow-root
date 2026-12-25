# Memoria del proyecto: TWRP para Samsung SM-T210 (lt02wifi)

Objetivo: compilar recovery TWRP para Galaxy Tab 3 7.0 WiFi (`lt02wifi`, PXA988)
y dejar artefactos listos para Odin.

## Estado

Build funcional: **TWRP 2.8.1.0**, `recovery.img` de 7.294.976 bytes.
Artefactos en `dist/` (servidos por `python3 -m http.server 12000`).

## Arbol de compilacion

* Ruta: `/opt/lt02twrp` (fuera del repo, en el disco grande).
* Manifiesto base: `minimal-manifest-twrp/platform_manifest_twrp_omni`, rama
  `twrp-4.4-deprecated`, con **override** de `bootable/recovery` a
  `omnirom/android_bootable_recovery@android-4.4` (TWRP 2.8.1.0). La rama 7.1
  que trae el manifiesto no compila contra un arbol 4.4.
* Clonado propio (sin `repo`): 52 proyectos clonados en superficial desde
  `default.xml`. Los scripts estan en `.build/` (`sync_tree.py`,
  `audit_tree.py`, `fix_revisions.py`).
* Contenedor: `debian:jessie` (`docker` con `sudo`), repos `archive.debian.org`,
  `gcc 4.9`, `python2.7`, `openjdk-7`.
* **`make 3.81`** compilado e instalado en `/usr/local/bin/make` del contenedor
  (make 4.0 de jessie rompe AOSP 4.4).

## Trampas encontradas (no repetir)

1. `git clone --branch refs/tags/android-4.4.4_r1` falla silenciosamente y deja el
   branch por defecto: hay que usar el nombre del tag sin `refs/tags/`. Afecto a
   29 de 52 proyectos; `audit_tree.py` lo detecta comparando con `git ls-remote`.
2. `device/common` esta en `https://android.googlesource.com/device/common`
   (sin prefijo `platform/`).
3. `external/stlport` debe ser el tag de 4.4 (en `main` ya no existe
   `libstlport.mk`).
4. `frameworks/native/opengl/tests` pide `LOCAL_SDK_VERSION := current` y rompe el
   parseo: se elimina.
5. `BOARD_SEPOLICY_DIRS` del arbol de dispositivo referencia tipos de CM
   (`camera_data_file`) inexistentes en AOSP 4.4: se comentan y hay que borrar
   `out/target/product/lt02wifi/obj/ETC/sepolicy_intermediates` (el `policy.conf`
   no se regenera solo).
6. El kernel Marvell exige `VARIANT_DEFCONFIG`; el mensaje es solo un warning.
   Compilarlo a mano y usar `TARGET_PREBUILT_KERNEL` (si `TARGET_KERNEL_SOURCE`
   existe, `build/core/tasks/kernel.mk` ignora el prebuilt y ademas necesita
   `ANDROID_BUILD_TOP`, que si se exporta rompe `OUT_DIR`).
7. `default.prop` del recovery se arma con `cat $(TARGET_ROOT_OUT)/default.prop`:
   en 4.4 la variable correcta es **`ADDITIONAL_DEFAULT_PROPERTIES`** en
   `BoardConfig.mk` (`DEFAULT_PROPERTY_OVERRIDES` no aplica en 4.4). Borrar
   `out/target/product/lt02wifi/root/default.prop` para forzar regeneracion.

## Cambios aplicados al device tree

* `TARGET_PREBUILT_KERNEL := device/samsung/lt02wifi/prebuilt/zImage`
* `TARGET_RECOVERY_FSTAB := device/samsung/lt02wifi/rootdir/twrp.fstab`
  (usa `mmcblk0pN`, no rutas `by-name`)
* `BOARD_KERNEL_CMDLINE := androidboot.hardware=pxa988`
* `ADDITIONAL_DEFAULT_PROPERTIES += ro.hardware=pxa988` (sin esto no se importa
  `init.recovery.pxa988.rc`, que fija la orientacion del tactil)
* `TARGET_KERNEL_SOURCE` / `TARGET_KERNEL_CONFIG` comentados

## Recompilar

    sudo docker exec b8 bash -c "cd /src && export TARGET_PRODUCT=full_lt02wifi \
      TARGET_BUILD_VARIANT=eng LC_ALL=C && /usr/local/bin/make -j4 recoveryimage"

Verificar con `.build/verify_bootimg.py` y `.build/cpio_list.py`.

## Datos del dispositivo del usuario

SM-T210, `KOT49H.T210XXBPA1`, bootloader `T210XXBPA1`, kernel 3.4.5-6996401,
Android 4.4.2. Tiene `/system/etc/install-recovery.sh` y
`/system/recovery-from-boot.p`, que restauran el recovery stock en cada arranque:
es la causa de que "volviera" el recovery original.

## Revision 2 (2026-12-25, datos reales del dispositivo)

El usuario paso `ls -l /dev/block/platform/sdhci-pxav3.2/by-name/`. Tabla real:
p1 MRD, p2 MRD_BK, p3 BOTA0, p4 SBL2, p5 SBL, p6 EFS, p7 PARAM, p8 MODEM,
p9 KERNEL, p10 RECOVERY, p11 MISC, p12 NVM, p13 MEP, p14 SYSTEM, p15 CACHE,
p16 HIDDEN, p17 USER.

Correcciones aplicadas al fstab: p16 se llamaba `/preload` (es HIDDEN), faltaba
`/nvm` (p12) y `/misc` (p11). El fstab correcto vive en `.build/fstab_lt02wifi.txt`.

En vez de recompilar (12 GB de arbol), el fstab se parchea dentro del ramdisk con
`.build/patch_ramdisk.py` (parsea/reescribe cpio newc y rehace el boot image con
el mismo header). Verificado: solo cambian las 3 entradas de fstab, kernel y el
resto del ramdisk quedan byte a byte identicos.

`/proc/cmdline` da Permission denied sin root en Samsung 4.4. Alternativas:
`getprop | grep ro.boot` y, ya con TWRP, `cat /proc/cmdline` en la terminal.

**El sandbox se reinicia entre sesiones**: `/opt` y el demonio docker no
persisten. Todo artefacto util debe quedar en `dist/` (dentro del repo) y el
servidor de descargas es `python3 -m http.server 12000` en ese directorio.

## Revision 3: truco anti-restauracion dentro del ramdisk

Se agrego `sbin/twrp-fix-restore.sh` + un bloque `service fixrestore ... class
default / oneshot` al final de `init.rc`. En cada arranque de TWRP monta
`/system` (mmcblk0p14) en ro y renombra `recovery-from-boot.p` e
`install-recovery.sh` a `.bak`, luego desmonta. Log en `/tmp/twrp-fixrestore.log`.
Constructor: `.build/build_r3.py` (usa las funciones de `patch_ramdisk.py`).

Limitacion real que hay que explicar al usuario: ningun truco dentro de la imagen
sirve si Android arranca antes de entrar a TWRP, porque el propio Android
sobrescribe la particion de recovery. La unica secuencia fiable es Odin sin
`Auto Reboot` -> apagar -> combo de teclas.

Combo SM-T210: Vol Up + Home + Power desde apagado; soltar Power en el logo y
seguir con Vol Up + Home. Alternativa sin botones: `adb reboot recovery`.

## Diagnostico final (sesion larga): la eMMC esta agotada

Conclusion definitiva tras agotar todas las vias: **la eMMC Samsung `8WMB3R` del
equipo ya no programa bloques**. Evidencia acumulada:

- CSD `d02701320f5903fff6dbffef8e406000`: byte 14 = `0x60`, es decir bit 13
  (`PERM_WRITE_PROTECT`) en 1. Una CSD sana lleva byte 14 = `0x40`.
- Odin reporta `RES OK` + `succeed 1` al flashear p9 y p10 y el contenido no
  cambia (probado con boot.img con marcadores: `ro.odin.test`, `mkdir
  /dev/odintest`, `write /proc/sys/kernel/hostname` -> ninguno aparecio).
- `dd` desde root (uid 0, dominio `init`) a `/dev/block/mmcblk0p10` escribe
  7.294.976 B y el md5 de la relectura inmediata no coincide ni con la imagen
  ni con el recovery stock, y **cambia entre intentos** (`de6d44de...`,
  `9d822f89...`). Releer 4 KB tarda 21 ms (195 KB/s) frente a 33 MB/s de
  escritura: reintentos del driver MMC.
- Todo `/data` se pierde en cada reinicio (verificado: `/data/local/tmp` vacio).

Nada de software lo arregla. Solo cambio de eMMC (reballing) o de placa base.
Los respaldos que importan son `efs.img` (p6, 12.582.912 B) y `nvm.img`
(p12, 16.777.216 B), y **se pierden en el primer reinicio**: hay que bajarlos al
PC en el mismo arranque en que se generan.

## Root real en Android 4.4.2 BPA1 (SM-T210) sin flashear nada

Cadena completa, verificada en este equipo:

1. `dirtycow3` (`.build/dirtycow3.c`): CVE-2016-5195 con **dos hilos** en bucle
   cerrado (`madvise(MADV_DONTNEED)` + `write(/proc/self/mem)`) y verificacion
   por relectura. La version de un solo hilo NO funciona; 4.000 intentos tampoco,
   pero con la carrera y ~1 s si. Binario estatico ARM: `dist/dirtycow3_arm`.
2. Objetivo: `/system/bin/dumpstate` (50.516 B, 0755 root:shell, binario real, no
   symlink a toolbox).
3. Disparador: `setprop ctl.start dumpstate`. La tabla `control_perms` del
   binario `init` permite a **AID_SHELL** controlar `dumpstate` y `ril-daemon`.
4. `service dumpstate` no tiene `user` (root) y **no existe `type_transition`
   init -> dumpstate_exec**, asi que el proceso se queda en `u:r:init:s0`, que
   esta en `unconfineddomain` -> `allow unconfineddomain dev_type:blk_file
   write` (la eMMC es `type block_device, dev_type`).

Payloads: `dist/root_payload` / `root_payload2` (dd fijo) y `dist/root_exec`
(ejecuta `/data/local/tmp/cmd.sh` como root; ruta fija, ojo). Todo vive en RAM:
el primer reinicio devuelve `dumpstate` a su estado original.

Vectores **descartados** con datos, para no repetirlos:

- `persist.sys.*` / `ro.*`: el shell no puede escribirlas (tabla `property_perms`
  del init exige AID_SYSTEM; `getenforce` = Enforcing pero `shell` es
  `unconfineddomain`, el bloqueo es por uid).
- `service.adb.root` -> `restart adbd` solo existe en `init_charging.rc` y
  `lpm.rc`, que **no se importan** en arranque normal (cadena real: `init.rc` ->
  `init.pxa988.rc` -> `usb`/`tel`/`wifi`).
- `/sbin/adbd` no es accesible (`ls /sbin`: Permission denied), no se puede mmap.
- `core_pattern` = `core` (no pipe) -> el kernel no ejecuta `debuggerd` como root.
- `/data/local.prop` no existe en este `init` (sin string en el binario).
- `run-as` es `-rwxr-x--- root shell` (**sin setuid**): no sirve para escalar.
- `service console /system/bin/sh` depende de `ro.debuggable=1`, propiedad `ro.`.
- `umount` es symlink a `toolbox`: sobrescribirlo rompe todos los applets.
- `mainlog`/`radiolog` (logcat) corren como `user radio`, sin acceso a bloques.

Utilidad de analisis: `sepolicy.bin` y `property_contexts.txt` volcados del equipo
se consultan con `sesearch`/`seinfo` (setools) en el sandbox.

## Repositorio publicado

El trabajo vive en `https://github.com/Snat87-M/sm-t210-dirtycow-root` (publico,
MIT para scripts y docs). Landing en GitHub Pages desde `main:/docs`:
`https://snat87-m.github.io/sm-t210-dirtycow-root/`. Release `v1.0.0` con la
imagen TWRP, el zip de herramientas y `SHA256SUMS.txt` como assets.

Notas de proceso utiles para futuras sesiones:

- El `GITHUB_TOKEN` del entorno es un **token de instalacion de app**: solo ve los
  repos donde la app esta instalada y **no puede crear repos** (`Resource not
  accessible by integration`). Para crear/pushear hace falta el secreto `GH_PAT`
  (PAT clasico con scope `repo`). Los secretos se inyectan **al iniciar** la
  conversacion: si se anaden a mitad, no aparecen hasta la siguiente.
- La herramienta `create_pr` usa el token de app y da 404 en repos nuevos; en ese
  caso hay que abrir el PR por API con `GH_PAT`.
- Un PR desde una rama sin historia comun con `main` falla con 422: hay que
  `git rebase origin/main` (o crear `main` desde el mismo commit) antes.
- La vista previa social (1280x640) no se puede subir por API: se genera con
  `.build/make_social_preview.py` y se sube a mano en
  *Settings -> Social preview*.
