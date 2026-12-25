/* setprop2 <nombre> <valor> - cliente directo de property_service (Android 4.4).
 * Sirve cuando toolbox quedo inutilizable (umount -> toolbox). */
#define SYS_exit    1
#define SYS_write   4
#define SYS_socket  281
#define SYS_connect 283

static long sc3(long n, long a, long b, long c)
{
    register long r7 __asm__("r7") = n;
    register long r0 __asm__("r0") = a;
    register long r1 __asm__("r1") = b;
    register long r2 __asm__("r2") = c;
    __asm__ volatile("svc #0" : "+r"(r0) : "r"(r7), "r"(r1), "r"(r2) : "memory");
    return r0;
}

struct prop_msg { unsigned cmd; char name[32]; char value[92]; };
struct sockaddr_un_t { unsigned short sun_family; char sun_path[108]; };

int real_main(int argc, char **argv)
{
    if (argc < 3) return 2;
    static struct sockaddr_un_t sa;
    static struct prop_msg msg;
    const char *path = "/dev/socket/property_service";
    int i = 0;

    sa.sun_family = 1; /* AF_UNIX */
    while (path[i]) { sa.sun_path[i] = path[i]; i++; }
    sa.sun_path[i] = 0;

    msg.cmd = 1; /* PROP_MSG_SETPROP */
    for (i = 0; argv[1][i] && i < 31; i++) msg.name[i] = argv[1][i];
    msg.name[i] = 0;
    for (i = 0; argv[2][i] && i < 91; i++) msg.value[i] = argv[2][i];
    msg.value[i] = 0;

    int s = (int)sc3(SYS_socket, 1, 1, 0);
    if (s < 0) return 3;
    if (sc3(SYS_connect, s, (long)&sa, sizeof(sa)) < 0) return 4;
    long r = sc3(SYS_write, s, (long)&msg, sizeof(msg));
    if (r != (long)sizeof(msg)) return 5;
    return 0;
}

__attribute__((naked)) void _start(void)
{
    __asm__ volatile("ldr r0, [sp]\n\t"
                     "add r1, sp, #4\n\t"
                     "bl real_main\n\t"
                     "mov r7, #1\n\t"
                     "svc #0\n\t");
}
