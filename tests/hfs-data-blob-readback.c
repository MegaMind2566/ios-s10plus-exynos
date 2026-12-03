/* Original no-write native readback control. Arguments are explicit host input,
 * whole-blob size, selected offset/length and expected lowercase SHA256.
 * No firmware-derived path, filesystem writer or linker fault hooks. */
#define _GNU_SOURCE
#include "hfs-data-blob.h"
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int number(const char *text, uint64_t *value)
{
    *value = 0;
    if (!*text) return 0;
    for (; *text; text++) {
        if (*text < '0' || *text > '9') return 0;
        unsigned digit = (unsigned)(*text-'0');
        if (*value > (UINT64_MAX-digit)/10) return 0;
        *value = *value*10+digit;
    }
    return 1;
}

static int sha256(const char *text, unsigned char output[32])
{
    const char *alphabet = "0123456789abcdef";
    if (strlen(text) != 64) return 0;
    for (unsigned i = 0; i < 64; i++) {
        const char *found = strchr(alphabet, text[i]);
        if (!found) return 0;
        unsigned nibble = (unsigned)(found-alphabet);
        if (!(i & 1u)) output[i/2] = (unsigned char)(nibble << 4);
        else output[i/2] |= (unsigned char)nibble;
    }
    return 1;
}

typedef struct { uint64_t bytes, calls; } Receipt;
static int count_bytes(void *context, uint64_t offset, const unsigned char *data, size_t length)
{
    Receipt *receipt = context;
    (void)data;
    if (offset != receipt->bytes || !length || length > B2L_DATA_CHUNK) return 1;
    receipt->bytes += length;
    receipt->calls++;
    return 0;
}

int main(int argc, char **argv)
{
    b2l_data_range range = {0, 0, {0}};
    uint64_t expected;
    if (argc != 6 || !number(argv[2], &expected) || !number(argv[3], &range.offset) ||
        !number(argv[4], &range.length) || !sha256(argv[5], range.sha256)) return 2;
    int fd = open(argv[1], O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0) return 1;
    b2l_data_blob *source = NULL;
    b2l_blob_error error = b2l_data_blob_open(fd, expected, &source);
    if (close(fd) && error == B2L_BLOB_OK) error = B2L_BLOB_SOURCE;
    Receipt receipt = {0, 0};
    if (error == B2L_BLOB_OK)
        error = b2l_data_blob_scan(source, &range, count_bytes, &receipt);
    if (b2l_data_blob_close(&source) != B2L_BLOB_OK) error = B2L_BLOB_SOURCE;
    printf("{\"status\":\"%s\",\"error\":%d,\"bytes\":%" PRIu64
           ",\"callbacks\":%" PRIu64 "}\n",
           error == B2L_BLOB_OK ? "SELECTED_RANGE_VERIFIED" : "FAILED",
           (int)error, receipt.bytes, receipt.calls);
    return error == B2L_BLOB_OK ? 0 : 1;
}
