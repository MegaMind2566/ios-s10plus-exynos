/* Original adapter only for the pinned formatter's measured libc imports.
 * Bind one freshly owned regular image; preserve real __read_chk fortification.
 * No flash/device entry point, global preload configuration or implicit success. */
#define _GNU_SOURCE
#include "hfs-image-cache.h"
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

static b2l_image_cache *cache;
static struct stat identity;
static int target = -1, inside, failed;
static unsigned closed;
static uint64_t writes;
static const char *receipt_path;
static ssize_t (*real_pwrite)(int, const void *, size_t, off64_t);
static ssize_t (*real_checked_read)(int, void *, size_t, size_t);
static int (*real_close)(int);

static void refuse(void)
{
    static const char message[] = "bounded formatter cache refused or failed\n";
    inside = 1;
    if (cache) b2l_image_cache_close(&cache);
    ssize_t written = write(STDERR_FILENO, message, sizeof(message)-1);
    _Exit(written == (ssize_t)(sizeof(message)-1) ? 125 : 126);
}
static uint64_t number(const char *name)
{
    const char *text = getenv(name);
    if (!text || !*text) refuse();
    for (const char *p = text; *p; p++) if (*p < '0' || *p > '9') refuse();
    errno = 0;
    char *end = NULL;
    uintmax_t value = strtoumax(text, &end, 10);
    if (errno || !end || *end || value > UINT64_MAX) refuse();
    return (uint64_t)value;
}
static int bound(int fd)
{
    if (inside || !cache || fd < 3) return 0;
    if (fd == target) return 1;
    struct stat value;
    if (fstat(fd, &value) || value.st_dev != identity.st_dev || value.st_ino != identity.st_ino) return 0;
    int flags = fcntl(fd, F_GETFL);
    if (target >= 0 || flags < 0 || (flags & O_ACCMODE) == O_RDONLY ||
        (flags & (O_APPEND | O_PATH | O_DIRECT)) || value.st_size != identity.st_size) refuse();
    target = fd;
    return 1;
}
static int flush(void)
{
    inside = 1;
    b2l_blob_error error = b2l_image_cache_flush(cache);
    inside = 0;
    if (error != B2L_BLOB_OK) { failed = 1; errno = EIO; return -1; }
    return 0;
}
__attribute__((constructor)) static void start(void)
{
    real_pwrite = (ssize_t (*)(int, const void *, size_t, off64_t))dlsym(RTLD_NEXT, "pwrite64");
    real_checked_read = (ssize_t (*)(int, void *, size_t, size_t))dlsym(RTLD_NEXT, "__read_chk");
    real_close = (int (*)(int))dlsym(RTLD_NEXT, "close");
    if (!real_pwrite || !real_checked_read || !real_close) refuse();
    const char *path = getenv("B2L_HFS_IMAGE");
    receipt_path = getenv("B2L_HFS_CACHE_RECEIPT");
    uint64_t size = number("B2L_HFS_IMAGE_BYTES"), device = number("B2L_HFS_IMAGE_DEVICE");
    uint64_t inode = number("B2L_HFS_IMAGE_INODE");
    if (!path || path[0] != '/' || !receipt_path || receipt_path[0] != '/' ||
        size < UINT64_C(64) << 20 || size > B2L_DATA_BLOB_MAX) refuse();
    int fd = open(path, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0 || fstat(fd, &identity) || !S_ISREG(identity.st_mode) || identity.st_nlink != 1 ||
        identity.st_size < 0 || (uint64_t)identity.st_size != size ||
        (uint64_t)identity.st_dev != device || (uint64_t)identity.st_ino != inode) {
        if (fd >= 0) real_close(fd);
        refuse();
    }
    inside = 1;
    b2l_blob_error error = b2l_image_cache_open(fd, size, &cache);
    inside = 0;
    if (real_close(fd) || error != B2L_BLOB_OK) refuse();
}
ssize_t pwrite64(int fd, const void *data, size_t length, off64_t at)
{
    if (!real_pwrite) refuse();
    if (!bound(fd)) return real_pwrite(fd, data, length, at);
    if (failed || at < 0 || length > (size_t)SSIZE_MAX || writes == UINT64_MAX) refuse();
    inside = 1;
    b2l_blob_error error = b2l_image_cache_write(cache, (uint64_t)at, length, data);
    inside = 0;
    if (error != B2L_BLOB_OK) refuse();
    writes++;
    return (ssize_t)length;
}
ssize_t __read_chk(int fd, void *data, size_t length, size_t capacity)
{
    if (!real_checked_read) refuse();
    if (bound(fd) && flush()) refuse();
    /* Never emulate/remove the real checked-buffer predicate or its abort. */
    return real_checked_read(fd, data, length, capacity);
}
int close(int fd)
{
    if (!real_close) {
        real_close = (int (*)(int))dlsym(RTLD_NEXT, "close");
        if (!real_close) refuse();
    }
    int was_target = bound(fd);
    if (was_target && flush()) refuse();
    int result = real_close(fd);
    if (was_target) {
        if (result) refuse();
        target = -1; closed++;
    }
    return result;
}
__attribute__((destructor)) static void finish(void)
{
    if (!cache) return;
    if (flush()) failed = 1;
    inside = 1;
    if (b2l_image_cache_close(&cache) != B2L_BLOB_OK) failed = 1;
    inside = 0;
    if (failed || !writes || !closed) refuse();
    static const char receipt[] = "{\"status\":\"BOUNDED_FORMATTER_CACHE_FLUSHED\"}\n";
    int fd = open(receipt_path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0) refuse();
    int okay = write(fd, receipt, sizeof(receipt)-1) == (ssize_t)(sizeof(receipt)-1) && fsync(fd) == 0;
    if (real_close(fd) || !okay) refuse();
}
