/* Original real-file LRU/boundary/error controls; no image/device fixtures. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hfs-image-cache.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "image cache control failed line %d: %s\n", __LINE__, #test); exit(1); \
} } while (0)
#define BYTES (UINT64_C(18)*B2L_IMAGE_CACHE_PAGE+37)
static int fail_read, fail_write, fail_page, fail_context, read_hook, write_hook;
void *__real_malloc(size_t);
void *__real_calloc(size_t, size_t);
ssize_t __real_pread(int, void *, size_t, off_t);
ssize_t __real___pread_chk(int, void *, size_t, off_t, size_t);
ssize_t __real_pwrite(int, const void *, size_t, off_t);
void *__wrap_malloc(size_t bytes)
{
    if (fail_page && bytes == B2L_IMAGE_CACHE_PAGE) { fail_page = 0; return NULL; }
    return __real_malloc(bytes);
}
void *__wrap_calloc(size_t count, size_t bytes)
{
    if (fail_context) { fail_context = 0; return NULL; }
    return __real_calloc(count, bytes);
}
ssize_t __wrap_pread(int fd, void *data, size_t length, off_t at)
{
    ssize_t got = __real_pread(fd, data, length, at);
    if (fail_read && got > 0) { read_hook++; return got-1; }
    return got;
}
ssize_t __wrap___pread_chk(int fd, void *data, size_t length, off_t at, size_t capacity)
{
    ssize_t got = __real___pread_chk(fd, data, length, at, capacity);
    if (fail_read && got > 0) { read_hook++; return got-1; }
    return got;
}
ssize_t __wrap_pwrite(int fd, const void *data, size_t length, off_t at)
{
    if (fail_write) { write_hook++; errno = EIO; return -1; }
    return __real_pwrite(fd, data, length, at);
}
static int fresh(const char *folder, const char *name)
{
    char path[4096];
    int length = snprintf(path, sizeof(path), "%s/%s", folder, name);
    REQUIRE(length > 0 && (size_t)length < sizeof(path));
    int fd = open(path, O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    REQUIRE(fd >= 0 && ftruncate(fd, (off_t)BYTES) == 0);
    return fd;
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 2);
    int fd = fresh(argv[1], "cache-positive.bin");
    b2l_image_cache *cache = NULL;
    int borrowed = dup(fd);
    REQUIRE(borrowed >= 0 && b2l_image_cache_open(borrowed, BYTES, &cache) == B2L_BLOB_OK && cache);
    REQUIRE(close(borrowed) == 0);
    REQUIRE(b2l_image_cache_open(fd, BYTES, &cache) == B2L_BLOB_ARGUMENT);
    unsigned char *expected = calloc(1, (size_t)BYTES), buffer[65536], crossing[34];
    REQUIRE(expected);
    memset(buffer, 0xa7, sizeof(buffer)); memset(crossing, 0x5c, sizeof(crossing));
    REQUIRE(b2l_image_cache_write(cache, 0, sizeof(buffer), buffer) == B2L_BLOB_OK);
    memcpy(expected, buffer, sizeof(buffer));
    REQUIRE(b2l_image_cache_write(cache, B2L_IMAGE_CACHE_PAGE-17, sizeof(crossing), crossing) == B2L_BLOB_OK);
    memcpy(expected+B2L_IMAGE_CACHE_PAGE-17, crossing, sizeof(crossing));
    for (unsigned i = 0; i <= 18; i++) {
        unsigned char value = (unsigned char)(i+1);
        uint64_t at = (uint64_t)i*B2L_IMAGE_CACHE_PAGE+3;
        REQUIRE(b2l_image_cache_write(cache, at, 1, &value) == B2L_BLOB_OK);
        expected[at] = value;
    }
    REQUIRE(b2l_image_cache_read(cache, BYTES-37, 37, buffer) == B2L_BLOB_OK &&
            !memcmp(buffer, expected+BYTES-37, 37));
    REQUIRE(b2l_image_cache_read(cache, BYTES, 0, NULL) == B2L_BLOB_OK);
    REQUIRE(b2l_image_cache_write(cache, BYTES, 0, NULL) == B2L_BLOB_OK);
    REQUIRE(b2l_image_cache_write(cache, BYTES, 1, buffer) == B2L_BLOB_RANGE);
    REQUIRE(b2l_image_cache_read(cache, UINT64_MAX, 1, buffer) == B2L_BLOB_RANGE);
    REQUIRE(b2l_image_cache_read(cache, 0, 1, NULL) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_image_cache_flush(cache) == B2L_BLOB_OK);
    REQUIRE(b2l_image_cache_close(&cache) == B2L_BLOB_OK && !cache);
    for (uint64_t at = 0; at < BYTES;) {
        size_t length = BYTES-at > sizeof(buffer) ? sizeof(buffer) : (size_t)(BYTES-at);
        REQUIRE(pread(fd, buffer, length, (off_t)at) == (ssize_t)length &&
                !memcmp(buffer, expected+(size_t)at, length));
        at += length;
    }
    free(expected);
    REQUIRE(close(fd) == 0 && b2l_image_cache_close(&cache) == B2L_BLOB_OK);
    fd = fresh(argv[1], "cache-refusals.bin");
    char readonly_path[4096];
    int path_length = snprintf(readonly_path, sizeof(readonly_path), "%s/cache-refusals.bin", argv[1]);
    REQUIRE(path_length > 0 && (size_t)path_length < sizeof(readonly_path));
    int readonly = open(readonly_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    REQUIRE(readonly >= 0 && b2l_image_cache_open(readonly, BYTES, &cache) == B2L_BLOB_SOURCE &&
            !cache && close(readonly) == 0);
    REQUIRE(b2l_image_cache_open(fd, BYTES-1, &cache) == B2L_BLOB_SOURCE && !cache);
    REQUIRE(b2l_image_cache_open(fd, B2L_DATA_BLOB_MAX+1, &cache) == B2L_BLOB_RANGE);
    REQUIRE(fcntl(fd, F_SETFL, O_APPEND) == 0);
    REQUIRE(b2l_image_cache_open(fd, BYTES, &cache) == B2L_BLOB_SOURCE && !cache);
    REQUIRE(fcntl(fd, F_SETFL, 0) == 0);
    fail_context = 1;
    REQUIRE(b2l_image_cache_open(fd, BYTES, &cache) == B2L_BLOB_MEMORY && !cache);
    REQUIRE(close(fd) == 0);
    int pipefd[2];
    REQUIRE(pipe(pipefd) == 0);
    REQUIRE(b2l_image_cache_open(pipefd[0], BYTES, &cache) == B2L_BLOB_SOURCE && !cache);
    REQUIRE(close(pipefd[0]) == 0 && close(pipefd[1]) == 0);
    const char *names[] = {"cache-read-fault.bin", "cache-write-fault.bin",
                           "cache-page-fault.bin", "cache-changed.bin", "cache-flags-changed.bin"};
    for (unsigned i = 0; i < 5; i++) {
        fd = fresh(argv[1], names[i]);
        REQUIRE(b2l_image_cache_open(fd, BYTES, &cache) == B2L_BLOB_OK);
        if (i == 0) {
            fail_read = 1;
            REQUIRE(b2l_image_cache_read(cache, 0, 1, buffer) == B2L_BLOB_READ && read_hook);
            fail_read = 0;
        } else if (i == 1) {
            REQUIRE(b2l_image_cache_write(cache, 0, 1, buffer) == B2L_BLOB_OK);
            fail_write = 1;
            REQUIRE(b2l_image_cache_flush(cache) == B2L_BLOB_SINK && write_hook);
            fail_write = 0;
        } else if (i == 2) {
            fail_page = 1;
            REQUIRE(b2l_image_cache_read(cache, 0, 1, buffer) == B2L_BLOB_MEMORY);
        } else if (i == 3) {
            REQUIRE(ftruncate(fd, (off_t)(BYTES+1)) == 0);
            REQUIRE(b2l_image_cache_read(cache, 0, 1, buffer) == B2L_BLOB_CHANGED);
        } else {
            REQUIRE(b2l_image_cache_write(cache, 0, 1, buffer) == B2L_BLOB_OK);
            REQUIRE(fcntl(fd, F_SETFL, O_APPEND) == 0);
            REQUIRE(b2l_image_cache_flush(cache) == B2L_BLOB_CHANGED);
            REQUIRE(fcntl(fd, F_SETFL, 0) == 0);
        }
        REQUIRE(b2l_image_cache_read(cache, 0, 1, buffer) != B2L_BLOB_OK);
        REQUIRE(b2l_image_cache_close(&cache) != B2L_BLOB_OK && !cache && close(fd) == 0);
    }
    fd = fresh(argv[1], "cache-dirty-close.bin");
    REQUIRE(b2l_image_cache_open(fd, BYTES, &cache) == B2L_BLOB_OK);
    REQUIRE(b2l_image_cache_write(cache, 0, 1, buffer) == B2L_BLOB_OK);
    REQUIRE(b2l_image_cache_close(&cache) == B2L_BLOB_SINK && !cache && close(fd) == 0);
    puts("{\"status\":\"BOUNDED_IMAGE_CACHE_CONTROLS_PASSED\"}");
    return 0;
}
