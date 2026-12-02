# Guarded 24B119 spawn translation: experimental component

The original `scripts/b2l-spawn27.h` is implemented and host-tested. It is
**not yet wired into prepared XNU**, built as a kernel, executed on the handset
or a complete modern-policy implementation.

## Narrow supported contract

- B2L only, with compile-time assertions of the pinned old LP64 size/offsets.
- Normal old 248-byte and 32-bit-process paths retain the original 192-byte
  prefix copy-in and its error result.
- Exactly 256-byte 64-bit attributes use the measured 200-byte prefix.
  Unknown nonzero 64-bit sizes refuse with ENOTSUP in this new profile.
- Preserve the common prefix through launch type; translate measured security
  policy to the old 16-bit field only if every bit belongs to the pinned legacy
  SECFLAG set (`0x1fff`); move all five measured resource-limit values.
- Reject nonzero sanitizer selection, unknown option bits beyond the old
  `0x0f` set, and a changed old reserved/coalition sentinel (default 1).
  They are not silently discarded or falsely emulated.
- The fixed wire model treats its scalar-alignment gaps as padding; their
  contents are not flags. Extension pointers are not read/copied from the
  attribute block and stay with the unchanged separate arguments descriptor.

The complete actual security-shim wrapper was reproduced byte-for-byte before
implementing the legacy bit translation. This still does not establish modern
kernel-policy/sanitizer behavior or the correctness of every prefix service.
This intentionally incomplete, fail-closed experiment is not a full iOS 27 ABI.

## Actual host tests

The original synthetic C boundary driver first failed for the missing header,
then passed with GCC **13.3.0**, `-Wall -Wextra -Werror -pedantic-errors`, and
again with fatal **ASan/UBSan**. It checks moved values, no pointer-extension
mutation, exact old/new read lengths, copy-in fault propagation, unsupported
requests and unknown-size refusal. Its copy-in provider is a host test double,
not a replaced/stubbed production kernel service.

The adapter also compiled against the unchanged source-extracted actual old
XNU struct declaration and checked scalar aliases. This is not a whole-header
or AArch64 kernel compile. Removing the unknown-security-bit guard made the
original test assertion fail; negative-control core dumps were disabled.

The [reviewed record](2026-12-02-ios27-spawn-decoder.json) matches private logs,
objects and the retained actual declaration under
`out/experiments/ios27-spawn-decoder-01/`. Existing Python suite remains at
243 tests; these C checks are separate, not silently counted as Python tests.

Next: an evidence-pinned separate source preparer, real 59-patch preparation,
native C/board-path checks and an actual derivative build. Keep the original
six-GiB and geometry-only preparers/profiles unchanged and bootstrap excluded.
