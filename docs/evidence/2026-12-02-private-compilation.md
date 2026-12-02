# Private-output compilation continuation - 2026-12-02

The owner reaffirmed private experimental use and no distribution of a working
image. No agreement was accepted, binary published or handset written. This
changes the execution scope from metadata inspection to controlled compilation;
it does not assert licence clearance or weaken the live-target/recovery gates.

## Actual local dependency generation

The exact pinned AvailabilityVersions source was fetched into
`out/sources/availability-149b177`, its generator/DSL/CMake rules reviewed and
actually built/installed with CMake/Ninja under WSL into the owned
`out/workspaces/availability-01/deps`. No Xcode, SDK/KDK or compiler was needed.

The installed `availability.pl` contains the real embedded DSL, rather than the
root wrapper. SHA256:
`e2f136c9d013adbf532d4c72d04ea62101160c9ea07e7eb5b5e3d24ae3f647be`.
Twelve real regular files and kernel-framework header symlinks were generated.
Its `--ios` output contains 76 versions and ends at **17.3**: this old pinned
version is not silently described as defining iOS 26.5 or 27. The intended kernel
target remains the audited baseline; actual build compatibility remains to test.
Per-file generated-header notices were preserved; no generated file is published.
A second install invocation left all 12 regular-file hashes unchanged.

## Real host cryptography checks

The prior extracted LLVM directory was no longer present. Thirteen retained
Ubuntu package archives were size/hash-verified again and extracted, without
installation/maintainer scripts, into a new owned `out/tooling/llvm18-local-02`.
Their notices remain local. No new package or system installation was needed.

The unchanged upstream AES host recipe omitted real `cc_abort.c`. An in-memory
recipe-only adapter added that exact real XNU file; no abort stub or modified
assertion was used. The first executable then returned **0 despite UBSan
misalignment diagnostics** in BearSSL's x86 unaligned-access path. That run
(`bearssl-provider-02`) is **not a sanitizer PASS**; MD5 additionally failed on
the missing Darwin `machine/types.h` host include.

Follow-up used fatal ASan/UBSan settings and BearSSL's documented portable byte
access (`BR_LE_UNALIGNED=0`, `BR_BE_UNALIGNED=0`), with no sanitizer suppression:

- The original x86 fast-path negative control now failed nonzero with UBSan.
- Actual AES128/192/256 CBC/ECB NIST, key-format/context-copy, overlap/IV/overflow
  and unavailable-GCM assertions passed with no sanitizer diagnostics in
  `bearssl-provider-03`.
- MD5's unchanged test passed RFC1321, block/padding/incremental/context-copy,
  HFS update-shape and counter-wrap checks in the separate `bearssl-provider-04`.
  The Linux host command selected the real header's kernel-type branch and
  added the real XNU BSD limits include path; no fake header was supplied.
- A compile-only ARM64/iPhoneOS macro probe confirmed the portable byte path is
  already this pinned BearSSL's ARM64 autodetection result. No production source
  or target macro was changed just to obtain a host PASS.
- A separately compiled real `cc_try_abort.c` + `cc_abort.c` control took the
  false conditional normally, then the true conditional terminated with expected
  **SIGABRT**. Core dumps were disabled for that controlled test.

All source inputs/assertions remain unchanged. These are separate completed
host checks, **not an aggregate production kernel build or runtime proof**.
Earlier failures/raw logs remain only in the owned ignored work directories.
The host-tested AES/MD5 overlay files were also byte-compared with the actual
prepared XNU copies and matched.

## Native build experiment

`scripts/kernel-build-probe.py` and its separate manual workflow now implement
the private-output sequence in `SPEC.md`: exact source fetches, real preparation/
providers, generated availability, verified Clang runtime staging, authenticated
KDK expansion/contained merge, header/firehose/kernel attempts. Raw command logs,
SDK/KDK files and all products remain in the ephemeral job filesystem, never
Actions artifacts or releases. No binary from that runner is a delivered local
flash candidate.

The selected pinned firehose Xcode target was also inspected: its only phases
are sources/frameworks/headers, with no shell build phase, custom build rule or
target dependency. The wrapper's ignored environment launcher is not executed.
The installed SDK/root and isolated paths are passed explicitly.

Focused RED initially failed because the experiment driver was absent. GREEN:
**11 new tests / 109 project tests**, zero skipped. Five workflows passed
actionlint. A deliberate in-memory mutation allowing a forbidden make target was
detected.

[Native run 46858915509](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46858915509)
was dispatched on source `777f0d1c31179eaa5927fe5667b3a27cabd1d667`.
Its actual first result is recorded below; a dispatch alone is not successful
staging, header generation or a kernel build. No artifact export is configured.

## First native result: real staging/header export; firehose failed

The run completed **FAILED**, 10:13:22–10:20:15 UTC. All **109 project tests**
passed on the actual macOS runner. The [reviewed metadata summary](2026-12-02-native-build-01.json)
is derived from its real report; raw downloaded logs/report remain only in
`out/experiments/native-kernel-probe-01/`.

Completed actual operations:

- All seven source revisions fetched/verified and all **59** board patches applied.
- Real libpthread/HFS/BearSSL staging and each upstream idempotence check passed.
  Their manifest hashes are recorded in the summary.
- Generated availability SHA256 exactly matched the completed local generation.
- The inspected real iPhoneOS compiler-runtime archive was copied/verified under
  the isolated `libcc_kext.a` path; no retained link flag was removed.
- The exact KDK was authenticated/expanded/unmounted, and **8057** payload entries
  merged without an escaped path or conflicting overwrite.
- The native XNU **`installhdrs` target completed with exit 0**.

Actual firehose compilation then failed with Xcode exit **65**, reporting missing
`TargetConditionals.h`. The standalone XNU `build` target was **NOT_RUN**, not a
failed or successful kernel link. Artifact count was zero; no binary exported.

The pinned firehose xcconfig deliberately uses `-nostdinc`; the existing explicit
kernel-header search roots did not supply this SDK header. The correction copies
the **real selected SDK header** into the owned
`deps/usr/local/include/kernel/TargetConditionals.h`, verifies its hash against
both actual staged libpthread/HFS manifests, and leaves `-nostdinc`, SDK/target
selection and all source pins unchanged. No stub header or blanket SDK search
path is introduced.

Two focused RED tests failed before that helper existed. GREEN: **13 focused /
111 project tests**, zero skipped; workflow lint still passed. Missing/escaped
inputs and conflicting output bytes refuse rather than being fabricated or
overwritten. One native follow-up may exercise the diagnosed correction.

## Second native result: firehose and XNU command succeed; checker path wrong

[Run 46861555002](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46861555002),
source `16a30dd3f8d5f72a020071ab0afd554012097024`, completed with experiment
status FAILED, 10:28:48–10:46:28 UTC. **111 project tests passed** on the runner.
The [reviewed summary](2026-12-02-native-build-02.json) preserves the distinction:

- The real 17,632-byte SDK header was copied and matched both provider manifests.
- **Firehose built successfully**, with one independently header-checked
  `ARM64_ALL` object and a retained archive index; its SHA256 is recorded.
- **Every command phase, including standalone XNU `make build`, exited 0.**
- The driver then reported `kernel_artifact_missing_or_ambiguous`. Its old
  `kernel_build: FAILED` label described the experiment's checker failure,
  **not a nonzero compiler/link command**. No kernel artifact bytes were inspected
  or hashed; zero artifacts were exported. Raw reports remain local and unchanged.

Pinned source inspection exposed the checker's incorrect assumptions:
`MakeInc.def` chooses prefix **`mach` for iPhoneOS**, not the macOS prefix
`kernel`; `MakeInc.kernel`'s `build` rules write the primary products in
`TARGET`, while installing symbols into `SYMROOT` is separate. The exact selected
configuration maps to
`build/obj/DEVELOPMENT_ARM64_B2L/mach.development.b2l`.

The correction checks only that canonical file, without changing any source pin,
build flag or target and without accepting an arbitrary glob match. A successful
make followed by inspection failure now has a distinct terminal state.

The next native validation also compiles/runs the pinned real
`tests/inspect_kernel.c` + EFI `MachO.c` parser under fatal ASan/UBSan against
the actual artifact. That parser bounds segments/load commands/entry, rejects
unsupported dynamic imports/fixups and is the same parser source used by the
selected loader. Only strictly parsed numeric metadata is eligible for output.
This is host parser acceptance, not kernel execution, image delivery or a flash.

Four focused RED tests reproduced the missing output helper, strict-metadata
parser and inspection-state issues. GREEN: **17 focused / 115 project tests**,
zero skipped; workflow lint passed. Header-only fixtures are explicitly
non-loadable and do not substitute for the real loader parser's native check.
A deliberate in-memory inversion of the artifact-header guard was detected by
the wrong-CPU/subtype/file-kind regression test. The second-run summary was
compared with its preserved actual report, run commit and native test count.
A single native validation of the corrected locator/parser is pending.

## Third native result: real kernel bytes located; inspector aborts

[Run 46867204836](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46867204836),
source `7f02ec1584dde35518d8e937f395e0be5385f08e`, completed **FAILED**,
11:02:28–11:23:57 UTC. All **115 tests** passed on that runner. The
[reviewed result](2026-12-02-native-build-03.json) distinguishes the operations:

- Native header/firehose/XNU compilation commands returned 0 again.
- The corrected canonical locator found a real **18,978,872-byte** thin generic
  ARM64 `MH_EXECUTE`. The report records its actual SHA256:
  `bd1c9b0839e9fb8dca03d3d4b18dec8a4704d6bc5ad2df65b7e80c92d16dc55d`.
  This is actual build/artifact-header evidence, not just make's exit status.
- The standalone inspector compiled with fatal ASan/UBSan, then terminated with
  **SIGABRT** (`-6`). Its fixed diagnostic-category list was empty.
- No segment/entry acceptance was obtained. No baseline-input final recheck was
  reached, and no kernel bytes were exported. The original report remains local
  and unchanged in `out/experiments/native-kernel-probe-03/`.

The inspector's ordinary explicit parser rejection returns 1, not -6. Sanitizer
startup/runtime or a detected problem therefore needs diagnosis before another
costly kernel experiment. The exact native stderr was private to the ephemeral
runner and was not retained publicly; its contents must **not** be invented.
In particular, unsupported Apple-toolchain `detect_leaks=1` is a hypothesis,
not an established cause of this third run.

A separate small manual sanitizer diagnostic now compiles an original clean
program plus intentional heap-overflow/signed-overflow controls. It exercises
the exact candidate options and separately measures ASan/UBSan startup without
claiming a kernel or leak-check PASS. Recognized fixed error categories and
bounded real-loader rejection codes are retained; raw diagnostics stay private.
The original kernel workflow/options/pins are unchanged.

The same real control program was compiled/run locally with Linux Clang 18:
clean cases exited 0, actual heap overflow failed with ASan, and signed overflow
failed with fatal UBSan. This proves the control program under Linux, **not the
Apple runtime**. The first six focused tests passed after RED on the absent
diagnostic script; the native diagnostic is pending.
GREEN: **129 full project tests**, zero skipped; both workflows passed lint.
An in-memory inversion of the negative-control exit guard was caught. The third
run's public summary was compared with the actual retained report and test count.

## Native sanitizer diagnosis: unsupported leak option, working fatal controls

[Run 46872237386](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46872237386)
completed with the original candidate profile **REJECTED**, source
`8252b006eff972399671b6ac5cf44bbd9d1a02e4`, 11:32:40–11:33:12 UTC.
All **129 project tests** passed on the actual Apple runner. The
[reviewed metadata](2026-12-02-native-sanitizer-01.json) records:

- The original smoke executable compiled successfully.
- Even its clean path aborts with **SIGABRT** under `detect_leaks=1`; the native
  runtime emitted the recognized **unsupported leak-detection option** category.
- With only `ASAN_OPTIONS=halt_on_error=1`, the same clean program exited 0.
- The intentional heap overflow and signed overflow each aborted nonzero, with
  the matching actual ASan and UBSan diagnostic categories. Thus both fatal
  controls work on this selected Apple runtime, independently of leak detection.

This identifies a concrete startup incompatibility in the third experiment's
environment; it does not retroactively grant parser acceptance of that kernel.
No kernel was rebuilt or exported by the 32-second diagnostic. All earlier
failed reports/workflows remain unchanged; leak effectiveness is NOT_TESTED.

The focused correction omits only the unsupported **opt-in** leak setting from
the kernel inspector environment. It does **not** add `detect_leaks=0`, disable
ASan/UBSan, remove `-fno-sanitize-recover=all`, suppress a diagnostic or change
the parser, kernel source, target or flags. The artifact report explicitly labels
leak detection **NOT_RUN_UNSUPPORTED_TOOLCHAIN**, never PASS. Fatal ASan/UBSan
and real EFI-parser acceptance remain mandatory. Native artifact validation
must still run again; the earlier ephemeral kernel is not available locally.
Two focused RED tests failed before the explicit command/environment helpers
existed. GREEN: **19 focused / 131 full project tests**, zero skipped. All
workflows passed lint; removing the sanitizer instruments was caught by a
deliberate mutation. The smoke summary matches the actual saved native report.

## Fourth native result: baseline kernel and real-loader parser accepted

[Run 46873435769](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46873435769),
source `a7455d9ad66c5081e985c8e12898fe1782d1fbad`, completed **COMPLETED**,
11:40:19–11:59:48 UTC. All **131 project tests** and every command phase passed.
The [reviewed artifact record](2026-12-02-native-build-04.json) is derived from
the actual retained report, not a reconstruction from make's success:

- The real **18,978,872-byte** generic ARM64 kernel was built and hashed.
- The pinned standalone inspector/EFI parser accepted **10 segments**, entry
  `0xfffffff0075216c8`, inside the recorded bounded kernel virtual span.
- Actual inspector execution returned 0 with fatal ASan/UBSan and strict
  numeric-output parsing. Leak detection remains explicitly NOT RUN because
  the selected Apple runtime does not support it.
- The parser-source digest matches the actual pinned local source bytes.
  Final checks confirm both baseline input repositories remained unchanged.
- No kernel execution, image delivery, iOS 27 userspace/runtime or phone access
  occurred. Artifact count is **zero**; these kernel bytes are not local.

This closes the actual baseline compile/artifact-format/parser experiment, not
flash readiness or iOS 27 integration. Legal clearance is still unclaimed.
The new hash differs from attempt 3 despite the same source pins and size;
the differing bytes were not retained for comparison. No bit-for-bit reproducible
build claim is made. Private delivery must verify its **own run's** actual hash.
