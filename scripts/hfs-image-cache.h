/* Original serial writeback I/O for fresh owned regular partial images only. */
#ifndef B2L_HFS_IMAGE_CACHE_H
#define B2L_HFS_IMAGE_CACHE_H
#include "hfs-data-blob.h"

#define B2L_IMAGE_CACHE_PAGES 16u
#define B2L_IMAGE_CACHE_PAGE (1024u * 1024u)
typedef struct b2l_image_cache b2l_image_cache;

/* *output must be NULL. Owns a duplicate; checks flags on that owned descriptor.
 * Caller guarantees exclusive ownership of a fresh regular image and serial,
 * non-reentrant use. No device I/O, concurrent writers or rollback guarantee. */
b2l_blob_error b2l_image_cache_open(int fd, uint64_t expected_bytes, b2l_image_cache **output);
b2l_blob_error b2l_image_cache_read(b2l_image_cache *cache, uint64_t offset, size_t length, void *data);
b2l_blob_error b2l_image_cache_write(b2l_image_cache *cache, uint64_t offset, size_t length, const void *data);
/* Required before acceptance, even for an all-read/all-clean session. Checks
 * owned identity/flags, flushes dirty pages, fsyncs and poisons on failure. */
b2l_blob_error b2l_image_cache_flush(b2l_image_cache *cache);
/* Always releases non-busy state; NEVER flushes implicitly. Dirty or poisoned
 * closure returns failure; the partial image is unaccepted, not rolled back. */
b2l_blob_error b2l_image_cache_close(b2l_image_cache **cache);
#endif
