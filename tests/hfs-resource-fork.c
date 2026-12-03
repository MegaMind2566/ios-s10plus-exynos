/* Original real-library ResourceFork control. Only fresh O_EXCL regular copies
 * of the accepted inert native-node fixture; no legacy CLI smoke or handset. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <inttypes.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hfs-resource-fork.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "resource control failed at line %d: %s\n", __LINE__, #test); \
    exit(1); \
} } while (0)
#define IMAGE_BYTES (UINT64_C(64) << 20)
#define PAYLOAD_BYTES (2*B2L_DATA_CHUNK+31)
typedef struct { int fd, writable; } Image;
char endianness;

static int image_read(io_func *io, off_t offset, size_t length, void *data)
{
    Image *image = io->data;
    return offset >= 0 && (uint64_t)offset <= IMAGE_BYTES &&
        length <= IMAGE_BYTES-(uint64_t)offset &&
        pread(image->fd, data, length, offset) == (ssize_t)length;
}
static int image_write(io_func *io, off_t offset, size_t length, void *data)
{
    Image *image = io->data;
    return image->writable && offset >= 0 && (uint64_t)offset <= IMAGE_BYTES &&
        length <= IMAGE_BYTES-(uint64_t)offset &&
        pwrite(image->fd, data, length, offset) == (ssize_t)length;
}
static void image_close(io_func *io) { (void)io; }
static int refuse_write(io_func *io, off_t at, size_t length, void *data)
{
    (void)io; (void)at; (void)length; (void)data;
    return 0;
}
static void digest(const char *text, unsigned char output[32])
{
    REQUIRE(strlen(text) == 64);
    for (unsigned i = 0; i < 32; i++) {
        unsigned value;
        REQUIRE(sscanf(text+2*i, "%2x", &value) == 1);
        output[i] = (unsigned char)value;
    }
}
static int clone_fixture(const char *input, const char *output)
{
    int in = open(input, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    struct stat identity;
    REQUIRE(in >= 0 && fstat(in, &identity) == 0 && S_ISREG(identity.st_mode) &&
            identity.st_size == (off_t)IMAGE_BYTES);
    int out = open(output, O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    if (out < 0) { REQUIRE(close(in) == 0); return -1; }
    unsigned char buffer[65536];
    for (off_t at = 0; at < (off_t)IMAGE_BYTES; at += (off_t)sizeof(buffer)) {
        REQUIRE(pread(in, buffer, sizeof(buffer), at) == (ssize_t)sizeof(buffer));
        REQUIRE(pwrite(out, buffer, sizeof(buffer), at) == (ssize_t)sizeof(buffer));
    }
    REQUIRE(fsync(out) == 0 && close(in) == 0);
    return out;
}
static void bounds(void)
{
    REQUIRE(b2l_hfs_resource_bounds(0, B2L_RESOURCE_VALUE_MAX) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_resource_bounds(0, B2L_RESOURCE_VALUE_MAX+1) == B2L_BLOB_RANGE);
    REQUIRE(b2l_hfs_resource_bounds(B2L_RESOURCE_TOTAL_MAX-B2L_RESOURCE_VALUE_MAX,
                                    B2L_RESOURCE_VALUE_MAX) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_resource_bounds(B2L_RESOURCE_TOTAL_MAX-B2L_RESOURCE_VALUE_MAX+1,
                                    B2L_RESOURCE_VALUE_MAX) == B2L_BLOB_RANGE);
    REQUIRE(b2l_hfs_resource_bounds(B2L_RESOURCE_TOTAL_MAX, 0) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_resource_bounds(B2L_RESOURCE_TOTAL_MAX, 1) == B2L_BLOB_RANGE);
    REQUIRE(b2l_hfs_resource_bounds(B2L_RESOURCE_TOTAL_MAX+1, 0) == B2L_BLOB_RANGE);
    REQUIRE(b2l_hfs_resource_bounds(UINT64_MAX, UINT64_MAX) == B2L_BLOB_RANGE);
}
static HFSPlusCatalogFile *file_by_id(Volume *volume, uint32_t id)
{
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    REQUIRE(file && file->recordType == kHFSPlusFileRecord && file->fileID == id);
    return file;
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 6 && (!strcmp(argv[5], "good") || !strcmp(argv[5], "bad-hash") ||
                          !strcmp(argv[5], "sink-failure")));
    bounds();
    uint16_t order = 1;
    endianness = *(unsigned char *)&order ? IS_LITTLE_ENDIAN : IS_BIG_ENDIAN;
    int output = clone_fixture(argv[1], argv[3]);
    if (output < 0) return 2;
    Image image = {output, 1};
    io_func io = {&image, image_read, image_write, image_close};
    Volume *volume = openVolume(&io);
    REQUIRE(volume && volume->volumeHeader->signature == 0x4858 &&
            volume->catalogTree->headerRec->keyCompareType == kHFSBinaryCompare);
    int input = open(argv[2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    b2l_data_blob *source = NULL;
    REQUIRE(input >= 0 && b2l_data_blob_open(input, PAYLOAD_BYTES+7, &source) == B2L_BLOB_OK);
    REQUIRE(close(input) == 0);
    b2l_data_range range = {3, PAYLOAD_BYTES, {0}};
    digest(argv[4], range.sha256);
    HFSPlusCatalogFile *file = file_by_id(volume, 21);
    HFSPlusCatalogFile before = *file;
    uint64_t total = B2L_RESOURCE_TOTAL_MAX-PAYLOAD_BYTES;
    io_func *fork = openRawFile(21, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(fork && b2l_hfs_resource_copy(source, &range, fork, &total) == B2L_BLOB_ARGUMENT);
    CLOSE(fork);
    fork = openRawFile(21, &file->resourceFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(fork);
    file->permissions.ownerFlags |= UF_COMPRESSED;
    REQUIRE(b2l_hfs_resource_copy(source, &range, fork, &total) == B2L_BLOB_ARGUMENT);
    file->permissions.ownerFlags &= (uint8_t)~UF_COMPRESSED;
    file->resourceFork.extents[0].startBlock = 1;
    REQUIRE(b2l_hfs_resource_copy(source, &range, fork, &total) == B2L_BLOB_ARGUMENT);
    file->resourceFork.extents[0].startBlock = 0;
    REQUIRE(total == B2L_RESOURCE_TOTAL_MAX-PAYLOAD_BYTES);
    REQUIRE(b2l_hfs_resource_copy(source, &range, fork, NULL) == B2L_BLOB_ARGUMENT);
    uint32_t free_blocks = volume->volumeHeader->freeBlocks;
    volume->volumeHeader->freeBlocks = 0;
    REQUIRE(b2l_hfs_resource_copy(source, &range, fork, &total) == B2L_BLOB_SINK);
    volume->volumeHeader->freeBlocks = free_blocks;
    REQUIRE(total == B2L_RESOURCE_TOTAL_MAX-PAYLOAD_BYTES && !memcmp(file, &before, sizeof(before)));
    int bad_hash = !strcmp(argv[5], "bad-hash"), bad_sink = !strcmp(argv[5], "sink-failure");
    if (bad_hash) range.sha256[0] ^= 1;
    if (bad_sink) fork->write = refuse_write;
    b2l_blob_error result = b2l_hfs_resource_copy(source, &range, fork, &total);
    if (bad_hash || bad_sink) {
        REQUIRE(result == (bad_hash ? B2L_BLOB_DIGEST : B2L_BLOB_SINK) && total == UINT64_MAX);
        REQUIRE(b2l_hfs_resource_copy(source, &range, fork, &total) != B2L_BLOB_OK);
        CLOSE(fork); free(file); closeVolume(volume);
        REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && fsync(output) == 0 && close(output) == 0);
        puts("{\"status\":\"FAILED_RESOURCE_SCAN_POISONED_PARTIAL\"}");
        return 1;
    }
    REQUIRE(result == B2L_BLOB_OK && total == B2L_RESOURCE_TOTAL_MAX);
    REQUIRE(b2l_hfs_resource_copy(source, &range, fork, &total) == B2L_BLOB_ARGUMENT);
    HFSPlusForkData written = file->resourceFork;
    file->resourceFork = before.resourceFork;
    REQUIRE(!memcmp(file, &before, sizeof(before)));
    CLOSE(fork); free(file);
    /* Pure bounds already tested the exact 8-GiB limit; an actual next value
     * must refuse on a different empty file without allocating any blocks. */
    file = file_by_id(volume, 24);
    fork = openRawFile(24, &file->resourceFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(fork && b2l_hfs_resource_copy(source, &range, fork, &total) == B2L_BLOB_RANGE);
    b2l_data_range empty = {PAYLOAD_BYTES+7, 0, {0}};
    digest("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", empty.sha256);
    REQUIRE(b2l_hfs_resource_copy(source, &empty, fork, &total) == B2L_BLOB_OK &&
            total == B2L_RESOURCE_TOTAL_MAX && !file->resourceFork.logicalSize &&
            !file->resourceFork.totalBlocks);
    CLOSE(fork); free(file);
    for (uint32_t id = 22; id <= 25; id++) {
        if (id == 24) continue;
        file = file_by_id(volume, id);
        fork = openRawFile(id, &file->resourceFork, (HFSPlusCatalogRecord *)file, volume);
        uint64_t separate = 0;
        REQUIRE(fork && b2l_hfs_resource_copy(source, &range, fork, &separate) == B2L_BLOB_ARGUMENT &&
                separate == 0);
        CLOSE(fork); free(file);
    }
    closeVolume(volume);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && fsync(output) == 0);
    image.writable = 0;
    volume = openVolume(&io);
    REQUIRE(volume);
    const char *paths[] = {"/Parent/Alias", "/parent/alias:case"};
    for (unsigned p = 0; p < 2; p++) {
        file = (HFSPlusCatalogFile *)getRecordFromPath(paths[p], volume, NULL, NULL);
        REQUIRE(file && file->fileID == 21 && !memcmp(&file->resourceFork, &written, sizeof(written)));
        file->resourceFork = before.resourceFork;
        REQUIRE(!memcmp(file, &before, sizeof(before)));
        file->resourceFork = written;
        fork = openRawFile(21, &file->resourceFork, (HFSPlusCatalogRecord *)file, volume);
        REQUIRE(fork);
        unsigned char buffer[65536];
        for (uint64_t at = 0; at < PAYLOAD_BYTES;) {
            size_t length = PAYLOAD_BYTES-at > sizeof(buffer) ? sizeof(buffer) : (size_t)(PAYLOAD_BYTES-at);
            REQUIRE(READ(fork, (off_t)at, length, buffer));
            for (size_t i = 0; i < length; i++) REQUIRE(buffer[i] == 'a');
            at += length;
        }
        CLOSE(fork);
        fork = openRawFile(21, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
        unsigned char ordinary[3];
        REQUIRE(fork && READ(fork, 0, 3, ordinary) && !memcmp(ordinary, "abc", 3));
        CLOSE(fork); free(file);
    }
    closeVolume(volume);
    REQUIRE(close(output) == 0);
    puts("{\"status\":\"NATIVE_RESOURCE_FORK_AND_SHARED_PATHS_VERIFIED\","
         "\"limit_checks_are_geometry_not_eight_GiB_writes\":true}");
    return 0;
}
