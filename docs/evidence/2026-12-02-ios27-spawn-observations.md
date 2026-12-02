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

## Completed first native observations

[Run 46976269390](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46976269390)
at **ff67eb5c6853f098bcc2a16d9fb3a4533ace9893** completed successfully at
**21:40:47 UTC**. It passed **232 Python / 27 Go native tests**, built the helper,
verified unchanged module pins and checked the native assembler's exact nine
control encodings. The control object was not linked or executed.

The real main file has **4759 image entries**; the selected libsystem image
has **1558 explicit function starts**. Exactly **1032 bytes across seven
bounded functions** were read in memory. Acquisition used **43,965,268 bytes /
118 ranges**, with zero artifacts and the same verified family-header digest.
The [reviewed numeric record](2026-12-02-ios27-spawn-native-01.json) is checked
against retained metadata/log/report under `out/experiments/ios27-spawn-native-01/`.

The three resource-limit setters have observed 32-bit stores through X8 at
`0xb4/0xb8`, `0xbc/0xc0` and `0xc4`; launch type has an 8-bit store at `0xa8`.
The security-transition setter instead has a **32-bit store at `0xac`**.
The pinned older header declares `psa_sec_flags` as **uint16_t**. Consequently,
an external tail-only adjustment is not an adequate whole-ABI contract.
Do not label `0xac` a meaningless new field and discard it.

The existing output does not classify every instruction or prove register
provenance/control flow. Next: bounded exported-setter metadata and strict
leaf-setter proofs, to locate changed fields without guessing their semantics.
No XNU spawn adapter, newer-field discard policy, populated root or phone write
has been performed.

## Implemented refinement: catalog and whole-leaf proofs

The next opt-in spawn run additionally visits only the
`_posix_spawnattr_set` export subtree in the same image, with at most 8192
visited/pending nodes, 128-byte names and 96 selected setters. Function reads
remain at most 4096 bytes each and **128 KiB total including the original seven
reads**. Existing HTTP/family/image budgets are unchanged.

A setter gets argument-index/offset/width facts only if its complete 32-byte
body matches the original eight-word pattern: both pointer null checks branch
to the constant EINVAL return, the attribute pointer comes from arg0, and the
only successful-path mutation stores untouched arg1[/arg2] before returning
zero. Changed branches, registers, stores or returns refuse that proof.
Unmatched bodies retain only their selected name, length/hash and explicit
unclassified status; no derived argument-store claim is made for them.

**234 Python / 31 Go local tests** pass, including the exact setter ceiling,
complete in-memory leaf acquisition, each changed instruction and the aggregate
read stop before another function body, accounting for prior reads. Removing
the null guard and aggregate-byte guard was caught by original assertions.
The native job must also assemble/check an original CBZ/RET leaf control,
without executing it. Native catalog/leaf results are next; security/new-field
semantics, a kernel adapter and flash clearance remain open.

## Independent older-layout host check

The actual pinned `_posix_spawnattr` declaration and task-role enum were
extracted unchanged into a private original LP64 compile harness. Scalar aliases
and NBINPREFS were checked against the pinned source definitions; pointer/int/
short/bool/uint64 alignment and task-role enum size are compile assertions.
GCC **13.3.0** passed the expected offsets/size; a control deliberately putting
the old security field at `0xac` failed its static assertion.

The [reviewed host result](2026-12-02-ios27-spawn-baseline-layout.json) places
launch type at `0xa8`, 16-bit security flags at `0xaa`, five 32-bit tail fields
at `0xac..0xbc`, pointer extensions at `0xc0`, total size `0xf8`.
The source `kern_exec.c` copies only through `offsetof(psa_ports)`, not all
`0xf8` bytes, and obtains extension pointers from the separate descriptor.

This is explicitly a source-extracted declaration with checked scalar aliases,
**not** compilation of the whole XNU header, an AArch64 kernel build or runtime.
No Apple implementation/object was executed. Source/notice and both positive/
negative compiler logs remain under
`out/experiments/ios27-spawn-baseline-layout-01/`; no harness or upstream code was
imported into Git.

## Completed native catalog and strict leaf proofs

[Run 46979968597](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46979968597),
source **b28b93e79776fc0f31ca9a7f326c9d34148469ea**, completed at **22:00:43 UTC**.
All **234 Python / 31 Go native tests** passed, as did both native assembler
controls. The original seven function observations and family metadata are
exactly unchanged from the first run.

The bounded catalog has **56 setters / 5176 body bytes**, of which **19** match
the entire guarded leaf pattern; **37 remain unclassified**. Including the
original seven reads, the probe read **6208 function bytes**, with **43,965,268
network bytes / 118 ranges** and zero artifacts. Canonical catalog hashing uses
ASCII JSON with sorted keys and `(',', ':')` separators.

The newly proved direct argument stores are:

| API suffix after `posix_spawnattr_set` | Offset | Width |
| --- | ---: | ---: |
| `_task_security_policy_np` | `0xac` | 4 |
| `_use_sanitizers_np` | `0xb0` | 1 |
| `_crash_count_np` (two arguments) | `0xb4 / 0xb8` | 4 / 4 |
| `_kqworklooplimit_ext` (two arguments) | `0xbc / 0xc0` | 4 / 4 |
| `_conclavememlimit_ext` | `0xc4` | 4 |
| `_launch_type_np` | `0xa8` | 1 |

Thus `0xac` and `0xb0` are associated with real named APIs, not meaningless
padding to discard. The mapping of modern task-security policy bits to the
older 16-bit kernel policy and the behavior requested by sanitizer flags are
still unverified. A pointer/store proof is not that semantic translation.
The [reviewed result](2026-12-02-ios27-spawn-native-02.json) matches retained
log/metadata/report under `out/experiments/ios27-spawn-native-02/`.
No XNU adaptation, root creation, phone operation or iOS execution occurred.
