/* Original large-catalog growth/error controls; no image or Apple payload. */
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static size_t realloc_calls;
static int fail_realloc;
static void *test_realloc(void *pointer, size_t size) {
    realloc_calls++;
    if (fail_realloc) { fail_realloc = 0; return NULL; }
    return realloc(pointer, size);
}
#define HFS_VERIFY_MEMORY_REALLOC test_realloc
#include "../scripts/hfs-verify-array.h"

typedef struct { uint32_t values[6]; } Item;

int main(void) {
    HfsVerifyMemory memory = {0};
    size_t capacity = 0;
    Item *items = NULL;
    for (size_t i = 0; i < 750000; i++) {
        items = hfs_verify_array_append(&memory, items, &capacity, i, sizeof(*items));
        assert(items && capacity > i && capacity <= 1048576);
        for (unsigned j = 0; j < 6; j++) items[i].values[j] = (uint32_t)i+j;
    }
    assert(realloc_calls <= 16 && capacity >= 750000);
    for (size_t i = 0; i < 750000; i++)
        for (unsigned j = 0; j < 6; j++) assert(items[i].values[j] == (uint32_t)i+j);
    hfs_verify_memory_cleanup(&memory);
    assert(!memory.head);

    capacity = 0; realloc_calls = 0; fail_realloc = 1;
    assert(!hfs_verify_array_append(&memory, NULL, &capacity, 0, sizeof(Item)));
    assert(!memory.head && !capacity && realloc_calls == 1);
    items = hfs_verify_array_append(&memory, NULL, &capacity, 0, sizeof(Item));
    assert(items && capacity == 64);
    memset(items, 0x5a, capacity*sizeof(*items));
    size_t calls = realloc_calls;
    assert(hfs_verify_array_append(&memory, items, &capacity, 7, sizeof(Item)) == items);
    assert(realloc_calls == calls);
    fail_realloc = 1;
    assert(!hfs_verify_array_append(&memory, items, &capacity, 64, sizeof(Item)));
    assert(capacity == 64 && memory.head->pointer == items && !memory.head->next);
    for (size_t i = 0; i < capacity*sizeof(*items); i++) assert(((unsigned char *)items)[i] == 0x5a);
    Item *grown = hfs_verify_array_append(&memory, items, &capacity, 64, sizeof(Item));
    assert(grown && capacity == 128);
    for (size_t i = 0; i < 64*sizeof(*items); i++) assert(((unsigned char *)grown)[i] == 0x5a);
    items = grown; calls = realloc_calls;
    assert(!hfs_verify_array_append(NULL, items, &capacity, 0, sizeof(Item)));
    assert(!hfs_verify_array_append(&memory, items, NULL, 0, sizeof(Item)));
    assert(!hfs_verify_array_append(&memory, items, &capacity, 0, 0));
    assert(!hfs_verify_array_append(&memory, items, &capacity, SIZE_MAX, sizeof(Item)));
    assert(!hfs_verify_array_append(&memory, items, &capacity, 129, sizeof(Item)));
    assert(!hfs_verify_array_append(&memory, items, &capacity, 128, SIZE_MAX));
    assert(!hfs_verify_array_append(&memory, NULL, &capacity, 0, sizeof(Item)));
    size_t zero = 0;
    assert(!hfs_verify_array_append(&memory, items, &zero, 0, sizeof(Item)));
    assert(realloc_calls == calls && capacity == 128 && !zero);
    hfs_verify_memory_cleanup(&memory);
    void *empty = hfs_verify_memory_calloc(&memory, 1, 1);
    assert(empty && !*(unsigned char *)empty);
    hfs_verify_memory_free(&memory, empty);
    assert(!memory.head);
    return 0;
}
