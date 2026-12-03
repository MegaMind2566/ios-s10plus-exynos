/* Original ordinary-data bridge. The caller, not this function, owns the fresh
 * partial image and its final readback/acceptance. Pinned HFS source is external. */
#include "hfs-data-fork.h"

_Static_assert(sizeof(off_t) >= 8, "HFS data bridge requires 64-bit file offsets");
typedef struct {
    io_func *io;
    RawFile *raw;
    uint64_t length, written;
} DataSink;

static int write_chunk(void *context, uint64_t offset, const unsigned char *data, size_t length)
{
    DataSink *sink = context;
    if (offset != sink->written || offset > sink->length || !length ||
        length > B2L_DATA_CHUNK || length > sink->length-offset) return 1;
    if (!offset && !allocate(sink->raw, (off_t)sink->length)) return 1;
    /* Pinned rawFileWrite reads, and does not modify, this buffer. */
    if (!WRITE(sink->io, (off_t)offset, length, (void *)data)) return 1;
    sink->written += length;
    return 0;
}

b2l_blob_error b2l_hfs_data_copy(b2l_data_blob *source, const b2l_data_range *range,
                                io_func *destination)
{
    if (!source || !range || !destination || !destination->data || !destination->write)
        return B2L_BLOB_ARGUMENT;
    RawFile *raw = destination->data;
    if (!raw->volume || !raw->volume->volumeHeader || !raw->catalogRecord ||
        raw->catalogRecord->recordType != kHFSPlusFileRecord) return B2L_BLOB_ARGUMENT;
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)raw->catalogRecord;
    if (raw->id != file->fileID || file->fileID < kHFSFirstUserCatalogNodeID ||
        raw->forkData != &file->dataFork || (file->permissions.fileMode & S_IFMT) != S_IFREG ||
        (file->permissions.ownerFlags & UF_COMPRESSED) ||
        file->userInfo.fileType == kHardLinkFileType) return B2L_BLOB_ARGUMENT;
    if (raw->forkData->logicalSize != 0 || raw->forkData->totalBlocks != 0 ||
        raw->extents != NULL) return B2L_BLOB_ARGUMENT;
    if (range->length > B2L_DATA_FILE_MAX) return B2L_BLOB_RANGE;
    uint32_t block = raw->volume->volumeHeader->blockSize;
    if (block < 512 || block > B2L_DATA_CHUNK || (block & (block-1))) return B2L_BLOB_ARGUMENT;
    uint64_t needed = range->length/block + (range->length % block != 0);
    if (needed > raw->volume->volumeHeader->freeBlocks) return B2L_BLOB_SINK;
    DataSink sink = {destination, raw, range->length, 0};
    b2l_blob_error error = b2l_data_blob_scan(source, range, write_chunk, &sink);
    if (error == B2L_BLOB_OK && sink.written != sink.length) return B2L_BLOB_SINK;
    return error;
}
