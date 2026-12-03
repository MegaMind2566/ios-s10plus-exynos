/* Original measured-class namespace API over the separately pinned HFS library. */
#ifndef B2L_HFS_NODES_H
#define B2L_HFS_NODES_H
#include "hfs-data-fork.h"

typedef struct {
    uint32_t uid, gid, bsd_flags;
    uint16_t mode;
    uint32_t seconds[4]; /* create, content modification, metadata change, access */
} b2l_hfs_metadata;

/* Fresh owned partial images only; serialized calls; no rollback on failure.
 * Names are POSIX-presentation ASCII leaves, never host paths. Output is a new
 * HFS CNID, not an APFS inode. All metadata seconds are already projected. */
b2l_blob_error b2l_hfs_node_new(Volume *volume, uint32_t parent, const char *name,
                               const b2l_hfs_metadata *metadata, uint32_t *id);
b2l_blob_error b2l_hfs_node_metadata(Volume *volume, uint32_t id,
                                    const b2l_hfs_metadata *metadata);
b2l_blob_error b2l_hfs_symlink_write(Volume *volume, uint32_t id,
                                    const unsigned char *target, size_t length);
/* Creates the exact generated kernel-format private folder once per image.
 * Backing files retain source metadata; link stubs use native infrastructure
 * metadata and a genuine doubly linked list. Caller verifies final group counts. */
b2l_blob_error b2l_hfs_private_directory(Volume *volume, uint32_t *id);
b2l_blob_error b2l_hfs_inode_new(Volume *volume, const b2l_hfs_metadata *metadata, uint32_t *id);
b2l_blob_error b2l_hfs_file_link(Volume *volume, uint32_t parent, const char *name,
                                uint32_t inode_id, uint32_t *id);
#endif
