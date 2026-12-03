/* Original measured-class node construction, using external pinned HFS APIs.
 * The native hardlink field meanings follow the pinned kernel's hfs_format.h,
 * hfs_link.c and hfs_catalog.c; their implementations are not copied here. */
#include "hfs-nodes.h"

typedef union { HFSPlusCatalogFolder folder; HFSPlusCatalogFile file; } Node;
static const uint16_t private_name[] =
    {0,0,0,0,'H','F','S','+',' ','P','r','i','v','a','t','e',' ','D','a','t','a'};

static int valid_volume(const Volume *volume)
{
    return volume && volume->volumeHeader && volume->catalogTree &&
        volume->volumeHeader->signature == 0x4858 &&
        volume->catalogTree->headerRec->keyCompareType == kHFSBinaryCompare;
}
static int valid_metadata(const b2l_hfs_metadata *metadata)
{
    if (!metadata || (metadata->bsd_flags & ~UINT32_C(0x00ff00ff)) ||
        (metadata->bsd_flags & UF_COMPRESSED)) return 0;
    unsigned kind = metadata->mode & S_IFMT;
    return kind == S_IFDIR || kind == S_IFREG || kind == S_IFLNK;
}
static int ascii_name(const char *text, HFSUniStr255 *name)
{
    if (!text) return 0;
    size_t length = 0;
    while (length < 256 && text[length]) length++;
    if (!length || length > 255 || !strcmp(text, ".") || !strcmp(text, "..")) return 0;
    memset(name, 0, sizeof(*name));
    for (size_t i = 0; i < length; i++) {
        unsigned char value = (unsigned char)text[i];
        if (value > 127 || value == '/') return 0;
        name->unicode[i] = value;
    }
    name->length = (uint16_t)length;
    return 1;
}
static void metadata_file(HFSPlusCatalogFile *file, const b2l_hfs_metadata *metadata)
{
    file->permissions.ownerID = metadata->uid; file->permissions.groupID = metadata->gid;
    file->permissions.fileMode = metadata->mode;
    file->permissions.ownerFlags = (uint8_t)metadata->bsd_flags;
    file->permissions.adminFlags = (uint8_t)(metadata->bsd_flags >> 16);
    file->createDate = metadata->seconds[0]; file->contentModDate = metadata->seconds[1];
    file->attributeModDate = metadata->seconds[2]; file->accessDate = metadata->seconds[3];
}
static void metadata_folder(HFSPlusCatalogFolder *folder, const b2l_hfs_metadata *metadata)
{
    folder->permissions.ownerID = metadata->uid; folder->permissions.groupID = metadata->gid;
    folder->permissions.fileMode = metadata->mode;
    folder->permissions.ownerFlags = (uint8_t)metadata->bsd_flags;
    folder->permissions.adminFlags = (uint8_t)(metadata->bsd_flags >> 16);
    folder->createDate = metadata->seconds[0]; folder->contentModDate = metadata->seconds[1];
    folder->attributeModDate = metadata->seconds[2]; folder->accessDate = metadata->seconds[3];
}
static b2l_blob_error insert_node(Volume *volume, uint32_t parent, const HFSUniStr255 *name,
                                 const b2l_hfs_metadata *metadata, uint32_t *id)
{
    if (!id || *id || !valid_volume(volume) || !valid_metadata(metadata)) return B2L_BLOB_ARGUMENT;
    HFSPlusCatalogFolder *folder = (HFSPlusCatalogFolder *)getRecordByCNID(parent, volume);
    if (!folder || folder->recordType != kHFSPlusFolderRecord) { free(folder); return B2L_BLOB_ARGUMENT; }
    HFSPlusVolumeHeader *header = volume->volumeHeader;
    int directory = (metadata->mode & S_IFMT) == S_IFDIR, exact = 0;
    if (header->nextCatalogID < 16 || header->nextCatalogID == UINT32_MAX ||
        header->fileCount == UINT32_MAX || header->folderCount == UINT32_MAX ||
        folder->valence == UINT32_MAX || (directory && folder->folderCount == UINT32_MAX)) {
        free(folder); return B2L_BLOB_RANGE;
    }
    HFSPlusCatalogKey key = {0};
    key.parentID = parent; key.nodeName = *name;
    key.keyLength = (uint16_t)(6u+2u*name->length);
    HFSPlusCatalogRecord *existing = search(volume->catalogTree, (BTKey *)&key, &exact, NULL, NULL);
    free(existing);
    if (exact) { free(folder); return B2L_BLOB_ARGUMENT; }
    uint32_t created = header->nextCatalogID;
    Node record = {0}, disk;
    size_t bytes;
    if (directory) {
        record.folder.recordType = kHFSPlusFolderRecord; record.folder.flags = kHFSHasFolderCountMask;
        record.folder.folderID = created; record.folder.permissions.special.linkCount = 1;
        metadata_folder(&record.folder, metadata);
        bytes = sizeof(record.folder);
    } else {
        record.file.recordType = kHFSPlusFileRecord; record.file.flags = kHFSThreadExistsMask;
        record.file.fileID = created; record.file.permissions.special.linkCount = 1;
        metadata_file(&record.file, metadata);
        if ((metadata->mode & S_IFMT) == S_IFLNK) {
            record.file.userInfo.fileType = kSymLinkFileType;
            record.file.userInfo.fileCreator = kSymLinkCreator;
        }
        bytes = sizeof(record.file);
    }
    disk = record;
    if (directory) flipCatalogFolder(&disk.folder); else flipCatalogFile(&disk.file);
    b2l_blob_error error = B2L_BLOB_SINK;
    if (!addToBTree(volume->catalogTree, (BTKey *)&key, bytes, (unsigned char *)&disk)) goto done;
    HFSPlusCatalogThread thread = {0};
    thread.recordType = directory ? kHFSPlusFolderThreadRecord : kHFSPlusFileThreadRecord;
    thread.parentID = parent; thread.nodeName = *name;
    flipCatalogThread(&thread, 1);
    key.parentID = created; key.nodeName.length = 0; key.keyLength = 6;
    if (!addToBTree(volume->catalogTree, (BTKey *)&key, 10u+2u*name->length, (unsigned char *)&thread)) goto done;
    folder->valence++;
    if (directory && (folder->flags & kHFSHasFolderCountMask)) folder->folderCount++;
    if (!updateCatalog(volume, (HFSPlusCatalogRecord *)folder)) goto done;
    header->nextCatalogID++;
    if (directory) header->folderCount++; else header->fileCount++;
    if (!updateVolume(volume)) goto done;
    *id = created; error = B2L_BLOB_OK;
done:
    free(folder);
    return error;
}

b2l_blob_error b2l_hfs_node_new(Volume *volume, uint32_t parent, const char *name,
                               const b2l_hfs_metadata *metadata, uint32_t *id)
{
    HFSUniStr255 projected;
    if (!ascii_name(name, &projected)) return B2L_BLOB_ARGUMENT;
    return insert_node(volume, parent, &projected, metadata, id);
}
b2l_blob_error b2l_hfs_node_metadata(Volume *volume, uint32_t id, const b2l_hfs_metadata *metadata)
{
    if (!valid_volume(volume) || !valid_metadata(metadata)) return B2L_BLOB_ARGUMENT;
    HFSPlusCatalogRecord *record = getRecordByCNID(id, volume);
    if (!record) return B2L_BLOB_ARGUMENT;
    b2l_blob_error error = B2L_BLOB_ARGUMENT;
    if (record->recordType == kHFSPlusFolderRecord && (metadata->mode & S_IFMT) == S_IFDIR)
        metadata_folder((HFSPlusCatalogFolder *)record, metadata);
    else if (record->recordType == kHFSPlusFileRecord) {
        HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)record;
        if (file->userInfo.fileType == kHardLinkFileType ||
            (file->permissions.fileMode & S_IFMT) != (metadata->mode & S_IFMT)) goto done;
        metadata_file(file, metadata);
    } else goto done;
    error = updateCatalog(volume, record) ? B2L_BLOB_OK : B2L_BLOB_SINK;
done:
    free(record);
    return error;
}
b2l_blob_error b2l_hfs_symlink_write(Volume *volume, uint32_t id,
                                    const unsigned char *target, size_t length)
{
    if (!valid_volume(volume) || !target || !length || length > 4096 || memchr(target, 0, length))
        return B2L_BLOB_ARGUMENT;
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    b2l_blob_error error = B2L_BLOB_ARGUMENT;
    if (!file || file->recordType != kHFSPlusFileRecord ||
        (file->permissions.fileMode & S_IFMT) != S_IFLNK ||
        (file->permissions.ownerFlags & UF_COMPRESSED) ||
        file->dataFork.logicalSize || file->dataFork.totalBlocks) goto done;
    io_func *io = openRawFile(id, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    if (!io) { error = B2L_BLOB_SINK; goto done; }
    error = allocate(io->data, (off_t)length) && WRITE(io, 0, length, (void *)target) ?
        B2L_BLOB_OK : B2L_BLOB_SINK;
    CLOSE(io);
done:
    free(file);
    return error;
}
b2l_blob_error b2l_hfs_private_directory(Volume *volume, uint32_t *id)
{
    if (!valid_volume(volume) || !id || *id || getMetadataDirectoryID(volume))
        return B2L_BLOB_ARGUMENT;
    HFSUniStr255 name = {0};
    name.length = (uint16_t)(sizeof(private_name)/sizeof(private_name[0]));
    memcpy(name.unicode, private_name, sizeof(private_name));
    uint32_t date = volume->volumeHeader->createDate, created = 0;
    b2l_hfs_metadata metadata = {0, 0, 2, S_IFDIR, {date,date,date,date}};
    b2l_blob_error error = insert_node(volume, 2, &name, &metadata, &created);
    if (error != B2L_BLOB_OK) return error;
    HFSPlusCatalogFolder *folder = (HFSPlusCatalogFolder *)getRecordByCNID(created, volume);
    if (!folder) return B2L_BLOB_SINK;
    folder->userInfo.finderFlags = kIsInvisible | kNameLocked;
    folder->userInfo.location.v = 16384; folder->userInfo.location.h = 16384;
    error = updateCatalog(volume, (HFSPlusCatalogRecord *)folder) ? B2L_BLOB_OK : B2L_BLOB_SINK;
    free(folder);
    if (error == B2L_BLOB_OK) { volume->metadataDir = created; *id = created; }
    return error;
}
b2l_blob_error b2l_hfs_inode_new(Volume *volume, const b2l_hfs_metadata *metadata, uint32_t *id)
{
    if (!valid_volume(volume) || !volume->metadataDir || !id || *id ||
        !valid_metadata(metadata) || (metadata->mode & S_IFMT) != S_IFREG) return B2L_BLOB_ARGUMENT;
    char name[32];
    uint32_t created = 0, wanted = volume->volumeHeader->nextCatalogID;
    int length = snprintf(name, sizeof(name), "iNode%u", wanted);
    if (length <= 0 || (size_t)length >= sizeof(name)) return B2L_BLOB_RANGE;
    b2l_blob_error error = b2l_hfs_node_new(volume, volume->metadataDir, name, metadata, &created);
    if (error != B2L_BLOB_OK) return error;
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(created, volume);
    if (!file || created != wanted) { free(file); return B2L_BLOB_SINK; }
    file->flags |= kHFSHasLinkChainMask;
    file->permissions.special.linkCount = 0; file->reserved1 = 0;
    error = updateCatalog(volume, (HFSPlusCatalogRecord *)file) ? B2L_BLOB_OK : B2L_BLOB_SINK;
    free(file);
    if (error == B2L_BLOB_OK) *id = created;
    return error;
}
b2l_blob_error b2l_hfs_file_link(Volume *volume, uint32_t parent, const char *name,
                                uint32_t inode_id, uint32_t *id)
{
    if (!valid_volume(volume) || !volume->metadataDir || parent == volume->metadataDir ||
        !id || *id) return B2L_BLOB_ARGUMENT;
    HFSPlusCatalogFile *inode = (HFSPlusCatalogFile *)getRecordByCNID(inode_id, volume), *old = NULL;
    HFSPlusCatalogFolder *folder = NULL;
    HFSPlusCatalogThread *thread = NULL;
    b2l_blob_error error = B2L_BLOB_ARGUMENT;
    if (!inode || inode->recordType != kHFSPlusFileRecord ||
        (inode->permissions.fileMode & S_IFMT) != S_IFREG ||
        inode->userInfo.fileType == kHardLinkFileType || !(inode->flags & kHFSHasLinkChainMask) ||
        (inode->permissions.ownerFlags & UF_COMPRESSED) ||
        !inode->permissions.special.linkCount != !inode->reserved1) goto done;
    if (inode->permissions.special.linkCount == UINT32_MAX) { error = B2L_BLOB_RANGE; goto done; }
    HFSPlusCatalogKey key = {0};
    key.parentID = inode_id; key.keyLength = 6;
    int exact = 0;
    thread = search(volume->catalogTree, (BTKey *)&key, &exact, NULL, NULL);
    char backing[32]; HFSUniStr255 expected;
    int length = snprintf(backing, sizeof(backing), "iNode%u", inode_id);
    if (!thread || !exact || length <= 0 || (size_t)length >= sizeof(backing) ||
        !ascii_name(backing, &expected) || thread->parentID != volume->metadataDir ||
        thread->nodeName.length != expected.length ||
        memcmp(thread->nodeName.unicode, expected.unicode, expected.length*2u)) goto done;
    folder = (HFSPlusCatalogFolder *)getRecordByCNID(volume->metadataDir, volume);
    if (!folder || folder->recordType != kHFSPlusFolderRecord) goto done;
    uint32_t previous = inode->reserved1, created = 0, date = folder->createDate;
    if (previous) {
        old = (HFSPlusCatalogFile *)getRecordByCNID(previous, volume);
        if (!old || old->recordType != kHFSPlusFileRecord ||
            old->userInfo.fileType != kHardLinkFileType || old->userInfo.fileCreator != kHFSPlusCreator ||
            old->permissions.special.iNodeNum != inode_id || old->permissions.ownerID != 0) goto done;
    }
    b2l_hfs_metadata metadata = {0, previous, 2, S_IFREG | 0444, {date,date,date,date}};
    error = b2l_hfs_node_new(volume, parent, name, &metadata, &created);
    if (error != B2L_BLOB_OK) goto done;
    HFSPlusCatalogFile *link = (HFSPlusCatalogFile *)getRecordByCNID(created, volume);
    if (!link) { error = B2L_BLOB_SINK; goto done; }
    link->flags |= kHFSHasLinkChainMask;
    link->userInfo.fileType = kHardLinkFileType; link->userInfo.fileCreator = kHFSPlusCreator;
    link->userInfo.finderFlags = kHasBeenInited; link->permissions.special.iNodeNum = inode_id;
    int updated = updateCatalog(volume, (HFSPlusCatalogRecord *)link);
    free(link);
    if (!updated) { error = B2L_BLOB_SINK; goto done; }
    if (old) {
        old->permissions.ownerID = created;
        if (!updateCatalog(volume, (HFSPlusCatalogRecord *)old)) { error = B2L_BLOB_SINK; goto done; }
    }
    inode->reserved1 = created; inode->permissions.special.linkCount++;
    if (!updateCatalog(volume, (HFSPlusCatalogRecord *)inode)) { error = B2L_BLOB_SINK; goto done; }
    *id = created;
done:
    free(thread); free(folder); free(old); free(inode);
    return error;
}
