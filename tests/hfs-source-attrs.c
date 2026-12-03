/* Original actual-library inactive-attribute control, not an Apple codec test. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hfs-source-attrs.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "source attribute control failed at line %d: %s\n", __LINE__, #test); \
    exit(1); \
} } while (0)
#define IMAGE_BYTES (UINT64_C(64) << 20)
typedef struct { int fd, writable; } Image;
char endianness;
static int image_read(io_func *io, off_t at, size_t length, void *data)
{
    Image *image = io->data;
    return at >= 0 && (uint64_t)at <= IMAGE_BYTES && length <= IMAGE_BYTES-(uint64_t)at &&
        pread(image->fd, data, length, at) == (ssize_t)length;
}
static int image_write(io_func *io, off_t at, size_t length, void *data)
{
    Image *image = io->data;
    return image->writable && at >= 0 && (uint64_t)at <= IMAGE_BYTES &&
        length <= IMAGE_BYTES-(uint64_t)at &&
        pwrite(image->fd, data, length, at) == (ssize_t)length;
}
static void image_close(io_func *io) { (void)io; }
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
static void digest(const char *text, unsigned char output[32])
{
    REQUIRE(strlen(text) == 64);
    for (unsigned i = 0; i < 32; i++) {
        unsigned value;
        REQUIRE(sscanf(text+2*i, "%2x", &value) == 1);
        output[i] = (unsigned char)value;
    }
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 7);
    uint16_t order = 1;
    endianness = *(unsigned char *)&order ? IS_LITTLE_ENDIAN : IS_BIG_ENDIAN;
    int output = clone_fixture(argv[1], argv[3]);
    if (output < 0) return 2;
    unsigned long requested = strtoul(argv[5], NULL, 10);
    REQUIRE(requested > 0 && requested <= 65535);
    Image image = {output, 1};
    io_func io = {&image, image_read, image_write, image_close};
    Volume *volume = openVolume(&io);
    REQUIRE(volume && volume->attrTree &&
            volume->volumeHeader->signature == 0x4858 &&
            volume->catalogTree->headerRec->keyCompareType == kHFSBinaryCompare);
    int symlink = !strncmp(argv[6], "symlink", 7);
    uint32_t id = symlink ? 25 : 21;
    b2l_source_attribute attribute = symlink ? B2L_SOURCE_SYMLINK : B2L_SOURCE_DECMPFS;
    const char *name = symlink ? B2L_SOURCE_SYMLINK_NAME : B2L_SOURCE_DECMPFS_NAME;
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    REQUIRE(file && file->recordType == kHFSPlusFileRecord);
    HFSPlusCatalogFile before = *file;
    free(file);
    int input = open(argv[2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    b2l_data_blob *source = NULL;
    REQUIRE(input >= 0 && b2l_data_blob_open(input, requested+7, &source) == B2L_BLOB_OK);
    REQUIRE(close(input) == 0);
    b2l_data_range range = {3, requested, {0}};
    digest(argv[4], range.sha256);
    b2l_data_range too_large = range;
    too_large.length = 65535;
    REQUIRE(b2l_hfs_source_attr_copy(volume, id, attribute, source, &too_large) == B2L_BLOB_RANGE);
    too_large.length = 0;
    REQUIRE(b2l_hfs_source_attr_copy(volume, id, attribute, source, &too_large) == B2L_BLOB_RANGE);
    REQUIRE(b2l_hfs_source_attr_copy(volume, 22, attribute, source, &range) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_hfs_source_attr_copy(volume, id, (b2l_source_attribute)3, source, &range) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_hfs_source_attr_copy(volume, symlink ? 21 : 25, attribute, source, &range) == B2L_BLOB_ARGUMENT);
    file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    REQUIRE(file);
    file->permissions.ownerFlags |= UF_COMPRESSED;
    REQUIRE(updateCatalog(volume, (HFSPlusCatalogRecord *)file));
    REQUIRE(b2l_hfs_source_attr_copy(volume, id, attribute, source, &range) == B2L_BLOB_ARGUMENT);
    file->permissions.ownerFlags &= (uint8_t)~UF_COMPRESSED;
    REQUIRE(updateCatalog(volume, (HFSPlusCatalogRecord *)file));
    free(file);
    uint8_t active_header[16] = {0};
    REQUIRE(setAttribute(volume, id, "com.apple.decmpfs", active_header, sizeof(active_header)));
    REQUIRE(b2l_hfs_source_attr_copy(volume, id, attribute, source, &range) == B2L_BLOB_ARGUMENT);
    REQUIRE(unsetAttribute(volume, id, "com.apple.decmpfs"));
    int bad_hash = !strcmp(argv[6], "bad-hash");
    int malformed = strstr(argv[6], "malformed") != NULL;
    if (bad_hash) range.sha256[0] ^= 1;
    b2l_blob_error result = b2l_hfs_source_attr_copy(volume, id, attribute, source, &range);
    if (bad_hash || malformed) {
        REQUIRE(result == (bad_hash ? B2L_BLOB_DIGEST : B2L_BLOB_ARGUMENT));
        uint8_t *value = NULL;
        REQUIRE(getAttribute(volume, id, name, &value) == 0 && !value);
        file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
        REQUIRE(file && !memcmp(file, &before, sizeof(before)));
        free(file);
    } else {
        REQUIRE(result == B2L_BLOB_OK);
        REQUIRE(b2l_hfs_source_attr_copy(volume, id, attribute, source, &range) == B2L_BLOB_ARGUMENT);
    }
    closeVolume(volume);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK && fsync(output) == 0);
    image.writable = 0;
    volume = openVolume(&io);
    REQUIRE(volume);
    if (!bad_hash && !malformed) {
        file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
        before.flags |= kHFSHasAttributesMask;
        REQUIRE(file && !memcmp(file, &before, sizeof(before)));
        free(file);
        uint8_t *value = NULL, *active = NULL;
        REQUIRE(getAttribute(volume, id, name, &value) == requested && value);
        input = open(argv[2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        unsigned char original[65535];
        REQUIRE(input >= 0 && pread(input, original, requested, 3) == (ssize_t)requested &&
                !memcmp(original, value, requested) && close(input) == 0);
        free(value);
        REQUIRE(getAttribute(volume, id, "com.apple.decmpfs", &active) == 0 && !active);
    }
    closeVolume(volume);
    REQUIRE(close(output) == 0);
    puts("{\"status\":\"NATIVE_INACTIVE_ATTRIBUTE_CONTROL_PASSED\"}");
    return 0;
}
