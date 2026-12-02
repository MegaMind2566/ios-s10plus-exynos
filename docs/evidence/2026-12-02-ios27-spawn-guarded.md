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

## Real source preparation and diagnosed host failure

The separate `prepare-ios27-spawn.py` now pins the exact native leaf/control,
old-layout and host-decoder evidence before invoking the unchanged geometry
preparer. It requires the exact prepared C/header hashes and only changes the
B2L include/copy-in path; non-B2L retains the original call and offset variable.
The normal old/32-bit route remains inside the decoder without copying pointers.

The first actual preparation applied all 59 patches and geometry but failed
before modifying `kern_exec.c`: Windows CP1252 could not decode a byte at
offset 44,499 in the valid UTF-8 source. The failed workspace/receipt and bounded
read-only diagnostic are preserved under `out/experiments/ios27-spawn-source-01/`.
No decoder was created there. A real Unicode fixture with a simulated CP1252
default first reproduced the error; explicit UTF-8 reading fixes it, with
unchanged source/hash/acceptance guards.

The fresh follow-up under `out/experiments/ios27-spawn-source-02/` succeeded:
all **59 patches**, seven-GiB geometry, exact decoder bytes and unchanged original
inputs. Its transformed C bytes equal exactly the intended transformation of
the original UTF-8 bytes. Extracted actual declaration/routing blocks compile
under GCC 13.3.0 for B2L and non-B2L. This is not a full XNU header/kernel build.
See the [reviewed source result](2026-12-02-ios27-spawn-source.json).

## Separate native build, not a flash package

The native derivative uses the same source/provider/KDK/target/link recipe and
fatal EFI parser sanitizers as the earlier successful builds. Before compiling
XNU it must pass both geometry macro modes and the original C boundary driver
under fatal native ASan/UBSan. Unsupported Apple leak detection is NOT RUN,
and its environment changes are restored before the original pipeline resumes.
No binary artifacts or handset access are added.

```sh
python3 scripts/prepare-ios27-spawn.py --port-source <pinned-port> --xnu-source <pinned-xnu> --output out/guarded-source-01
python3 scripts/ios27-spawn-build.py --output out/ios27-spawn-kernel-01
```

The guarded native kernel build is next. Modern-policy/sanitizer requests,
complete userspace/root/identity/bootstrap integration, actual hardware runtime
and a tested restoration transport are still separate open requirements.

## Completed native guarded build

[Run 46990867898](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46990867898),
source **1172bda0dd284ea8654ac3ebaeee22f77a64811c**, completed successfully at
**2026-12-02 23:24:46 UTC** (recorded on December 3).
All **251 native Python tests**, both geometry macro modes and the original
decoder C tests under fatal native ASan/UBSan passed. KDK authentication and
the 8057-entry merge passed; actual XNU `make build` returned zero.

The resulting generic-ARM64 kernel is **18,978,872 bytes**, SHA256
`ec384cfa2c67a4096d44ec1bd1334852eea5dc353d6e588a37bc4abe0b33b5e5`.
The pinned real EFI parser accepted all **10 segments** under fatal ASan/UBSan.
Leak detection remains explicitly NOT RUN under the previously diagnosed Apple
toolchain limitation. Source/decoder hashes match the local prepared derivative,
and original pinned inputs remain unchanged.

The [reviewed native record](2026-12-03-ios27-spawn-kernel-native-01.json)
matches retained report/log/metadata under
`out/experiments/ios27-spawn-kernel-native-01/`. Zero artifacts existed.
The kernel was **not delivered locally, packaged into a new BOOT or executed**.
The existing local BOOT/TAR still contains the original baseline kernel.

All three kernels have the same file length but different hashes: baseline
`08915eeb...`, geometry-only `fb8dae00...`, guarded `ec384cfa...`.
File length is not identity. Do not reuse the baseline package as this new
derivative or as a completed iOS 27 system.

The recipe remains the older pinned XNU / SDK target 26.5 / Darwin 25.5.0 with
bootstrap excluded, not a newer XNU release. Complete modern policy/sanitizer,
root/helper/identity/bootstrap integration, restoration transport and handset
runtime remain unproved.
