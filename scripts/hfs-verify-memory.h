/* Original per-check allocation ownership for setjmp/longjmp error cleanup.
 * The owning context must outlive the jump; no parser predicate is changed. */
#ifndef HFS_VERIFY_MEMORY_H
#define HFS_VERIFY_MEMORY_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifndef HFS_VERIFY_MEMORY_MALLOC
#define HFS_VERIFY_MEMORY_MALLOC malloc
#endif
#ifndef HFS_VERIFY_MEMORY_REALLOC
#define HFS_VERIFY_MEMORY_REALLOC realloc
#endif

typedef struct HfsVerifyAllocation {
    void *pointer;
    struct HfsVerifyAllocation *next;
} HfsVerifyAllocation;
typedef struct {
    HfsVerifyAllocation *head;
} HfsVerifyMemory;

static void *hfs_verify_memory_realloc(HfsVerifyMemory *memory, void *pointer, size_t size) {
    HfsVerifyAllocation *entry = NULL, *created = NULL;
    void *replacement;
    if (!size) return NULL;
    if (pointer) {
        for (entry = memory->head; entry && entry->pointer != pointer; entry = entry->next) {}
        if (!entry) abort();
    } else {
        created = HFS_VERIFY_MEMORY_MALLOC(sizeof(*created));
        if (!created) return NULL;
        entry = created;
    }
    replacement = HFS_VERIFY_MEMORY_REALLOC(pointer, size);
    if (!replacement) {
        free(created);
        return NULL;
    }
    entry->pointer = replacement;
    if (created) {
        entry->next = memory->head;
        memory->head = entry;
    }
    return replacement;
}

static void *hfs_verify_memory_malloc(HfsVerifyMemory *memory, size_t size) {
    return hfs_verify_memory_realloc(memory, NULL, size);
}

static void *hfs_verify_memory_calloc(HfsVerifyMemory *memory, size_t count, size_t size) {
    void *pointer;
    if (!size || !count || count > SIZE_MAX / size) return NULL;
    pointer = hfs_verify_memory_malloc(memory, count * size);
    if (pointer) memset(pointer, 0, count * size);
    return pointer;
}

static void hfs_verify_memory_free(HfsVerifyMemory *memory, void *pointer) {
    HfsVerifyAllocation **link = &memory->head, *entry;
    if (!pointer) return;
    while (*link && (*link)->pointer != pointer) link = &(*link)->next;
    if (!*link) abort();
    entry = *link;
    *link = entry->next;
    free(entry->pointer);
    free(entry);
}

static void hfs_verify_memory_cleanup(HfsVerifyMemory *memory) {
    while (memory->head) hfs_verify_memory_free(memory, memory->head->pointer);
}
#endif
