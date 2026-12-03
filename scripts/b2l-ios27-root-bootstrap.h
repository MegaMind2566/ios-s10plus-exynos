/* Original mounted-HFS read-only admission for preinstalled owned bootstrap
 * files. Included only by the explicit experimental-root preparation profile.
 * Does not publish files, invoke migration or authenticate an Apple signature. */
#ifndef B2L_IOS27_ROOT_BOOTSTRAP_H
#define B2L_IOS27_ROOT_BOOTSTRAP_H
#ifndef B2L_BOOT27_VFS_HOST_TEST
#include <pexpert/pexpert.h>
#include <kern/kalloc.h>
#endif
#include "b2l-bootstrap27-core.h"
#include "b2l-ios27-bootstrap-pins.h"

static int b2l_apps_cache_ready;
int b2l_apps_cache_is_ready(void) { return b2l_apps_cache_ready; }
static const char *const b2l_boot27_paths[3] = {
    "/usr/local/libexec/b2l-ios27-runtime-diagnostic",
    "/System/Library/LaunchDaemons/dev.b2l.ios27-runtime-diagnostic.plist",
    "/private/var/db/b2l-ios27-launchd-cache.plist"
};
typedef struct {
    vfs_context_t context;
    vnode_t opened;
    unsigned role;
} b2l_boot27_vfs;

static int b2l_boot27_vfs_stamp(b2l_boot27_vfs *io, b2l_boot27_stamp *stamp)
{
    struct vnode_attr va;
    VATTR_INIT(&va);
    VATTR_WANTED(&va, va_uid); VATTR_WANTED(&va, va_gid); VATTR_WANTED(&va, va_mode);
    VATTR_WANTED(&va, va_nlink); VATTR_WANTED(&va, va_data_size); VATTR_WANTED(&va, va_fileid);
    VATTR_WANTED(&va, va_modify_time); VATTR_WANTED(&va, va_change_time);
    int error = vnode_getattr(io->opened, &va, io->context);
    if (error) return error;
    if (!VATTR_IS_SUPPORTED(&va, va_uid) || !VATTR_IS_SUPPORTED(&va, va_gid) ||
        !VATTR_IS_SUPPORTED(&va, va_mode) || !VATTR_IS_SUPPORTED(&va, va_nlink) ||
        !VATTR_IS_SUPPORTED(&va, va_data_size) || !VATTR_IS_SUPPORTED(&va, va_fileid) ||
        !VATTR_IS_SUPPORTED(&va, va_modify_time) || !VATTR_IS_SUPPORTED(&va, va_change_time) ||
        va.va_nlink > UINT32_MAX || va.va_data_size < 0 ||
        va.va_modify_time.tv_sec < 0 || va.va_change_time.tv_sec < 0 ||
        va.va_modify_time.tv_nsec < 0 || va.va_modify_time.tv_nsec >= 1000000000 ||
        va.va_change_time.tv_nsec < 0 || va.va_change_time.tv_nsec >= 1000000000) return EINVAL;
    stamp->regular = root_type(io->opened, VREG) ? 1u : 0u;
    stamp->uid = va.va_uid; stamp->gid = va.va_gid;
    stamp->mode = (uint32_t)(va.va_mode & 07777); stamp->links = (uint32_t)va.va_nlink;
    stamp->bytes = (uint64_t)va.va_data_size; stamp->file_id = va.va_fileid;
    stamp->mtime_sec = (uint64_t)va.va_modify_time.tv_sec;
    stamp->mtime_nsec = (uint64_t)va.va_modify_time.tv_nsec;
    stamp->ctime_sec = (uint64_t)va.va_change_time.tv_sec;
    stamp->ctime_nsec = (uint64_t)va.va_change_time.tv_nsec;
    return 0;
}
static int b2l_boot27_vfs_begin(void *context, unsigned role, b2l_boot27_stamp *stamp)
{
    b2l_boot27_vfs *io = context;
    if (role >= 3 || io->opened) return EINVAL;
    io->role = role;
    int error = vnode_lookup(b2l_boot27_paths[role], VNODE_LOOKUP_NOFOLLOW_ANY, &io->opened, io->context);
    if (!error) error = b2l_boot27_vfs_stamp(io, stamp);
    if (error && io->opened) { vnode_put(io->opened); io->opened = NULL; }
    return error;
}
static int b2l_boot27_vfs_read(void *context, unsigned role, uint64_t at, void *data, size_t length)
{
    b2l_boot27_vfs *io = context;
    if (!io->opened || role >= 3 || role != io->role || !length || length > 4096 ||
        at > b2l_boot27_pins[role].bytes || length > b2l_boot27_pins[role].bytes-at) return EINVAL;
    int remaining = 0;
    int error = vn_rdwr(UIO_READ, io->opened, data, (int)length, (off_t)at, UIO_SYSSPACE,
                        0, kauth_cred_get(), &remaining, current_proc());
    return error ? error : remaining ? EIO : 0;
}
static int b2l_boot27_vfs_end(void *context, unsigned role, b2l_boot27_stamp *stamp)
{
    b2l_boot27_vfs *io = context;
    if (!io->opened || role != io->role) return EINVAL;
    int error = b2l_boot27_vfs_stamp(io, stamp);
    vnode_put(io->opened); io->opened = NULL;
    return error;
}
static void b2l_userspace_before_init(void)
{
    b2l_apps_cache_ready = 0;
    int enabled = 0, diagnostic = 0;
    PE_parse_boot_argn("b2l_userspace_bootstrap", &enabled, sizeof(enabled));
    PE_parse_boot_argn("b2l_ios27_diagnostics", &diagnostic, sizeof(diagnostic));
    if (enabled != 1 || diagnostic != 1 || !b2l_amfi_active() || !rootvnode ||
        vfs_isrdonly(vnode_mount(rootvnode)) ||
        strcmp(vfs_statfs(vnode_mount(rootvnode))->f_fstypename, "hfs")) return;
    unsigned char *scratch = kalloc_data(4096, Z_WAITOK);
    int error = ENOMEM;
    if (scratch) {
        b2l_boot27_vfs mounted = {vfs_context_current(), NULL, 0};
        b2l_boot27_io io = {&mounted, b2l_boot27_vfs_begin, b2l_boot27_vfs_read, b2l_boot27_vfs_end};
        error = b2l_boot27_verify(&io, b2l_boot27_pins, scratch, 4096);
        kfree_data(scratch, 4096);
    }
    b2l_apps_cache_ready = error == B2L_BOOT27_OK;
    printf("B2L IOS27: preinstalled diagnostic/cache check=%d ready=%d; no migration\n",
           error, b2l_apps_cache_ready);
}
#endif
