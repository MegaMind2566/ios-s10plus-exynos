/* Original type-only Linux adapter. The exact widths are defined by pinned
 * XNU ac9718fb1af618d5ce8678d0dc6e8a58f252216f bsd/sys/_types.h:101-102.
 * The reference journal translation unit invokes no UUID operations. */
#ifndef B2L_JOURNAL_UUID_TYPES_H
#define B2L_JOURNAL_UUID_TYPES_H
typedef unsigned char uuid_t[16];
typedef char uuid_string_t[37];
#endif
