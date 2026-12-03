/* Original allocator/error-unwind control; no filesystem or Apple data. */
#include <assert.h>
#include <setjmp.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static int fail_malloc, fail_realloc;
static void *test_malloc(size_t size) {
    if (fail_malloc) { fail_malloc = 0; return NULL; }
    return malloc(size);
}
static void *test_realloc(void *ptr, size_t size) {
    if (fail_realloc) { fail_realloc = 0; return NULL; }
    return realloc(ptr, size);
}
#define HFS_VERIFY_MEMORY_MALLOC test_malloc
#define HFS_VERIFY_MEMORY_REALLOC test_realloc
#include "../scripts/hfs-verify-memory.h"

typedef struct {
    jmp_buf error;
    HfsVerifyMemory allocations;
} Context;

int main(void) {
    HfsVerifyMemory memory = {0};
    unsigned char *data = hfs_verify_memory_malloc(&memory, 16);
    assert(data && memory.head);
    memset(data, 0x5a, 16);
    data = hfs_verify_memory_realloc(&memory, data, 128);
    assert(data);
    for (size_t i = 0; i < 16; ++i) assert(data[i] == 0x5a);
    assert(memory.head && !memory.head->next);
    fail_realloc = 1;
    assert(!hfs_verify_memory_realloc(&memory, data, 256));
    assert(memory.head->pointer == data && data[0] == 0x5a);
    hfs_verify_memory_cleanup(&memory);
    assert(!memory.head);

    fail_malloc = 1;
    assert(!hfs_verify_memory_malloc(&memory, 32) && !memory.head);
    fail_realloc = 1;
    assert(!hfs_verify_memory_malloc(&memory, 32) && !memory.head);
    assert(!hfs_verify_memory_calloc(&memory, SIZE_MAX, 2));
    assert(!hfs_verify_memory_malloc(&memory, 0));
    data = hfs_verify_memory_calloc(&memory, 7, 9);
    assert(data);
    for (size_t i = 0; i < 63; ++i) assert(data[i] == 0);
    hfs_verify_memory_free(&memory, data);
    hfs_verify_memory_free(&memory, NULL);
    assert(!memory.head);

    Context *context = calloc(1, sizeof(*context));
    assert(context);
    if (!setjmp(context->error)) {
        assert(hfs_verify_memory_malloc(&context->allocations, 32));
        assert(hfs_verify_memory_calloc(&context->allocations, 3, 64));
        assert(hfs_verify_memory_malloc(&context->allocations, 11));
        longjmp(context->error, 1);
    }
    hfs_verify_memory_cleanup(&context->allocations);
    assert(!context->allocations.head);
    free(context);
    return 0;
}
