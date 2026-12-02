# iOS 27 shared-cache geometry investigation - 2026-12-02

The completed four-file probe does not establish whether the larger dyld shared
cache fits the baseline kernel. This continuation preserves that baseline and
the owner's existing launch-cache budgets.

## Original bounded-prefix inspector

`scripts/inspect-dyld-cache.py` inspects at most 64 KiB of a main ARM64e iOS 27.2
cache. It checks header identity, arithmetic overflow, complete prefix-resident
mapping tables, logical file/VM extents and overlap. The header's declared whole
cache-set span plus maximum slide is compared with the unchanged XNU baseline.
Unread subcache mappings, payloads, signatures and runtime are not validated.

Format reference: Apple's dyld
**fd8d0c4d52320ebf64db34f3cb280310d905c5ae**,
`include/mach-o/dyld_cache_format.h`. Its APSL notice is retained with the private
reference; no implementation/header was imported into Git.

The baseline `shared_region.h` still defines both ARM64 base and size as
`0x180000000` (six GiB). Local nested Git metadata was not recognized during this
recheck, so no successful local Git lookup is claimed: the unchanged file was
instead matched byte-for-byte against the official existing pinned raw source
and its previously retained hash. No source or Git metadata was repaired/edited.

Seven new inspector tests first failed without the implementation. One malformed
fixture initially placed two 32-byte entries at byte 4000, still inside its
4096-byte buffer; moving that fixture table to 4080 corrected the expectation,
not the production guard. **201 Python tests** now pass. An exact-end comparison
mutation was caught. Private failure/source records remain in
`out/experiments/ios27-shared-cache-01/`.

## Fixed SystemOS input and acquisition preparation

A bounded ZIP-header/prefix recheck identified SystemOS member
`141-10128-227.dmg.aea`: **2,415,919,104 bytes**, data offset **8,184,688,763**
inside the fixed 10,977,446,442-byte archive. Its actual **2,172-byte** prefix
again matched `9348e73864d9f5970992a8750b8043ff8015de537d8dc04b5e903b9ca74a3e85`.
This pass fetched **13,628 bytes in seven ranges**, no restore key or payload.
AEA payload authentication and actual cache-prefix acquisition remain NOT RUN.

The existing ipsw `dyld info` command requires a local cache; its ranged file
extractor copies complete files. Neither is used to silently download a cache
for this header-only task. A separate bounded sparse helper is the next slice.

## Sparse transport and physical-file boundaries tested locally

The original Go transport restricts requests to the fixed Apple archive, exact
HEAD/range responses, 4-MiB individual ranges and aggregate 256-MiB / 1024-request
budgets. The path selector ignores symlink aliases and requires exactly one
physical regular cache among the two documented directory layouts. Output is a
single 64-KiB prefix in a fresh owned directory, never a full cache copy.
Explicit restoration-key selection refuses missing/ambiguous key identities;
it does not enable an embedded-key or online lookup fallback.

**Eleven original Go boundary tests passed** after RED on the missing functions,
using the standard library only and no external network. Gofmt reported no diff.
These are Windows host tests, not native AEA/APFS acquisition.

The official Go **1.27.4** Windows archive was size/SHA256-verified and expanded
only under ignored tooling output. Its BSD licence/PATENTS were retained, no
global installation occurred, and telemetry was disabled in an owned isolated
configuration. The pinned Darwin archive was also verified and exercised through
the new extraction adapter locally, but its binaries were not executed here.
Native reader-library compilation and actual prefix acquisition remain pending.
