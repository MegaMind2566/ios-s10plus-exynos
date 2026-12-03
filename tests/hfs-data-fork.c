/* Original actual-library integration control, not the deferred add/extract
 * CLI smoke. Only fresh O_EXCL regular output; no image/device overwrite. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <inttypes.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hfs-data-fork.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "native fork control failed at line %d: %s\n", __LINE__, #test); \
    exit(1); \
} } while (0)
#define IMAGE_BYTES (UINT64_C(64) << 20)
#define PAYLOAD_BYTES (2*B2L_DATA_CHUNK+31)
typedef struct { int fd, writable; } Image;
char endianness; /* Required by the pinned library's actual byte-order API. */

static int image_read(io_func *io, off_t offset, size_t length, void *data)
{
    Image *image = io->data;
    return offset >= 0 && (uint64_t)offset <= IMAGE_BYTES && length <= IMAGE_BYTES-(uint64_t)offset &&
        pread(image->fd, data, length, offset) == (ssize_t)length;
}
static int image_write(io_func *io, off_t offset, size_t length, void *data)
{
    Image *image = io->data;
    return image->writable && offset >= 0 && (uint64_t)offset <= IMAGE_BYTES &&
        length <= IMAGE_BYTES-(uint64_t)offset &&
        pwrite(image->fd, data, length, offset) == (ssize_t)length;
}
static void image_close(io_func *io) { (void)io; } /* Stack adapter; main owns fd. */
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
static HFSPlusCatalogFile *new_plain(Volume *volume, const char *path)
{
    HFSCatalogNodeID id = newFile(path, volume);
    REQUIRE(id >= kHFSFirstUserCatalogNodeID);
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    REQUIRE(file && file->recordType == kHFSPlusFileRecord && file->fileID == id);
    file->permissions.ownerID = 42; file->permissions.groupID = 84;
    file->permissions.fileMode = S_IFREG | 0640;
    file->createDate = 2082844801; file->contentModDate = 2082844802;
    file->attributeModDate = 2082844803; file->accessDate = 2082844804;
    file->backupDate = 0;
    REQUIRE(updateCatalog(volume, (HFSPlusCatalogRecord *)file));
    return file;
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 6 && (!strcmp(argv[5], "good") || !strcmp(argv[5], "bad-hash")));
    uint16_t order = 1;
    endianness = *(unsigned char *)&order ? IS_LITTLE_ENDIAN : IS_BIG_ENDIAN;
    int output = clone_fixture(argv[1], argv[3]);
    if (output < 0) return 2;
    Image image = {output, 1};
    io_func io = {&image, image_read, image_write, image_close};
    Volume *volume = openVolume(&io);
    REQUIRE(volume && volume->volumeHeader->signature == 0x4858 &&
            volume->catalogTree->headerRec->keyCompareType == kHFSBinaryCompare);
    uint32_t block_bytes = volume->volumeHeader->blockSize;
    int input = open(argv[2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    b2l_data_blob *source = NULL;
    REQUIRE(input >= 0 && b2l_data_blob_open(input, PAYLOAD_BYTES+7, &source) == B2L_BLOB_OK);
    REQUIRE(close(input) == 0);
    HFSPlusCatalogFile *file = new_plain(volume, "/Ordinary:Case");
    HFSPlusCatalogFile expected = *file;
    io_func *fork = openRawFile(file->fileID, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(fork);
    b2l_data_range range = {3, PAYLOAD_BYTES, {0}};
    digest(argv[4], range.sha256);
    int bad_hash = !strcmp(argv[5], "bad-hash");
    if (bad_hash) range.sha256[0] ^= 1;
    b2l_blob_error result = b2l_hfs_data_copy(source, &range, fork);
    if (bad_hash) {
        REQUIRE(result == B2L_BLOB_DIGEST);
        CLOSE(fork); free(file); closeVolume(volume);
        REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && fsync(output) == 0 && close(output) == 0);
        puts("{\"status\":\"WRONG_HASH_PARTIAL_IMAGE_REFUSED\"}");
        return 1;
    }
    REQUIRE(result == B2L_BLOB_OK && file->dataFork.logicalSize == PAYLOAD_BYTES);
    REQUIRE(b2l_hfs_data_copy(source, &range, fork) == B2L_BLOB_ARGUMENT);
    CLOSE(fork);
    HFSPlusForkData written = file->dataFork;
    REQUIRE(written.totalBlocks == written.extents[0].blockCount &&
            !memcmp(&written.extents[1], (HFSPlusExtentDescriptor[7]){{0}}, 7*sizeof(written.extents[0])));
    file->dataFork = expected.dataFork;
    REQUIRE(!memcmp(file, &expected, sizeof(expected)));
    free(file);
    file = new_plain(volume, "/ordinary:case");
    fork = openRawFile(file->fileID, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(fork);
    file->permissions.ownerFlags |= UF_COMPRESSED;
    REQUIRE(b2l_hfs_data_copy(source, &range, fork) == B2L_BLOB_ARGUMENT);
    file->permissions.ownerFlags &= (uint8_t)~UF_COMPRESSED;
    b2l_data_range empty = {PAYLOAD_BYTES+7, 0, {0}};
    digest("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", empty.sha256);
    REQUIRE(b2l_hfs_data_copy(source, &empty, fork) == B2L_BLOB_OK && !file->dataFork.logicalSize);
    CLOSE(fork); free(file); closeVolume(volume);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && fsync(output) == 0);
    image.writable = 0;
    volume = openVolume(&io);
    REQUIRE(volume);
    file = (HFSPlusCatalogFile *)getRecordFromPath("/Ordinary:Case", volume, NULL, NULL);
    REQUIRE(file && file->recordType == kHFSPlusFileRecord && file->fileID == expected.fileID);
    REQUIRE(!memcmp(&file->dataFork, &written, sizeof(written)));
    file->dataFork = expected.dataFork;
    REQUIRE(!memcmp(file, &expected, sizeof(expected)));
    file->dataFork = written;
    fork = openRawFile(file->fileID, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(fork);
    unsigned char buffer[65536];
    for (uint64_t at = 0; at < PAYLOAD_BYTES;) {
        size_t length = PAYLOAD_BYTES-at > sizeof(buffer) ? sizeof(buffer) : (size_t)(PAYLOAD_BYTES-at);
        REQUIRE(READ(fork, (off_t)at, length, buffer));
        for (size_t i = 0; i < length; i++) REQUIRE(buffer[i] == 'a');
        at += length;
    }
    CLOSE(fork); free(file);
    file = (HFSPlusCatalogFile *)getRecordFromPath("/ordinary:case", volume, NULL, NULL);
    REQUIRE(file && file->fileID != expected.fileID && !file->dataFork.logicalSize &&
            !file->dataFork.totalBlocks);
    free(file); closeVolume(volume);
    REQUIRE(close(output) == 0);
    printf("{\"status\":\"NATIVE_DATA_FORK_WRITTEN_AND_REOPENED\",\"bytes\":%u,"
           "\"block_bytes\":%u,\"extent_start\":%u,\"extent_blocks\":%u,"
           "\"all_metadata_unchanged\":true}\n", PAYLOAD_BYTES,
           block_bytes, written.extents[0].startBlock, written.extents[0].blockCount);
    return 0;
}
