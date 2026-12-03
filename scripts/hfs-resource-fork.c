/* Original raw ResourceFork sink. No decoder or source-metadata conversion. */
#include "hfs-resource-fork.h"

_Static_assert(sizeof(off_t) >= 8, "ResourceFork bridge requires 64-bit offsets");
typedef struct {
    io_func *io;
    RawFile *raw;
    uint64_t length, written;
} ResourceSink;

b2l_blob_error b2l_hfs_resource_bounds(uint64_t used, uint64_t length)
{
    if (used > B2L_RESOURCE_TOTAL_MAX || length > B2L_RESOURCE_VALUE_MAX ||
        length > B2L_RESOURCE_TOTAL_MAX-used) return B2L_BLOB_RANGE;
    return B2L_BLOB_OK;
}
static int write_chunk(void *context, uint64_t offset, const unsigned char *data, size_t length)
{
    ResourceSink *sink = context;
    if (offset != sink->written || offset > sink->length || !length ||
        length > B2L_DATA_CHUNK || length > sink->length-offset) return 1;
    if (!offset && !allocate(sink->raw, (off_t)sink->length)) return 1;
    if (!WRITE(sink->io, (off_t)offset, length, (void *)data)) return 1;
    sink->written += length;
    return 0;
}
b2l_blob_error b2l_hfs_resource_copy(b2l_data_blob *source, const b2l_data_range *range,
                                    io_func *destination, uint64_t *aggregate_bytes)
{
    if (!source || !range || !aggregate_bytes || !destination ||
        !destination->data || !destination->write) return B2L_BLOB_ARGUMENT;
    RawFile *raw = destination->data;
    if (!raw->volume || !raw->volume->volumeHeader || !raw->catalogRecord ||
        raw->catalogRecord->recordType != kHFSPlusFileRecord) return B2L_BLOB_ARGUMENT;
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)raw->catalogRecord;
    if (raw->id != file->fileID || file->fileID < kHFSFirstUserCatalogNodeID ||
        raw->forkData != &file->resourceFork || (file->permissions.fileMode & S_IFMT) != S_IFREG ||
        (file->permissions.ownerFlags & UF_COMPRESSED) ||
        file->userInfo.fileType == kHardLinkFileType || raw->extents ||
        memcmp(raw->forkData, &(HFSPlusForkData){0}, sizeof(*raw->forkData)))
        return B2L_BLOB_ARGUMENT;
    b2l_blob_error error = b2l_hfs_resource_bounds(*aggregate_bytes, range->length);
    if (error != B2L_BLOB_OK) return error;
    uint32_t block = raw->volume->volumeHeader->blockSize;
    if (block < 512 || block > B2L_DATA_CHUNK || (block & (block-1))) return B2L_BLOB_ARGUMENT;
    uint64_t needed = range->length/block + (range->length % block != 0);
    if (needed > raw->volume->volumeHeader->freeBlocks) return B2L_BLOB_SINK;
    ResourceSink sink = {destination, raw, range->length, 0};
    *aggregate_bytes += range->length;
    error = b2l_data_blob_scan(source, range, write_chunk, &sink);
    if (error == B2L_BLOB_OK && sink.written != sink.length) error = B2L_BLOB_SINK;
    if (error != B2L_BLOB_OK) *aggregate_bytes = UINT64_MAX;
    return error;
}
