/* Original adapter ABI/control helper. All files are synthetic/private. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

extern ssize_t __read_chk(int, void *, size_t, size_t);
#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "formatter cache control failed line %d: %s\n", __LINE__, #test); return 1; \
} } while (0)
int main(int argc, char **argv)
{
    REQUIRE(argc == 4);
    int fd = open(argv[1], O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    REQUIRE(fd >= 0);
    if (!strcmp(argv[3], "fortify")) {
        char data[8];
        volatile size_t too_many = 16;
        ssize_t got = __read_chk(fd, data, too_many, sizeof(data));
        return got >= 0 ? 2 : 3;
    }
    REQUIRE(pwrite64(fd, "hello", 5, 1021) == 5);
    char data[8] = {0};
    REQUIRE(lseek(fd, 1021, SEEK_SET) == 1021);
    REQUIRE(__read_chk(fd, data, 5, sizeof(data)) == 5 && !memcmp(data, "hello", 5));
    REQUIRE(lseek(fd, 0, SEEK_CUR) == 1026);
    REQUIRE(pwrite64(fd, "tail", 4, (64 << 20)-4) == 4 && close(fd) == 0);
    int other = open(argv[2], O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
    REQUIRE(other >= 0 && pwrite64(other, "other", 5, 7) == 5 && close(other) == 0);
    puts("{\"status\":\"FORMATTER_CACHE_ABI_PASSTHROUGH_AND_CHECKED_READ_PASSED\"}");
    return 0;
}
