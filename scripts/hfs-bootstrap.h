/* Original fixed-path bootstrap preinstallation over the pinned native HFS API.
 * Caller binds complete helper/job/cache ranges to the matched build receipts,
 * owns a fresh partial image and performs independent complete final readback.
 * Failure never permits resumption or acceptance of that partial image. */
#ifndef B2L_HFS_BOOTSTRAP_H
#define B2L_HFS_BOOTSTRAP_H
#include "hfs-nodes.h"

typedef struct { uint32_t ids[5]; } b2l_hfs_bootstrap_result;

static HFSPlusCatalogRecord *b2l_bootstrap_child(Volume *volume, uint32_t parent, const char *name)
{
    HFSPlusCatalogKey key = {0};
    size_t length = strlen(name);
    if (!length || length > 255) return NULL;
    key.parentID = parent; key.nodeName.length = (uint16_t)length;
    for (size_t i = 0; i < length; i++) key.nodeName.unicode[i] = (unsigned char)name[i];
    key.keyLength = (uint16_t)(6u+2u*length);
    int exact = 0;
    HFSPlusCatalogRecord *record = search(volume->catalogTree, (BTKey *)&key, &exact, NULL, NULL);
    if (!exact) { free(record); return NULL; }
    return record;
}
static uint32_t b2l_bootstrap_parent(Volume *volume, const char *const *parts, b2l_hfs_metadata *metadata)
{
    uint32_t id = 2;
    for (unsigned i = 0; parts[i]; i++) {
        HFSPlusCatalogFolder *folder = (HFSPlusCatalogFolder *)b2l_bootstrap_child(volume, id, parts[i]);
        if (!folder || folder->recordType != kHFSPlusFolderRecord ||
            folder->permissions.ownerID || folder->permissions.groupID ||
            folder->permissions.fileMode != (S_IFDIR | 0755) ||
            folder->permissions.ownerFlags || folder->permissions.adminFlags) {
            free(folder); return 0;
        }
        id = folder->folderID;
        metadata->uid = 0; metadata->gid = 0; metadata->bsd_flags = 0; metadata->mode = S_IFDIR | 0755;
        metadata->seconds[0] = folder->createDate; metadata->seconds[1] = folder->contentModDate;
        metadata->seconds[2] = folder->attributeModDate; metadata->seconds[3] = folder->accessDate;
        free(folder);
    }
    for (unsigned i = 0; i < 4; i++) if (metadata->seconds[i] < UINT32_C(2082844800)) return 0;
    return id;
}
static int b2l_bootstrap_absent(Volume *volume, uint32_t parent, const char *name)
{
    HFSPlusCatalogRecord *record = b2l_bootstrap_child(volume, parent, name);
    int absent = record == NULL;
    free(record);
    return absent;
}
static b2l_blob_error b2l_hfs_bootstrap_install(Volume *volume, b2l_data_blob *sources[3],
                                               const b2l_data_range ranges[3],
                                               b2l_hfs_bootstrap_result *result)
{
    if (!volume || !volume->volumeHeader || !volume->catalogTree ||
        volume->volumeHeader->signature != 0x4858 ||
        volume->catalogTree->headerRec->keyCompareType != kHFSBinaryCompare ||
        !sources || !ranges || !result) return B2L_BLOB_ARGUMENT;
    for (unsigned i = 0; i < 5; i++) if (result->ids[i]) return B2L_BLOB_ARGUMENT;
    if (ranges[0].length < 32 || ranges[0].length > UINT64_C(512) << 10 ||
        ranges[1].length != 761 || ranges[2].length != 2534094) return B2L_BLOB_RANGE;
    uint32_t block = volume->volumeHeader->blockSize;
    if (block < 512 || block > B2L_DATA_CHUNK || (block & (block-1))) return B2L_BLOB_ARGUMENT;
    uint64_t blocks = 0;
    for (unsigned i = 0; i < 3; i++) {
        if (!sources[i] || ranges[i].offset) return B2L_BLOB_ARGUMENT;
        b2l_blob_error error = b2l_data_blob_scan(sources[i], &ranges[i], NULL, NULL);
        if (error != B2L_BLOB_OK) return error;
        blocks += (ranges[i].length+block-1)/block;
    }
    if (blocks > volume->volumeHeader->freeBlocks ||
        volume->volumeHeader->nextCatalogID > UINT32_MAX-5 ||
        volume->volumeHeader->fileCount > UINT32_MAX-3 ||
        volume->volumeHeader->folderCount > UINT32_MAX-2 ||
        volume->catalogTree->headerRec->treeDepth > 16 ||
        volume->catalogTree->headerRec->freeNodes <
            10u*((uint32_t)volume->catalogTree->headerRec->treeDepth+1u)) return B2L_BLOB_SINK;
    static const char *const paths[3][4] = {
        {"usr", NULL, NULL, NULL},
        {"System", "Library", "LaunchDaemons", NULL},
        {"private", "var", "db", NULL}
    };
    static const char *const names[3] = {
        "b2l-ios27-runtime-diagnostic", "dev.b2l.ios27-runtime-diagnostic.plist", "b2l-ios27-launchd-cache.plist"
    };
    uint32_t parents[3] = {0};
    b2l_hfs_metadata metadata[3] = {{0}};
    for (unsigned i = 0; i < 3; i++)
        if (!(parents[i] = b2l_bootstrap_parent(volume, paths[i], &metadata[i]))) return B2L_BLOB_ARGUMENT;
    if (!b2l_bootstrap_absent(volume, parents[0], "local") ||
        !b2l_bootstrap_absent(volume, parents[1], names[1]) ||
        !b2l_bootstrap_absent(volume, parents[2], names[2])) return B2L_BLOB_ARGUMENT;
    b2l_hfs_bootstrap_result installed = {{0}};
    b2l_blob_error error = b2l_hfs_node_new(volume, parents[0], "local", &metadata[0], &installed.ids[0]);
    if (error != B2L_BLOB_OK) return error;
    error = b2l_hfs_node_new(volume, installed.ids[0], "libexec", &metadata[0], &installed.ids[1]);
    if (error != B2L_BLOB_OK) return error;
    parents[0] = installed.ids[1];
    for (unsigned i = 0; i < 3; i++) {
        metadata[i].mode = (uint16_t)(S_IFREG | (i ? 0644 : 0755));
        error = b2l_hfs_node_new(volume, parents[i], names[i], &metadata[i], &installed.ids[i+2]);
        if (error != B2L_BLOB_OK) return error;
        HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(installed.ids[i+2], volume);
        if (!file || file->recordType != kHFSPlusFileRecord || file->fileID != installed.ids[i+2]) {
            free(file); return B2L_BLOB_SINK;
        }
        io_func *fork = openRawFile(file->fileID, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
        error = fork ? b2l_hfs_data_copy(sources[i], &ranges[i], fork) : B2L_BLOB_SINK;
        if (fork) CLOSE(fork);
        free(file);
        if (error != B2L_BLOB_OK) return error;
    }
    *result = installed;
    return B2L_BLOB_OK;
}
#endif
