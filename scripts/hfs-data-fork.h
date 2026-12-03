/* Original bridge to the separately pinned private HFS library. */
#ifndef B2L_HFS_DATA_FORK_H
#define B2L_HFS_DATA_FORK_H
#include "hfs-data-blob.h"
#include <hfs/hfsplus.h>

/* Destination must be openRawFile for a newly created ordinary file's empty
 * data fork, inside a fresh owned partial image. Caller owns/closes the handle.
 * Serial calls only. Failure leaves an UNACCEPTED partial image, not rollback.
 * No resource-fork, compression/metadata conversion or hardlink construction. */
b2l_blob_error b2l_hfs_data_copy(b2l_data_blob *source, const b2l_data_range *range,
                                io_func *destination);
#endif
