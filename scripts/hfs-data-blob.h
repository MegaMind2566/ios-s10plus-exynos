/* Original ordinary-data blob contract. No path lookup, image or device writes. */
#ifndef B2L_HFS_DATA_BLOB_H
#define B2L_HFS_DATA_BLOB_H
#include <stddef.h>
#include <stdint.h>

#define B2L_DATA_BLOB_MAX (UINT64_C(64) << 30)
#define B2L_DATA_FILE_MAX (UINT64_C(16) << 30)
#define B2L_DATA_CHUNK (1024u * 1024u)

typedef enum {
    B2L_BLOB_OK = 0, B2L_BLOB_ARGUMENT, B2L_BLOB_RANGE, B2L_BLOB_SOURCE,
    B2L_BLOB_CHANGED, B2L_BLOB_READ, B2L_BLOB_SINK, B2L_BLOB_DIGEST, B2L_BLOB_MEMORY
} b2l_blob_error;
typedef struct b2l_data_blob b2l_data_blob;
typedef struct {
    uint64_t offset, length;
    unsigned char sha256[32];
} b2l_data_range;

/* Zero means the complete chunk was accepted. Any nonzero value stops scanning.
 * Earlier emitted chunks are NOT accepted data until the entire scan returns OK.
 * A sink must use only a fresh owned partial destination, never an existing image. */
typedef int (*b2l_blob_sink)(void *context, uint64_t file_offset,
                            const unsigned char *data, size_t length);

/* Pure geometry check; permits a zero-length range exactly at EOF. */
b2l_blob_error b2l_data_bounds(uint64_t blob_bytes, uint64_t offset, uint64_t length);
/* *output must be NULL. Owns a new duplicate; never closes the borrowed fd. */
b2l_blob_error b2l_data_blob_open(int fd, uint64_t expected_bytes, b2l_data_blob **output);
/* Synchronous, non-reentrant, not thread-safe: serialize all source calls.
 * Active range is copied; close/reentry while scanning refuses. NULL sink is
 * read/hash-only. Checks selected SHA256, not the aggregate blob or filesystem
 * snapshot isolation. Failed/short reads (including EINTR) refuse without retry. */
b2l_blob_error b2l_data_blob_scan(b2l_data_blob *source, const b2l_data_range *range,
                                  b2l_blob_sink sink, void *context);
b2l_blob_error b2l_data_blob_close(b2l_data_blob **source);
#endif
