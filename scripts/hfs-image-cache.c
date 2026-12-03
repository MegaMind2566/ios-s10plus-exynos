/* Original bounded serial LRU. Never accepts an image or targets a device. */
#define _GNU_SOURCE
#include "hfs-image-cache.h"
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

_Static_assert(sizeof(off_t) >= 8, "image cache requires 64-bit offsets");
typedef struct {
    uint64_t number, age;
    size_t length;
    unsigned char *data;
    int valid, dirty;
} Page;
struct b2l_image_cache {
    int fd, busy;
    b2l_blob_error failed;
    struct stat identity;
    uint64_t clock;
    Page pages[B2L_IMAGE_CACHE_PAGES];
};
static int flags_ok(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    return flags >= 0 && (flags & O_ACCMODE) == O_RDWR && !(flags & (O_APPEND | O_PATH | O_DIRECT));
}
static int basic(const b2l_image_cache *cache, struct stat *now)
{
    return flags_ok(cache->fd) && fstat(cache->fd, now) == 0 && S_ISREG(now->st_mode) &&
        now->st_nlink == 1 && now->st_dev == cache->identity.st_dev &&
        now->st_ino == cache->identity.st_ino && now->st_size == cache->identity.st_size;
}
static int unchanged(const b2l_image_cache *cache)
{
    struct stat now;
    const struct stat *old = &cache->identity;
    return basic(cache, &now) && now.st_mtim.tv_sec == old->st_mtim.tv_sec &&
        now.st_mtim.tv_nsec == old->st_mtim.tv_nsec && now.st_ctim.tv_sec == old->st_ctim.tv_sec &&
        now.st_ctim.tv_nsec == old->st_ctim.tv_nsec;
}
b2l_blob_error b2l_image_cache_open(int fd, uint64_t expected, b2l_image_cache **output)
{
    if (!output || *output) return B2L_BLOB_ARGUMENT;
    if (!expected || expected > B2L_DATA_BLOB_MAX) return B2L_BLOB_RANGE;
    b2l_image_cache *cache = calloc(1, sizeof(*cache));
    if (!cache) return B2L_BLOB_MEMORY;
    cache->fd = fcntl(fd, F_DUPFD_CLOEXEC, 0);
    if (cache->fd < 0 || !flags_ok(cache->fd) || fstat(cache->fd, &cache->identity) ||
        !S_ISREG(cache->identity.st_mode) || cache->identity.st_nlink != 1 ||
        cache->identity.st_size < 0 || (uint64_t)cache->identity.st_size != expected) {
        if (cache->fd >= 0) close(cache->fd);
        free(cache);
        return B2L_BLOB_SOURCE;
    }
    *output = cache;
    return B2L_BLOB_OK;
}
static b2l_blob_error flush_page(b2l_image_cache *cache, Page *page)
{
    if (!page->dirty) return B2L_BLOB_OK;
    if (!unchanged(cache)) return B2L_BLOB_CHANGED;
    uint64_t at = page->number*B2L_IMAGE_CACHE_PAGE;
    if (pwrite(cache->fd, page->data, page->length, (off_t)at) != (ssize_t)page->length)
        return B2L_BLOB_SINK;
    struct stat now;
    if (!basic(cache, &now)) return B2L_BLOB_CHANGED;
    cache->identity = now;
    page->dirty = 0;
    return B2L_BLOB_OK;
}
static Page *page_for(b2l_image_cache *cache, uint64_t number, b2l_blob_error *error)
{
    if (cache->clock == UINT64_MAX) { *error = B2L_BLOB_RANGE; return NULL; }
    Page *victim = &cache->pages[0];
    for (unsigned i = 0; i < B2L_IMAGE_CACHE_PAGES; i++) {
        Page *page = &cache->pages[i];
        if (page->valid && page->number == number) { page->age = ++cache->clock; return page; }
        if (!page->valid || (victim->valid && page->age < victim->age)) victim = page;
    }
    *error = flush_page(cache, victim);
    if (*error != B2L_BLOB_OK) return NULL;
    if (!unchanged(cache)) { *error = B2L_BLOB_CHANGED; return NULL; }
    if (!victim->data) victim->data = malloc(B2L_IMAGE_CACHE_PAGE);
    if (!victim->data) { *error = B2L_BLOB_MEMORY; return NULL; }
    uint64_t at = number*B2L_IMAGE_CACHE_PAGE, remaining = (uint64_t)cache->identity.st_size-at;
    size_t length = remaining > B2L_IMAGE_CACHE_PAGE ? B2L_IMAGE_CACHE_PAGE : (size_t)remaining;
    if (pread(cache->fd, victim->data, length, (off_t)at) != (ssize_t)length) {
        *error = B2L_BLOB_READ; return NULL;
    }
    if (!unchanged(cache)) { *error = B2L_BLOB_CHANGED; return NULL; }
    victim->number = number; victim->length = length; victim->valid = 1;
    victim->dirty = 0; victim->age = ++cache->clock;
    return victim;
}
static b2l_blob_error transfer(b2l_image_cache *cache, uint64_t at, size_t length, void *data, int writing)
{
    if (!cache || cache->busy || (length && !data)) return B2L_BLOB_ARGUMENT;
    if (cache->failed != B2L_BLOB_OK) return cache->failed;
    uint64_t size = (uint64_t)cache->identity.st_size;
    if (at > size || length > size-at) return B2L_BLOB_RANGE;
    cache->busy = 1;
    b2l_blob_error error = B2L_BLOB_OK;
    unsigned char *buffer = data;
    while (length) {
        Page *page = page_for(cache, at/B2L_IMAGE_CACHE_PAGE, &error);
        if (!page) break;
        size_t within = (size_t)(at % B2L_IMAGE_CACHE_PAGE);
        size_t take = length < page->length-within ? length : page->length-within;
        if (writing) {
            memcpy(page->data+within, buffer, take);
            page->dirty = 1;
        } else memcpy(buffer, page->data+within, take);
        buffer += take; length -= take; at += take;
    }
    cache->busy = 0;
    if (error != B2L_BLOB_OK) cache->failed = error;
    return error;
}
b2l_blob_error b2l_image_cache_read(b2l_image_cache *cache, uint64_t at, size_t length, void *data)
{
    return transfer(cache, at, length, data, 0);
}
b2l_blob_error b2l_image_cache_write(b2l_image_cache *cache, uint64_t at, size_t length, const void *data)
{
    /* transfer's writing branch only reads the caller's buffer. */
    return transfer(cache, at, length, (void *)data, 1);
}
b2l_blob_error b2l_image_cache_flush(b2l_image_cache *cache)
{
    if (!cache || cache->busy) return B2L_BLOB_ARGUMENT;
    if (cache->failed != B2L_BLOB_OK) return cache->failed;
    cache->busy = 1;
    b2l_blob_error error = unchanged(cache) ? B2L_BLOB_OK : B2L_BLOB_CHANGED;
    for (unsigned i = 0; error == B2L_BLOB_OK && i < B2L_IMAGE_CACHE_PAGES; i++)
        error = flush_page(cache, &cache->pages[i]);
    if (error == B2L_BLOB_OK && fsync(cache->fd)) error = B2L_BLOB_SINK;
    struct stat now;
    if (error == B2L_BLOB_OK) {
        if (basic(cache, &now)) cache->identity = now; else error = B2L_BLOB_CHANGED;
    }
    cache->busy = 0;
    if (error != B2L_BLOB_OK) cache->failed = error;
    return error;
}
b2l_blob_error b2l_image_cache_close(b2l_image_cache **output)
{
    if (!output || (*output && (*output)->busy)) return B2L_BLOB_ARGUMENT;
    if (!*output) return B2L_BLOB_OK;
    b2l_image_cache *cache = *output;
    b2l_blob_error error = cache->failed == B2L_BLOB_OK ? B2L_BLOB_OK : B2L_BLOB_SINK;
    for (unsigned i = 0; i < B2L_IMAGE_CACHE_PAGES; i++) {
        if (cache->pages[i].dirty) error = B2L_BLOB_SINK;
        free(cache->pages[i].data);
    }
    if (close(cache->fd)) error = B2L_BLOB_SOURCE;
    free(cache); *output = NULL;
    return error;
}
