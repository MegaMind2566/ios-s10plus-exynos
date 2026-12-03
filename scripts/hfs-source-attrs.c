/* Original measured raw-value mapping. No Apple decoder or active decmpfs. */
#include "hfs-source-attrs.h"

typedef struct { unsigned char *data; size_t length, used; } ValueSink;
static int collect(void *context, uint64_t offset, const unsigned char *data, size_t length)
{
    ValueSink *sink = context;
    if (offset != sink->used || sink->used > sink->length || length > sink->length-sink->used)
        return 1;
    memcpy(sink->data+sink->used, data, length);
    sink->used += length;
    return 0;
}
static uint64_t little(const unsigned char *data, unsigned length)
{
    uint64_t value = 0;
    for (unsigned i = 0; i < length; i++) value |= (uint64_t)data[i] << (8*i);
    return value;
}
static int data_matches(Volume *volume, HFSPlusCatalogFile *file,
                        const unsigned char *expected, size_t length)
{
    if (length != file->dataFork.logicalSize || length > 65535) return 0;
    if (!length) return 1;
    io_func *fork = openRawFile(file->fileID, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    if (!fork) return 0;
    unsigned char data[65535];
    int matches = READ(fork, 0, length, data) && !memcmp(data, expected, length);
    CLOSE(fork);
    return matches;
}
static int valid_value(Volume *volume, HFSPlusCatalogFile *file, b2l_source_attribute attribute,
                       const unsigned char *data, size_t length)
{
    uint64_t logical = file->dataFork.logicalSize;
    if (attribute == B2L_SOURCE_SYMLINK) {
        if (!logical || logical > 4096 || (length != logical && length != logical+1)) return 0;
        if (memchr(data, 0, (size_t)logical) || (length > logical && data[logical])) return 0;
        return data_matches(volume, file, data, (size_t)logical);
    }
    if (length < 16 || little(data, 4) != UINT32_C(0x636d7066) ||
        little(data+8, 8) != logical) return 0;
    uint64_t type = little(data+4, 4);
    if (type == 4 || type == 14) return length == 16;
    return type == 9 && length >= 17 && logical == length-17 && data[16] == 0xcc &&
        data_matches(volume, file, data+17, length-17);
}
static int exists(Volume *volume, uint32_t id, const char *name)
{
    HFSPlusAttrKey key = {0};
    key.fileID = id;
    ASCIIToUnicode(name, &key.name);
    key.keyLength = (uint16_t)(12u+2u*key.name.length);
    int exact = 0;
    void *record = search(volume->attrTree, (BTKey *)&key, &exact, NULL, NULL);
    free(record);
    return exact;
}
b2l_blob_error b2l_hfs_source_attr_copy(Volume *volume, uint32_t id,
                                       b2l_source_attribute attribute,
                                       b2l_data_blob *source, const b2l_data_range *range)
{
    if (!volume || !volume->attrTree || !source || !range ||
        id < kHFSFirstUserCatalogNodeID ||
        (attribute != B2L_SOURCE_DECMPFS && attribute != B2L_SOURCE_SYMLINK))
        return B2L_BLOB_ARGUMENT;
    const char *name = attribute == B2L_SOURCE_DECMPFS ? B2L_SOURCE_DECMPFS_NAME : B2L_SOURCE_SYMLINK_NAME;
    size_t overhead = 18u+2u+12u+2u*strlen(name)+sizeof(HFSPlusAttrData)+1u;
    size_t node = volume->attrTree->headerRec->nodeSize;
    if (!range->length || range->length > 65535 || overhead >= node || range->length > node-overhead)
        return B2L_BLOB_RANGE;
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    b2l_blob_error error = B2L_BLOB_ARGUMENT;
    unsigned char *data = NULL;
    if (!file || file->recordType != kHFSPlusFileRecord || file->fileID != id ||
        (file->permissions.ownerFlags & UF_COMPRESSED) ||
        file->userInfo.fileType == kHardLinkFileType ||
        (file->permissions.fileMode & S_IFMT) != (attribute == B2L_SOURCE_SYMLINK ? S_IFLNK : S_IFREG) ||
        exists(volume, id, name) || exists(volume, id, "com.apple.decmpfs")) goto done;
    data = malloc((size_t)range->length);
    if (!data) { error = B2L_BLOB_MEMORY; goto done; }
    ValueSink sink = {data, (size_t)range->length, 0};
    error = b2l_data_blob_scan(source, range, collect, &sink);
    if (error != B2L_BLOB_OK) goto done;
    if (sink.used != sink.length || !valid_value(volume, file, attribute, data, sink.length)) {
        error = B2L_BLOB_ARGUMENT; goto done;
    }
    error = B2L_BLOB_SINK;
    if (!setAttribute(volume, id, name, data, sink.length)) goto done;
    file->flags |= kHFSHasAttributesMask;
    if (updateCatalog(volume, (HFSPlusCatalogRecord *)file)) error = B2L_BLOB_OK;
done:
    free(data); free(file);
    return error;
}
