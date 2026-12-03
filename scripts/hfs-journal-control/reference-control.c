/* Original inert-fixture harness. Links unchanged Apple journal replay privately.
 * Input is read-only; callbacks can write only two expected volume-header sectors
 * in a newly exclusively created 64-MiB regular-file copy. No device or mount. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "check.h"
#include "fsck_journal.h"
#include <hfs/hfs_format.h>

_Static_assert(sizeof(journal_header) == 48, "journal header layout changed");
_Static_assert(JOURNAL_HEADER_CKSUM_SIZE == 44, "journal checksum coverage changed");
_Static_assert(sizeof(block_list_header) == 32, "block-list checksum coverage changed");
_Static_assert(sizeof(JournalInfoBlock) == 180, "JIB layout changed");
_Static_assert(offsetof(JournalInfoBlock, offset) == 36, "JIB offset field changed");

struct journal_debug_state state = {1};
int ctx;
static int target = -1, rejected;
static unsigned seen, records;
static uint64_t image_bytes;
static unsigned char expected[1024];

void fsck_print(int context, int type, const char *format, ...)
{
    (void)context;
    (void)type;
    va_list arguments;
    va_start(arguments, format);
    vfprintf(stderr, format, arguments);
    va_end(arguments);
}

static int write_expected(off_t offset, void *data, size_t length)
{
    unsigned index;
    if (offset == 1024) index = 0;
    else if (offset >= 0 && (uint64_t)offset == image_bytes-1024) index = 1;
    else goto refuse;
    if (length != 512 || (seen & (1u << index)) ||
        memcmp(data, expected+512*index, 512)) goto refuse;
    if (pwrite(target, data, length, offset) != (ssize_t)length) goto refuse;
    seen |= 1u << index;
    records++;
    return 0;
refuse:
    rejected = 1;
    return -1;
}

static int regular_input(const char *path, uint64_t bytes)
{
    int fd = open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    struct stat value;
    if (fd < 0) return -1;
    if (fstat(fd, &value) || !S_ISREG(value.st_mode) ||
        value.st_size < 0 || (uint64_t)value.st_size != bytes) {
        close(fd);
        return -1;
    }
    return fd;
}

static int decimal(const char *text, uint64_t *value)
{
    if (!text[0]) return -1;
    for (const char *p = text; *p; p++)
        if (*p < '0' || *p > '9') return -1;
    errno = 0;
    char *end;
    unsigned long long parsed = strtoull(text, &end, 10);
    if (errno || *end) return -1;
    *value = parsed;
    return 0;
}

int main(int argc, char **argv)
{
    int input = -1, facts = -1, status = 1, reference_result = -2;
    uint64_t offset, length, wanted;
    unsigned char buffer[65536];
    struct stat original, after, output;
    image_bytes = 64ull << 20;
    if (argc != 7 || decimal(argv[4], &offset) || decimal(argv[5], &length) ||
        decimal(argv[6], &wanted) || (wanted != 0 && wanted != 2) ||
        offset < 1536 || offset % 512 ||
        length < (256u << 10) || length > (1u << 20) || length % 512 ||
        offset > image_bytes-1024-length) goto done;
    input = regular_input(argv[1], image_bytes);
    facts = regular_input(argv[2], sizeof(expected));
    if (input < 0 || facts < 0 || fstat(input, &original) ||
        pread(facts, expected, sizeof(expected), 0) != (ssize_t)sizeof(expected)) goto done;
    target = open(argv[3], O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (target < 0 || fstat(target, &output) || !S_ISREG(output.st_mode) ||
        output.st_size != 0 || output.st_nlink != 1) goto done;
    for (uint64_t position = 0; position < image_bytes; position += sizeof(buffer)) {
        if (pread(input, buffer, sizeof(buffer), (off_t)position) != (ssize_t)sizeof(buffer) ||
            pwrite(target, buffer, sizeof(buffer), (off_t)position) != (ssize_t)sizeof(buffer))
            goto done;
    }
    reference_result = journal_open(input, (off_t)offset, (off_t)length, 512, 0,
                                    "inert-regular-file-only",
                                    ^(off_t at, void *bytes, size_t count) {
                                        return write_expected(at, bytes, count);
                                    });
    if (fsync(target) || fstat(input, &after) ||
        after.st_dev != original.st_dev || after.st_ino != original.st_ino ||
        after.st_size != original.st_size ||
        after.st_mtim.tv_sec != original.st_mtim.tv_sec ||
        after.st_mtim.tv_nsec != original.st_mtim.tv_nsec) goto done;
    status = (reference_result == 0 && !rejected && records == wanted &&
              seen == (wanted == 2 ? 3u : 0u)) ? 0 : 1;
done:
    if (input >= 0 && close(input)) status = 1;
    if (facts >= 0 && close(facts)) status = 1;
    if (target >= 0 && close(target)) status = 1;
    printf("{\"status\":\"%s\",\"reference_exit\":%d,\"callback_records\":%u,"
           "\"callback_bytes\":%u,\"callback_rejected\":%s,"
           "\"input_opened_readonly\":true,\"phone_access\":false,"
           "\"flash_clearance\":\"BLOCKED\"}\n",
           status ? "FAILED" : "INERT_REFERENCE_CONTROL_PASSED",
           reference_result, records, records*512, rejected ? "true" : "false");
    return status;
}
