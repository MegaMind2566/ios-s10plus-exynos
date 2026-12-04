/* Original geometric reserve for one appended verifier catalog item.
 * The existing per-check owner retains every allocation on error/longjmp. */
#ifndef HFS_VERIFY_ARRAY_H
#define HFS_VERIFY_ARRAY_H
#include "hfs-verify-memory.h"

static void *hfs_verify_array_append(HfsVerifyMemory *memory, void *pointer,
                                     size_t *capacity, size_t count, size_t width) {
    if (!memory || !capacity || !width) return NULL;
    size_t limit = SIZE_MAX/width;
    if (*capacity > limit || count > *capacity || count >= limit ||
        ((*capacity == 0) != (pointer == NULL))) return NULL;
    if (count < *capacity) return pointer;
    size_t next = *capacity ? (*capacity > limit/2 ? limit : *capacity*2)
                            : (limit < 64 ? limit : 64);
    if (next <= count) return NULL;
    void *replacement = hfs_verify_memory_realloc(memory, pointer, next*width);
    if (replacement) *capacity = next;
    return replacement;
}
#endif
