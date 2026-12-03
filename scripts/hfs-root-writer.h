/* Original consumer of the independently reconciled native root program. */
#ifndef B2L_HFS_ROOT_WRITER_H
#define B2L_HFS_ROOT_WRITER_H
#include "hfs-nodes.h"
#include "hfs-resource-fork.h"
#include "hfs-source-attrs.h"

typedef struct {
    uint32_t nodes, regular_files, directories, symlink_paths, hardlink_aliases;
    uint64_t resource_bytes;
    uint32_t *cnids; /* Per-program-node native catalog ID; caller frees on success. */
} b2l_hfs_root_result;

/* Serial, fresh owned regular partial image only. Whole program SHA256 is checked
 * before any mutation; the caller must bind the accepted compiler/input receipt.
 * The native framing guards are not independent APFS/source-table validation.
 * Metadata trees must already be sufficiently preallocated to avoid expansion.
 * Program range must cover the whole <=128-MiB source, at offset zero. Sources
 * are already-open owned read-only blobs whose expected lengths were checked.
 * Result must be zero initialized; failure leaves it unchanged and invalidates
 * the partial image. No rollback, accepted output name, journal init or flash.
 */
b2l_blob_error b2l_hfs_root_apply(Volume *volume, b2l_data_blob *program,
                                 const b2l_data_range *whole_program,
                                 b2l_data_blob *sources[5], const uint64_t sizes[5],
                                 b2l_hfs_root_result *result);
#endif
