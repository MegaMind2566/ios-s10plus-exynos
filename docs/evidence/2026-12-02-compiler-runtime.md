# Compiler-runtime identity correction - 2026-12-02

**Source/local checks complete; first native inventory rejected. No XNU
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

Even a positive observation leaves
archive staging, all remaining providers, licensed input use, production
compilation/link, iOS 27 integration and handset/layout/recovery verification
open. No spending, agreement acceptance, binary publication or phone operation.
