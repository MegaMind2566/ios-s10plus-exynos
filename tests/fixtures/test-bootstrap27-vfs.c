/* Original real-file host VFS-adapter control. Kernel types/metadata below are
 * explicit test doubles, never a kernel runtime or a usable device driver. */
#define _GNU_SOURCE
#define B2L_BOOT27_VFS_HOST_TEST 1
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "CacheCore.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "bootstrap VFS control failed line %d: %s\n", __LINE__, #test); exit(1); \
} } while (0)
typedef struct { char f_fstypename[16]; } HostStatfs;
typedef struct { int readonly; HostStatfs stat; } HostMount;
typedef struct { int fd, regular, samples; HostMount *mount; } HostVnode;
typedef HostVnode *vnode_t;
typedef void *vfs_context_t;
enum { VREG = 1, VDIR, VNODE_LOOKUP_NOFOLLOW_ANY, UIO_READ, UIO_SYSSPACE, Z_WAITOK };
enum {
    GOOD, BAD_UID, BAD_GID, BAD_MODE, BAD_LINKS, LARGE_LINKS, BAD_SIZE, BAD_ID, BAD_TYPE,
    WRONG_MOUNT, BAD_TIME, BAD_NANOSECONDS, OPEN_ERROR, PARTIAL_OPEN_ERROR, ATTR_ERROR,
    END_ATTR_ERROR, SHORT_READ, READ_ERROR, HASH_ERROR, CHANGED_AFTER_READ, ALLOCATION_ERROR
};
static int fault, bootstrap = 1, diagnostic = 1, development = 1, live_handles;
static unsigned short_reads, puts_count;
static HostMount root_mount = {0, {"hfs"}}, other_mount = {0, {"hfs"}};
static HostVnode root_node = {-1, 0, 0, &root_mount};
static vnode_t rootvnode = &root_node;
static char files[3][4096];
struct vnode_attr {
    uint64_t wanted, supported, va_nlink, va_fileid;
    uid_t va_uid; gid_t va_gid; mode_t va_mode; off_t va_data_size;
    struct timespec va_modify_time, va_change_time;
};
#define BIT_va_uid 1u
#define BIT_va_gid 2u
#define BIT_va_mode 4u
#define BIT_va_nlink 8u
#define BIT_va_data_size 16u
#define BIT_va_fileid 32u
#define BIT_va_modify_time 64u
#define BIT_va_change_time 128u
#define VATTR_INIT(v) memset((v), 0, sizeof(*(v)))
#define VATTR_WANTED(v, name) ((v)->wanted |= BIT_##name)
#define VATTR_IS_SUPPORTED(v, name) (((v)->supported & BIT_##name) != 0)
static uint64_t unsupported;
static int root_type(vnode_t node, int type)
{
    return node && (node->regular ? VREG : VDIR) == type && node->mount == rootvnode->mount;
}
static HostMount *vnode_mount(vnode_t node) { return node->mount; }
static int vfs_isrdonly(HostMount *mount) { return mount->readonly; }
static HostStatfs *vfs_statfs(HostMount *mount) { return &mount->stat; }
static vfs_context_t vfs_context_current(void) { return &root_mount; }
static int b2l_amfi_active(void) { return development; }
static int PE_parse_boot_argn(const char *name, void *value, size_t length)
{
    REQUIRE(length == sizeof(int));
    if (!strcmp(name, "b2l_userspace_bootstrap")) *(int *)value = bootstrap;
    else if (!strcmp(name, "b2l_ios27_diagnostics")) *(int *)value = diagnostic;
    else return 0;
    return 1;
}
static void *kalloc_data(size_t length, int flags)
{
    REQUIRE(length == 4096 && flags == Z_WAITOK);
    return fault == ALLOCATION_ERROR ? NULL : malloc(length);
}
static void kfree_data(void *data, size_t length) { REQUIRE(length == 4096); free(data); }
static int vnode_lookup(const char *path, int flags, vnode_t *result, vfs_context_t context)
{
    static const char *const paths[] = {
        "/usr/local/libexec/b2l-ios27-runtime-diagnostic",
        "/System/Library/LaunchDaemons/dev.b2l.ios27-runtime-diagnostic.plist",
        "/private/var/db/b2l-ios27-launchd-cache.plist"
    };
    REQUIRE(context && flags == VNODE_LOOKUP_NOFOLLOW_ANY && !*result);
    if (fault == OPEN_ERROR) return EACCES;
    unsigned role = 0;
    while (role < 3 && strcmp(path, paths[role])) role++;
    REQUIRE(role < 3);
    HostVnode *node = calloc(1, sizeof(*node));
    REQUIRE(node);
    node->fd = open(files[role], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    REQUIRE(node->fd >= 0);
    node->regular = fault != BAD_TYPE;
    node->mount = fault == WRONG_MOUNT ? &other_mount : &root_mount;
    *result = node; live_handles++;
    return fault == PARTIAL_OPEN_ERROR ? EIO : 0;
}
static int vnode_put(vnode_t node)
{
    REQUIRE(node && node != &root_node && live_handles > 0 && close(node->fd) == 0);
    free(node); live_handles--; puts_count++;
    return 0;
}
static int vnode_getattr(vnode_t node, struct vnode_attr *value, vfs_context_t context)
{
    REQUIRE(context && node && value->wanted == 255);
    node->samples++;
    if (fault == ATTR_ERROR || (fault == END_ATTR_ERROR && node->samples > 1)) return EIO;
    struct stat s;
    REQUIRE(fstat(node->fd, &s) == 0);
    value->supported = value->wanted & ~unsupported;
    value->va_uid = fault == BAD_UID ? 1u : 0u; value->va_gid = fault == BAD_GID ? 1u : 0u;
    value->va_mode = (mode_t)(S_IFREG | (s.st_size == 8193 ? 0755 : 0644));
    if (fault == BAD_MODE) value->va_mode |= 0002;
    value->va_nlink = fault == LARGE_LINKS ? (UINT64_C(1) << 32)+1 : fault == BAD_LINKS ? 2 : 1;
    value->va_data_size = s.st_size+(fault == BAD_SIZE);
    value->va_fileid = fault == BAD_ID ? 0 : (uint64_t)s.st_ino;
    value->va_modify_time = s.st_mtim; value->va_change_time = s.st_ctim;
    if (fault == BAD_TIME) value->va_modify_time.tv_sec = -1;
    if (fault == BAD_NANOSECONDS) value->va_change_time.tv_nsec = 1000000000;
    if (fault == CHANGED_AFTER_READ && node->samples > 1) value->va_change_time.tv_sec++;
    return 0;
}
static int kauth_cred_get(void) { return 0; }
static int current_proc(void) { return 0; }
static int vn_rdwr(int direction, vnode_t node, void *data, int length, off_t at, int space,
                   int flags, int credential, int *remaining, int process)
{
    REQUIRE(direction == UIO_READ && space == UIO_SYSSPACE && !flags && !credential && !process);
    REQUIRE(node && 0 < length && length <= 4096);
    if (fault == READ_ERROR) return EIO;
    size_t take = (size_t)length-(fault == SHORT_READ ? 1u : 0u);
    ssize_t got = pread(node->fd, data, take, at);
    REQUIRE(got >= 0 && got <= length);
    *remaining = length-(int)got;
    if (fault == SHORT_READ) short_reads++;
    if (fault == HASH_ERROR && got) ((unsigned char *)data)[0] ^= 1;
    return 0;
}
#include "b2l-ios27-root-bootstrap.h"

static void refuses(void)
{
    b2l_userspace_before_init();
    REQUIRE(!b2l_apps_cache_is_ready() && !live_handles);
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 2);
    unsigned char data[12289];
    for (unsigned role = 0; role < 3; role++) {
        int length = snprintf(files[role], sizeof(files[role]), "%s/value-%u.bin", argv[1], role);
        REQUIRE(length > 0 && (size_t)length < sizeof(files[role]));
        int fd = open(files[role], O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
        REQUIRE(fd >= 0);
        size_t bytes = (size_t)b2l_boot27_pins[role].bytes;
        if (role == 1) memcpy(data, "abc", 3); else memset(data, role ? 'b' : 'a', bytes);
        REQUIRE(write(fd, data, bytes) == (ssize_t)bytes && fsync(fd) == 0 && close(fd) == 0);
    }
    b2l_userspace_before_init();
    REQUIRE(b2l_apps_cache_is_ready() && !live_handles && puts_count == 3);
    for (fault = BAD_UID; fault <= ALLOCATION_ERROR; fault++) refuses();
    fault = GOOD;
    REQUIRE(short_reads);
    for (unsigned bit = 0; bit < 8; bit++) { unsupported = UINT64_C(1) << bit; refuses(); }
    unsupported = 0;
    bootstrap = 0; refuses(); bootstrap = 2; refuses(); bootstrap = 1;
    diagnostic = 0; refuses(); diagnostic = 2; refuses(); diagnostic = 1;
    development = 0; refuses(); development = 1;
    root_mount.readonly = 1; refuses(); root_mount.readonly = 0;
    strcpy(root_mount.stat.f_fstypename, "apfs"); refuses();
    strcpy(root_mount.stat.f_fstypename, "hfs");
    rootvnode = NULL; refuses(); rootvnode = &root_node;
    b2l_userspace_before_init();
    REQUIRE(b2l_apps_cache_is_ready() && !live_handles);
    puts("{\"status\":\"BOOTSTRAP27_VFS_ADAPTER_HOST_CONTROLS_PASSED_NOT_XNU_RUNTIME\"}");
    return 0;
}
