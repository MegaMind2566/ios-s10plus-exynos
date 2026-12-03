/* Original ordinary-data range scanner; OpenSSL EVP 3.0 return/cleanup contract:
 * https://docs.openssl.org/3.0/man3/EVP_DigestInit/
 * No library-private HFS API, path traversal, decompression or image mutation. */
#define _GNU_SOURCE
#include "hfs-data-blob.h"
#include <fcntl.h>
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

_Static_assert(sizeof(off_t) >= 8, "ordinary-data reader requires 64-bit file offsets");

struct b2l_data_blob {
    int fd, busy;
    struct stat identity;
};

b2l_blob_error b2l_data_bounds(uint64_t blob_bytes, uint64_t offset, uint64_t length)
{
    if (blob_bytes > B2L_DATA_BLOB_MAX || length > B2L_DATA_FILE_MAX ||
        offset > blob_bytes || length > blob_bytes-offset) return B2L_BLOB_RANGE;
    return B2L_BLOB_OK;
}

static int unchanged(const b2l_data_blob *source)
{
    struct stat now;
    const struct stat *old = &source->identity;
    return fstat(source->fd, &now) == 0 && S_ISREG(now.st_mode) &&
        now.st_dev == old->st_dev && now.st_ino == old->st_ino && now.st_size == old->st_size &&
        now.st_mtim.tv_sec == old->st_mtim.tv_sec && now.st_mtim.tv_nsec == old->st_mtim.tv_nsec &&
        now.st_ctim.tv_sec == old->st_ctim.tv_sec && now.st_ctim.tv_nsec == old->st_ctim.tv_nsec;
}

b2l_blob_error b2l_data_blob_open(int fd, uint64_t expected_bytes, b2l_data_blob **output)
{
    if (!output || *output) return B2L_BLOB_ARGUMENT;
    if (expected_bytes > B2L_DATA_BLOB_MAX) return B2L_BLOB_RANGE;
    b2l_data_blob *source = calloc(1, sizeof(*source));
    if (!source) return B2L_BLOB_MEMORY;
    source->fd = fcntl(fd, F_DUPFD_CLOEXEC, 0);
    /* Check the owned descriptor, not a borrowed number that could be reused. */
    int flags = source->fd < 0 ? -1 : fcntl(source->fd, F_GETFL);
    if (flags < 0 || (flags & O_ACCMODE) != O_RDONLY || (flags & O_PATH) ||
        fstat(source->fd, &source->identity) ||
        !S_ISREG(source->identity.st_mode) || source->identity.st_size < 0 ||
        (uint64_t)source->identity.st_size != expected_bytes) {
        if (source->fd >= 0) close(source->fd);
        free(source);
        return B2L_BLOB_SOURCE;
    }
    *output = source;
    return B2L_BLOB_OK;
}

b2l_blob_error b2l_data_blob_scan(b2l_data_blob *source, const b2l_data_range *range,
                                  b2l_blob_sink sink, void *context)
{
    if (!source || !range || source->busy) return B2L_BLOB_ARGUMENT;
    const b2l_data_range request = *range; /* A callback cannot change the active range. */
    b2l_blob_error error = b2l_data_bounds((uint64_t)source->identity.st_size,
                                         request.offset, request.length);
    if (error != B2L_BLOB_OK) return error;
    if (!unchanged(source)) return B2L_BLOB_CHANGED;
    source->busy = 1;
    EVP_MD_CTX *digest = NULL;
    unsigned char *buffer = malloc(B2L_DATA_CHUNK);
    if (!buffer) { error = B2L_BLOB_MEMORY; goto done; }
    digest = EVP_MD_CTX_new();
    error = B2L_BLOB_DIGEST;
    if (!digest || EVP_DigestInit_ex(digest, EVP_sha256(), NULL) != 1) goto done;
    for (uint64_t position = 0; position < request.length;) {
        size_t length = request.length-position > B2L_DATA_CHUNK ?
            B2L_DATA_CHUNK : (size_t)(request.length-position);
        ssize_t got = pread(source->fd, buffer, length, (off_t)(request.offset+position));
        if (got != (ssize_t)length) { error = B2L_BLOB_READ; goto done; }
        if (EVP_DigestUpdate(digest, buffer, length) != 1) goto done;
        if (sink && sink(context, position, buffer, length) != 0) { error = B2L_BLOB_SINK; goto done; }
        if (!unchanged(source)) { error = B2L_BLOB_CHANGED; goto done; }
        position += length;
    }
    {
        unsigned char actual[EVP_MAX_MD_SIZE];
        unsigned int length = 0;
        if (EVP_DigestFinal_ex(digest, actual, &length) != 1 || length != 32) goto done;
        if (!unchanged(source)) { error = B2L_BLOB_CHANGED; goto done; }
        if (memcmp(actual, request.sha256, 32) != 0) goto done;
    }
    error = B2L_BLOB_OK;
done:
    EVP_MD_CTX_free(digest);
    free(buffer);
    source->busy = 0;
    return error;
}

b2l_blob_error b2l_data_blob_close(b2l_data_blob **source)
{
    if (!source || (*source && (*source)->busy)) return B2L_BLOB_ARGUMENT;
    if (!*source) return B2L_BLOB_OK;
    int result = close((*source)->fd);
    free(*source);
    *source = NULL;
    return result == 0 ? B2L_BLOB_OK : B2L_BLOB_SOURCE;
}
