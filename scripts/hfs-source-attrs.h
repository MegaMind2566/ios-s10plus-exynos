/* Original measured raw-value preservation, with deliberately inactive names. */
#ifndef B2L_HFS_SOURCE_ATTRS_H
#define B2L_HFS_SOURCE_ATTRS_H
#include "hfs-data-blob.h"
#include <hfs/hfsplus.h>

typedef enum { B2L_SOURCE_DECMPFS = 1, B2L_SOURCE_SYMLINK = 2 } b2l_source_attribute;
#define B2L_SOURCE_DECMPFS_NAME "org.beyond2lte.source.decmpfs"
#define B2L_SOURCE_SYMLINK_NAME "org.beyond2lte.source.symlink"

/* Fresh owned partial HFSX image, serial calls only; no rollback on write error.
 * The caller binds the complete accepted source index. Hash before insertion.
 * Source xattr names/flags remain in its private authoritative sidecars; these
 * inert native names preserve exact values, not the original runtime names.
 * No active compression, overwrite, ResourceFork disposal or codec execution.
 * Updates only the inline attribute and native has-attributes catalog flag. */
b2l_blob_error b2l_hfs_source_attr_copy(Volume *volume, uint32_t id,
                                       b2l_source_attribute attribute,
                                       b2l_data_blob *source, const b2l_data_range *range);
#endif
