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
