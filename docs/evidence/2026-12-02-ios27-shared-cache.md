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

## Separate native acquisition experiment implemented

`ios27-cache-probe.yml` is manual, public-only, standard `xcode-27`, read-only
contents, fifteen-minute job limit and no artifact upload. It leaves the
successful four-file workflow unchanged. Its original driver stages the verified
Go SDK and pinned ipsw source in a fresh owned output, disables telemetry in an
isolated home, and uses a private module/cache directory with checksum checking
and no VCS fallback. It runs the eleven standard-library boundary tests before
building the small reader, not the full ipsw CLI.

The helper links the existing pinned AEA reader and go-apfs v1.0.33. Reviewed
`reader.go` supplies physical directory/inode access and sparse `ReaderAt`;
its exact digest is checked after the build, along with unchanged `go.mod` and
`go.sum`. Notices remain with sources/module/tool outputs. Explicit PEM input
prevents the AEA library's embedded/online-key fallback; only the already
restricted Python FCS request retrieves that public restoration key.

The helper supports a naked APFS container or the reviewed UDIF/APFS reader,
refusing unsupported layouts. It authenticates AEA cluster metadata and touched
segments, not unread payloads or an APFS seal. Only the main cache's 64-KiB prefix
is written; private helper output is checked against an allowlisted JSON schema
and its own prefix digest before the independent geometry inspector runs.
Raw compiler/reader logs, prefix bytes and restoration keys are never uploaded.

The added Python driver/workflow/schema tests passed after RED; review additionally
caught and fixed optional-field validation on failed helper reports. **210 full
Python tests** and **11 Go boundary tests** pass locally, with no skipped tests
or workflow-lint diagnostics. Mutations widening the archive host policy,
following aliases, accepting arbitrary report fields and bypassing the SDK
digest were caught. The real pinned Darwin SDK extraction adapter also passed.
Native library compilation and actual geometry are still the next experiment,
not inferred from these local fixtures.

## Actual native geometry: the six-GiB baseline does not fit

[Run 46950606288](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46950606288),
source **7feb1407bd79438583db21a105b041f48ae502a5**, completed successfully at
**19:23:12 UTC**. It passed **210 Python / 11 Go native tests**, built the actual
reader, verified module/source pins and returned zero from every command.
The [reviewed numeric record](2026-12-02-ios27-cache-native-01.json) matches the
retained actual report/log/metadata and zero-artifact response.

The fixed SystemOS image is naked APFS. The main metadata cache is **802,816
bytes**; only its first **65,536 bytes** were copied into private job output.
The sparse reader fetched **4,168,221 bytes in 39 requests**; these counts do not
include toolchain/source/module downloads. Prefix SHA256:
`0d7bfe66bae3e81a1dbb6d33d731de1d0d40c8adac0798a88e73f38e0a9cd66d`.
The header reports one main-file mapping and **79 subcaches**, whose individual
payloads/mappings were not acquired or validated.

The actual declared cache-set span is **6,569,639,936 bytes**, starting at
`0x180000000`; maximum slide is **536,870,912 bytes**. The resulting required
span is **7,106,510,848 bytes**. Both the unslid and maximum-slide extents exceed
the unchanged six-GiB kernel region. Seven GiB would cover the advertised span
with **409,681,920 bytes** remaining. This is virtual-address space, **not an
allocation of seven GiB of physical RAM** or a hardware-purchase requirement.

No kernel, firmware, source input or handset was modified. A B2L-only geometry
derivative can now be based on actual input data, but all-subcache, fixup, spawn,
root, device-profile and hardware-runtime acceptance remain open. Private
records are in `out/experiments/ios27-cache-native-01/`.
