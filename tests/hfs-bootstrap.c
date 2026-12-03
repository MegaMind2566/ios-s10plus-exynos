/* Original real-library bootstrap-install control; inert files, never iOS execution. */
#define main b2l_original_root_copy_main
#include "hfs-root-copy.c"
#undef main
#include "hfs-bootstrap.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "bootstrap control line %d failed: %s\n", __LINE__, #test); exit(1); \
} } while (0)

static uint32_t directory(Volume *volume, uint32_t parent, const char *name)
{
    b2l_hfs_metadata meta = {0, 0, 0, S_IFDIR | 0755, {2082844801,2082844802,2082844803,2082844804}};
    uint32_t id = 0;
    REQUIRE(b2l_hfs_node_new(volume, parent, name, &meta, &id) == B2L_BLOB_OK);
    return id;
}
typedef struct { io_func *fork; unsigned char *scratch; } Compare;
static int compare_bytes(void *context, uint64_t at, const unsigned char *data, size_t length)
{
    Compare *compare = context;
    return !READ(compare->fork, (off_t)at, length, compare->scratch) ||
        memcmp(compare->scratch, data, length) != 0;
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 10);
    uint16_t order = 1;
    endianness = *(unsigned char *)&order ? IS_LITTLE_ENDIAN : IS_BIG_ENDIAN;
    b2l_data_blob *sources[3] = {0};
    b2l_data_range ranges[3] = {{0}};
    for (unsigned i = 0; i < 3; i++) {
        REQUIRE(strlen(argv[5+i]) == 64);
        for (unsigned j = 0; j < 32; j++) {
            unsigned byte;
            REQUIRE(sscanf(argv[5+i]+2*j, "%2x", &byte) == 1);
            ranges[i].sha256[j] = (unsigned char)byte;
        }
        REQUIRE(open_source(argv[2+i], UINT64_C(4) << 20, &sources[i], &ranges[i].length));
    }
    Image image = {-1, 0, NULL};
    REQUIRE(clone(argv[1], argv[8], &image) == 1);
    REQUIRE(b2l_image_cache_open(image.fd, image.bytes, &image.cache) == B2L_BLOB_OK);
    io_func io = {&image, image_read, image_write, image_close};
    Volume *volume = openVolume(&io);
    REQUIRE(volume);
    uint32_t usr = directory(volume, 2, "usr"), system = directory(volume, 2, "System");
    uint32_t library = directory(volume, system, "Library");
    uint32_t launch = directory(volume, library, "LaunchDaemons");
    uint32_t private_id = directory(volume, 2, "private"), var = directory(volume, private_id, "var");
    uint32_t db = 0;
    if (strcmp(argv[9], "missing-parent")) db = directory(volume, var, "db");
    b2l_hfs_metadata meta = {0, 0, 0, S_IFREG | 0644, {2082844801,2082844802,2082844803,2082844804}};
    if (!strcmp(argv[9], "occupied-local")) directory(volume, usr, "local");
    if (!strcmp(argv[9], "occupied-job")) {
        uint32_t occupied = 0;
        REQUIRE(b2l_hfs_node_new(volume, launch, "dev.b2l.ios27-runtime-diagnostic.plist",
                                 &meta, &occupied) == B2L_BLOB_OK);
    }
    if (!strcmp(argv[9], "bad-owner")) {
        meta.mode = S_IFDIR | 0755; meta.uid = 501;
        REQUIRE(b2l_hfs_node_metadata(volume, db, &meta) == B2L_BLOB_OK);
    }
    if (!strcmp(argv[9], "bad-hash")) ranges[2].sha256[0] ^= 1;
    if (!strcmp(argv[9], "bad-range")) ranges[0].offset = 1;
    uint32_t next = volume->volumeHeader->nextCatalogID, files = volume->volumeHeader->fileCount;
    uint32_t folders = volume->volumeHeader->folderCount;
    b2l_hfs_bootstrap_result installed = {{0}};
    b2l_blob_error error = b2l_hfs_bootstrap_install(volume, sources, ranges, &installed);
    int success = !strcmp(argv[9], "success");
    if (!success) {
        REQUIRE(error != B2L_BLOB_OK);
        REQUIRE(volume->volumeHeader->nextCatalogID == next && volume->volumeHeader->fileCount == files &&
                volume->volumeHeader->folderCount == folders);
        for (unsigned i = 0; i < 5; i++) REQUIRE(!installed.ids[i]);
    } else {
        REQUIRE(error == B2L_BLOB_OK);
        REQUIRE(volume->volumeHeader->nextCatalogID == next+5 &&
                volume->volumeHeader->fileCount == files+3 && volume->volumeHeader->folderCount == folders+2);
        b2l_hfs_bootstrap_result refused = {{0}};
        REQUIRE(b2l_hfs_bootstrap_install(volume, sources, ranges, &refused) != B2L_BLOB_OK);
        closeVolume(volume); volume = NULL;
        REQUIRE(b2l_image_cache_flush(image.cache) == B2L_BLOB_OK);
        volume = openVolume(&io);
        REQUIRE(volume);
        for (unsigned i = 0; i < 3; i++) {
            HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(installed.ids[i+2], volume);
            REQUIRE(file && file->recordType == kHFSPlusFileRecord && file->fileID == installed.ids[i+2] &&
                    !file->permissions.ownerID && !file->permissions.groupID &&
                    file->permissions.fileMode == (S_IFREG | (i ? 0644 : 0755)) &&
                    !file->permissions.ownerFlags && !file->permissions.adminFlags &&
                    file->permissions.special.linkCount == 1 && file->dataFork.logicalSize == ranges[i].length);
            io_func *fork = openRawFile(file->fileID, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
            REQUIRE(fork);
            Compare compare = {fork, malloc(B2L_DATA_CHUNK)};
            REQUIRE(compare.scratch &&
                    b2l_data_blob_scan(sources[i], &ranges[i], compare_bytes, &compare) == B2L_BLOB_OK);
            free(compare.scratch); CLOSE(fork); free(file);
        }
    }
    closeVolume(volume);
    REQUIRE(b2l_image_cache_flush(image.cache) == B2L_BLOB_OK &&
            b2l_image_cache_close(&image.cache) == B2L_BLOB_OK && close(image.fd) == 0);
    for (unsigned i = 0; i < 3; i++) REQUIRE(b2l_data_blob_close(&sources[i]) == B2L_BLOB_OK);
    printf("{\"status\":\"NATIVE_BOOTSTRAP_CONTROL_PASSED\",\"installed\":%s,"
           "\"ids\":[%u,%u,%u,%u,%u]}\n", success ? "true" : "false",
           installed.ids[0], installed.ids[1], installed.ids[2], installed.ids[3], installed.ids[4]);
    return 0;
}
