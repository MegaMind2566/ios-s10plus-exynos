/* Original separate raw-ResourceFork bridge; external HFS implementation private. */
#ifndef B2L_HFS_RESOURCE_FORK_H
#define B2L_HFS_RESOURCE_FORK_H
#include "hfs-data-blob.h"
#include <hfs/hfsplus.h>

#define B2L_RESOURCE_VALUE_MAX (UINT64_C(512) << 20)
#define B2L_RESOURCE_TOTAL_MAX (UINT64_C(8) << 30)

b2l_blob_error b2l_hfs_resource_bounds(uint64_t used, uint64_t length);
/* Serial, fresh-partial-image use only. Destination is openRawFile for the empty
 * resourceFork of a regular file or native backing inode, never a link stub.
 * The caller binds the accepted index and owns one initially-zero counter for
 * the whole image. A started scan reserves the complete value; on failure the
 * counter becomes UINT64_MAX (poisoned). No rollback/resume/output acceptance.
 * Metadata/dataFork are untouched. Does not strip flags or apply decmpfs.
 * Caller owns/closes destination and must independently read back the image. */
b2l_blob_error b2l_hfs_resource_copy(b2l_data_blob *source, const b2l_data_range *range,
                                    io_func *destination, uint64_t *aggregate_bytes);
#endif
