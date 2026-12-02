# Compiler-runtime identity correction - 2026-12-02

**Native inventory found real generic-arm64 runtime candidates. No XNU
build, archive staging, package or phone write is claimed.**

## Correction to the previous conclusion

`cc_kext` is LLVM compiler-rt kernel/kext runtime support, not corecrypto.
The retained `-lcc_kext` requirement is unchanged. Earlier authenticated KDK
and selected-SDK searches established absence only in their actual search
roots, using `libcc_kext.a` / `.tbd`; neither searched Clang's resource directory
or the `libclang_rt.cc_kext*.a` names. Their records remain historical evidence,
not proof that Xcode contains no provider.

Official LLVM tag `llvmorg-18.1.3` / annotated tag object
`ae96967dcb2001160069230bbb94d549384b28c1` resolves to commit
`c13b7485b87909fcf739f62cfa382b55407433c0`. Source references in `SOURCES.md`
establish:

- Clang `AddCCKextLibArgs` searches `ResourceDir/lib/darwin`, selecting
  `libclang_rt.cc_kext_ios.a` for iPhoneOS or `libclang_rt.cc_kext.a` for macOS.
- The Darwin compiler-rt recipe combines filtered builtins and six profiling
  translation units using `-mkernel` and `KERNEL_USE`. Compiler-rt's source
  notices are independent of corecrypto's mixed Internal Use/APSL notices.
- The already pinned UniXNU Linux preparation script builds the profiling half
  with installed XNU/Libc headers. It is a reference, not adopted code: neither
  its launcher/system installer nor its warning suppression was executed here.
- The actual pinned XNU profiling consumers reference four
  `__llvm_profile_{get_size_for_buffer,write_buffer}{,_internal}` C functions.
  Their presence is a useful metadata gate, not a complete kernel-link proof.

## New bounded collector

`scripts/runtime-inventory.py` resolves the selected Xcode 27.1 default
toolchain's resource directory; checks the two exact archive names, file
containment/magic/size; records hashes and native `lipo` architectures; and uses
`nm -arch arm64 -g -U -j` for defined external profiling symbols. An arm64e-only
archive never qualifies. Only reviewed relative paths and allowlisted symbol
booleans are published.

The separate manual `.github/workflows/runtime-inventory.yml` keeps the
historical metadata workflow's free standard runner, pinned checkout, read-only
permission, fixed environment and absence of uploads/installs/builds/secrets.
It does not stage, extract or export a runtime archive or grant use rights.
The original three workflows are unchanged.

## Local verification

- RED: focused tests failed before the new collector existed.
- GREEN: **13 focused tests; 88 project tests**, zero skipped.
- Four workflows passed actionlint v1.7.12.
- A deliberate in-memory guard bypass that probed arm64e as generic arm64 was
  detected by the negative control; the real source was not changed.
- The initial extra containment fixture could not create a Windows symlink
  (`WinError 1314`). It now uses an actual unprivileged directory junction on
  Windows and a symlink on macOS/Linux; the escape still fails before commands.
  No test was skipped and no production guard was weakened.

## First native attempt: rejected architecture list

[Run 46841567042](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46841567042),
source `f17ac7c50e3fa114f6f531f4fc1d52c2f1dab7cc`, ran from
08:28:27 to 08:28:56 UTC. All **88 project tests passed** on the macOS runner,
but the collector returned `FAILED / invalid_architectures`. Raw logs and job
metadata are retained only in `out/experiments/runtime-inventory-01/`.

The original error discarded the rejected values, so it does not identify the
exact failing archive/token and does not prove a provider is absent. Source
inspection of official LLVM `compiler-rt/cmake/builtin-config-ix.cmake` exposed
a definite fixture/classifier gap: Darwin runtime archives may include i386 and
armv7/armv7s/armv7k slices as well as the four originally allowlisted names.

The correction recognizes LLVM's named Darwin slices (including arm64_32 for
classification only), still requires **exact arm64**, still runs `nm -arch arm64`
with undefined symbols excluded, and leaves every build/licence gate unchanged.
Unknown/duplicate/empty architecture lists still reject; failure now retains only
the exact candidate basename, a count and allowlisted architecture categories.
Two focused RED tests reproduced the whitelist and lost-diagnostic gaps before
the correction. A single native follow-up will test this source-backed
false-negative hypothesis; no blind rerun or fabricated success is recorded.
GREEN: **15 focused tests / 90 project tests**, zero skipped; all four
workflow lint checks still passed.

## Successful native follow-up

[Run 46842245408](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46842245408),
source `7cf6d2036a5cf7c635521115fec20b02271a4810`, completed successfully,
08:32:43–08:33:14 UTC. **90 project tests passed**, with **zero artifacts**.
The [sanitized report](2026-12-02-compiler-runtime.json) records Xcode 27.1 /
27A9275, Apple Clang 21.0.0, resource version 21, and:

| Archive under `lib/darwin/` | Bytes | Native architectures |
| --- | ---: | --- |
| `libclang_rt.cc_kext.a` | 855272 | i386, x86_64, x86_64h, arm64, arm64e |
| `libclang_rt.cc_kext_ios.a` | 612864 | armv7, armv7s, arm64, arm64e |

Both archives define all four inspected external profiling symbols in the
**arm64** slice. Their SHA256 values are in the report. The observed historical
slices confirm the original classifier was incomplete; no arm64e substitution,
symbol fabrication or link-flag removal was needed.

This closes the narrow **installed provider-location/symbol-presence** question,
not the complete dependency. Member-level CPU/subtype, profiling ABI, link and
permitted-input-use verification remain open; no archive was staged or exported.

### Source ABI control: LLVM 18 is not a drop-in provider

The local cross compiler is LLVM 18.1.3, but selecting runtime sources by that
host version alone would be incorrect. The actual pinned XNU `OSKext.cpp`
declares the size helper with **12 pointer parameters**, including VTable/VNames;
LLVM 18.1.3 declares only **8**. Both versions use the same symbol name.

Official LLVM 21.1.0, annotated tag `827731c0bf12b0ce8d70e15ebf9f731e7961fe51`,
commit `3623fe661ae35c6c80ac221f14d85be76aa870f1`, has a 12-pointer size helper
and 9-pointer buffer writer, matching the inspected XNU call shapes. This is a
source-level ABI control, not proof that Apple's installed archive is byte-for-
byte that source or that all profiling layouts/behaviors agree. No older runtime
was silently built/staged merely because its exported names would satisfy `nm`.

## Member-header validation: local checks

The original `scripts/runtime-archive.py` now reads the selected FAT32/BSD-ar
slice entirely in memory. Pinned XNU Mach-O definitions and official LLVM ar
parsing source are linked from `SOURCES.md`. It rejects overlapping/out-of-bounds
FAT ranges, duplicate identities, bad member bounds/names/padding, thin external
archives, non-object/bitcode payloads, wrong CPUs, arm64e/capability subtypes and
malformed Mach-O load-command bounds/alignment. Symbol indexes are recognized,
not treated as object code. Arbitrary member names/bytes are never exported.

This is deliberately **header validation**, not a complete Mach-O section,
symbol-index, relocation or ABI validator. The separate native `nm` defined-
symbol check is retained. The six profiling object names are reported as
allowlisted presence booleans, not fabricated when absent.

RED: parser absent; separately, integration tests showed that the previous
collector could accept an arm64e object behind a mocked arm64 container label.
GREEN: **7 parser tests + 16 collector tests; 98 project tests**, zero skipped.
All four workflow lint checks passed. A deliberate in-memory mutation accepting
ARM64e object headers was detected. Fixtures contain only original non-linkable
headers/index bytes and never serve as production inputs.

### Actual member-level result

[Run 46844418554](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46844418554),
source `1c990cc3f1ccb571abfb11448507ee093aba7395`, passed, 08:46:31–08:46:51 UTC.
All **98 project tests passed** on the actual macOS runner. Artifact count was
**zero**. The [sanitized report](2026-12-02-runtime-members.json) records:

- macOS runtime arm64 slice: **291 objects**, all `ARM64_ALL` / `MH_OBJECT`.
- iPhoneOS runtime arm64 slice: **182 objects**, all `ARM64_ALL` / `MH_OBJECT`.
- Both retain an archive symbol index, all six named profiling objects and all
  four inspected defined symbols. Container hashes match the preceding run.
- Each selected slice has its own recorded SHA256. No archive bytes/arbitrary member names,
  extracted objects or archives were exported or staged.

The iPhoneOS candidate is now a concrete inspected runtime input, not a missing
or invented library. This remains a **member-header/symbol inventory**, not
proof of full profiling ABI behavior, relocation/link closure or permitted use.

### Local checkout-health observation

A later `git -C` source recheck unexpectedly discovered the parent project,
not either nested source repository. Inspection found that both owned source
checkouts still had their exact detached HEAD/config/objects, but lacked Git's
required empty `.git/refs` directory. The cause of those missing empty directories
is not established. Only that directory was recreated in each checkout; no tracked
file, existing ref, object, HEAD or configuration was edited.

Afterward explicit top-level checks identified each correct source root, HEADs
matched the retained port/XNU pins, and both tracked/untracked statuses were
clean. A parent repository's clean status was **not** accepted as source identity.
Future preparation must retain its exact-root/pin checks and reject this state.

The positive observation still leaves
archive staging, all remaining providers, licensed input use, production
compilation/link, iOS 27 integration and handset/layout/recovery verification
open. No spending, agreement acceptance, binary publication or phone operation.
