/* Original synthetic LP64 model and copy-in boundary tests, not XNU runtime. */
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint64_t user_addr_t;
struct _posix_spawnattr {
    uint8_t before_reserved[56];
    uint64_t psa_reserved;
    uint8_t before_options[64];
    uint32_t psa_options;
    uint8_t before_launch[36];
    uint8_t psa_launch_type, padding;
    uint16_t psa_sec_flags;
    uint32_t psa_crash_count, psa_throttle_timeout;
    uint32_t psa_kqworkloop_soft_limit, psa_kqworkloop_hard_limit;
    uint32_t psa_conclave_mem_limit;
    void *psa_ports, *other_extensions[6];
};

static unsigned char input[256];
static size_t read_bytes;
static int read_error, read_calls;
static int copyin(user_addr_t address, void *target, size_t length)
{
    assert(address == 0x1234);
    read_calls++;
    read_bytes = length;
    if (read_error)
        return read_error;
    assert(length <= 200);
    memcpy(target, input, length);
    return 0;
}

#define ARM64_BOARD_CONFIG_B2L 1
#include "b2l-spawn27.h"

static void put32(size_t offset, uint32_t value)
{
    for (unsigned index = 0; index < 4; index++)
        input[offset+index] = (unsigned char)(value >> (index*8));
}

static void reset(void)
{
    memset(input, 0, sizeof(input));
    input[56] = 1;
    read_bytes = 0;
    read_error = read_calls = 0;
}

int main(void)
{
    struct _posix_spawnattr destination, before;
    reset();
    input[168] = 3;
    put32(172, 0x1fff);
    for (unsigned index = 0; index < 5; index++)
        put32(180+index*4, 101+index);
    memset(&destination, 0xa5, sizeof(destination));
    memcpy(&before, &destination, sizeof(before));
    assert(b2l_spawn27_copyin(0x1234, &destination, 256, 1) == 0);
    assert(read_calls == 1 && read_bytes == 200);
    assert(destination.psa_launch_type == 3 && destination.psa_sec_flags == 0x1fff);
    assert(destination.psa_crash_count == 101 && destination.psa_throttle_timeout == 102);
    assert(destination.psa_kqworkloop_soft_limit == 103 && destination.psa_kqworkloop_hard_limit == 104);
    assert(destination.psa_conclave_mem_limit == 105);
    assert(!memcmp((unsigned char *)&destination+192, (unsigned char *)&before+192, sizeof(destination)-192));

    for (unsigned kind = 0; kind < 4; kind++) {
        reset();
        if (kind == 0) put32(172, 0x2000);
        if (kind == 1) input[176] = 1;
        if (kind == 2) put32(128, 0x10);
        if (kind == 3) input[56] = 2;
        memset(&destination, 0xa5, sizeof(destination));
        memcpy(&before, &destination, sizeof(before));
        assert(b2l_spawn27_copyin(0x1234, &destination, 256, 1) == ENOTSUP);
        assert(!memcmp(&destination, &before, sizeof(before)));
    }

    reset();
    read_error = EFAULT;
    assert(b2l_spawn27_copyin(0x1234, &destination, 256, 1) == EFAULT);
    assert(read_bytes == 200);
    for (unsigned mode = 0; mode < 2; mode++) {
        reset();
        memset(input, 0x53, 192);
        assert(b2l_spawn27_copyin(0x1234, &destination, mode ? 256 : 248, mode ? 0 : 1) == 0);
        assert(read_bytes == 192 && !memcmp(&destination, input, 192));
        reset();
        read_error = EFAULT;
        assert(b2l_spawn27_copyin(0x1234, &destination, mode ? 256 : 248, mode ? 0 : 1) == EFAULT);
    }
    reset();
    assert(b2l_spawn27_copyin(0x1234, &destination, 257, 1) == ENOTSUP && read_calls == 0);
    puts("PASS: guarded translation, unsupported requests, copy faults and legacy routing");
    return 0;
}
