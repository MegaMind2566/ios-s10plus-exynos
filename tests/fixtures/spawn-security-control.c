/* Original control of the legacy flag algorithm; compiled, never executed.
 * Bit meanings are referenced to the existing public XNU pin in SOURCES.md.
 * Unlike that older wrapper's uint16_t intermediate, this control deliberately
 * retains the measured modern 32-bit value. It is not a kernel policy adapter.
 */
typedef __UINT32_TYPE__ b2l_u32;

struct b2l_security_control {
    unsigned char prefix[172];
    b2l_u32 policy;
};

_Static_assert(__builtin_offsetof(struct b2l_security_control, policy) == 172,
    "measured 24B119 policy offset");
_Static_assert(sizeof(b2l_u32) == 4 && sizeof(void *) == 8,
    "control scalar and pointer contract");

int
b2l_security_wrapper_control(struct b2l_security_control **attributes, b2l_u32 flags)
{
    if (attributes == 0 || *attributes == 0)
        return 22;
    b2l_u32 policy = flags;
    if ((policy & 0x402) == 0)
        policy |= 1;
    if ((policy & 0x100) == 0)
        policy |= 0x200;
    (*attributes)->policy = policy;
    return 0;
}
