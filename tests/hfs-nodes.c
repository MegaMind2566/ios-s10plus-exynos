/* Original actual-library namespace control. DAMP fixture I/O is deliberately
 * local: no changes to the previously accepted fork control or production code. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hfs-nodes.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "native node control failed at line %d: %s\n", __LINE__, #test); exit(1); \
} } while (0)
#define IMAGE_BYTES (UINT64_C(64) << 20)
char endianness;
typedef struct { int fd, writable; } Image;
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
        length <= IMAGE_BYTES-(uint64_t)offset && pwrite(image->fd, data, length, offset) == (ssize_t)length;
}
static void borrowed_close(io_func *io) { (void)io; } /* main closes the borrowed fd. */
static int clone(const char *input, const char *output)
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
    REQUIRE(close(in) == 0 && fsync(out) == 0);
    return out;
}
static HFSPlusCatalogFile *file_by_id(Volume *volume, uint32_t id)
{
    HFSPlusCatalogRecord *record = getRecordByCNID(id, volume);
    REQUIRE(record && record->recordType == kHFSPlusFileRecord);
    return (HFSPlusCatalogFile *)record;
}
static void check_visible(Volume *volume, const char *path, uint32_t inode)
{
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordFromPath(path, volume, NULL, NULL);
    REQUIRE(file && file->recordType == kHFSPlusFileRecord && file->fileID == inode);
    REQUIRE(file->permissions.ownerID == 501 && file->permissions.groupID == 20 &&
            file->permissions.fileMode == (S_IFREG | 0751) && file->permissions.special.linkCount == 2);
    io_func *data = openRawFile(inode, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    unsigned char bytes[3];
    REQUIRE(data && file->dataFork.logicalSize == 3 && READ(data, 0, 3, bytes) && !memcmp(bytes, "abc", 3));
    CLOSE(data); free(file);
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 4);
    uint16_t order = 1;
    endianness = *(unsigned char *)&order ? IS_LITTLE_ENDIAN : IS_BIG_ENDIAN;
    int output = clone(argv[1], argv[3]);
    if (output < 0) return 2;
    Image image = {output, 1};
    io_func io = {&image, image_read, image_write, borrowed_close};
    Volume *volume = openVolume(&io);
    REQUIRE(volume && volume->volumeHeader->signature == 0x4858);
    uint32_t private_id = 0, upper = 0, lower = 0, inode = 0, a = 0, b = 0, plain = 0, link = 0;
    b2l_hfs_metadata directory = {501, 20, 0, S_IFDIR | 0750, {2082844801,2082844802,2082844803,2082844804}};
    b2l_hfs_metadata regular = directory; regular.mode = S_IFREG | 0751;
    b2l_hfs_metadata symlink = directory; symlink.mode = S_IFLNK | 0777;
    REQUIRE(b2l_hfs_private_directory(volume, &private_id) == B2L_BLOB_OK && private_id >= 16);
    uint32_t rejected = 0, next = volume->volumeHeader->nextCatalogID;
    REQUIRE(b2l_hfs_private_directory(volume, &rejected) == B2L_BLOB_ARGUMENT && !rejected);
    REQUIRE(b2l_hfs_node_new(volume, 2, "Parent", &directory, &upper) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_node_new(volume, 2, "parent", &directory, &lower) == B2L_BLOB_OK && lower != upper);
    REQUIRE(b2l_hfs_node_new(volume, 2, "Parent", &directory, &rejected) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_hfs_node_new(volume, 2, "../bad", &directory, &rejected) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_hfs_node_new(volume, 2, "\xc3\xa8", &directory, &rejected) == B2L_BLOB_ARGUMENT);
    REQUIRE(!rejected && volume->volumeHeader->nextCatalogID == next+2);
    REQUIRE(b2l_hfs_inode_new(volume, &regular, &inode) == B2L_BLOB_OK);
    int input = open(argv[2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    b2l_data_blob *source = NULL;
    REQUIRE(input >= 0 && b2l_data_blob_open(input, 10, &source) == B2L_BLOB_OK && close(input) == 0);
    HFSPlusCatalogFile *file = file_by_id(volume, inode);
    io_func *fork = openRawFile(inode, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    b2l_data_range range = {3, 3, {
        0xba,0x78,0x16,0xbf,0x8f,0x01,0xcf,0xea,0x41,0x41,0x40,0xde,0x5d,0xae,0x22,0x23,
        0xb0,0x03,0x61,0xa3,0x96,0x17,0x7a,0x9c,0xb4,0x10,0xff,0x61,0xf2,0x00,0x15,0xad}};
    REQUIRE(fork && b2l_hfs_data_copy(source, &range, fork) == B2L_BLOB_OK);
    CLOSE(fork); free(file);
    REQUIRE(b2l_data_blob_close(&source) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_file_link(volume, upper, "Alias", inode, &a) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_file_link(volume, lower, "alias:case", inode, &b) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_node_metadata(volume, a, &regular) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_hfs_node_new(volume, upper, "plain", &regular, &plain) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_node_new(volume, lower, "Jump:Now", &symlink, &link) == B2L_BLOB_OK);
    const unsigned char target[] = "../Parent/Alias";
    REQUIRE(b2l_hfs_symlink_write(volume, link, target, sizeof(target)-1) == B2L_BLOB_OK);
    REQUIRE(b2l_hfs_symlink_write(volume, link, target, sizeof(target)-1) == B2L_BLOB_ARGUMENT);
    REQUIRE(b2l_hfs_node_metadata(volume, upper, &directory) == B2L_BLOB_OK);
    closeVolume(volume); REQUIRE(fsync(output) == 0);
    image.writable = 0; volume = openVolume(&io);
    REQUIRE(volume && volume->metadataDir == private_id);
    check_visible(volume, "/Parent/Alias", inode);
    check_visible(volume, "/parent/alias:case", inode);
    file = file_by_id(volume, inode);
    REQUIRE(file->reserved1 == b && (file->flags & kHFSHasLinkChainMask));
    free(file); file = file_by_id(volume, a);
    REQUIRE(file->permissions.ownerID == b && file->permissions.groupID == 0 &&
            file->permissions.special.iNodeNum == inode);
    uint32_t stub_date = file->createDate;
    free(file); file = file_by_id(volume, b);
    REQUIRE(file->permissions.ownerID == 0 && file->permissions.groupID == a &&
            file->permissions.special.iNodeNum == inode && file->createDate == stub_date);
    free(file); file = file_by_id(volume, link);
    unsigned char actual[sizeof(target)-1];
    fork = openRawFile(link, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    REQUIRE(file->permissions.fileMode == (S_IFLNK | 0777) &&
            file->userInfo.fileType == kSymLinkFileType && file->userInfo.fileCreator == kSymLinkCreator &&
            file->dataFork.logicalSize == sizeof(actual) && fork && READ(fork, 0, sizeof(actual), actual) &&
            !memcmp(actual, target, sizeof(actual)));
    CLOSE(fork); free(file);
    HFSPlusCatalogFolder *folder = (HFSPlusCatalogFolder *)getRecordByCNID(upper, volume);
    REQUIRE(folder && folder->recordType == kHFSPlusFolderRecord && folder->valence == 2 &&
            !folder->folderCount && folder->permissions.ownerID == 501);
    free(folder);
    folder = (HFSPlusCatalogFolder *)getRecordByCNID(private_id, volume);
    REQUIRE(folder && folder->createDate == stub_date && folder->valence == 1);
    free(folder); closeVolume(volume); REQUIRE(close(output) == 0);
    printf("{\"status\":\"NATIVE_NAMESPACE_AND_HARDLINK_CHAIN_VERIFIED\","
           "\"private_id\":%u,\"upper_id\":%u,\"lower_id\":%u,\"inode_id\":%u,"
           "\"first_alias_id\":%u,\"second_alias_id\":%u,\"plain_id\":%u,\"symlink_id\":%u}\n",
           private_id, upper, lower, inode, a, b, plain, link);
    return 0;
}
