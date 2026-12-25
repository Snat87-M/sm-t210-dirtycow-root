/* Payload que init ejecuta como root: copia twrp.img a la particion RECOVERY
 * y deja un log con contexto SELinux, euid y resultado. Sin libc. */
#define SYS_exit     1
#define SYS_read     3
#define SYS_write    4
#define SYS_open     5
#define SYS_close    6
#define SYS_geteuid  49
#define SYS_fsync    118

static long sc3(long n, long a, long b, long c)
{
    register long r7 __asm__("r7") = n;
    register long r0 __asm__("r0") = a;
    register long r1 __asm__("r1") = b;
    register long r2 __asm__("r2") = c;
    __asm__ volatile("svc #0" : "+r"(r0) : "r"(r7), "r"(r1), "r"(r2) : "memory");
    return r0;
}

static char log[2048];
static int lp;

static void ps(const char *s) { while (*s && lp < 2000) log[lp++] = *s++; }
static void pn(long v)
{
    static const long P[10] = {1000000000L,100000000L,10000000L,1000000L,
                               100000L,10000L,1000L,100L,10L,1L};
    int i, started = 0;
    if (v < 0) { log[lp++] = '-'; v = -v; }
    if (v == 0) { log[lp++] = '0'; return; }
    for (i = 0; i < 10; i++) {
        int d = 0;
        while (v >= P[i]) { v -= P[i]; d++; }
        if (d || started) { log[lp++] = (char)('0' + d); started = 1; }
    }
}
static void pkey(const char *k, long v) { ps(k); pn(v); ps("\n"); }

void _start(void)
{
    char ctx[128];
    long n = 0;
    int c = (int)sc3(SYS_open, (long)"/proc/self/attr/current", 0, 0);
    if (c >= 0) {
        n = sc3(SYS_read, c, (long)ctx, 120);
        sc3(SYS_close, c, 0, 0);
        if (n < 0) n = 0;
    }
    ctx[n] = 0;
    ps("ctx="); ps(ctx);
    pkey("euid=", sc3(SYS_geteuid, 0, 0, 0));

    int in  = (int)sc3(SYS_open, (long)"/data/local/tmp/twrp.img", 0, 0);
    int out = (int)sc3(SYS_open, (long)"/dev/block/mmcblk0p10", 1, 0);
    pkey("img_fd=", in);
    pkey("p10_fd=", out);
    if (out < 0) {
        out = (int)sc3(SYS_open, (long)"/dev/block/platform/sdhci-pxav3.2/by-name/RECOVERY", 1, 0);
        pkey("byname_fd=", out);
    }

    long total = 0;
    if (in >= 0 && out >= 0) {
        static char buf[65536];
        long r;
        while ((r = sc3(SYS_read, in, (long)buf, 65536)) > 0) {
            long off = 0;
            while (off < r) {
                long w = sc3(SYS_write, out, (long)(buf + off), r - off);
                if (w <= 0) { pkey("write_err=", w); break; }
                off += w;
            }
            total += off;
            if (off < r) break;
        }
        sc3(SYS_fsync, out, 0, 0);
    }
    pkey("escritos=", total);
    ps("FIN\n");

    int lf = (int)sc3(SYS_open, (long)"/data/local/tmp/root.log", 577 /*O_WRONLY|O_CREAT|O_TRUNC*/, 0666);
    if (lf >= 0) {
        sc3(SYS_write, lf, (long)log, lp);
        sc3(SYS_close, lf, 0, 0);
    }
    sc3(SYS_exit, 0, 0, 0);
    for (;;) ;
}
