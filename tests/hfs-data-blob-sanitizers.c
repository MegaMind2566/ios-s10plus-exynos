/* Original intentional faults for the GCC Linux host build. Both instruments
 * stay enabled: a released-object read isolates ASan from UBSan object-size
 * preemption. The existing journal sanitizer control remains unchanged. */
#include <limits.h>
#include <stdlib.h>
#include <string.h>

static int *volatile released;
__attribute__((noinline)) static void release_object(void)
{
    int *value = malloc(sizeof(*value));
    if (!value) abort();
    *value = 7;
    released = value;
    free(value);
}

__attribute__((noinline)) static void lose_object(void)
{
    unsigned char *value = malloc(7);
    if (!value) abort();
    value[0] = 1;
    __asm__ volatile("" : : "r"(value) : "memory");
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    if (!strcmp(argv[1], "clean")) return 0;
    if (!strcmp(argv[1], "asan")) {
        release_object();
        return *released;
    }
    if (!strcmp(argv[1], "ubsan")) {
        volatile int value = INT_MAX;
        return value+argc;
    }
    if (!strcmp(argv[1], "lsan")) {
        lose_object();
        return 0;
    }
    return 2;
}
