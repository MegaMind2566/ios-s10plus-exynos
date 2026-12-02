# Bounded cache-family metadata investigation - 2026-12-02

The measured seven-GiB geometry derivative built successfully, but the earlier
reader inspected only the main cache header. It did not verify the actual
79-member family, its mapping/slide formats or process ABI.

The new separate `--family` mode retains the fixed SystemOS/AEA envelope, exact
observed main-prefix hash, physical paths and 256-MiB / 1024-request range
budgets. It follows only bounded suffixes declared by the known main header,
requires matching UUIDs and regular-file identities, and reads at most 64 KiB
per member plus eight-byte slide-info prefixes. It neither follows aliases nor
copies cache bodies or executable instructions.

Original decoders check family-table bounds, suffix/identity uniqueness,
per-member file/VM mappings, agreement between mapping/slide tables and global
non-overlap. Results expose only aggregate counts, versions, page sizes, hashes
and virtual fit. Existing source support for slide v3/v5 and 4/16-KiB logical
pages is classified separately from actual execution; an unfamiliar format is
not silently called compatible.

Four new Go metadata tests passed after RED on the missing decoder. The complete
local checks are **223 Python / 15 Go tests**, with no skipped tests or workflow
lint/gofmt diagnostics. A mutation removing member UUID binding was caught.
The successful main-prefix and kernel workflows retain their original modes;
a separate manual free public-only no-export workflow selects family metadata.
Native family acquisition remains pending, not inferred from fixtures.

This is also preparation for actual process-ABI evidence. The pinned external
HakiOS patch describes newer spawn attributes and getter/setter offsets, but its
Qualcomm result is not our runtime evidence. No external spawn patch, new-field
discard policy, syscall stand-in or filesystem workaround was copied/applied.

Private local verification is in `out/experiments/ios27-cache-family-01/`.

## First native family attempt and bounded diagnostic

[Run 46964272533](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46964272533)
used **327a0b832ce8e9195d2e80646631bd6e92aa0c2e** and completed at **20:34:36 UTC**.
All **223 Python / 15 Go native tests** passed, the actual reader built and its
modules verified. The same known main prefix was read successfully; family
inspection then refused `family_table_refused`. No member-family acceptance or
changed kernel conclusion follows from this failure. Zero artifacts existed.
The [reviewed record](2026-12-02-ios27-cache-family-native-01.json) matches the
actual retained report/log/metadata in `out/experiments/ios27-cache-family-native-01/`.

This revision collapsed more specific entry-decoder errors into the table error
and did not retain the referenced table offset. The diagnostic correction now
preserves fixed decoder codes and only numeric table offset/count/width/scope
booleans. It does not extend the prefix, read another range, raise a budget or
accept partial results. The new observation schema first failed, then **224
Python tests** passed; workflow lint/gofmt remain clean. One diagnosed native
follow-up is next to identify the actual condition.

## Referenced-table diagnosis and sparse-range correction

[Run 46966205482](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46966205482),
source **b08efd1bf5f959d99b088f0156644357cc3e7b24**, completed at **20:45:09 UTC**.
It passed 224 Python / 15 Go native tests and retained the actual table fields:
offset **369,256**, **79 × 56-byte** entries, inside the **802,816-byte** main
file but outside the first **65,536 bytes**. The
[diagnostic record](2026-12-02-ios27-cache-family-native-02.json) preserves the
failure; this is our prefix-only table assumption, not an invalid cache.

The corrected reader follows that declared table offset for exactly **4,424
bytes**, with logical-file bounds and a 64-KiB table ceiling, rather than copying
the file or enlarging every header prefix. All existing aggregate HTTP budgets
remain unchanged. A new original test places a valid table outside its header
prefix, proves only its exact range is read, and rejects an out-of-file extent.
**224 Python / 16 Go tests** pass locally. Actual member-family validation is
still pending the next diagnosed native run; no acceptance was fabricated.

## Completed actual family metadata verification

[Run 46968922402](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46968922402),
source **8fc5ac32fc0fdec67e3e7b92d475c0d472bbe05b**, completed successfully at
**20:59:47 UTC**. It passed **224 Python / 16 Go native tests** and read the
referenced table plus headers for all **79** declared subcaches. All member
UUID/physical-file bindings and **105 global mappings** passed bounds and
non-overlap checks. All advertised maximum-slide mappings fit seven GiB.

The family has **18 slide regions**, version **5**, logical page size **16,384
bytes**, a format for which source support exists in the pinned baseline.
This is not execution or comprehensive pager/instruction/security acceptance.
The family routine read **5,177,344 header bytes** in aggregate; smaller members
are read only to their file length. Header-set SHA256:
`aa807ab092b2830e1c827f778424481d5b80a5495ee70ed6a394b2c476954164`.

The sparse reader fetched **40,704,587 bytes in 113 ranges**, inside the unchanged
aggregate budgets. There were zero artifacts, no payload/code/key export and no
phone operation. The [reviewed result](2026-12-02-ios27-cache-family-native-03.json)
matches actual metadata/log/report under `out/experiments/ios27-cache-family-native-03/`.
Its separate main-prefix geometry subsection retains its own conservative
`all_subcache_mappings_verified=false`; the family subsection supplies the new
all-member *metadata* checks, not unread-payload or signature validation.
