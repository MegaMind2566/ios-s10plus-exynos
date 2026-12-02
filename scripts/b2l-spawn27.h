/* Original, narrow 24B119 wire adapter. No modern-policy/sanitizer emulation.
 * The preparer must pin the measured evidence and unchanged old header.
 * Wire gaps follow the measured scalar alignment; pointer extensions stay in
 * the separate arguments descriptor, never copied from this attribute block.
 */
#ifndef B2L_SPAWN27_H
#define B2L_SPAWN27_H

#if defined(ARM64_BOARD_CONFIG_B2L)
#define B2L_SPAWN27_OFFSET(member) __builtin_offsetof(struct _posix_spawnattr, member)
_Static_assert(sizeof(void *) == 8 && sizeof(struct _posix_spawnattr) == 248,
    "pinned old LP64 attribute size changed");
_Static_assert(B2L_SPAWN27_OFFSET(psa_reserved) == 56 &&
    B2L_SPAWN27_OFFSET(psa_options) == 128 &&
    B2L_SPAWN27_OFFSET(psa_launch_type) == 168,
    "pinned common prefix changed");
_Static_assert(B2L_SPAWN27_OFFSET(psa_sec_flags) == 170 &&
    sizeof(((struct _posix_spawnattr *)0)->psa_sec_flags) == 2,
    "pinned legacy security field changed");
_Static_assert(B2L_SPAWN27_OFFSET(psa_crash_count) == 172 &&
    B2L_SPAWN27_OFFSET(psa_throttle_timeout) == 176 &&
    B2L_SPAWN27_OFFSET(psa_kqworkloop_soft_limit) == 180 &&
    B2L_SPAWN27_OFFSET(psa_kqworkloop_hard_limit) == 184 &&
    B2L_SPAWN27_OFFSET(psa_conclave_mem_limit) == 188 &&
    B2L_SPAWN27_OFFSET(psa_ports) == 192,
    "pinned legacy tail or pointer boundary changed");

static inline uint32_t
b2l_spawn27_u32(const uint8_t *bytes)
{
    return (uint32_t)bytes[0] | (uint32_t)bytes[1] << 8 |
        (uint32_t)bytes[2] << 16 | (uint32_t)bytes[3] << 24;
}

static inline uint64_t
b2l_spawn27_u64(const uint8_t *bytes)
{
    return (uint64_t)b2l_spawn27_u32(bytes) |
        (uint64_t)b2l_spawn27_u32(bytes+4) << 32;
}

static inline int
b2l_spawn27_copyin(user_addr_t address, struct _posix_spawnattr *destination,
    size_t attribute_size, int is_64)
{
    /* Preserve the real old/32-bit copy-in, including its error result. */
    if (!is_64 || attribute_size == 248)
        return copyin(address, destination, B2L_SPAWN27_OFFSET(psa_ports));
    if (attribute_size != 256)
        return ENOTSUP;

    uint8_t wire[200];
    int error = copyin(address, wire, sizeof(wire));
    if (error)
        return error;

    uint32_t policy = b2l_spawn27_u32(wire+172);
    uint32_t options = b2l_spawn27_u32(wire+128);
    /* Only the pinned old SECFLAG / PSA_OPTION sets are implemented.
     * Nonzero sanitizers and a modern namespace/sentinel request are unsupported.
     * Do not truncate high policy bits or silently discard a new request.
     */
    if ((policy & ~((uint32_t)0x1fff)) != 0 || wire[176] != 0 ||
        (options & ~((uint32_t)0x0f)) != 0 || b2l_spawn27_u64(wire+56) != 1)
        return ENOTSUP;

    /* Bytes 169..171 and 177..179 are alignment gaps in this fixed wire model.
     * Preserve every old prefix field through the one-byte launch type.
     * Do not touch extension pointers or the separate descriptor's contents.
     */
    memcpy(destination, wire, 169);
    destination->psa_sec_flags = (uint16_t)policy;
    destination->psa_crash_count = b2l_spawn27_u32(wire+180);
    destination->psa_throttle_timeout = b2l_spawn27_u32(wire+184);
    destination->psa_kqworkloop_soft_limit = b2l_spawn27_u32(wire+188);
    destination->psa_kqworkloop_hard_limit = b2l_spawn27_u32(wire+192);
    destination->psa_conclave_mem_limit = b2l_spawn27_u32(wire+196);
    return 0;
}
#undef B2L_SPAWN27_OFFSET
#endif
#endif
