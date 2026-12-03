/* Original Linux adapter using compiler byte-swap intrinsics. */
#include <stdint.h>
#define OSSwapInt16(value) __builtin_bswap16((uint16_t)(value))
#define OSSwapInt32(value) __builtin_bswap32((uint32_t)(value))
#define OSSwapInt64(value) __builtin_bswap64((uint64_t)(value))
