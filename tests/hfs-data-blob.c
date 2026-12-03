/* Original native controls. Run only in a fresh owned private working directory.
 * Linker fault hooks apply only to this test binary, never the production reader. */
#define _GNU_SOURCE
#include "hfs-data-blob.h"
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "blob native control failed at line %d: %s\n", __LINE__, #test); \
    exit(1); \
} } while (0)
enum { NORMAL, SHORT_READ, READ_ERROR, ALLOCATION_ERROR, SOURCE_ALLOCATION_ERROR };
static int fault;
static int replacement_fd = -1;
static size_t largest_read, read_calls, malloc_calls;
ssize_t __real_pread(int fd, void *data, size_t size, off_t offset);
ssize_t __real___pread_chk(int fd, void *data, size_t size, off_t offset, size_t capacity);
void *__real_malloc(size_t size);
void *__real_calloc(size_t count, size_t size);
int __real_fcntl(int fd, int command, ...);
int __wrap_fcntl(int fd, int command, ...)
{
    if (command == F_GETFL) return __real_fcntl(fd, command);
    REQUIRE(command == F_DUPFD_CLOEXEC);
    va_list arguments; va_start(arguments, command);
    int minimum = va_arg(arguments, int); va_end(arguments);
    if (replacement_fd >= 0) {
        REQUIRE(dup2(replacement_fd, fd) == fd);
        replacement_fd = -1; /* Deterministically replace the borrowed fd at dup. */
    }
    return __real_fcntl(fd, command, minimum);
}
static int read_request(size_t size)
{
    REQUIRE(size > 0 && size <= B2L_DATA_CHUNK);
    if (size > largest_read) largest_read = size;
    read_calls++;
    if (fault == READ_ERROR) { errno = EIO; return 1; }
    return 0;
}
static ssize_t read_result(ssize_t value)
{
    return fault == SHORT_READ && value > 0 ? value-1 : value;
}
ssize_t __wrap_pread(int fd, void *data, size_t size, off_t offset)
{
    if (read_request(size)) return -1;
    return read_result(__real_pread(fd, data, size, offset));
}
/* Preserve the real glibc bound check; Ubuntu's fortified build emits this
 * symbol instead of pread. Never disable fortification to reach a test hook. */
ssize_t __wrap___pread_chk(int fd, void *data, size_t size, off_t offset, size_t capacity)
{
    if (read_request(size)) return -1;
    return read_result(__real___pread_chk(fd, data, size, offset, capacity));
}
void *__wrap_malloc(size_t size)
{
    malloc_calls++;
    return fault == ALLOCATION_ERROR ? NULL : __real_malloc(size);
}
void *__wrap_calloc(size_t count, size_t size)
{
    return fault == SOURCE_ALLOCATION_ERROR ? NULL : __real_calloc(count, size);
}
static void digest(const char *hex, unsigned char output[32])
{
    for (unsigned i = 0; i < 32; i++) {
        unsigned value;
        REQUIRE(sscanf(hex+2*i, "%2x", &value) == 1);
        output[i] = (unsigned char)value;
    }
}
static b2l_data_range abc(void)
{
    b2l_data_range value = {3, 3, {0}};
    digest("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", value.sha256);
    return value;
}
static int small_fixture(char path[40])
{
    strcpy(path, "ordinary-range-XXXXXX");
    int fd = mkstemp(path);
    REQUIRE(fd >= 0 && write(fd, "PADabctail", 10) == 10 && fsync(fd) == 0);
    return fd;
}
typedef struct { uint64_t bytes; unsigned calls; int refuse, truncate_fd; } Sink;
static int collect(void *context, uint64_t offset, const unsigned char *data, size_t size)
{
    Sink *sink = context;
    REQUIRE(offset == sink->bytes && size > 0 && size <= B2L_DATA_CHUNK);
    if (sink->refuse) return 1;
    if (sink->truncate_fd >= 0) REQUIRE(ftruncate(sink->truncate_fd, 0) == 0);
    if (size == 3) REQUIRE(!memcmp(data, "abc", 3));
    sink->bytes += size; sink->calls++;
    return 0;
}
static void geometry(void)
{
    REQUIRE(b2l_data_bounds(B2L_DATA_BLOB_MAX, B2L_DATA_BLOB_MAX-B2L_DATA_FILE_MAX,
                            B2L_DATA_FILE_MAX) == B2L_BLOB_OK);
    REQUIRE(b2l_data_bounds(B2L_DATA_BLOB_MAX, 0, B2L_DATA_FILE_MAX+1) == B2L_BLOB_RANGE);
    REQUIRE(b2l_data_bounds(B2L_DATA_BLOB_MAX+1, 0, 0) == B2L_BLOB_RANGE);
    REQUIRE(b2l_data_bounds(B2L_DATA_BLOB_MAX, B2L_DATA_BLOB_MAX-B2L_DATA_FILE_MAX+1,
                            B2L_DATA_FILE_MAX) == B2L_BLOB_RANGE);
    REQUIRE(b2l_data_bounds(10, 10, 0) == B2L_BLOB_OK);
    REQUIRE(b2l_data_bounds(10, 11, 0) == B2L_BLOB_RANGE);
    REQUIRE(b2l_data_bounds(10, UINT64_MAX, 1) == B2L_BLOB_RANGE);
    REQUIRE(b2l_data_bounds(10, 9, UINT64_MAX) == B2L_BLOB_RANGE);
}
static void source_contract(void)
{
    char path[40]; int writer = small_fixture(path), fd = open(path, O_RDONLY | O_CLOEXEC);
    b2l_data_blob *source = NULL;
    REQUIRE(fd >= 0 && b2l_data_blob_open(writer, 10, &source) == B2L_BLOB_SOURCE && !source);
    REQUIRE(b2l_data_blob_open(fd, 11, &source) == B2L_BLOB_SOURCE && !source);
    fault = SOURCE_ALLOCATION_ERROR;
    REQUIRE(b2l_data_blob_open(fd, 10, &source) == B2L_BLOB_MEMORY && !source);
    fault = NORMAL;
    REQUIRE(b2l_data_blob_open(fd, 10, &source) == B2L_BLOB_OK);
    REQUIRE(b2l_data_blob_open(fd, 10, &source) == B2L_BLOB_ARGUMENT);
    REQUIRE(close(fd) == 0); /* Owned duplicate must remain usable. */
    b2l_data_range range = abc();
    REQUIRE(b2l_data_blob_scan(source, &range, NULL, NULL) == B2L_BLOB_OK);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && !source);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK);
    REQUIRE(b2l_data_blob_open(-1, 10, &source) == B2L_BLOB_SOURCE && !source);
    int pathfd = open(path, O_PATH);
    REQUIRE(pathfd >= 0 && b2l_data_blob_open(pathfd, 10, &source) == B2L_BLOB_SOURCE && !source);
    REQUIRE(close(pathfd) == 0);
    int pipefd[2]; REQUIRE(pipe(pipefd) == 0);
    REQUIRE(b2l_data_blob_open(pipefd[0], 0, &source) == B2L_BLOB_SOURCE && !source);
    REQUIRE(close(pipefd[0]) == 0 && close(pipefd[1]) == 0 && close(writer) == 0);
    int directory = open(".", O_RDONLY | O_DIRECTORY);
    REQUIRE(directory >= 0 && b2l_data_blob_open(directory, 0, &source) == B2L_BLOB_SOURCE);
    REQUIRE(!source && close(directory) == 0);

    writer = small_fixture(path); fd = open(path, O_RDONLY);
    REQUIRE(fd >= 0);
    replacement_fd = writer;
    REQUIRE(b2l_data_blob_open(fd, 10, &source) == B2L_BLOB_SOURCE && !source);
    REQUIRE(replacement_fd == -1 && close(fd) == 0 && close(writer) == 0);
}
static void range_and_empty_digests(void)
{
    char path[40]; int writer = small_fixture(path), fd = open(path, O_RDONLY);
    b2l_data_blob *source = NULL; REQUIRE(b2l_data_blob_open(fd, 10, &source) == B2L_BLOB_OK);
    REQUIRE(lseek(fd, 7, SEEK_SET) == 7);
    Sink sink = {0, 0, 0, -1}; b2l_data_range range = abc();
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_OK);
    REQUIRE(sink.bytes == 3 && sink.calls == 1);
    REQUIRE(lseek(fd, 0, SEEK_CUR) == 7); /* pread must not move the borrowed cursor. */
    range.sha256[0] ^= 1; sink = (Sink){0, 0, 0, -1};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_DIGEST);
    range.offset = 11;
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_RANGE);
    REQUIRE(b2l_data_blob_scan(source, NULL, collect, &sink) == B2L_BLOB_ARGUMENT);
    REQUIRE(sink.bytes == 3); /* Partial emission is not successful acceptance. */
    range = (b2l_data_range){10, 0, {0}};
    digest("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", range.sha256);
    sink = (Sink){0, 0, 0, -1};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_OK && sink.calls == 0);
    range.sha256[0] ^= 1;
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_DIGEST);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && close(fd) == 0 && close(writer) == 0);
}
static void failures_before_acceptance(void)
{
    char path[40]; int writer = small_fixture(path), fd = open(path, O_RDONLY);
    b2l_data_blob *source = NULL; REQUIRE(b2l_data_blob_open(fd, 10, &source) == B2L_BLOB_OK);
    b2l_data_range range = abc();
    for (int mode = SHORT_READ; mode <= ALLOCATION_ERROR; mode++) {
        Sink sink = {0, 0, 0, -1}; fault = mode; read_calls = 0; malloc_calls = 0;
        b2l_blob_error result = b2l_data_blob_scan(source, &range, collect, &sink);
        fault = NORMAL;
        REQUIRE(read_calls == (mode == ALLOCATION_ERROR ? 0u : 1u));
        REQUIRE(malloc_calls > 0);
        REQUIRE(result == (mode == ALLOCATION_ERROR ? B2L_BLOB_MEMORY : B2L_BLOB_READ));
        REQUIRE(sink.calls == 0);
    }
    Sink sink = {0, 0, 1, -1};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_SINK);
    struct stat identity; REQUIRE(fstat(writer, &identity) == 0);
    struct timespec times[2] = {identity.st_atim, identity.st_mtim};
    times[1].tv_sec--;
    REQUIRE(futimens(writer, times) == 0);
    sink = (Sink){0, 0, 0, -1};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_CHANGED && sink.calls == 0);
    REQUIRE(ftruncate(writer, 0) == 0);
    sink = (Sink){0, 0, 0, -1};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_CHANGED && sink.calls == 0);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && close(fd) == 0 && close(writer) == 0);
}
typedef struct { b2l_data_blob **source; b2l_data_range *range; unsigned calls; } Reentry;
static int change_descriptor(void *context, uint64_t offset, const unsigned char *data, size_t size)
{
    Reentry *state = context;
    (void)offset; (void)data; (void)size;
    REQUIRE(b2l_data_blob_close(state->source) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_data_blob_scan(*state->source, state->range, NULL, NULL) == B2L_BLOB_ARGUMENT);
    *state->range = (b2l_data_range){UINT64_MAX, 0, {0}};
    state->calls++;
    return 0;
}
static void chunking_and_midstream_change(const char *large_sha256)
{
    char path[40] = "ordinary-range-large-XXXXXX"; int writer = mkstemp(path);
    unsigned char block[65536]; memset(block, 'a', sizeof(block));
    REQUIRE(writer >= 0);
    for (unsigned i = 0; i < 32; i++) REQUIRE(write(writer, block, sizeof(block)) == (ssize_t)sizeof(block));
    REQUIRE(write(writer, block, 31) == 31 && fsync(writer) == 0);
    int fd = open(path, O_RDONLY); b2l_data_blob *source = NULL;
    const uint64_t size = 2*B2L_DATA_CHUNK+31;
    REQUIRE(b2l_data_blob_open(fd, size, &source) == B2L_BLOB_OK);
    b2l_data_range range = {0, size, {0}}; digest(large_sha256, range.sha256);
    Sink sink = {0, 0, 0, -1};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_OK);
    REQUIRE(sink.bytes == size && sink.calls == 3 && largest_read == B2L_DATA_CHUNK);
    Reentry state = {&source, &range, 0};
    REQUIRE(b2l_data_blob_scan(source, &range, change_descriptor, &state) == B2L_BLOB_OK);
    REQUIRE(state.calls == 3 && range.offset == UINT64_MAX);
    range = (b2l_data_range){0, size, {0}}; digest(large_sha256, range.sha256);
    sink = (Sink){0, 0, 0, writer};
    REQUIRE(b2l_data_blob_scan(source, &range, collect, &sink) == B2L_BLOB_CHANGED);
    REQUIRE(sink.calls == 1 && sink.bytes == B2L_DATA_CHUNK);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && close(fd) == 0 && close(writer) == 0);
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 2 && strlen(argv[1]) == 64);
    geometry(); source_contract(); range_and_empty_digests();
    failures_before_acceptance(); chunking_and_midstream_change(argv[1]);
    puts("{\"status\":\"NATIVE_ORDINARY_BLOB_CONTROLS_PASSED\",\"control_groups\":5,"
         "\"filesystem_images_modified\":false,\"phone_access\":false}");
    return 0;
}
