/* Original intentional faults: the native fatal sanitizer configuration must
 * reject every fault while the clean path succeeds. Never a production helper. */
#include <limits.h>
#include <stdlib.h>
#include <string.h>

__attribute__((noinline)) static void lose_allocation(void)
{
    unsigned char *p = malloc(7);
    if (!p) abort();
    p[0] = 1;
    __asm__ volatile("" : : "r"(p) : "memory");
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    if (!strcmp(argv[1], "clean")) return 0;
    if (!strcmp(argv[1], "asan")) {
        volatile int *p = malloc(sizeof(int));
        if (!p) abort();
        p[argc-1] = 7;
        free((void *)p);
        return 0;
    }
    if (!strcmp(argv[1], "ubsan")) {
        volatile int value = INT_MAX;
        return value+argc;
    }
    if (!strcmp(argv[1], "lsan")) {
        lose_allocation();
        return 0;
    }
    return 2;
}
