# Bounded spawn-function observations

## Purpose and evidence limits

Follow actual 27.2 / 24B119 process-ABI leads without adopting external offsets
as this project's ABI. The kernel, loader and handset remain unchanged.

The original reader selects `/usr/lib/system/libsystem_kernel.dylib` from at
most 8192 main-cache image entries, then translates addresses through the
verified 79-member family. Identical physical offsets in separate members do
not identify the same bytes. No third-party reader modification is used.

Only these fixed exports may be inspected:

- `_posix_spawnattr_init`
- `_posix_spawn`
- `_posix_spawnattr_set_use_sec_transition_shims_np`
- `_posix_spawnattr_set_crash_count_np`
- `_posix_spawnattr_set_kqworklooplimit_ext`
- `_posix_spawnattr_set_conclavememlimit_ext`
- `_posix_spawnattr_set_launch_type_np`

The command parser requires matching ARM64e dylib/install identity, bounded
file-backed `__text` and `__LINKEDIT`, at most 1 MiB each of export/function-start
metadata, exact regular exports and explicit terminated `LC_FUNCTION_STARTS`.
An exported interior address, resolver/reexport or function larger than 4096
bytes refuses. There is no instruction-scanning/dependency/full-image fallback.

Selected bodies remain in memory. Output contains lengths/hashes and numeric
facts for scalar unsigned-offset loads/stores, offset pairs and MOVZ only.
Every other instruction word is counted as unclassified, not inferred.
These observations do **not** prove register provenance/control flow,
new-field semantics, complete ABI compatibility or execution. No new-field
discard policy or XNU spawn adapter has been implemented.

## Local implementation checks

- **232 Python / 27 Go tests passed**, no skips; actionlint/gofmt clean.
- Original split-member, malformed-Mach-O, export-cycle/overflow, explicit
  function-boundary, report-minimization and operand-budget fixtures.
- Original end-to-end in-memory fixture reads exactly the selected 16-byte
  synthetic function, without APFS, networking or Apple function bytes.
- Overlap acceptance, unsupported-export flags and memory-budget mutations
  were each caught by their test assertions. An earlier mutation-control
  compile failure is retained separately and not claimed as a caught mutation.
- The native job must first assemble the original nine-instruction control and
  independently check its object encodings, without linking/executing it.
  That control has **not yet run**; local inspected Clang paths were unavailable.

The existing sparse acquisition limits remain 256 MiB / 1024 requests /
4 MiB per HTTP range. Only the spawn mode's bounded metadata-report tail is
256 KiB; the existing modes retain their 64-KiB report tail. No binary upload,
key export, paid runner, mount or handset operation is added.

Private local logs: `out/experiments/ios27-spawn-reader-01/`.

## Next native experiment

```sh
python3 scripts/ios27-cache-probe.py --output out/ios27-spawn-01 --spawn
```

Manual workflow: `.github/workflows/ios27-spawn-probe.yml`, standard free public
`xcode-27`, `contents: read`, unchanged pinned checkout/no credentials. Actual
function acquisition, native assembler validation and ABI acceptance remain
**NOT RUN** until a source-identified result is retained.
