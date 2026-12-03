/* Original host-only entry point: exclusive regular output, explicit source paths.
 * This is not a flasher; successful writing still needs independent readback. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <inttypes.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hfs-root-writer.h"
#include "hfs-image-cache.h"

char endianness;
typedef struct { int fd; uint64_t bytes; b2l_image_cache *cache; } Image;
static int image_read(io_func *io, off_t at, size_t length, void *data)
{
    Image *image = io->data;
    return at >= 0 && (uint64_t)at <= image->bytes && length <= image->bytes-(uint64_t)at &&
        b2l_image_cache_read(image->cache, (uint64_t)at, length, data) == B2L_BLOB_OK;
}
static int image_write(io_func *io, off_t at, size_t length, void *data)
{
    Image *image = io->data;
    return at >= 0 && (uint64_t)at <= image->bytes && length <= image->bytes-(uint64_t)at &&
        b2l_image_cache_write(image->cache, (uint64_t)at, length, data) == B2L_BLOB_OK;
}
static void image_close(io_func *io) { (void)io; }
static int open_source(const char *path, uint64_t maximum, b2l_data_blob **out, uint64_t *size)
{
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    struct stat identity;
    int okay = fd >= 0 && fstat(fd, &identity) == 0 && S_ISREG(identity.st_mode) &&
        identity.st_size >= 0 && (uint64_t)identity.st_size <= maximum;
    if (okay) {
        *size = (uint64_t)identity.st_size;
        okay = b2l_data_blob_open(fd, *size, out) == B2L_BLOB_OK;
    }
    if (fd >= 0 && close(fd) != 0) okay = 0;
    return okay;
}
static int clone(const char *input, const char *output, Image *image)
{
    int in = open(input, O_RDONLY | O_CLOEXEC | O_NOFOLLOW), status = 0;
    struct stat identity, after;
    unsigned char *data = NULL;
    if (in < 0 || fstat(in, &identity) || !S_ISREG(identity.st_mode) ||
        identity.st_size < (off_t)(UINT64_C(64) << 20) ||
        (uint64_t)identity.st_size > B2L_DATA_BLOB_MAX) goto done;
    image->bytes = (uint64_t)identity.st_size;
    image->fd = open(output, O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (image->fd < 0) { status = 2; goto done; }
    if (ftruncate(image->fd, identity.st_size)) goto done;
    data = malloc(B2L_DATA_CHUNK);
    if (!data) goto done;
    for (uint64_t at = 0; at < image->bytes;) {
        size_t length = image->bytes-at > B2L_DATA_CHUNK ? B2L_DATA_CHUNK : (size_t)(image->bytes-at);
        if (pread(in, data, length, (off_t)at) != (ssize_t)length) goto done;
        size_t nonzero = 0;
        while (nonzero < length && !data[nonzero]) nonzero++;
        if (nonzero != length && pwrite(image->fd, data, length, (off_t)at) != (ssize_t)length) goto done;
        at += length;
    }
    if (fstat(in, &after) || after.st_dev != identity.st_dev || after.st_ino != identity.st_ino ||
        after.st_size != identity.st_size ||
        after.st_mtim.tv_sec != identity.st_mtim.tv_sec || after.st_mtim.tv_nsec != identity.st_mtim.tv_nsec ||
        after.st_ctim.tv_sec != identity.st_ctim.tv_sec || after.st_ctim.tv_nsec != identity.st_ctim.tv_nsec ||
        fsync(image->fd)) goto done;
    status = 1;
done:
    free(data);
    if (in >= 0 && close(in) != 0) status = 0;
    return status;
}
static int write_ids(const char *path, const b2l_hfs_root_result *result)
{
    int fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600), okay = 0;
    if (fd < 0) return 0;
    unsigned char buffer[4096] = {'B','2','L','C','N','I','D','1'};
    for (unsigned j = 0; j < 4; j++) buffer[8+j] = (unsigned char)(result->nodes >> (24-8*j));
    if (write(fd, buffer, 12) != 12) goto done;
    for (uint32_t at = 0; at < result->nodes;) {
        uint32_t count = result->nodes-at > 1024 ? 1024 : result->nodes-at;
        for (uint32_t i = 0; i < count; i++)
            for (unsigned j = 0; j < 4; j++)
                buffer[4*i+j] = (unsigned char)(result->cnids[at+i] >> (24-8*j));
        if (write(fd, buffer, (size_t)count*4) != (ssize_t)count*4) goto done;
        at += count;
    }
    okay = fsync(fd) == 0;
done:
    if (close(fd)) okay = 0;
    return okay;
}
int main(int argc, char **argv)
{
    if (argc != 11 || strlen(argv[3]) != 64) return 1;
    b2l_data_range whole = {0, 0, {0}};
    for (unsigned i = 0; i < 64; i++) {
        char ch = argv[3][i];
        if (!((ch >= '0' && ch <= '9') || (ch >= 'a' && ch <= 'f'))) return 1;
        unsigned value = ch <= '9' ? (unsigned)(ch-'0') : (unsigned)(ch-'a'+10);
        whole.sha256[i/2] |= (unsigned char)(value << (i%2 ? 0 : 4));
    }
    uint16_t order = 1;
    endianness = *(unsigned char *)&order ? IS_LITTLE_ENDIAN : IS_BIG_ENDIAN;
    b2l_data_blob *program = NULL, *sources[5] = {0};
    uint64_t sizes[5] = {0};
    Image image = {-1, 0, NULL};
    io_func io = {&image, image_read, image_write, image_close};
    Volume *volume = NULL;
    b2l_hfs_root_result result = {0};
    int status = 1;
    if (!open_source(argv[2], UINT64_C(128) << 20, &program, &whole.length)) goto done;
    for (unsigned i = 0; i < 5; i++)
        if (!open_source(argv[4+i], B2L_DATA_BLOB_MAX, &sources[i], &sizes[i])) goto done;
    int cloned = clone(argv[1], argv[9], &image);
    if (cloned == 2) { status = 2; goto done; }
    if (!cloned) goto done;
    if (b2l_image_cache_open(image.fd, image.bytes, &image.cache) != B2L_BLOB_OK) goto done;
    volume = openVolume(&io);
    if (!volume || b2l_hfs_root_apply(volume, program, &whole, sources, sizes, &result) != B2L_BLOB_OK)
        goto done;
    closeVolume(volume); volume = NULL;
    if (b2l_image_cache_flush(image.cache) != B2L_BLOB_OK ||
        fsync(image.fd) || !write_ids(argv[10], &result)) goto done;
    printf("{\"status\":\"NATIVE_ROOT_WRITTEN_READBACK_PENDING\",\"nodes\":%u,"
           "\"unique_regular_files\":%u,\"hardlink_aliases\":%u,"
           "\"resource_bytes\":%" PRIu64 "}\n",
           result.nodes, result.regular_files, result.hardlink_aliases, result.resource_bytes);
    status = 0;
done:
    if (volume) closeVolume(volume);
    if (b2l_image_cache_close(&image.cache) != B2L_BLOB_OK) status = 1;
    free(result.cnids);
    if (b2l_data_blob_close(&program) != B2L_BLOB_OK) status = 1;
    for (unsigned i = 0; i < 5; i++)
        if (b2l_data_blob_close(&sources[i]) != B2L_BLOB_OK) status = 1;
    if (image.fd >= 0 && close(image.fd)) status = 1;
    if (status) fprintf(stderr, "native root output unaccepted (status %d)\n", status);
    return status;
}
