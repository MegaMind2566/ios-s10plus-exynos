# Development audit - 2026-12-02

## Latest continuation checkpoint

The actual matched kernel/helper, N104 EFI/FD and **23,552,800-byte BOOT**
now pass compilation/receipt and independent readback. The complete **32-GiB
base root** is [accepted](evidence/2026-12-04-native-root-accepted.json) after
full program/payload/metadata/bitmap/journal reconciliation and read-only fsck/
native checks with unchanged full hash. The fresh matched three-file bootstrap
derivative also [passes full acceptance](evidence/2026-12-04-matched-root-accepted.json);
the [coherent matched pair](evidence/2026-12-04-matched-component-set.json) is now
privately collected, not an Odin-transport-validated installer. All proprietary
bytes remain private.

[The authorized TWRP/ADB flash](evidence/2026-12-04-twrp-adb-pair-readback.json)
has now written and rehashed all 34,359,738,368 root bytes and 23,552,800 BOOT
bytes from separately reopened on-device partitions. USERDATA passed before
BOOT began. After the system reboot, the owner's
[display photo](evidence/2026-12-04-ios27-first-runtime-init-panic.json) shows
the first real XNU/launchd execution on this handset and a PID 1 abort.
The [owner's video](evidence/2026-12-04-ios27-video-pid1-exit.json) shows
the HFS mount, launch-cache handoff, launchd's early-boot milestone and
the same PID 1 exit signature just before the display goes black.
A graphical session and stock restoration remain unverified.
The earlier Odin transfer failure
at 240 MiB remains [recorded separately](evidence/2026-12-04-post-recovery-odin-transfer-failure.json).
Only existing named partitions were targeted. Raw offsets remain unmeasured,
and the retained [stock recovery inputs](evidence/2026-12-02-stock-recovery-reference.md)
were kept without another archive audit.

## Initial audit verdict (before the later builds)

**GO for further controlled research; NO-GO for building/flashing a trusted
image now.** The exact-device source contains real loader, instruction-compatibility,
UFS and CPU presentation implementations, but the public workflow is not yet a
closed, verified build recipe. This audit does not reproduce an iOS boot.

Source paths below refer to `orhunnx/beyond2lte-ios` at
`9c6bae4dab4345ff537b1fc2c9de90ae01362c4b`, linked in [SOURCES.md](../SOURCES.md).

## Dependency inventory

| Input | Declared immutable revision / identity | Audit boundary |
| --- | --- | --- |
| Apple XNU | `ac9718fb1af618d5ce8678d0dc6e8a58f252216f` | Public commit resolves; not staged/built here. |
| libpthread | `1f4f5265b319111142f1bf3a27d4484ef5a98314` | Public commit resolves; staging also needs an SDK header. |
| HFS | `124b970fd5390f1c2cd6f985478616a04f6eeb1f` | Public commit resolves; same external SDK boundary. |
| BearSSL | `7bea48e5e850ab4cafbe68d3765cdaba13a86d6f` | Later staged as 24 verified files; host AES recipe failed to link; see provider evidence. |
| AvailabilityVersions | `149b1777f3e8c2133042d8e188f72e3adf6a7110` | Public commit resolves; dependency-root preparation not reproduced. |
| libdispatch/firehose | `701f4d1a24ae9c6863901bbbb22624b7d1b87321` | Public commit resolves; requires Apple build tools. |
| Mu Basecore | `762a65dad79e2934cddbefa467b7e2c7b5ee4bc0` | Public commit resolves; does not pin the complete firmware workspace. |
| SDK/KDK | Upstream: Xcode 27.1; KDK 26.5 build 25F71, both package payloads | Authorized inputs, hashes and setup remain unverified. |
| iOS source image | 26.6.2 / 23G90, local prepared HFS image | Not supplied, downloaded or generated in this audit. |

`scripts/prepare-xnu.sh` lists 59 patches; every named patch exists. The fresh
checkout lacks the external XNU tree, prepared build environment and iOS image.
That is expected for external inputs, not proof the upstream runtime is false.

## Concrete reproducibility blockers

1. **Preparation depends on private userland input.** `prepare-xnu.sh:80`
   unconditionally calls `build-userspace-bootstrap.py`. That script uses
   `xcrun`, Foundation and `/usr/bin/codesign`, then reads the launch cache from
   `out/ipsw/ios26-userdata.hfs.img: /System/Library/xpc/launchd.plist`.
   `xnu-overlay/bsd/kern/b2l_userspace_seed.h:6` includes its generated header.
   The documented IPSW-free standalone-kernel path is therefore not independently
   reproducible through the current preparation entry point without addressing
   this coupling. Removing guards or inventing a payload is not a solution.
   The later separate kernel-only preparer avoids this dependency for source
   preparation; the original upstream entry point remains unchanged.
2. **Apple build environment is not prepared here.** `build-kernel.sh` requires
   `KDKROOT` and `B2L_DEPSROOT`; `build-firehose.sh` sources an ignored
   `out/build-env-0063/env.sh` before `xcodebuild`. The full construction of that
   environment is not provided as a single pinned, verified recipe.
3. **Firmware dependency is incompletely pinned.** The separate UEFI overlay is
   public; the observed revision in SOURCES is not identified as the revision
   used for the XNU checkpoint. The complete Mu-Silicium/submodule set, tools,
   DTB provenance and model/RAM compatibility still need a locked manifest.
   Do not run its launcher on a shared Mu tree: it resets a tracked source file,
   changes firmware sources and replaces output files.
4. **Existing fixture regression.** All six tests in
   `tests/test_prepare_boot_firmware.py` fail first because their shared fixture
   omits `Silicon/Samsung/SamsungPkg/Library/RamManagerLib/RamManager.c`, now
   required by the preparation code. This is one common fixture/input mismatch,
   not six proven hardware bugs. The fixture's memory-map text also lacks the
   `// DDR Regions` anchor consumed by the new profile. Adding one missing file
   alone is not demonstrated to restore the suite. No guard/test was weakened.
5. **Licensing is not cleared for wholesale reuse.** No LICENSE/COPYING/NOTICE
   path exists in the enumerated XNU-port tree. Leading source headers contain
   BSD-2-Clause, MIT and BSD-2-Clause-Patent identifiers, but not every source is
   tagged. Preserve per-file/upstream notices and investigate untagged/derived
   files; absence of a general licence does not erase the existing file licences.

## Compatibility assessment

- ARM64e support is a development compatibility layer, not hardware PAC.
  `b2l_arm64e_compat.c:233-311` gates EL0/process state, decodes into a candidate,
  rejects failures and commits state only after success. This is executable
  implementation, not universal instruction coverage or a security certificate.
- The observed-instruction cache can update HFS code pages on later boots.
  EFI read-only staging must not be confused with a read-only XNU/runtime trial.
  See upstream `docs/native-cache.md` before proposing an experiment.
- `B2LFramebuffer.cpp` implements the iOS 26.6.2 `0x588` swap contract and
  BGRA CPU copies. `B2LBlit.h` checks extents and copies rows; no Mali/Metal
  accelerator or hardware-vsync implementation follows from it.
- Unsigned-execution patches and a volatile no-passcode KeyStore deliberately
  differ from production iPhone signing, SEP and encrypted data protection.
- iOS 27 is not an IPSW swap: the prepared runtime helper explicitly gates
  `23G90`, and loader/VM/dyld/service/display contracts require independent
  validation. HakiOS's newer-userland notes show examples of changed interfaces
  on Qualcomm, not a drop-in Exynos port.
- Proposed 0101 graphics/HFS adapters exist, but upstream marks their privileged
  runtime activation as pending. Do not treat source or host tests as installation.

## Host checks actually run

WSL x86_64: Python 3.12.3, GCC 13.3.0; CMake/Ninja available, Clang absent from
the inspected standard PATH. An initial login-shell inventory timed out; a
bounded non-login query with a clean host PATH succeeded. No distro changes.

Reviewed host tests were run against the unchanged ignored checkout:

```sh
python3 -m unittest discover -s upstream/beyond2lte-ios/tests -p test_package_boot.py -v
python3 upstream/beyond2lte-ios/tests/test-launch-cache-handoff.py
python3 -m unittest discover -s upstream/beyond2lte-ios/tests -p test_prepare_boot_firmware.py -v
```

Results: **12 packaging tests passed; the launch-cache assertion model passed;
6 firmware-preparation fixture tests failed** as described above. Only synthetic
temporary fixtures were used. No complete suite, ARM64 execution, native Quartz
adapter test, kernel build, firmware build or phone test is claimed.

## Possible next scope: macOS runner preflight

The official `xcode-27` ARM64 inventory lists Xcode 27.1. Standard hosted runner
usage is free for public repositories; paid larger runners are a different
product. Published inventory is not proof this repository can run/build there.

Recommend a separately approved, manual **metadata-only** job to verify actual
architecture, selected Xcode/SDKs, tools and free disk/RAM. No Apple account
credentials, firmware/IPSW downloads, builds, phone access or binary artifact
uploads in that first job. KDK acquisition/provenance, workspace closure,
licensing and the standalone-kernel coupling remain separate blockers.

No Actions workflow was added/run during the initial audit. The phone can remain
outside the experiment: there is currently no validated artifact to flash.

## Approved metadata collector - 2026-12-02

The owner approved publishing and running a manual metadata-only preflight.
`scripts/macos-preflight.py` uses only Python's standard library. Run the project
tests from the repository root (these do not run the upstream audit suites):

```sh
python -m unittest discover -s tests -v
```

The first run failed because the collector was absent (RED); after implementation,
17 tests passed (GREEN). A deliberately inverted Xcode-version check made the
valid-metadata regression fail; the condition was restored. The real subprocess
test checks small-output acceptance and oversized-output rejection using Python,
not Apple tools or a phone.

The collector requires Darwin/arm64 and the exact Xcode 27.1 `DEVELOPER_DIR`
before probing. It calls seven fixed version/resource commands with a ten-second
timeout, no shell/stdin and discarded stderr. Raw stdout is held in an automatically
closed temporary file, not printed; at most 4096 bytes per probe are read for parsing.
Only numeric versions, an Apple build token, resource integers and tool-presence
booleans are published. Other compiler lines, including installation paths, are
discarded. A malformed required result yields a generic error and exit status 1.

Auxiliary tool presence means only “found on PATH”, not correct version or
executability. Resources are observations, not build-size thresholds. Every report
keeps build clearance BLOCKED, builds/readback/runtime NOT_RUN and phone access
false. Windows/Linux invocation must fail before any Apple command.

### Manual workflow

`.github/workflows/macos-preflight.yml` uses JSON-compatible YAML so its structural
boundary checks can parse it with the Python standard library, without adding a
YAML dependency. The tests allow only the approved trigger, permissions, runner,
environment, checkout options and two Python commands. They reject extra steps,
jobs, inputs, credential persistence and failure bypasses.

Checkout v7.0.1 is SHA-pinned and uses Node 24 (runner v2.327.1 or later). It checks
out the event SHA with read-only contents permission and removes authentication
before the test/collector steps. No global Xcode selection is changed. The hosted
runner's setup/checkout logs are GitHub-generated; the collector does not dump its
environment, host paths or command output.

Job timeout: five minutes; checkout/collector: two minutes each; tests: one minute.
Only `workflow_dispatch` can start it; it does not run on push/PR, enforce branch
protection or gate a kernel build. No project secrets, build inputs or artifacts
are requested. The first completed run is recorded below.

Local lint command (actionlint v1.7.12; provenance in `SOURCES.md`):

```sh
actionlint .github/workflows/macos-preflight.yml
```

Its built-in runner-label table predates `xcode-27`. The initial lint failed on
that label only; the pinned official runner-image README and current GitHub
standard-runner table both list it. `.github/actionlint.yaml` adds this single
exact known label through actionlint's label-extension field (named
`self-hosted-runner` by that tool). It does not configure a self-hosted job,
disable a rule, ignore diagnostics or accept wildcard labels. A boundary test
locks the extension; a misspelled label must still fail lint.

Local validation: **22 project tests passed, zero skipped**, including five
workflow/config boundary checks. actionlint v1.7.12 passed with no diagnostics;
an unknown `xcode-27-typo` label was rejected as a negative control. The pre-existing
six upstream firmware-fixture failures remain a separate unresolved audit result.

### Actual runner result

[Run 46773756786](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46773756786)
completed successfully on source commit
`8c96454a88f530f799719aab94ff7c079cf54b82`, attempt 1.
[Dated evidence](evidence/2026-12-02-macos-preflight.md) includes the UTC times,
runner image, sanitized collector JSON and explicit NOT_RUN boundaries.

Observed: arm64/macOS 27.0.1, Xcode 27.1 (27A9275), macOS SDK 27.0,
iPhoneOS SDK 27.1, Apple Clang 21.0.0, three logical CPUs, 7 GiB RAM and
about 45.37 GiB free disk. All 22 project tests passed on the actual runner;
artifact count was zero. `iasl`, `llvm-lib`, `llvm-rc` and `lld-link` were not found
on the inspected PATH; this does not prove they are absent elsewhere.

This closes host-availability/metadata uncertainty only. KDK provenance and input
closure, private-image coupling, firmware dependency pins, licensing and the six
upstream fixture failures remain unresolved. No build or phone operation followed.
Next proposed scope: source-only dependency/input closure; further downloads,
builds and hardware experiments require their own scope approval.

## Source-only build-input closure - 2026-12-02

Scope approved after the preflight: investigate sources, with no Apple binary
downloads, upstream execution, build, new Actions run or phone access.
[Evidence](evidence/2026-12-02-input-closure.md).

### Exact private-image dependency

At the audited `9c6bae4dab4345ff537b1fc2c9de90ae01362c4b` revision:

1. [`prepare-xnu.sh:80`][input-prepare] always invokes the bootstrap generator.
2. [`build-userspace-bootstrap.py:9-41`][input-bootstrap] compiles/signs an owned
   arm64e helper, reads the original launch cache from a local HFS image, and emits
   three arrays: executable, launch job and derived launch cache.
3. [`b2l_persona_seed.c:97-104`][input-persona] includes the userspace seeder and
   calls it. The seeder includes the generated payload at line 6, defines
   `b2l_apps_cache_is_ready()` at line 9 and uses all three arrays at lines 90-94.
4. [`b2l_exec_bootstrap_cache.h:7-20`][input-exec-cache] calls that readiness symbol.
   Patch 0058 includes and calls this helper from `kern_exec.c`.

The `b2l_userspace_bootstrap` boot argument gates execution **after compilation**;
setting it to 0 cannot supply a missing header or prevent the generator running.
`B2L_PERSONA_HOST_TEST` only omits kernel includes/calls for a synthetic host test;
it is not a complete kernel build profile. No complete opt-out was found in the
audited entry points. Deleting the generator call alone would leave the missing
header, and deleting the seeder alone would leave the exec path's external symbol.

### Historical source control, not a baseline switch

GitHub's path history places the generator's introduction in
`53abba664c46231ceb6b0a21c0825e154da61309`. Its parent,
**`1e77ae3afa690e2ae0bb8b2af3bdf9152406c83d`**, provides a useful source-only
comparison: [preparation][input-old-prepare] lists 52 patches, does not call the
generator, and its persona source has no userspace seeder include/call. The
generator, seeder, exec-cache helper and patch 0055 are absent from its tree.

This identifies a pre-bootstrap compile candidate, **not a passing build**.
It predates patch 0055's discontiguous-RAM changes and other later fixes; it is
not interchangeable with the audited 59-patch snapshot or appropriate to flash
without separate analysis. It still needs Apple SDK/KDK inputs and has unresolved
licensing. Only public text/tree metadata was read; the local checkout was not
switched, fetched or modified.

### Smallest proposed change on the current snapshot

**At this source-audit checkpoint: design only, not implemented or compiled.**
The later implementation is recorded below. Keep the audited revision rather
than silently downgrading. Introduce an explicit, shared preparation/compile
profile: kernel-only versus the existing iOS bootstrap profile.

- Kernel-only must skip the Objective-C/sign/cache generator and compile out both
  the seeder include/call in the persona translation unit and the exec-cache
  include/call added by patch 0058. Remove those feature paths from that profile,
  rather than inventing payload arrays or a fake “cache ready” implementation.
- Use one validated feature value in both translation units; record the profile
  in an owned preparation receipt. Refuse mixed/stale profile trees and preserve
  existing patch-state/overwrite checks. The full bootstrap profile must keep
  all existing image, architecture, cache-integrity and publication checks.
- Do not package a kernel-only result with the current loader's hard-coded
  `b2l_userspace_bootstrap=1` boot configuration. This proposed first profile is
  for preparation/link experiments, not iOS installation or a read-only boot.
  Other persona/native-cache code can still write at runtime.

Required RED/GREEN tests before accepting such a change:

1. Missing/invalid profile and a profile/tree mismatch fail before source mutation.
2. Kernel-only preparation never invokes the image reader, Objective-C compiler
   or signer, even when no payload header/image exists.
3. Preprocess/compile the actual affected translation-unit paths with the profile
   off: no generated-header or readiness-symbol dependency may remain. A grep
   check or a replacement one-byte payload is not sufficient.
4. The bootstrap profile still refuses missing/malformed inputs and passes its
   existing publication/cache gates; profile switching must not reuse old output.
5. A later real kernel link must confirm symbol closure and generic ARM64
   instruction requirements. Synthetic tests alone cannot establish that.

Checks needing the complete SDK/KDK header environment must remain BLOCKED until
those inputs are available; an offline preparation fixture is not a full
production-translation-unit check.

The existing exec-cache host test itself reads an ignored prepared
`out/build-env-0063/src/xnu/bsd/kern/kern_exec.c`; it cannot be claimed runnable
from a fresh checkout. A future regression must derive its real source input
from a verified, pinned preparation tree rather than substitute an invented helper.

### Ordered kernel dependency recipe: source-derived, not executed

This is the construction order to verify, **not a ready-to-run build script**:

1. Establish Xcode 27.1's actual SDK/tool identities and an authorized merged
   KDK 26.5 / 25F71 root containing both package payloads. Retain origin, licence,
   signatures, hashes, member paths and symlink layout locally. No package or
   merged-root inventory has been obtained in this project.
2. Prepare the pinned XNU source/profile, then stage the pinned libpthread,
   BearSSL and HFS providers. Their stagers verify source revisions and record
   staged hashes. libpthread/HFS additionally copy the selected macOS SDK's
   `TargetConditionals.h`. A future recipe must also reject untracked source
   additions; their current `git diff HEAD` checks cover tracked files only.
3. Generate/install the pinned AvailabilityVersions into isolated `B2L_DEPSROOT`.
   Its [CMake install rule][input-availability] puts the **preprocessed, DSL-embedded
   `availability` program under the name `availability.pl`** in
   `usr/local/libexec`. Copying the repository's tiny `availability.pl` shell
   wrapper alone is not equivalent. The Makefile requires CMake and Ninja; the
   generator uses Python's standard library.
4. Install XNU public/private headers into that isolated root before building
   firehose; XNU's [official dependency sequence][input-xnu-readme] confirms this
   order. Derive and verify the B2L/iPhoneOS header configuration rather than
   copying the Mac example or installing into the runner's shared SDK.
5. Build/install real `libfirehose_kernel.a` from the pinned libdispatch for
   **iPhoneOS / generic arm64**, preserving the inherited kernel flags.
   The [provider config][input-firehose-config] installs the archive and
   kernel-filtered headers. The port's wrapper supplies the isolated/KDK include
   paths but sources an ignored `env.sh`; creation of that environment remains
   missing. Its final archive rename must be checked, not assumed portable.
6. Only after every input is verified, attempt the standalone `build` target
   with fresh object/output roots. Do not use `all` to pull unsupported Apple
   kext KPI bundles into this first experiment.

**Additional link input:** XNU's pinned `MakeInc.def:1150` retains
`LD_KERNEL_LIBS = -lcc_kext`; [`MakeInc.kernel:226-236`][input-xnu-link] passes it to
the linker. No audited B2L patch overrides it. The actual provider, generic-arm64
compatibility, provenance and licence remain unverified. BearSSL's AES/MD5
provider is unrelated to this compiler-runtime dependency; the earlier
corecrypto classification was incorrect (see the correction below).
Do not delete `-lcc_kext` or fabricate missing functions to get a successful link.

SDK selection must remain distinct from version targeting:
`build-kernel.sh:20-23` chooses `SDKROOT=macosx` but `PLATFORM=iPhoneOS`,
`SDKVERSION=26.5` and Darwin 25.5.0. XNU resolves the SDK path separately, then
uses `SDKVERSION` for deployment flags. Those values do not download/select an
iOS 26.5 SDK, and Xcode 27.1 does not mean the kernel target is iOS 27.
See the pinned [XNU tool rules][input-xnu-tools] and
[Apple build-setting definitions][input-xcode-settings].

The wrapper advertises 16 GiB/4 jobs by default, whereas the observed runner has
7 GiB/3 CPUs. `MakeInc.top:301-312` uses memory for concurrency heuristics, and
the wrapper already forces one kernel configuration at a time: **16 GiB is not
a measured minimum**. A later experiment should use real resource readings and
conservative job limits, then measure peak usage. Tool availability beyond the
preflight's seven probes/presence list remains unverified. Do not inherit the
upstream guide's blanket `CWARNFLAGS=-w CXXWARNFLAGS=-w` as a new project guard.

### Licensing and firmware boundary

Public source access does not clear binary-input or redistribution rights.
XNU's `APPLE_LICENSE` and inspected HFS/libpthread source notices identify APSL
2.0; libdispatch identifies Apache 2.0; BearSSL's pinned licence is MIT.
AvailabilityVersions has no general licence file in its enumerated 19-file tree;
that component needs clarification, not an assumed permissive licence.
The three seeder/exec/persona files have BSD-2-Clause SPDX headers, but this
does not license every shell script, patch or overlay file. No third-party code
was imported and no SDK/KDK/archive redistribution was approved.

Mu/EDK II, native BaseTools, the board/DTB/BootShim inputs and CLANGPDB tools are
**firmware/loader dependencies, not inputs to `build-kernel.sh`**. Their missing
pins and the six fixture failures block trustworthy firmware packaging; they do
not by themselves prove the standalone kernel cannot compile.

Static inspection reconfirms that all six fixture methods share a missing
RamManager file; the memory-map fixture also lacks the required `// DDR Regions`
anchor. A real repair must model the RamManager source/query anchors and exercise
hole sorting/clipping/overflow/error handling, not add an empty file or bypass the
memory checks. `--enable-touch` currently edits two files before this complete
input validation, so future failure/no-mutation coverage is also warranted.
These are source-level findings, not new execution results; the earlier six
failures remain recorded and untouched.

### Next bounded experiment

Recommend implementing/testing the explicit kernel-only preparation seam on the
current pinned snapshot, in an isolated work area and only for files whose reuse
licence is established. Use the older snapshot only as a comparison/control.
This would be a separate code/preparation-test scope, **not approval for KDK
acquisition, a kernel link, an Actions dispatch or a hardware operation**.
The input recipe is now more specific, but build clearance remains BLOCKED.

## Kernel-only preparer implemented - 2026-12-02

The owner approved implementation and conditionally necessary flashing, with no
spending. This result is **source preparation, not a flashable artifact**. Live
model/layout, a validated image and a concrete rollback route are still missing;
no phone operation was necessary or performed.

`scripts/prepare-kernel.py` is original Python standard-library code. It reads
the pinned patch list as data; it does not execute `prepare-xnu.sh`, the bootstrap
generator, a compiler, signer, package manager or device tool. Its subprocesses
are local Git commands with a 120-second timeout, disabled hooks/interactive
credential prompts and no network protocol except local file cloning.

### Contract and usage

```sh
python scripts/prepare-kernel.py --profile kernel-only \
  --port-source out/sources/b2l-9c6bae4d \
  --xnu-source out/sources/xnu-ac9718fb \
  --output out/prepared/kernel-only-new
```

The two inputs must already be clean, top-level local checkouts at
`9c6bae4dab4345ff537b1fc2c9de90ae01362c4b` and
`ac9718fb1af618d5ce8678d0dc6e8a58f252216f`. The preparer performs no fetch.
It checks each selected port file against its committed Git blob, including
files hidden from status by `assume-unchanged`; it rejects symlink inputs,
untracked changes, malformed/duplicate patch lists and existing output trees.

The Windows audit checkout uses CRLF. Instead of weakening byte checks or
modifying that input, this experiment made a separate, local LF checkout with
`core.autocrlf=false`. The original audit checkout stayed unchanged. The public
XNU source was fetched at its exact pin; its `APPLE_LICENSE` remains alongside
the source. No SDK/KDK or Apple binary was downloaded.

Output layout:

```text
<new-output>/preparation.json
<new-output>/board-0001.patch ... board-0059.patch
<new-output>/xnu/
```

The new output directory is claimed exclusively. A receipt starts PREPARING and
becomes PREPARED only after all patches, overlay transfers, strict profile edits
and final input checks succeed. A failed operation retains its owned output with
a FAILED receipt for inspection; it is never automatically deleted/reused.
Missing required arguments and invalid profiles fail before preparation.

The receipt records the input pins, preparer/patch hashes and final copied/profile
file hashes. `copied_files` describes final bytes, including the persona file
after transformation. Build and packaging clearance always remain BLOCKED.
The only supported wrapper profile is `kernel-only`; the original upstream
bootstrap route is unchanged, not simulated or reimplemented.

### Verification result and limits

The five transformation tests and fifteen preparation/command-boundary tests
passed: **42 project tests total, zero skipped**. The tests use small original
fixtures and real local Git, with no network. RED/GREEN and negative controls
include rejecting a bootstrap-enabled profile, malformed/dirty inputs, stale
output reuse, symlinks, patch failure, conflicting overlays and noisy subprocesses.
A receipt-hash regression exposed a stale pre-transformation persona hash; it was
fixed and now checks final bytes.
The inventory is read from the immutable port revision, not a moving `HEAD`;
its regression compares two actual local commits.

The actual preparer also completed on the real pinned source: **59 patches
applied, private payload absent, generator not invoked**, both source inputs
unchanged. This is stronger than the earlier patch-path inventory but still not
a kernel build. [Dated evidence](evidence/2026-12-02-kernel-only.md) records
source/profile hashes and the exact implementation commit.

WSL GCC 13.3.0 preprocessed include/call blocks extracted verbatim from the actual
prepared persona/exec sources with the generated profile header. Both passed
without defining the persona host-test macro. Error-only canary headers rejected
both blocks when bootstrap was deliberately enabled in the separate probe copy.
These probes cover the feature edges, **not complete production translation
units**; no Apple headers, fake payload arrays or fake readiness service were
used to substitute for a real kernel compile/link.

The first probe-construction attempt hit Windows' implicit CP1252 decoder on the
UTF-8 exec source, before preprocessing. Explicit UTF-8 reads fixed the probe;
the preparer already uses explicit UTF-8. Prepared source bytes were unchanged.
Full SDK/KDK production compilation and link closure remain BLOCKED. No new
Actions job or paid service was used.

## Continuation: EFI/firmware builds and KDK inspection - 2026-12-02

The owner requested continued work through a flash candidate, with zero spending.
The [historical kernel preparation](evidence/2026-12-02-kernel-only.md) remains
unchanged. Real AARCH64 EFI applications and a 4 MiB firmware FD have now compiled;
the actual FD's embedded-loader identity and Windows-app exclusions also passed
inspection. [Dated build evidence](evidence/2026-12-02-efi-firmware.md) records
hashes, exact candidate pins, diagnostics and the assembled BootShim. There is still
no linked XNU kernel, installable iOS 27 image or verified live target/recovery.

The original `scripts/prepare-efi.py` stages the pinned EFI/shared sources in a new
`B2LXnuPkg`, verifies Git/blob identity and shares the kernel's generated profile.
It sets `b2l_userspace_bootstrap=0` and rejects bootstrap-on at compile time. This
is feature agreement, not a read-only runtime guarantee.

```sh
python scripts/prepare-efi.py --profile kernel-only \
  --port-source out/sources/b2l-9c6bae4d \
  --output out/workspaces/new-efi/B2LXnuPkg
```

Compiler tools were extracted into ignored local output from hash-verified
Ubuntu packages, without system installation or maintainer-script execution.
The Mu candidate matches the exact required Basecore pin, rather than latest
Mu. The firmware launcher was not executed. `scripts/firmware-policy.py` is a
pure, tested source transformation excluding the separately licensed Windows
Factory OS UFP binary and its launcher from both build and FV inputs.

### New manual input-inspection job

`.github/workflows/kdk-inspection.yml` is distinct from the unchanged historical
metadata workflow. [Inspector evidence](evidence/2026-12-02-kdk-inspector.md)
records the fixed mirror candidate and local RED/GREEN/boundary checks. The job
checks size/hash, native Apple installer trust, version/payload layout and actual
archive architectures without installation or script execution. It never grants
build or licence clearance and publishes no binary artifacts. Use only a free
standard runner while this repository is public; no credentials or licence
acceptance on the owner's behalf.

```sh
python -m unittest discover -s tests -v
actionlint .github/workflows/macos-preflight.yml .github/workflows/kdk-inspection.yml
```

At this checkpoint **75 project tests passed**, zero skipped. Separately, all six
upstream firmware checks passed with a fixture-only adapter adding the real pinned
RamManager source and exact DDR anchor, without changing assertions. The unchanged
fixture's six failures were reproduced and retained. Neither result is runtime
or a kernel link; the original checkout was not silently repaired.

### First provider staging

[Provider evidence](evidence/2026-12-02-provider-staging.md) records real pinned
BearSSL staging/idempotence in a new prepared kernel workspace. The upstream AES
host recipe failed to link `cc_abort`, and MD5 was not reached. This is a separate
failed host-test result, not a passing kernel compile or evidence that the full
crypto dependency was removed. The real abort source exists, but its per-file
corecrypto notices require licensing review before reuse/redistribution.

The [native KDK inventory](evidence/2026-12-02-kdk-inspector.md) has now passed
authentication, signed install-location checks and cleanup; no `libcc_kext.a`
was found in either payload. A separate [SDK metadata collector](evidence/2026-12-02-sdk-inventory.md)
and manual workflow also completed successfully: Xcode 27.1, macOS SDK 27.0 and
iPhoneOS SDK 27.1, **no `libcc_kext.a` or `.tbd` matches in either SDK**. All 75
project tests passed on that runner, with zero binary artifacts. Neither SDK nor
KDK closes the retained link input. A real, compatible and permitted generic-arm64
provider is now a concrete prerequisite, not a library to replace with a stub.
All successful metadata reports retain build/licence clearance BLOCKED; the
original two workflows are unchanged.

### Input/use-rights boundary

The published [Xcode and Apple SDKs Agreement](https://www.apple.com/legal/sla/docs/xcode.pdf)
distinguishes Xcode/macOS SDK development of other software from the tighter
Apple-product targeting conditions for other Apple SDKs (section 2.2). It also
limits execution of the Apple tools themselves to Apple-branded macOS hosts.
Using a standard Apple-hosted runner does not by itself clear Samsung iOS use,
proprietary library redistribution or the separate KDK/corecrypto terms.

These are unresolved input/permission boundaries, not legal clearance supplied
by a successful hash, certificate check or metadata job. The original source/
binary notices remain local; no new agreement is accepted on the owner's behalf.
The source-only kernel profile must not be presented as an authorized iOS 27
installer or as a substitute for actually reproducing that userspace/ABI.

### Correction: `cc_kext` belongs to compiler-rt, not corecrypto

Official LLVM 18.1.3 resolves to commit
`c13b7485b87909fcf739f62cfa382b55407433c0`. Its
[`Darwin.cpp::AddCCKextLibArgs`](https://github.com/llvm/llvm-project/blob/c13b7485b87909fcf739f62cfa382b55407433c0/clang/lib/Driver/ToolChains/Darwin.cpp#L2669-L2699)
selects `ResourceDir/lib/darwin/libclang_rt.cc_kext_ios.a` for iPhoneOS, or
`libclang_rt.cc_kext.a` for macOS. SDK/KDK-only searches for `libcc_kext.a`
therefore do not establish its absence from Xcode.

The official
[Darwin build rules](https://github.com/llvm/llvm-project/blob/c13b7485b87909fcf739f62cfa382b55407433c0/compiler-rt/cmake/Modules/CompilerRTDarwinUtils.cmake#L419-L499)
combine filtered compiler builtins with six profiling sources, `-mkernel` and
`KERNEL_USE`. Compiler-rt has its own Apache-2.0 WITH LLVM-exception notices;
this is independent of the unresolved per-file corecrypto notices. Pinned XNU
`bsd/pgo/profile_runtime.c` and `libkern/c++/OSKext.cpp` reference the four
`__llvm_profile_{get_size_for_buffer,write_buffer}{,_internal}` C functions.
No previous kernel link was run, so no complete unresolved-symbol list exists.

The already pinned UniXNU
[`scripts/linux/prepare-xnu.py`](https://github.com/UniXNU/UniXNU/blob/137740473de6ce9026484f69eb3c5d1703cf77ee/scripts/linux/prepare-xnu.py#L106-L129)
independently builds the profiling half from compiler-rt using installed XNU
headers. Its builtins omission, different LLVM/kernel/target pins, warning
suppression and launcher are **not adopted**. Its setup script installs system
shims and builds a modified toolchain; neither script was executed here.

`scripts/runtime-inventory.py` and its separate manual workflow inspect the
installed Clang archives with native `lipo` and `nm -arch arm64 -g -U -j`.
Only defined generic-arm64 profiling symbols count; no library is copied,
linked or published. A successful inventory still leaves build/use-rights
clearance BLOCKED. The [first native attempt](evidence/2026-12-02-compiler-runtime.md)
passed all 88 tests but rejected an architecture list without retaining its
values. Official LLVM permits historical Darwin slices omitted by that initial
classifier. The correction recognizes those named slices, keeps the exact-arm64
and defined-symbol gate, and adds bounded failure observations. The native
follow-up passed all **90 project tests** and found both real archives with
generic arm64 and all four inspected defined symbols, with zero artifacts.
The provider-location question is answered; member/ABI verification, staging,
permitted use and a real kernel link are not. Source comparison additionally
rejects assuming LLVM 18's identically named profiling API matches this XNU:
its size-helper declaration has 8 parameters, versus 12 in XNU/LLVM 21.

The next read-only validation adds `scripts/runtime-archive.py`, a bounded
FAT32/BSD-ar reader grounded in the pinned XNU Mach-O definitions and official
LLVM archive reader. It checks every selected object header for `ARM64_ALL`,
`MH_OBJECT` and bounded/aligned load commands, rather than trusting only a
container architecture label. It reports a slice hash/count and six allowlisted
profiling-member booleans, with no extraction or binary export. This does not
validate every relocation, profile ABI or link. The real member-level inspection
also passed all **98 project tests** and checked 291 macOS / 182 iPhoneOS arm64
objects; every checked object header was `ARM64_ALL` / `MH_OBJECT`, and all six
profiling objects/four defined symbols were present. Slice/container hashes are
recorded in the evidence; zero binary artifacts, staging or phone access.

The next executable dependency stage is still gated on permitted SDK/KDK and
per-file corecrypto use, rather than a supposedly absent compiler runtime.
The pinned XNU search rule already puts
`B2L_DEPSROOT/usr/local/lib/kernel` first, so an approved real archive can be
staged there under `libcc_kext.a` without deleting `-lcc_kext` or modifying the
shared SDK. This is the identified staging route, **not an operation already
performed**. Availability generation, exact libpthread/HFS SDK headers, firehose
and complete production compilation/link remain unverified.

## Private-output compilation continuation

The owner reaffirmed private experimental use and no distribution of the image.
The [new evidence](evidence/2026-12-02-private-compilation.md) records real local
AvailabilityVersions generation and completed strict AES/MD5/abort host controls,
including the newly exposed sanitizer-recovery and host-header failures. No
original source/assertion was changed, sanitizer disabled or warning added to
silence the failure. The generated pinned availability data ends at iOS 17.3;
this is not passed off as iOS 26.5/27 definitions.

A separate manual `kernel-build-probe.yml` now attempts real native dependency
staging/header/firehose/kernel compilation, with one job and isolated roots.
SDK/KDK files, runtime archives, generated products and raw logs stay only in the
ephemeral runner filesystem. Public output is bounded metadata, never binary
artifacts, source dumps or raw compiler logs. The original four metadata workflows
are unchanged. Preinstalled tools are used without licence-acceptance commands;
legal clearance and flash readiness are not inferred from private use or a build.
The first native experiment passed **109 project tests** and completed real
provider/runtime staging, KDK authentication/8057-entry merge and XNU header
export. It failed while compiling firehose: missing `TargetConditionals.h` under
the inherited `-nostdinc` profile. The standalone XNU build was NOT_RUN; zero
artifacts were exported.

The focused correction stages the actual selected SDK header in the isolated
kernel include root, checks its digest against both provider manifests and keeps
all inherited compiler flags/targets intact. **111 local project tests passed**
and workflow lint passed; a native follow-up is pending.

That native follow-up has now passed all 111 tests, built/checked generic-arm64
firehose and completed **standalone XNU `make build` with exit 0**. Its final
failure was the driver's wrong artifact locator, not a nonzero compiler/link
command. Pinned iPhoneOS rules produce
`OBJROOT/DEVELOPMENT_ARM64_B2L/mach.development.b2l`, not a macOS-style
`kernel.development.b2l` installed under SYMROOT. The canonical locator is now
regression-tested and a successful make is reported separately from inspection
failure. The real pinned EFI Mach-O parser will additionally validate the actual
artifact under fatal sanitizers. **115 local tests passed**; native artifact
inspection is pending and no kernel bytes have been exported/delivered.

The third run has now located/hashed an actual **18,978,872-byte** generic ARM64
`MH_EXECUTE` after another successful XNU build command. Its standalone real
loader inspector compiled, then aborted with signal 6 and no recognized category.
The [third-run record](evidence/2026-12-02-native-build-03.json) is not parser
acceptance. The original runtime options remain unchanged while
`sanitizer-preflight.yml` diagnoses native sanitizer startup/negative controls
without another KDK download or kernel rebuild. Linux controls passed separately;
native cause/support remains pending.

That small native diagnostic has now completed: all 129 project tests passed,
but the original leak option aborts a clean executable with an unsupported-option
diagnostic. Without that opt-in, clean startup and both actual fatal ASan/UBSan
negative controls work. The inspector correction omits only that unavailable
option, keeps both sanitizer instruments and all fatal flags, and records leak
detection NOT RUN rather than claiming it passed. See the
[native smoke record](evidence/2026-12-02-native-sanitizer-01.json).
A new full native artifact validation is still required; no kernel is local.

That fourth native run has now completed successfully: **131 project tests**,
all command phases, actual generic-ARM64 kernel bytes/hash and **10-segment
acceptance by the real EFI parser under fatal ASan/UBSan**. Both baseline input
repositories were rechecked unchanged. The
[actual result](evidence/2026-12-02-native-build-04.json) closes the baseline build/
artifact-parser experiment only. No kernel runtime or image delivery occurred;
licence clearance and the requested iOS 27 integration remain separate gates.
Hashes differ across the two observed builds; do not claim bit reproducibility
or compare a future delivered kernel against another run's hash.

### Temporary encrypted delivery

The owner selected GitHub for delivery. The
[bounded encrypted-only implementation](evidence/2026-12-02-encrypted-transfer.md)
uses a separate manual workflow and verified age 1.4.0 hybrid encryption.
`private-kernel-delivery.py` requires accepted current build metadata and hashes,
then prepares exactly one ciphertext; no raw output, source input or private key
is uploaded. Only the public recipient is supplied to the job.

The local `kernel-transfer.py` receiver authenticates into a fresh private partial
file and checks the delivered run's hash/size/header before creating an accepted
local filename. age can leave partial output on failure, so exit status alone
must never be ignored. Deleting the temporary artifact after verified receipt is
not a promise to erase logs, caches or external copies.

The encrypted delivery is dispatched as run `46881723402`, source
`44119c90fd8ad892528190ebf3dafa214406d75e`; its result is pending. Local
`kernel-transfer.py:unpack_artifact(data, expected, size, output)` accepts only a
bounded single-file ZIP containing the exact expected ciphertext and refuses
paths, extra entries, symlinks, CRC/hash/size mismatch or existing output.
Read the download with a size ceiling before calling it. Then use `decrypt`
with that same run's plaintext hash/size, followed by the actual pinned EFI
parser against the delivered bytes. Only after verified receipt may that one
temporary GitHub artifact be removed. The runner's input/source identity is the
dispatch commit, not a later local receiver commit.

The delivery has now completed. Exactly one encrypted artifact was downloaded
with bounded reads and both ZIP/ciphertext digest checks, authenticated locally
and rechecked with that run's own plaintext hash/size/header. The actual pinned
EFI parser accepted the delivered bytes under fatal sanitizers on Linux, with
matching native geometry and a real corrupt-magic negative control.
Artifact **15606371110 only** was removed after receipt: DELETE 204, GET 404,
zero remaining run artifacts. The private key/raw logs and historical evidence
remain intact. This is not a trace-erasure guarantee.

## Independent BOOT-container slice

The [offline container evidence](evidence/2026-12-02-boot-container.md) records
fresh actual FD/loader/shim hash checks, the pinned board DTB comparison and the
real **4,573,184-byte Android prefix**. This `.component` has no XNU trailer and
is not a completed boot image. Its metadata and all original components remain
local; no archive was created.

`scripts/inspect-boot.py` supplies a pure, independent check for a later real
unpersonalized BOOT-v1 / B2LXNU02 file:

```python
report = inspector.inspect(
    image_bytes,
    kernel_sha256=validated_kernel_sha256,
    android_component_sha256=validated_component_sha256,
    boot_partition_bytes=confirmed_capacity_or_none,
)
```

Read file inputs with an explicit size limit before passing bytes. The function
does not perform file I/O, export seed/identifier bytes, execute a kernel, validate
firmware identity or grant flash clearance. It checks full-length arithmetic,
padding, the legacy image ID, exact profile fields and both component hashes.
Use the real EFI parser and FD inspector separately. Unknown/personalized layouts
are deliberately unsupported, not silently normalized.

The current native artifact-validation run is
[`46867204836`](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46867204836)
on source `7f02ec1584dde35518d8e937f395e0be5385f08e`. It located/header-checked the
kernel but aborted in the sanitized inspector, as recorded above.
No local kernel or authorized private binary-delivery route exists yet; no
complete package is claimed. The 11:03 UTC USB query again found zero matching
Download-mode interfaces; target/recovery verification remains open.

After the owner reconnected, the **12:45:53 UTC** query found two matching
Samsung Download-mode interfaces (USB/Modem, status OK). The
[current-device record](evidence/2026-12-02-current-device.md) retains the earlier
zero results separately. The owner reaffirmed OEM unlock but could not supply
PRODUCT NAME/RP SWREV. Current driver services are Samsung/Modem, not a confirmed
libusb transport. No PIT was read or driver replaced; live model/BOOT geometry
and a compatible stock recovery package remain prerequisites, not inferred facts.

## Complete baseline package and stock reference

The [actual package experiment](evidence/2026-12-02-complete-boot.md) now uses the
authenticated local kernel, not synthetic bytes or a previous run's hash.
The reviewed unchanged upstream packager rebuilt the expected shim, reproduced
the retained prefix, appended a fresh full seed and XNU, and completed with exit 0.
Independent BOOT/FD checks and exact image/TAR readback passed. No source was
retargeted and no userspace bootstrap was enabled.

Local paths, all ignored and owner-protected:

- `out/private-transfer/recipient-01/kernel-receipt-01/kernel.macho`
- `out/private-transfer/recipient-01/offline-boot-01/boot.img`
- `out/private-transfer/recipient-01/offline-boot-01/baseline-BOOT-only.NOT-FLASH-CLEARED.tar`

The upstream research TAR also contains `manifest.json`; do not assume that is
an Odin-accepted flash member. The separate transfer TAR has only `boot.img`.
Neither archive's handset/Odin acceptance has run. The independent stock PIT
comparison fits the image against the original reference, **not a live layout**.

The owner supplied the original installed **G975FXXUHHXJ1** set. Complete
AP/BL/CP/CSC checksum checks, bounded actual LZ4 component decoding and offline
PIT field reads are recorded in the
[stock evidence](evidence/2026-12-02-stock-recovery-reference.md). The same
4096-byte unit is supported independently by the stock BOOT and recovery lengths.
No live model/SWREV/PIT match or restoration was tested. Do not send the stock
PIT, replace drivers, repartition, downgrade or touch EFS/radio as a shortcut.

## iOS 27 inputs remain a separate milestone

The [bounded archive-metadata experiment](evidence/2026-12-02-ios27-input-metadata.md)
read the actual Apple-hosted BuildManifest for **27.2 / 24B119 / iPhone12,1**:
seven HTTP ranges, 52,138 compressed bytes, not a full IPSW or extracted userland.
This identifies a concrete comparison input while preserving the original
kernel baseline. Shared-region bounds, spawn attributes, helper identity guards
and display/filesystem contracts still need actual 27.x input/runtime evidence.
Do not turn those gaps into permissive guards or relabel the kernel-only package.

The [next ranged-input slice](evidence/2026-12-02-ios27-ranged-input.md) checked
actual OS/SystemOS AEA prefix metadata and selected a pinned, reviewed sparse
extractor. It will request only the real SystemVersion.plist and launchd from the
fixed comparison input in a separate manual, no-export native job. No whole-image
fallback, mounts, extracted-program execution, owner identity or runtime-helper
guard changes are allowed. Public Apple restore-key material, if fetched, stays
inside private job files and is not the owner's age identity.

`scripts/ios27-input-probe.py` and its workflow gates passed **163 local tests**,
with real tool-archive/prefix adapters and a Linux output-ceiling negative control.
Native extraction and actual 27.x version/program headers remain pending.

The first native attempt, **46894378261**, passed all 163 tests and the pinned
prefix, then stopped at `public_restore_key / apple_redirect_refused` with zero
artifacts. The diagnosed HTTP 301 has an exact same-key Apple CDN destination.
The narrowly scoped GET/301/one-hop handler now passes **17 focused / 168 full
tests**, including URL-control, final-response and unchanged archive-redirect
guards. Its real local HTTP-200 control read no response body. See the
[failed-run/redirect evidence](evidence/2026-12-02-ios27-ranged-input.md).
Publish that correction before one new native dispatch; do not retry the old SHA.

That corrected follow-up, **46897164744** at
**fb80434be3454bf6898ea5737635b96cfbdbca7e**, succeeded with 168 native tests.
The real 571-byte plist reports **27.2/24B119**; the real 639,568-byte launchd has
an ARM64e execute header. Their hashes, exact one-hop FCS source and zero-artifact
result are in the [native record](evidence/2026-12-02-ios27-input-native-02.json).
These Apple files existed only in the no-export runner work area; only metadata
was retrieved locally. No ABI or runtime compatibility follows from their headers.

The next [loader-contract inspection](evidence/2026-12-02-ios27-loader-contracts.md)
adds only the physical dyld and launch-cache files through the same bounded
sparse path. The default two-file mode is retained; the manual workflow now uses:

```sh
python3 scripts/ios27-input-probe.py --output out/ios27-input-01 --loader-contracts
```

The new pure inspectors and wiring pass 188 tests with no new dependency. Native
dyld/cache inspection is pending; do not treat load-command metadata or a plist
dictionary as a validated shared-cache/spawn ABI or a prepared userspace root.

Native four-file run **46900017367** passed 188 tests and completed extraction,
then refused the cache table. Its rejected trailer values were not retained.
The [diagnostic continuation](evidence/2026-12-02-ios27-loader-contracts.md)
adds only bounded failure observations, passes **191 tests**, and preserves
all predicates including the object ceiling. No threshold change is justified
until actual numeric metadata identifies the failing condition.

Diagnostic run **46901190426** now identifies it: the 2,534,094-byte launch-cache
declares **86,930 objects**, above the inspector's 50,000 ceiling; all other
trailer predicates pass. Its object graph remains unparsed. Partial actual
launchd/dyld command metadata is retained in the
[diagnostic record](evidence/2026-12-02-ios27-loader-native-02.json). The ceiling
has not been raised. Any new budget requires an explicit reviewed decision,
with negative tests and the existing file/time/export limits retained.

The owner has now selected **maintain the current limits**. The original
50,000-object / 100,000-visit / depth-32 / four-MiB cache budgets remain binding
in `CONSTRAINTS.md`; the larger actual cache stays unaccepted. No bypass or
further identical-input retry was made. Independent loader metadata does not
complete the blocked cache/root step or establish flash readiness.

The owner subsequently requested raising our code-imposed object ceiling after
its arbitrary, project-local origin was clarified. The active ceiling is now
**100,000 declared objects**, not 50,000; all traversal/depth/file/time and privacy
limits remain unchanged. The new complete-plist boundary tests and regressions
pass **194 local tests**, with both downward and upward ceiling mutations caught.
See the [dated decision and verification](evidence/2026-12-02-ios27-loader-contracts.md).
A new native result is required; passing fixture tests is not real-cache or
userspace/runtime acceptance.

The new native run, **46911133597**, succeeded at source
**a6e6b60639ef8cda1c5a01be1edd636eff244524**, with 194 native tests and zero
artifacts. The actual launch-cache parsed with **86,930 objects / 732 daemon
entries / zero agent entries** under the authorized object ceiling and unchanged
other limits. The four selected file checks and prior reference hashes passed;
the cache was not modified. See the
[actual native record](evidence/2026-12-02-ios27-loader-native-03.json).
This resolves the parser-budget refusal only, not the remaining integration or
hardware/runtime gates.

The [next shared-cache slice](evidence/2026-12-02-ios27-shared-cache.md) adds an
original 64-KiB-prefix inspector, with **201 Python tests** and a detected fit
boundary mutation. The actual SystemOS AEA prefix/data offset was rechecked with
bounded ranges. Header-only sparse acquisition is being implemented separately;
no actual cache geometry or kernel adaptation is claimed from fixture tests.

The separate header-only acquisition workflow is now implemented. Its local
verification is **210 Python tests / 11 Go boundary tests**, with workflow lint
and actual Go-SDK archive verification. The first native run will compile the
small pinned-reader adapter and request only the main cache prefix:

```sh
python3 scripts/ios27-cache-probe.py --output out/ios27-cache-01
```

`report.json` retains only source/tool hashes, fixed command outcomes, sanitized
reader metadata and numeric geometry. A geometry result outside the baseline
range is evidence for an adaptation, not permission to change guards or flash.
No native prefix acquisition or helper compilation is claimed before that run.

That native run now succeeded: **46950606288**, 210 Python / 11 Go tests and all
command exits zero. It read only the main cache prefix through authenticated
sparse AEA/APFS access. The actual advertised set/slide span needs
**7,106,510,848 virtual bytes**, exceeding the baseline's six GiB. See the
[actual numeric evidence](evidence/2026-12-02-ios27-cache-native-01.json).
A seven-GiB B2L-only derivative is now justified for source/build investigation;
it does not allocate that much physical RAM or close other runtime interfaces.

The [geometry source derivative](evidence/2026-12-02-ios27-geometry-profile.md)
has now been exercised on real pinned inputs with all 59 patches. It is separate
from the unchanged original preparer/profile. Its evidence/source gates and
macro probes pass locally, with 221 project tests; native compilation is next.

```sh
python3 scripts/prepare-ios27-geometry.py --port-source <pinned-port> --xnu-source <pinned-xnu> --output out/geometry-source-01
python3 scripts/ios27-geometry-build.py --output out/ios27-geometry-kernel-01
```

The second command requires the verified native Mac host and keeps binaries/raw
logs in its owned work area. It preserves the original 26.5 SDK / Darwin 25.5.0
baseline target and kernel-only bootstrap exclusion; it is not a newer XNU source
release or proof that iOS 27 executes.

Native derivative run **46955774360** succeeded with 221 tests, both native
macro checks, real XNU build and ten-segment EFI parser acceptance under fatal
sanitizers. See the [actual result](evidence/2026-12-02-ios27-geometry-kernel-native-01.json).
The local watcher's API disconnection was recovered without restarting the
build. No derivative binary was exported/received or packaged, and no runtime
is inferred. The next integration evidence must cover the real 27.x spawn/cache
and identity/root contracts, not only the now-built geometry adaptation.

The next [family-metadata probe](evidence/2026-12-02-ios27-cache-family.md)
verifies declared member identities/mappings and fixed-size slide headers before
locating process-ABI evidence inside the shared cache. Its separate command is:

```sh
python3 scripts/ios27-cache-probe.py --output out/ios27-cache-family-01 --family
```

Local checks pass 223 Python / 15 Go tests. No family payload, code body or
spawn-ABI change is claimed; the first native family run is next.

The first native family run, **46964272533**, built the helper and passed 223
Python / 15 Go tests but refused the family table after reading the known main
prefix. No family acceptance was established. The bounded diagnostic correction
passes 224 Python tests and preserves detailed fixed decoder codes and numeric
table observations without changing any read/acceptance budget. See the
[retained failure](evidence/2026-12-02-ios27-cache-family-native-01.json).

The diagnostic identifies a valid referenced table at byte 369,256, outside the
main header prefix but inside the file. The corrected sparse table reader is
covered by an exact-range/out-of-file original fixture; 224 Python / 16 Go checks
pass locally. The next native run must still verify the real family.

The owner also authorized ADB and approved its Android consent prompt. Live
allowlisted reads now confirm SM-G975F / Exynos 9820, G975FXXUHHXJ1 and unlocked
boot state; selected by-name and `/proc/partitions` metadata corroborate stock
BOOT/recovery capacities. Shell is UID 2000, and sysfs/ioctl reads were denied
without escalation. See [current-device evidence](evidence/2026-12-02-current-device.md);
raw layout offsets, FRP/KG and an actual restoration route remain open.

Family run **46968922402** now passed 224 Python / 16 Go native tests and verified
all 79 member identities, 105 non-overlapping mapping intervals, 18 slide-v5
regions with 16-KiB logical pages, and seven-GiB maximum-slide fit. No payload or
instruction body was exported/validated. See the
[actual family result](evidence/2026-12-02-ios27-cache-family-native-03.json).
The pinned kernel copies spawn attributes only through `offsetof(psa_ports)`;
other action/credential pointers come from the separate arguments descriptor.
Actual newer setter/layout evidence is still required before adapting that path.

The next opt-in spawn probe now has an original bounded VM/member reader and
ARM64e command parser, covered by five original Go tests (RED then GREEN).
The split-member fixture puts text and linkedit at identical physical offsets
in different members; the parser selects through the declared linkedit VM
range, never through an assumed global file offset. Missing function-start
metadata, wrong install identity and invalid segment/read extents refuse.
The existing 224 Python checks pass. This is local parser work only: no actual
spawn code has yet been acquired, interpreted or run, and no ABI changed.
Private test logs: `out/experiments/ios27-spawn-reader-01/`.

The original targeted export/function-boundary decoder adds three Go tests
(eight total for this reader): exact regular exports only, cycle/overflow/
ambiguity refusal, explicit terminated function starts and a 4096-byte function
ceiling. Interior exports, missing starts, reexports and resolvers fail rather
than trigger a code scan. RED/GREEN logs are retained; actual acquisition and
kernel adaptation are still NOT RUN.

The fixed seven-symbol spawn probe and strict numeric-output schema now pass
four Python and ten Go focused tests, including malformed report/refused export
cases. Operand observations cover only scalar unsigned-offset loads/stores,
offset pairs and MOVZ; other words are counted, not inferred. An original native
assembler control is implemented but has not yet run (Clang is not available at
the inspected local host paths). The forthcoming separate native job must check
that control before acquiring any selected function. No actual ABI result is
claimed from synthetic fixtures or source comparison.

The [separate opt-in native observation mode](evidence/2026-12-02-ios27-spawn-observations.md)
is now wired through the existing sparse AEA/APFS acquisition after all family
checks. Existing prefix/family modes do not acquire any function bodies.
**232 Python / 27 Go tests** pass locally, including an original complete
in-memory selected-function fixture. Workflow lint and gofmt pass. Next is one
manual no-export native run; assembler output and actual 24B119 function
observations must be checked before inferring an ABI mapping.

The parallel [root/presentation source review](evidence/2026-12-02-ios27-root-contracts.md)
records the remaining loader/helper/cache/filesystem contracts. It byte-checks
eight files at the unchanged port pin, without executing their scripts.
In particular, USERDATA is the intended populated HFS root; SYSTEM's optional
native-code cache is a different object, bound to that root's volume metadata.
Upstream's older 32-GiB/20.28-GB example is not a measured 27.x root requirement.

First actual spawn run **46976269390** succeeded with 232 Python / 27 Go native
tests and native assembler control. It observed seven functions / 1032 bytes
inside 118 ranges, zero artifacts. Important: the security-transition setter
stores 32 bits at `0xac`, while the older header's security field is 16 bits;
the externally reported tail shift alone is insufficient. See
[actual observations](evidence/2026-12-02-ios27-spawn-native-01.json).
Control-flow/register-provenance and newer-field semantics remain unverified.

The next refinement adds an original bounded setter-prefix catalog and a strict
eight-word null-guard/argument-store/return recognizer. Fourteen reader-focused
Go checks now include the exact 96-setter ceiling, refusal at 97, and mutations
of each instruction in the leaf pattern. This does not classify the longer
security setter or interpret the meaning of newly observed fields.

The catalog/leaf refinement is now wired through the fixed input mode. **234
Python / 31 Go local tests** pass, no skips; actionlint/gofmt pass. The aggregate
128-KiB function budget includes the original seven reads, and unsupported
bodies publish no attributed argument stores. A second original native
assembler control must verify the exact CBZ/RET leaf pattern before one
no-export acquisition. This does not execute Apple code or modify XNU.

An independent [source-extracted LP64 host layout check](evidence/2026-12-02-ios27-spawn-baseline-layout.json)
also passed GCC 13.3.0 static assertions and rejected a wrong security-offset
control. The old model is `0xf8` bytes, with a `0xc0` copied prefix and 16-bit
security flags at `0xaa`. This is not a full-header or AArch64 kernel compile.

Second native spawn run **46979968597** passed 234 Python / 31 Go tests and both
assembler controls, inspecting 56 setters and proving 19 complete leaf patterns
(37 unclassified). Actual direct stores identify task-security policy at `0xac`
as 32 bits and sanitizer selection at `0xb0` as 8 bits. The two are not disposable
padding. All seven original observations and family metadata are unchanged.
See [native catalog evidence](evidence/2026-12-02-ios27-spawn-native-02.json);
policy/sanitizer semantics and a compatible kernel adapter remain open.

A separate [fixed installed-SDK spawn-header inventory](evidence/2026-12-02-ios27-spawn-headers.md)
is now implemented to seek authoritative declarations in the already installed
Xcode SDKs, without copying headers. Five original fixtures bring the Python
suite to **239**; workflow lint and containment mutation checks pass. This does
not install/download an SDK or infer semantics from missing declarations.

Native header run **46982482030** passed all 239 Python tests and completed its
fixed inventory: each SDK supplies only public `usr/include/spawn.h` among the
eight candidates; none of the selected modern/internal tokens or declarations
is present. This exact search does not resolve task-policy/sanitizer semantics.
See [native header result](evidence/2026-12-02-ios27-spawn-headers-native-01.json).

The next [original security-wrapper control](evidence/2026-12-02-ios27-spawn-security-control.md)
compiles only the documented legacy flag algorithm with the measured modern
field width/offset, then requires exact complete-text identity with the retained
60-byte wrapper hash. It cannot grant kernel-policy or sanitizer semantics.
**243 Python tests** pass locally; an altered-control mismatch remains FAILED
and removal of that gate is caught. No original/Apple control is executed.

Native control run **46984906788** passed all 243 Python tests and produced a
complete **60-byte text hash identical** to the actual 24B119 security-shim
wrapper, with zero artifacts and no code execution. The widened legacy wrapper
algorithm is now established; modern kernel policy/sanitizer semantics remain
separate. See [actual comparison](evidence/2026-12-02-ios27-spawn-security-control-native-01.json).

The independent [root-input metadata check](evidence/2026-12-02-ios27-root-image-metadata.json)
also measured the three archive components: approximately 10.41 GB compressed
in total, with AppOS ZIP-DEFLATED rather than STORED. The failed stored-only
assumption and numeric diagnostic are preserved; no image body was opened,
decrypted, mounted or accepted as a populated root.

The [guarded spawn decoder component](evidence/2026-12-02-ios27-spawn-guarded.md)
is now implemented and passed separate original C boundary tests under GCC
13.3.0 with fatal ASan/UBSan, plus the actual source-extracted old declaration.
It preserves normal old/32-bit copy-in, rejects unsupported modern requests and
does not touch extension pointers. It is not yet wired into prepared XNU or
built as a kernel. The Python count remains 243, separate from these C checks.

The separate guarded preparer now passed real pinned input preparation with
all 59 patches, unchanged inputs, seven-GiB geometry and exact new hook bytes.
Its first Windows default-encoding failure is retained; a Unicode regression
requires explicit UTF-8 rather than weakening a hash or source anchor. Actual
old declaration/transformed routing blocks compile in both B2L/non-B2L host
modes. See [source evidence](evidence/2026-12-02-ios27-spawn-source.json).

The separate guarded native build wrapper preserves the original recipe and
first requires native geometry macros and fatal sanitized original C tests.
Original six-GiB/geometry profiles and workflows remain unchanged. The new
Python source/build tests bring the suite to **251**, with no skips; native
guarded compilation and runtime are still NOT RUN.

Guarded native run **46990867898** now succeeded: 251 Python tests, native
decoder C tests with fatal ASan/UBSan, both geometry macro modes, real XNU build
and ten-segment EFI parser acceptance. The kernel is 18,978,872 bytes, SHA256
`ec384cfa2c67a4096d44ec1bd1334852eea5dc353d6e588a37bc4abe0b33b5e5`.
See [native build evidence](evidence/2026-12-03-ios27-spawn-kernel-native-01.json).
It differs from both earlier kernels despite equal length. Zero artifacts,
no local receipt/new BOOT packaging and no kernel/iOS runtime. This guarded
legacy subset remains a kernel-only prerequisite, not the complete iOS 27 goal.

The next [private AppOS input stage](evidence/2026-12-03-ios27-appos-input.md)
pins and streams only the 16-MiB ZIP-DEFLATED component, with exact CRC/length/
manifest-SHA384 checks before an accepted local filename. Its nine original
fixtures bring the Python suite to **260**; a complete-digest bypass mutation
is caught and output publication does not overwrite intervening files.
This is a new explicit component slice, not a larger SystemOS read budget,
image mount, full root or binary publication.

The actual local AppOS acquisition now passed exact length/ZIP CRC/SHA384 and
an independent full-file readback: 16,777,216 accepted private bytes, 19 ranges /
8,973,867 fetched bytes, APFS container magic, no UDIF footer. See
[local component evidence](evidence/2026-12-03-ios27-appos-local-01.json).
It has not been mounted, copied into a root or publicly exported.

Full-root workspace/delivery remains unresolved: only the current workspace
filesystem was queried, with approximately 9 GiB free versus 10.41 GB of
compressed source components alone. No unrelated volume/personal files were
read or cleaned and no large Actions storage assumption is made. Choose a
larger authorized workspace or a verified zero-spending staging/delivery plan
before large root-image work.

The owner authorized only capacity/format checks and a new private workspace
on another fixed volume. D: supplies about 250 GB free; the fresh directory's
owner-only ACL is verified. No personal files were read/deleted or volume
formatted. Its private location is in the ignored placement record, not Git.
AI/client and connection plans are already accounted for; no extra project
purchases, paid storage/runner/services or unverified delivery route is enabled.

The next [complete-input stage](evidence/2026-12-03-ios27-complete-inputs.md)
pins and streams only OS/SystemOS ciphertext into that workspace, with budgets
derived from the two fixed members (1240 body ranges / 10,401,873,920 bytes),
metadata/header/span/CRC/reference-hash/disk-readback checks and no-overwrite
acceptance. AppOS is copied locally rather than downloaded again. Twelve
original fixtures bring the Python suite to **272**, with no skips. This
separate full-component mode changes no existing sparse-probe budget.

The actual OS input batch failed closed after full length and ZIP CRC matched:
ciphertext SHA384 differs from the retained manifest reference. Independent
disk readback and pinned prefix agree with the transfer. No SystemOS transfer,
accepted OS filename, redownload or weakened gate followed. See
[retained failure](evidence/2026-12-03-ios27-root-inputs-failure-01.json).
The digest-domain hypothesis now requires bounded authenticated decryption and
full plaintext hashing, not a change to the expected hash.

The bounded OS diagnostic now passed full authenticated decryption and whole-file
disk hashing. Its 9,265,217,536-byte APFS-shaped plaintext matches the unchanged
manifest SHA384 exactly. The OS digest domain is therefore measured as plaintext;
the original ciphertext/failure stays preserved and was not redownloaded.
See [OS domain evidence](evidence/2026-12-03-ios27-os-digest-domain.json).
SystemOS, APFS seal/signature, complete root assembly and runtime remain open.

The resulting transport/domain correction passes **274 local Python tests**.
`acquire_stored` now accepts only raw-reference components; the production
`collect` refuses before network/output because AEA needs layered verification.
`transfer_aea_ciphertext` checks complete length/ZIP CRC and independent disk
identity but deliberately leaves `.partial` and manifest acceptance false.
It is a pending-input helper, not a way to waive the manifest comparison.

The next layer, `scripts/ios27-root-acceptance.py`, separately reopens the retained
ciphertext and plaintext inside the owned workspace. It checks ciphertext length,
ZIP CRC and decoder-receipt identity; exact pinned decoder/version/source, exit
zero and explicit PEM/no-fallback provenance; then complete APFS-shaped plaintext
SHA384 against both the receipt and unchanged manifest. A successful no-overwrite
hardlink publishes only `OS.dmg` or `SystemOS.dmg` in the private accepted directory,
leaving both original files intact. The receipt is local execution provenance,
not a cryptographic signature. No mount, seal, runtime or flash claim follows.
The SystemOS-only transport now has its own **288 requests / 2,415,919,104-byte**
budget and cannot read the retained OS span.

`scripts/ios27-root-decrypt.py` now supplies the reusable Windows/WSL decoding
boundary: hash/size-pinned ELF, component-specific pinned prefix, exact canonical
FCS fetch, explicit local PEM and no embedded-key fallback. It uses fresh owned
home/config/tmp/plaintext directories, private logs, single-worker/512-MiB Go
memory settings, a 64-GiB per-file ceiling, disabled core dumps and native
`timeout` (3600 seconds, TERM then KILL after five seconds). Windows also has a
3630-second command timeout. Native timeout/Python presence was checked, without
installation. Failure keeps a FAILED proof and unaccepted output.

Only a zero-exit complete decode and whole-file unchanged manifest match can
produce the input/output-bound proof consumed by the separate acceptance layer.
The six original decoder fixtures and regressions bring the local suite to
**287 tests**; removing the command-success gate is caught. No extracted Apple
program is executed and no image mounted by these tools.

The actual source-`0ad742b` reuse/transfer experiment accepted OS through full
ciphertext/plaintext readbacks with the original decoder records, without another
OS download. AppOS was copied locally. SystemOS's first transfer completed in
288 body ranges; CRC **2243114796** and independent ciphertext identity matched.
The source-`4ad5caf` decoder then authenticated its complete **6,178,209,792-byte**
APFS-shaped plaintext and accepted it against the unchanged manifest SHA384.
See [SystemOS evidence](evidence/2026-12-03-ios27-systemos-digest-domain.json).
Both AEA domains are now independently measured as plaintext, not inferred from
each other. All original ciphertexts, diagnostic outputs and failure records stay
private and intact. No background transfer/decryption remains.

`verify_input_set` now requires all three accepted component receipts and freshly
rehashes each private file against its fixed reference. Pending/missing receipts
or changed bytes cannot complete the input set. This final input-only checkpoint
still does not create HFS, a populated root, a matching BOOT or flash clearance.

The actual source-`f924270` final input-set readback completed at **02:09:27 UTC**:
all three accepted plaintext components match their fixed references, totaling
**15,460,204,544 bytes**. It used zero image-body requests. See
[complete private input set](evidence/2026-12-03-ios27-root-input-set.json).
The pinned CLI also listed OS/AppOS root directories through userspace APFS
readers with exit zero and no mount; this is shallow metadata, not content-copy
fidelity or seal/signature verification.

The next [local physical APFS inventory](evidence/2026-12-03-ios27-apfs-inventory.md)
measures actual logical file/hardlink/symlink footprints under separate explicit
bounds. Its original standard-library traversal fixtures pass; an isolated native
module build is active. The official Linux Go toolchain has been privately staged
and version-checked with retained notices, not installed globally. Full ownership/
xattr fidelity is deliberately unclaimed because the selected public Reader API
does not supply that complete metadata contract.

That native helper build now passed six original Go tests against the pinned
module and produced the exact final formatted-source ELF. A one-space formatter
diagnostic and the earlier successful ELF remain retained, not overwritten.
See [source-bound build receipt](evidence/2026-12-03-ios27-apfs-helper-build.json).
The helper is not a root copier: the legacy go-apfs `Copy` routine also creates
default-mode directories/files without a complete ownership/xattr/hardlink
restoration contract, so it must not be used as if it established root fidelity.

The actual inventory completed SystemOS/AppOS but **failed OS at the 250,000-entry
budget** after 249,980 emitted records. A separate declared-volume diagnostic
measured 487,998 objects (including 258,298 directories), demonstrating that the
budget is insufficient without rerunning or relaxing it. The original partial/
failure and both completed manifests are retained; all input-integrity results
remain valid. See [measured failure and diagnosis](evidence/2026-12-03-ios27-apfs-inventory.md).
Increasing the entry budget is awaiting an explicit owner decision; do not
silently increase it or repeat the failed OS traversal.

The owner has now explicitly approved the **750,000-entry** ceiling. The
exact/next-entry original fixture was RED under the old setting and GREEN after
the single constant change; every other default limit is asserted unchanged.
The new source-bound helper passed seven native Go tests and compiled with
unchanged module inputs. See [750k build receipt](evidence/2026-12-03-ios27-apfs-750k-helper-build.json).
Only OS will be traversed again in a fresh private output; retain the earlier
failure and both completed cryptex inventories.

The separate N104 presentation investigation has now located the exact selected
manifest's [DeviceTree member metadata](evidence/2026-12-03-ios27-n104-profile-metadata.json):
`Firmware/all_flash/DeviceTree.n104ap.im4p`, 45,289 logical / 45,288 ZIP-DEFLATED
bytes. Four bounded metadata ranges fetched 11,405 bytes; no payload was opened.
This is a fixed candidate for observing actual resource/artwork properties,
not evidence of their values or permission to replace Samsung hardware nodes.
The inspected pinned CLI has a local IM4P `dtree` path; its remote/OTA mode has
broader fallback behavior and is not selected. A future payload inspection must
separately enforce CRC/reference-domain, decompression/tree/resource bounds and
allowlisted metadata-only output. No presentation/helper/loader gate was changed.

The approved OS-only inventory now passed **513,068 entries** and independent
106,822,770-byte JSONL readback. With the retained SystemOS/AppOS inventories,
the measured unique regular-file payload is **21,493,446,736 bytes** before HFS
metadata, journal and free working space. See the
[complete inventory checkpoint](evidence/2026-12-03-ios27-apfs-inventories-complete.json).
No image body was downloaded again, no completed cryptex traversal repeated and
no original failure/partial overwritten. Full ownership/xattr/content-copy
fidelity and actual Journaled HFS+ construction still need separate evidence.

The next host-only original fixture now succeeded: privately staged Ubuntu
`mkfs.hfsplus` created HFSX on a fresh **64-MiB regular file**, and read-only
fsck returned zero while preserving its full hash. The original inspector
independently checked geometry and binary catalog comparison. Its **512-KiB**
internal journal explicitly still **needs initialization**; no flags were
cleared or initialized-journal claim made. See
[actual host fixture](evidence/2026-12-03-hfsx-host-fixture-local-01.json).
This establishes a local tool route, not a populated root or completed package.

The next [bounded inode metadata probe](evidence/2026-12-03-apfs-inode-metadata-probe.md)
uses the same pinned module's legacy public typed records to measure UID/GID/
POSIX mode and xattr storage classes missing from the modern File interface.
It hashes embedded attribute values, marks streams unread and keeps copy fidelity
false. Four original typed/error/CLI fixtures pass; actual sampling remains next.

Actual sampling now passed eight selected inodes via the unmodified public record
API. The first selector assumed `/Applications` in AppOS and stopped before the
native probe; a preserved diagnosis found its actual `/System` layout, and only
that selection changed in a fresh attempt. Sampled UID/GID/mode fields are now
observed, with two OS stream-backed xattrs still unread. See
[actual bounded records](evidence/2026-12-03-apfs-inode-probe-local-02.json).
Full all-node metadata/stream content and copy fidelity remain unverified.

The next [bounded raw attribute reader](evidence/2026-12-03-apfs-attribute-streams.md)
has four original/native Go tests and a real source-bound native build. It may
read only the two measured small ResourceFork streams into private partials;
all extent/input/length/hash gates remain required. Actual readback is next.

A fresh [read-only target query](evidence/2026-12-03-live-target-refresh-01.json)
also confirms one authorized SM-G975F/beyond2/universal9820 transport, expected
G975FXXUHHXJ1 stock build, unlocked/orange state. No mode or partition changed.
This refresh is not raw layout, FRP/KG or tested restoration/flash clearance.

The actual source-`ed1ca1c` raw stream probe now received both measured ResourceFork
values and passed exact size/independent complete disk hash checks before private
accepted names. See [two-stream readback](evidence/2026-12-03-apfs-attribute-streams-local-01.json).
No data was executed/applied and full-root copy fidelity remains unverified.

The pinned HFS writer candidate `a220c95...` is now privately checked out with its
GPL notice, immutable source/clean-worktree checks and selected blob equality.
No upstream build/script or installation was run. Existing runtime `libcrypto.so.3`
and `libjson-c.so.5` were found, despite absent development pkg-config metadata.
Fresh APT metadata identifies candidates for private-only headers/libraries;
do not equate missing development metadata with missing runtime providers, install
globally, or call the unbuilt candidate a proven root copier.

The candidate was subsequently built with fatal ASan/UBSan/LSan; runtime
journal refusal exposed leaked local vectors across `longjmp`. The separate
[owned-allocation repair](evidence/2026-12-03-hfs-verifier-memory-fix.md) now
preserves every original predicate while cleaning all per-check allocations.
Original C failure/unwind controls and six real inert verifier cases pass
without sanitizer diagnostics or changed input hashes; the full Python suite
passes **298 tests**. The clean source/baseline failures remain preserved.
Journal need-init still refuses, and write/copy fidelity remains unverified.

The owner deferred the optional inert copying smoke; it is NOT RUN, not PASS.
Independent N104 profile investigation continued instead. Its exact 45,289-byte
IM4P now matches the unchanged manifest SHA384/ZIP CRC and disk readback.
A local pinned decoder with native time/address-space/output limits parsed
the private tree; only allowlisted root/product properties were retained in
[reviewed observations](evidence/2026-12-03-n104-profile-observed.json).
The selected source really uses iPhone12,1 / N104, artwork subtype **1792**,
scale **2**, gamut **P3**. This is measured source presentation metadata, not
proof that the Samsung panel/rendering path implements P3 or permission to
replace its hardware/security nodes. Loader/helper/bootstrap changes remain
separate coherent integration work; the old D94/23G90 profile is untouched.

### Measured N104 source integration and native diagnostic boundary

The shared profile and strict read-only diagnostic are now original project
sources. A fresh private port checkout at the unchanged pin supplied
byte-verified DeviceTree/test sources; the obsolete `upstream/` directory was
not accepted as an independent clean Git checkout. Both real baseline and
N104-derived DeviceTree controls pass with fatal ASan/UBSan/LSan and every
original assertion retained. Samsung hardware/geometry/sRGB/GLES2 transport and
the legacy SystemAppMigrator's old gate remain unchanged. No EFI/BOOT rebuild,
bootstrap activation, migration or iOS execution follows from this host result.
See [integration evidence](evidence/2026-12-03-n104-source-integration.md).

Native job **47094830199** failed before compilation because six local
Windows-only decoder fixtures were not isolated from their host/path boundary
(three failures, two errors among the 306 tests). WSL reproduced the same gates.
Only the fixture boundaries were corrected, with new host-refusal/drive controls;
production decryption and its Windows requirement are unchanged. The full
**308-test** suite passes on Windows and WSL; removing the host gate is caught.
Reproduce with `python -m unittest discover -s tests`; no fixtures fetch keys or
execute a decoder. The manual `ios27-diagnostic-build.yml` follow-up must still
compile/sign/inspect the actual arm64e diagnostic without execution or export.

That follow-up, **47097112495**, source `47bbd06`, has now passed all 308 tests
on the actual macOS runner and compiled/signed/inspected the real **69,200-byte
arm64e** diagnostic. The iPhoneOS SDK is 27.1; deployment minimum is 27.0.
The native ad-hoc signature check passed. The file stayed on the ephemeral runner:
no delivery, execution, migration, bootstrap enablement or Apple trust follows.
See [native result](evidence/2026-12-03-diagnostic-native-02.json).

The local N104 loader now also **actually compiles**, not just its host
DeviceTree control. Fresh pinned Basecore/MIPI checkouts and the same twelve
rehashed/extracted LLVM 18.1.3 packages supply an isolated build workspace.
No global installation or original-source mutation is involved. Staging order:

1. Run the unchanged `prepare-efi.py --profile kernel-only` against the fresh,
   clean pinned port and an absent `B2LXnuPkg` output.
2. Verify its receipt, then apply `transform_device_tree` and `profile_header`
   from `ios27-n104-integration.py` in that owned derivative. Preserve the baseline
   receipt and write a separate final-file `n104-preparation.json`.
3. Use the same BaseTools Conf templates, native Common/GenFw build, isolated
   LLVM tool paths and `build -a AARCH64 -t CLANGPDB -b RELEASE -n 2` boundary.
4. Inspect the new PE32+/ARM64/EFI application, exact N104/software/transport
   strings and bootstrap-off policy; independently read back its complete hash.

The **36,864-byte** loader has a new hash; BootSurvey remains byte-identical.
Two ignored optional PDB-copy errors and clock-skew warnings are retained.
The final receipt and [actual metadata](evidence/2026-12-03-n104-efi-build-01.json)
do not grant firmware/BOOT, bootstrap, helper/runtime or flashing acceptance.

### Complete root namespace plan — 2026-12-03

`scripts/ios27-root-layout.py` composes the actual three inventories without
mounting/extracting an image or creating host paths from firmware names. OS wins
over cryptex fallbacks; SystemOS/AppOS remain preserved under their proper private
preboot prefixes. Image symlink resolution stays inside this namespace, and a
broken existing terminal symlink is preserved rather than replaced.
Source component and inode together identify hardlinks; numeric inode IDs from
different volumes must never collide.

The actual plan contains **517,662 paths**, **138 added fallback entries**,
**229,736 unique regular files** and **25,857 regular hardlink aliases**.
Its unique logical payload remains exactly **21,493,446,736 bytes**; the aliases
do not double that storage requirement. The 96,356,024-byte private JSONL plan
passed independent complete hash readback and separate reconciliation of every
OS node, every prefixed cryptex source node, parent and hardlink target.
All three original inventory hashes/counts were reverified; no APFS traversal
was repeated. Metadata for the newly required Cryptexes container is explicitly
unresolved, not guessed.

This is the root's **namespace plan, not a populated filesystem**. Content
export/readback, full numeric ownership/xattrs, faithful HFS writing and genuine
journal initialization/replay remain requirements. No preferences, activation
state, Apple executable, journal flag or phone partition was modified.
See [reviewed plan metadata](evidence/2026-12-03-root-layout-01.json).

### Private ordinary-data content packer

The original `root-apfs-content*.go` helper consumes canonical regular-file IDs
from an exact hash-bound plan. It uses the unchanged pinned Reader's decompressed
`ReaderAt` data, creates only exclusive partial blob/index files, and hashes every
file plus the concatenated stream. It never uses an image filename as a host
output path or applies ownership/compression xattrs. Source and declared sizes,
EOF/short/error reads, write/index failures and all current budgets fail closed.
Partial output is not an accepted content store.

Eight original native Go controls pass, including refusal before touching an
existing output. Dropping exact read-length checking is detected by a mutation.
The first build/test commands succeeded, but the post-check correctly refused
the unnecessary `go mod download all` expansion of the checksum file (40 extra
entries, none removed). The failed batch is retained. A fresh **offline** build
reuses the verified cache with `GOFLAGS=-mod=readonly`, original unchanged module
files and `go mod verify`; all three phases pass. The actual 5,311,648-byte ELF is
SHA256 `1c22df5b25ddaac36e756ec06ef81eb3bf27614a7d71b0f46e3fea893261003c`.
See [native build](evidence/2026-12-03-apfs-content-build-02.json).

Before any whole-data export, rehash the three accepted plaintext references,
compare the first-process files with their existing native-probe digests, then
independently read back the full blob, contiguous index and each file hash before
accepted names. The interface is explicit local inputs:

```text
root-apfs-content-pack OS.dmg SystemOS.dmg APPOS.dmg PLAN.jsonl PLAN_SHA256 CONTENTS.partial.bin INDEX.partial.jsonl
```

Successful helper output remains `PENDING_INDEPENDENT_READBACK`, never HFS/root/
journal acceptance. The optional HFS copier smoke remains deferred, not passed.

The actual source-`293de4f` export now completed and passed independent readback.
Its first-process control matched all four unchanged native-probe references.
The complete blob contains **229,736 files / 21,493,446,736 ordinary bytes**;
every index identity/contiguous range/size and each file hash was checked against
the plan and independently reread from disk. Aggregate blob SHA256:
`b149157472d87b21f4ff44315505f39bf7ea11b98fe22646357c1146b9e6089f`.
The 36,869,534-byte index is SHA256
`c8a9d0a74b09d1467dd2e5cdac1ff2352e2f07f8e3610b2bbca6755f7b3984ee`.
All three source images passed complete SHA384 checks both before and after.
Accepted blob/index names are inside the approved workspace's
`root-content-export-01/complete`; no body, raw identifier or index is published.
See [actual data-store result](evidence/2026-12-03-root-content-export-01.json).
Ownership/xattrs, HFS construction/journal and runtime remain separate requirements.

### Whole-input numeric inode stat sidecar — 2026-12-03

The separate original `scripts/root-apfs-stat*.go` helper adds a bounded numeric
projection; it does not extend or weaken the old eight-inode sampler.
The actual offline build passed module verification, **11 original native Go
tests**, formatting and a namespace-identity mutation control. All **316 Windows
Python regression tests** pass separately. The 5,446,656-byte ELF is SHA256
`26ec0d50416f52ecc895b5a146b24e06154528492a9f0b6ab696f2247800c5f8`.
See [build/request evidence](evidence/2026-12-03-apfs-stat-helper-build.json);
no complete image run is claimed at that build checkpoint.
Requests were derived from the completed hash-bound inventories, without another
image traversal: **491,798 unique (component, inode) identities**, comprising
487,999 OS / 2,787 SystemOS / 1,012 AppOS.
Physical directory-child and source-path counts are exact request fields.
The largest directory has 3,195 children; eight regular OS inodes have over 250
paths, with a maximum of 6,131. Those namespace references have separate
inventory-bound counts; the 256 non-namespace-record / 64-attribute / 1-MiB
embedded-attribute budgets remain unchanged.

The versioned columnar JSONL keeps UID/GID/POSIX mode, raw flags/protection,
parent/private IDs, four exact nanosecond integers, write generation, bounded
FinderInfo and raw data-stream descriptors. It explicitly does **not** export
xattr values or other xfield values; observed type/flag bits are not conversion
semantics. Exact integers must never pass through a float64 decoder.

```text
root-apfs-inode-stats OS.dmg SystemOS.dmg APPOS.dmg REQUESTS.jsonl REQUESTS_SHA256 INODE-STATS.partial.jsonl
```

Native success remains `COMPLETE_INODE_STATS_PENDING_READBACK`. Before acceptance,
independently reconcile every table/request identity, kind and child/link count;
cross-check all regular-file permission bits against the original inventories;
rehash the complete output and source images. Preserve failures and all content
store files. A metadata sidecar is not a populated HFS root, full metadata copy,
initialized journal, bootstrapped system or permission to flash the baseline TAR.

The independent [HFS conversion source review](evidence/2026-12-03-hfs-metadata-conversion-source.md)
records further representation/interface boundaries: nanosecond versus classic/
expanded HFS times, flag-width semantics, native link topology, Unicode names,
inline attributes and the candidate importer's host-tree requirement. No
conversion or journal control is implemented or accepted by that source review.

The actual source-`8f8a96d` whole-input run then **FAILED** at
`stat_request_or_record_budget_refused` after 488,023 rows (all 487,999 OS
requests and 24 SystemOS requests). Its next request is a regular SystemOS inode
with one physical source path, not a directory with uncounted children.
The 101,605,937-byte partial remains unaccepted and unchanged. Independent
prefix readback reconciled all completed identities/kinds/child-link counts and
226,995 regular permission rows; this does not accept a complete table.
The failed receipt did not record the rejected record-type counts, so the next
diagnostic adds only fixed numeric failure counters and examines that one
hash-bound request, without raising a budget or repeating the completed prefix.
See [retained refusal](evidence/2026-12-03-apfs-stat-refusal-01.json).

That one-request diagnostic now reproduces the unchanged refusal and counts
**8,031 records: one inode, one data-stream ID and 8,029 FILE_INFO records**.
The instrumented helper passes 12 native tests and keeps the projection byte-
identical. All three complete image SHA384s match afterward, and the original
partial/request hashes are unchanged. This diagnoses additional file-data
integrity records, not an unexplained ownership/xattr or directory failure.
See [diagnosis](evidence/2026-12-03-apfs-stat-record-diagnostic.json).
No raised limit, ignored record class or complete metadata acceptance follows.

A separate explicit `--file-info-descriptors` profile now has 17 passing native
controls, including unchanged v1 refusals, exact/next descriptor limits, unknown
subtypes, physical overlap, inventoried-size and remaining-metadata checks.
Dropping its physical-end bound is detected by a mutation. It classifies only
fixed subtype-1 descriptors under their own 65,536-record budget, then calls the
unchanged v1 projection for everything else. Variable hash bytes remain absent
from the pinned API and unverified; this is not seal validation or a larger
general metadata cap.

```text
root-apfs-inode-stats --file-info-descriptors OS.dmg SystemOS.dmg APPOS.dmg TAIL-REQUESTS.jsonl TAIL_SHA256 STATS.partial.jsonl
```

The new profile requires an explicit inventoried `file_bytes` field and emits
`b2l-inode-stat-v2` with the same numeric columns and additional integrity gaps.
The [source-bound build](evidence/2026-12-03-apfs-stat-fileinfo-build.json) is a
5,493,168-byte ELF, SHA256
`0033df2592f9e6cf510c089572c81aa53cf787187f56c68c8922b7c279b11b4f`.
Fresh tail requests cover only the uncompleted **3,775 inodes** (2,763 SystemOS /
1,012 AppOS). The old failed prefix must remain preserved; a future combined
numeric-stat collection must identify both parts and state that descriptor
geometry is checked only in the new tail. No image run or combined acceptance
is claimed by this build/request result.

The actual source-`5a67524` one-inode control then **FAILED** at
`stat_file_info_descriptor_refused` before writing any numeric row. The tail
phase never started, and no combined collection exists. All original prefix
data remain preserved; the new profile's descriptor predicates are not relaxed.
The next one-request diagnostic retains only subtype, declared length/hash size
and in-image span booleans, not addresses or variable hashes, to distinguish a
real newer representation from an incorrect field/unit assumption.
See [second retained refusal](evidence/2026-12-03-apfs-stat-fileinfo-refusal-02.json).

The 18-test scalar diagnostic reproduces that refusal with subtype **1**, declared
length **4**, hash size **32**, a false physical-block-span predicate and a true
byte-span predicate. All three source-image SHA384s match afterward; no tail ran.
See [bounded observations](evidence/2026-12-03-apfs-stat-descriptor-diagnostic.json).
The already pinned APFS candidate's `seal.c` treats the key address as a
file-relative byte offset, unlike the physical-address assumption taken from the
older PDF. That hypothesis requires actual coverage/Fext reconciliation and new
RED/GREEN controls, not simply removing the failing image bound.

The separate explicit logical-byte profile now passes **25 native Go tests**,
module verification, formatting, build and a logical-gap mutation control.
All earlier tests, the v1 projection, the physical-v2 projection and the old
eight-inode sampler remain intact. This profile requires complete aligned
logical descriptor coverage, inventory/dstream size agreement, plain data and
an independently queried, bounded Fext mapping with matching private IDs,
contiguous coverage and non-overlapping in-image physical spans.

```text
root-apfs-inode-stats --file-info-ranges OS.dmg SystemOS.dmg APPOS.dmg TAIL-REQUESTS.jsonl TAIL_SHA256 STATS.partial.jsonl
```

Its `b2l-inode-stat-v3` schema names the file-relative byte unit and Fext
requirement explicitly. See [source-bound build](evidence/2026-12-03-apfs-stat-ranges-build.json).
The one-file control and tail have NOT RUN at this build checkpoint. Before a
fresh tail, require that real one-file coverage/Fext control under 60 seconds;
preserve the two failed hypotheses. An eventual combined numeric table must
identify its v1 prefix and v3 tail, not advertise tail-only checks for all inodes.
No variable digest bytes, seal verification or HFS readiness is added.

The actual source-`b31d73c` run now **passes** the one-inode control and the
3,775-inode tail. The control's 8,029 descriptors cover 32,116 blocks and agree
with one independent Fext extent. Across the tail, **332,293 descriptors /
1,328,557 blocks / 298 inodes / 298 Fext extents** pass the strict v3 checks.
This establishes the tested input's file-relative byte geometry, not hash bytes
or APFS seal verification.

The accepted private numeric collection is
`root-inode-stats-03/all-inode-stats.jsonl`: **102,248,054 bytes**, SHA256
`7a56a5503a4ad3c0adcd17f15b0731aa2081931be163075523eef79211fb09c1`.
It preserves the original 488,023-row prefix byte-for-byte, explicitly identifies
the v1/v3 parts and scopes descriptor/Fext validation to the v3 tail. There were
**zero repeated prefix APFS queries** and no repeated ordinary-data export.
Independent readback reconciles all **491,798** request identities, kinds and
namespace counts, plus permission bits for **229,736** regular inodes. All three
complete source SHA384s match before/after; original prefix and request hashes
and content-store file identities remain unchanged.

The collection observes **256,126 xattrs**, including **40,802 stream-backed
values** and **39,031 ResourceFork observations**. Their values and nonselected
xfields are not exported by this sidecar. Numeric acceptance is not full metadata
conversion, faithful HFS copying, real journal initialization/replay or bootstrap
readiness. Both earlier failed batches remain retained.
See [complete numeric evidence](evidence/2026-12-03-root-inode-stats-03.json).

The original streaming `scripts/ios27-root-metadata-audit.py` now examines only
that accepted table, without another APFS query. Five RED/GREEN controls, an
exact-integer mutation and the full **321-test** Windows suite pass. Complete
table hash/readback and identity checks pass.

The actual conversion demand is narrower than a generic APFS importer:
**217,095 inodes bear 256,126 xattrs**, with 214,380 compression observations,
39,031 ResourceFork observations and 2,715 remaining attributes. Counts alone
do not establish those remaining names or any value/storage policy.
Observed BSD flags are only zero and `0x20`; protection-class fields are all
zero, and selected xfield types are only name/data-stream. These are observations,
not permission to discard APFS semantics. No FinderInfo field was present.

All observed timestamps fit classic HFS's structural seconds range, but
subseconds occur in 2,959 create, 43,539 modification, 487,999 change and
2,959 access values. A later mapping must explicitly account for that precision
loss and preserve this original table; the audit performs no conversion.
See [count-only demand evidence](evidence/2026-12-03-numeric-conversion-demand.json).
Next inspect names/value descriptors only for the 217,095 xattr-bearing inodes,
binding counts to the accepted table and namespace facts to the original requests.

The separate attribute catalog now has **14 passing native Go tests** (six new,
eight unchanged stat controls), module/format/build checks and a count-mutation
control. It reuses the unchanged v1 projection, not a larger sampler or ignored
record class. The private 5,452,336-byte ELF is SHA256
`d5ecdce048c9921a414881f80e3251cabae3787f1b8bb2602d8068b30aa15b96`.

```text
root-apfs-xattr-catalog OS.dmg SystemOS.dmg AppOS.dmg REQUESTS.jsonl REQUESTS_SHA256 CATALOG.partial.jsonl
```

The 38,509,939-byte hash-bound request file selects only **217,095** xattr-bearing
inodes (214,644 OS / 1,688 SystemOS / 763 AppOS). Every regular logical size was
reconciled with the accepted content index; 2,715 link hash/length references
come from the original rehashed inventories. No selected row has FILE_INFO,
so no descriptor bypass/limit change is needed for this new metadata operation.

`b2l-xattr-catalog-v1` retains private names/flags/embedded digests and raw stream
scalars. Inline decmpfs exposes only its fixed header's type/size; stream values
remain unread. Embedded symlink target hash/length uses the pinned reader's
single-trailing-NUL rule. Unknown valid names remain in the catalog.
See [source/request build evidence](evidence/2026-12-03-apfs-xattr-catalog-build.json).
The reviewed private runner must independently reconcile every row/count/link
reference and rehash all source images before accepting a catalog name.
This image run has NOT RUN at the build checkpoint. Full values, compression/
fork policy, HFS writer/journal and complete bootstrap integration remain open.

The source-`47d2476` image run now **passes** every catalog/request/link check.
Accepted private `root-xattr-catalog-01/catalog.jsonl` is **69,333,005 bytes**,
SHA256 `f33b04e5a8ee48bd88a0b93d17e0dceff736b29f90d8064716fabb9e57a50f91`.
All 256,126 names classify as decmpfs (214,380), ResourceFork (39,031) or symlink
(2,715), with **zero other names**. All embedded link hashes match the inventories.
All complete source SHA384s match before/after; accepted numeric/content files
remain unchanged.

Of the compression headers, **212,609 embedded** observations are type 4 (36,597),
type 9 (173,578) and type 14 (2,434). The remaining **1,771** decmpfs values are
stream-backed, with a measured maximum of **2,065 bytes**. Their headers/values
are still unread; the catalog does not infer a codec for them. The largest
ResourceFork is **256,771,285 bytes**, well above the old one-MiB stream copier's
limit; that guard is unchanged and no such large fork was read here.
Next a separately bounded small-decmpfs-value batch can reuse the existing
one-MiB/256-extent copier unchanged, selecting no ResourceFork and no ordinary
file. Classification of all compression/fork relationships and explicit HFS
conversion remain separate from descriptor acceptance.
See [actual catalog evidence](evidence/2026-12-03-root-xattr-catalog-01.json).

The separate small-decmpfs batch reader now passes **nine native Go tests**,
module/format/build and logical-size mutation checks; all **321 Python tests**
still pass. The original `copyBoundedStream`, its three tests, the sampler and
old single-stream adapter are unchanged. New build:
**5,503,040 bytes**, SHA256
`525e1a37a5d23acae60382d3094d1da1ec893b939c641fe5b2f7bc83b424c980`.

```text
root-apfs-small-compression OS.dmg SystemOS.dmg AppOS.dmg REQUESTS.jsonl REQUESTS_SHA256 VALUES.partial.bin VALUES.partial.jsonl
```

Exactly 1,771 catalog-selected **OS decmpfs streams**, all declared crypto ID
zero, request **1,605,851 raw bytes** in total. The 265,300-byte request file is
SHA256 `e83b66bb33691d36f6cea3727cd86010efd4339781c072b3a023ef1d1364d9b1`;
logical-size references were cross-checked against the accepted content index.
No ResourceFork, main file or full numeric traversal is selected.
See [source/request build evidence](evidence/2026-12-03-apfs-small-compression-build.json).
The image run has NOT RUN at this build checkpoint. Full independent per-value/
range/header/hash and source readback must precede an accepted private pair.
Even success in this small raw-value class does not accept a codec, declare
large forks exported or establish the HFS compression/fork conversion policy.

The source-`5990a3e` small-value run now **passes**: all **1,771 values /
1,605,851 bytes** have independently checked index identities/ranges, full value
hashes and fixed-header/logical-size agreement. Every observed header is type 9.
Accepted private pair: `small-compression-values-01/complete/{values.bin,values.jsonl}`.
Blob SHA256:
`6206e70c56be1dbb5d08c1518a6fb1fab9d808b337ba0f3ffb624878699fe154`;
416,548-byte index SHA256:
`4555fe247f56fd7d0374a9550c64e3081f72d0642cfd73340b4409ce33b3c3fb`.
All three source SHA384s match before/after; catalog and content files are unchanged.
No ResourceFork was read by this batch and no value was decoded/applied.
See [actual small-value evidence](evidence/2026-12-03-small-compression-values-01.json).

The compression header alone does **not** establish that every byte in a
ResourceFork is disposable compressed storage. Preserve that distinction before
choosing a root conversion policy; do not silently drop large forks or bypass
the old one-MiB copier limit. Embedded values can instead be tested for exact
reproduction from already verified content/header/link facts, accepting nothing
unless both the original measured raw length and SHA256 match.

The owner then explicitly approved a **separate full ResourceFork preservation
profile: 512 MiB per fork / 8 GiB aggregate**, after the catalog measured 765
values above the old cap. This does not change `copyBoundedStream`, its original
tests, the old adapter or the small-decmpfs profile. The new copier streams raw
forks with at most one-MiB buffers and retains all 256-extent/crypto/identity/
overlap/source checks. It does not interpret or discard any resource data.

```text
root-apfs-resource-forks --profile resource-forks-512m OS.dmg SystemOS.dmg AppOS.dmg REQUESTS.jsonl REQUESTS_SHA256 FORKS.partial.bin FORKS.partial.jsonl
```

The explicit-profile build passes **12 native Go tests**, including real
512-MiB synthetic streaming, exact/next 8-GiB request budgets, the unchanged old
one-MiB refusal, geometry/short-read controls and an aggregate-bound mutation.
All **321 Python tests** still pass. The 5,424,056-byte ELF is SHA256
`874634782723d74673791e6a8166700bc2ae80b3883e0406e20b59b77372d873`.
Hash-bound requests cover all 39,031 raw forks / 4,670,085,748 bytes, with zero
declared stream crypto IDs. The 5,340,780-byte request file is SHA256
`31b430498f2cb398f5e1c7a4efe4037b3f86ff64c0da44be9e323d597c5ddf32`.
See [source/request build evidence](evidence/2026-12-03-apfs-resource-forks-build.json).
The image run has NOT RUN at this build checkpoint. Full independent streamed
value/index/source readback is still required. Raw-fork preservation does not
apply HFS metadata or initialize/replay a journal.

The actual source-`ad1f070` full-fork batch **FAILED** at
`resource_fork_extent_lookup_refused` after all **36,597 OS forks**. The first
SystemOS request was refused before its value was written. Preserve the failed
batch; no complete fork collection is accepted. All source SHA384s match after
failure.

Independent prefix readback now verifies every identity/range/value hash across
**4,167,221,605 bytes**, blob SHA256
`6ceee77bcce2bda722e48dc6edb8f468c347fb236593b8894ee137ad0437bafb`;
7,066,945-byte index SHA256
`be1ac3e280f83ebcc15b41104d8b4b15120bba3b51a8c4329f1ffd32fcd9d01d`.
The prefix includes 754 forks over one MiB and has a 55,532,854-byte maximum.
Exactly **2,434** requests remain; derive them from the unchanged original file,
never repeat the successful OS value reads.
See [retained refusal/prefix evidence](evidence/2026-12-03-resource-fork-refusal-01.json).

Source localization: our adapter rejects a filesystem-tree lookup error or excess
records **before** its Fext fallback. The unchanged pin's modern `Reader.extents`
instead selects the physical extent tree whenever present; its legacy
`resourceForkExtents` also permits Fext fallback despite a filesystem lookup error.
This is a concrete namespace/API lead, not permission to increase the 256-record
cap or ignore a record class. First retain bounded scalar observations of only
the failed request and distinguish an API error from a record-count refusal.

The unchanged-predicate one-request diagnostic now reproduces the failure with
**2,067 FILE_INFO records, zero filesystem extent records, no lookup API error,
and a present Fext tree**. No value byte was written. All source SHA384s and
original prefix/request hashes still match. The instrumented build passes
13 native controls and a scalar-observation mutation.
See [actual bounded diagnosis](evidence/2026-12-03-resource-fork-lookup-diagnostic.json).

The next correction must select the actual extent namespace, not raise the
metadata count or filter away FILE_INFO. Test Fext preference and fail-closed
missing/error/foreign/over-budget mappings, preserving the filesystem branch's
original 256-record guard. Validate the exact failed value before a tail-only
continuation and a clearly identified prefix/tail collection.

The namespace correction now passes **15 native Go tests**, module/format/build
and a Fext-preference mutation; **321 Python tests** still pass. It selects Fext
directly when present, as the pinned modern Reader does. An empty, failed,
foreign or over-budget Fext result refuses without a cross-tree fallback.
The no-Fext filesystem path still rejects the measured 2,067-record fixture at
its unchanged 256-record guard. All data-copy/extent/crypto/buffer budgets and
old helpers remain intact.

The 5,466,000-byte ELF is SHA256
`2bcbaa60b3056297af9d870a0009eb885a82b5165e941c63fe55ae53d3e43559`.
See [source-bound correction build](evidence/2026-12-03-resource-fork-namespace-build.json).
The one-exact-value control and 2,434-value / 502,864,143-byte tail have NOT RUN
at this build checkpoint. The reviewed private continuation keeps both raw
blobs as separately hashed parts, reuses the already reconciled OS prefix and
never repeats its value exports. Any combined collection must identify each
part's original index/hash and validation scope; neither a successful native
exit nor the build alone accepts all ResourceFork values.

The actual source-`0596ab7` correction now **passes** the exact failed-value
control (**12,831,652 bytes**, full independent hash/readback) and the tail.
All **39,031 raw ResourceForks / 4,670,085,748 bytes** are now preserved and
verified. No OS prefix value was exported again. The old failed batch remains
retained and unchanged, not relabelled as a successful complete batch.

Accepted private collection:
`resource-fork-values-02/complete/{forks-prefix.bin,forks-tail.bin,forks.jsonl}`.
The blobs remain separately hash-bound parts; the **7,824,056-byte collection
index** is SHA256
`71f83e36e793fa3ad58879d7a7c43e81e1c30edf6484920c1c2668ddfdca827b`.
The 502,864,143-byte tail blob is SHA256
`de711d8969da7844333df798d42b47acb8efd7e71a86364a0543c2d8dc5c581e`.
Every combined request identity/range is reconciled, with inherited prefix
value-hash validation explicitly distinguished from fresh tail readback.
All complete source SHA384s match before/after; original prefix and content
identities remain unchanged. No fork was interpreted, discarded or applied.
See [complete raw-fork evidence](evidence/2026-12-03-resource-fork-values-02.json).
This accepts raw-value preservation, not HFS mapping, APFS seals, journal
initialization/replay, bootstrap integration or a complete flash package.

The original `scripts/ios27-embedded-recovery.py` now has six focused RED/GREEN
controls and a detected raw-hash mutation. This is deliberately not a generic
metadata generator: a candidate is returned only when both the measured original
length and full SHA256 match. A known hash with an unobserved payload marker
still refuses; no alternate encoding is guessed. Type-4/type-14 header-only and
single-optional-NUL symlink cases are likewise exact-hash bound.

This recovers raw embedded values from accepted content/header/link facts without
another APFS lookup. The private runner rehashes every selected ordinary-data
range against the accepted content index and later every output against the
original attribute catalog. It does not rehash the unselected 21.49-GB content
blob in full. Source file identities and all relevant catalog/index/inventory
hashes must remain unchanged, and output limits remain 65,535 bytes per value,
one MiB embedded per inode and 128 MiB per blob/index.

The source is SHA256
`e19551b6d06fa4c8677fe21c247809ed266733db74216198bba582c46988b9c2`.
The full Windows suite now passes **327 tests**.
See [source controls](evidence/2026-12-03-embedded-recovery-controls.json).
Expected complete embedded demand is **215,324 values / 70,851,552 bytes**.
Actual full embedded recovery has NOT RUN at this source checkpoint and supplies
no HFS or copy-fidelity clearance. The earlier exact raw-fork and small-stream
results are separate value classes, not substitutes for this full readback.

Actual source-`766e5b8` embedded recovery now **passes**: all **215,324 values /
70,851,552 bytes** reproduce their original catalogued raw length and SHA256.
All output values independently reconcile to the original catalog. The selected
173,578 ordinary-file ranges (**67,200,850 logical bytes**) also match their
accepted per-file content digests. The unselected full content blob was not
rehashed; its identity/size/mtime and all catalog/content-index/link-inventory
hashes remain unchanged. No APFS lookup was performed.

Accepted private pair: `embedded-values-01/complete/{values.bin,values.jsonl}`.
Blob SHA256:
`88c81df22f0614ee10d2dbcdb5304a69de65bcc8e925607eb5c17105de0ee681`;
42,766,375-byte index SHA256:
`b3bf5547c7bf59defcb6fd107a0ae4ffb3f2018c470cdd3a09d1c5d9ecaa0d1d`.
See [actual exact-value evidence](evidence/2026-12-03-embedded-values-01.json).

The three disjoint, exhaustive value classes now cover the unchanged catalog:
**215,324 embedded + 1,771 stream-backed decmpfs + 39,031 raw ResourceFork =
256,126 values**, totaling **4,742,543,151 raw bytes**. Each class independently
reconciles all of its catalog/request identities and byte ranges; embedded
values additionally match the original embedded digests. None has been applied
or interpreted as HFS metadata. Explicit flag/time/name/link/fork mapping,
the unresolved new Cryptexes directory, faithful native copier and genuine
journal initialization/replay remain requirements before a populated root.

### Narrow inert journal control — source/byte checks

`scripts/hfs-journal-fixture.py` constructs/checks only a complete fresh
little-endian journal or one non-wrapping transaction with up to two 512-byte
writes. It checks full header geometry/checksum, sequence state, block-list
shape/checksum, each payload checksum, target ranges and the unused zero ring.
Seven original RED/GREEN tests, a header-checksum mutation and all **334 Windows
Python tests** pass. See
[byte controls](evidence/2026-12-03-hfs-journal-byte-controls.json).

No filesystem or journal has been changed by these pure byte controls. The
original 64-MiB fixture still has need-init flags 5. Next: compile the unchanged
pinned userspace reference with narrow Linux adapters and real private Blocks
runtime, then prove initialization/nonempty replay/readback on fresh copies.
The reference does not validate every payload checksum; original strict
preflight and exact callback-byte checks are independently required. A zero
reference exit without actual writes is not nonempty replay acceptance.

The unchanged Apple userspace reference now builds privately with Clang 18.1.3,
real Blocks runtime and original Linux logging/ioctl/byte-order/UUID type
adapters. The UUID types match pinned XNU's 16-/37-byte declarations; compile-time
assertions check header/checksum/JIB sizes and offsets. Preserve build-01's
missing UUID include and build-02's missing harness `<stddef.h>` failure; neither
was fixed by removing headers, predicates, warnings or sanitizers.

Build-03 also passes real clean/intentional ASan/UBSan/LSan controls with fatal
settings. Its 1,711,984-byte ELF is SHA256
`bb67256146c9589a12027ca0a4c07ff87f473662b92135a7157656503e364d05`.
See [native build](evidence/2026-12-03-hfs-journal-reference-build.json).
No image was used or changed at that build checkpoint. The private next runner
`out/experiments/run-hfs-journal-reference.py` is reviewed separately; it uses
only new duplicates of the original inert 64-MiB fixture, never Apple inputs.

The actual control now **passes**: a complete 512-KiB checksummed journal is
flushed/read back and opened by the unchanged reference **before** its new
fixture JIB transitions to initialized flags 1. The original fixture remains
byte-identical with need-init flags 5.

A real nonempty transaction replays exactly **two 512-byte writes**, updating
only the matching primary/alternate volume-header write counters. Full output
comparison checks every byte outside those sectors; repeating the pending
transaction produces a byte-identical result. Only after durable verified
callback writes is the owned control ring checkpointed empty. Independent
read-only fsck and the repaired sanitized verifier pass on both initialized and
checkpointed controls without changing either complete image hash.

All eight native controls pass: clean initialization/open, nonempty replay,
repeat replay, empty checkpoint, journal/block-list checksum refusals and
payload/exact-byte callback refusals. The source's payload-checksum omission is
observed at the exact-byte guard, not misreported as native payload validation.
Removing the callback byte comparison produces a false two-write success and
is caught by the same negative control; its mutation output is not accepted.
Windows and WSL project regression suites both pass **334 tests**.
See [actual journal evidence](evidence/2026-12-03-hfs-journal-reference-control.json).

Accepted private host fixtures:
`hfs-journal-reference-control-01/complete/{INERT-initialized.img,INERT-replayed-checkpointed.img}`.
These are not roots, portable recovery software or crash/power-loss tests.
The kernel's `journal_create` and on-device journaling have not run. The old
optional copier smoke remains NOT RUN; all-node copy and root-sized journal
integration remain separate.

Original native harness/adapters: `scripts/hfs-journal-control/`. For a fresh
private reproduction, stage only the unchanged pinned `fsck_journal.{c,h}` into
the reference source directory, the pinned `hfs_format.h`/`hfs_unistr.h` into
`include/hfs/`, and the retained pinned XNU `sys/appleapiopts.h`. Overlay only
the original `check.h`, `sys/disk.h`, `libkern/OSByteOrder.h` and `uuid/uuid.h`
adapters into that private include root. Retain every original notice.

Compile the reference and original control separately with Clang 18.1.3,
`-O1 -g -fblocks -fsanitize=address,undefined -fno-sanitize-recover=all
-fno-omit-frame-pointer`, defining the source's `__unused` as the compiler
unused attribute. Use the private source/include roots and actual staged Clang
resource headers/runtimes; keep `-Wall -Wextra -Werror` on owned C files. Link
through Clang with the real inspected `libBlocksRuntime.a`, not a runtime stub.
Before any fixture input, run the owned sanitizer control's `clean`, `asan`,
`ubsan` and `lsan` cases under `ASAN_OPTIONS=halt_on_error=1:detect_leaks=1`
and `UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1`; only clean may succeed.

Never pass arbitrary/untrusted images directly to the reference: it is not
hardened by the Linux adapters. Require this project's bounded strict fixture
preflight and fresh exclusive regular-file outputs. The reviewed private runner
retains full byte comparisons, exact callback facts, negative receipts and
failure partials. Do not retry its existing batch or turn these fixture limits
into a root initializer without a separately tested integration.

### Complete measured ASCII name projection

The unchanged hash-bound namespace plan contains **517,661 leaf names, all
ASCII**, maximum **157 UTF-16 units**, with exactly **one colon-bearing name**.
`scripts/hfs-ascii-names.py` now projects that narrow class, refusing Unicode
instead of silently choosing a modern normalization scheme. It preserves
case/control/backslash bytes and distinguishes POSIX-presentation UTF-16 from
the raw HFS catalog key's colon/slash exchange. Reuse the canonical root-layout
path guards; do not resolve paths against the host or rewrite link targets.

All **517,662 nodes** pass parent/type/path and per-parent projected-key checks
with **zero collisions**. A separate complete scan assembles and reconciles every
name byte independently. Full plan hash/identity remain unchanged, no image is
read or modified, and no new host tree is created. Six focused tests, the colon
mutation and **340 Windows / 340 WSL regressions** pass.
See [complete measured-name evidence](evidence/2026-12-03-hfs-ascii-name-audit.json).

This settles the measured namespace's name projection only, not the native
importer's storage API or any non-ASCII format profile. HFS time precision,
compression/fork semantics, generated-directory metadata, hardlink construction
and whole-image copying still require explicit tested policies.

The next time-policy decision is structural, not an arbitrary tool budget:
the pinned HFS `hfs_vnop_getattr` explicitly returns zero subseconds. Preserving
raw nanoseconds in a verified sidecar would preserve source evidence, but not
give applications identical timestamp precision. The original full numeric
table is already safe and unchanged; no truncation has been applied.
See [source-backed precision decision](evidence/2026-12-03-hfs-time-precision-decision.md).
Do not silently choose the seconds-only runtime interpretation or describe
a sidecar alone as native fidelity.

The owner subsequently selected **exact sidecar + HFS seconds** after that
disclosure. `scripts/hfs-time-projection.py` requires an explicit named policy,
retains all four integer source values and remainders, and supports exact inverse
reconstruction. Dates outside the selected classic 1904-second range refuse;
there is no rounding, clamping, floating-point path or expanded-times guess.
Six original RED/GREEN controls and a float-precision mutation pass.

The complete 102,248,054-byte numeric collection remains the authoritative raw
sidecar, SHA256
`7a56a5503a4ad3c0adcd17f15b0731aa2081931be163075523eef79211fb09c1`.
A separate fresh private fixed-width projection is pending complete readback:
`>BQ8I` records contain component index, source inode, four classic HFS seconds
and four exact nanosecond remainders. These are source identities, **not HFS
CNIDs**, and the projection is not a catalog or image mutation. Its descriptor
binds the original raw sidecar digest and time-field order. Do not copy/apply
it until every source identity/value and output range/hash independently match.

The full actual projection now **passes** for all **491,798 source inodes**:
every one of the **1,967,192 original timestamp values** independently
reconstructs exactly from the projected integer second/remainder. Counts agree
with the unchanged earlier demand audit. All original table identities and its
complete hash remain unchanged; no second APFS export or original-table copy
was made. Both Windows and WSL suites pass **346 tests**.

Accepted private projection:
`hfs-time-projection-01/complete/{projection.bin,projection.json}`.
The **20,163,718-byte binary** is SHA256
`657bc607b789888b9a688a2993f40b4a68d3b22fa5d65c45a9d81eebffb5bcca`;
its 755-byte descriptor is SHA256
`dd2e5be1003f9905715be579ad1dd812998f46f17bb03d1c90eb5d27baba9c42`.
See [complete time projection](evidence/2026-12-03-hfs-time-projection.json).
This establishes the owner's explicit timestamp policy and source-preserving
projection, not applied HFS fields, runtime nanosecond support, native hardlink/
fork construction, generated-directory ownership or a ready root.

### Native ordinary-data range reader, before HFS fork integration

The legacy `manifest.c` importer requires host tree/inode correspondence and
whole-file `tree`/`storage` descriptors; `forkimport` reads through EOF. Its
whole-document 256-MiB manifest cap remains unchanged. Replacing only its opener
would neither implement bounded ranges nor remove the host-tree requirement.
No pinned HFS source or existing importer was changed by this slice.

The original `scripts/hfs-data-blob.{c,h}` now implements a separate synchronous
Linux reader: explicitly borrowed read-only regular descriptor, owned duplicate,
expected whole-blob size, pinned device/inode/size/nanosecond mtime/ctime, checked
64-GiB blob / 16-GiB file ranges, one-MiB reads and OpenSSL EVP SHA256.
Validate access flags on the duplicate; a deterministic descriptor-replacement
RED/GREEN control caught checking only the borrowed descriptor before duplication.
Calls must be serialized; metadata comparisons are not filesystem snapshot
isolation. Short reads, including EINTR, intentionally refuse without retry.

A callback receives file-relative contiguous chunks. It can receive **unaccepted
partial bytes before the final hash comparison**. Only a successful complete
scan accepts a value; a future HFS sink must target a fresh owned partial image,
not an existing image/device. Null sink means read/hash-only. This reader does
not itself bind component/inode/index identities or verify an aggregate blob
hash. It is an ordinary-data profile, not a ResourceFork-budget replacement.

Five native control groups and eight no-hook readback cases now pass under fatal
ASan/UBSan/LSan; digest and short-read refusal mutations are detected. Preserve
the failed builds: the first compared canonical inventory hash with pretty JSON,
the next fault hook missed the emitted glibc `__pread_chk`, and the old journal
overflow fault reached GCC UBSan before ASan. The new reader test wraps both
read symbols while retaining the real checked function and verifies hook reach.
A separate intentional released-object read demonstrates actual fatal ASan with
UBSan still enabled; the original journal sanitizer control remains unchanged.

Actual selected-store readback then passed **9 existing values / 5,291,115 bytes**
through the no-hook native binary, independently hashed on Windows: all three
components, four original first-process references, an empty value and an offset
above 4 GiB. The full **229,736-record** index reconciles with the unchanged plan;
all plan/index hashes and content file identities match. This does **not** rehash
the complete 21.49-GB blob, repeat its export, query APFS or write HFS.
Windows and WSL suites separately pass **346 Python tests**.
See [native reader evidence](evidence/2026-12-03-hfs-data-blob-reader.json).

For private Linux reproduction, use a fresh owned working directory because
`tests/hfs-data-blob.c` creates synthetic files relative to the process cwd.
Compile the reader plus that control with GCC, `-std=c11 -O1 -g -Wall -Wextra
-Werror -Wconversion -fsanitize=address,undefined -fno-sanitize-recover=all
-fno-omit-frame-pointer`, the `scripts/` include root, both inspected OpenSSL
include directories and its actual `libcrypto.a -ldl -pthread`. Link only the
fault-control binary with `--wrap=pread`, `--wrap=__pread_chk`, `--wrap=malloc`,
`--wrap=calloc` and `--wrap=fcntl`. Its sole argument is the independent SHA256
of `2*1048576+31` ASCII `a` bytes. Compile the production object and
`tests/hfs-data-blob-readback.c` **without** these hooks. Compile
`tests/hfs-data-blob-sanitizers.c` with the same fatal instrument flags and require
clean success plus recognized failing `asan`, `ubsan`, `lsan` cases under
`ASAN_OPTIONS=halt_on_error=1:detect_leaks=1` and
`UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1`. Keep cores disabled, timeouts,
private logs and all dependency notices. The reviewed private recipes/receipts
are `out/experiments/{build,readback}-hfs-data-blob.py`, build-04 and readback-01.

Next is actual fork writing with mandatory class-fidelity fixtures, not a revival
or acceptance of the deferred optional smoke. Full metadata/compression/fork/
native-hardlink policy, generated-directory metadata, root-sized journal,
bootstrap/matched BOOT and live restoration/layout gates remain open.

The owner then requested **only essentials toward flash and a real test**.
The next original bridge, `scripts/hfs-data-fork.{c,h}`, now calls the actual
pinned `allocate`/`WRITE` API directly from the accepted range scanner. It
requires an empty ordinary data fork and refuses populated forks, active
compression and native hardlink stubs. The caller must own a fresh partial
image; failure is not rollback and never accepts that partial image.

This connection now **passes actual native writing and reopen/readback** on a
fresh 64-MiB initialized inert HFSX copy, using unchanged source-reverified host
libraries and fatal sanitizers. A **2,097,183-byte** generated payload crosses
one-MiB chunk boundaries; an empty, case-distinct colon-bearing file is retained.
Independent Python reads check the real raw catalog names, UID/GID/mode/dates,
physical payload hash and zero allocation padding. The entire native non-fork
record remains unchanged. Existing-output, populated-fork, compression-flag and
wrong-hash refusals hold. Read-only fsck and repaired verification pass without
changing the complete image hash; original fixture/JIB/full journal are unchanged.
Removing the populated-fork guard is detected by the focused native control;
its output is never accepted. All 346 Windows Python regressions pass. The
unchanged WSL Python suite was not repeated for this native-only slice.
See [essential fork integration](evidence/2026-12-03-hfs-data-fork-integration.json).

Private accepted control: `hfs-data-fork-control-01/complete/INERT-data-fork.img`;
reviewed recipes: `out/experiments/{build,run}-hfs-data-fork.py`. The RED build-01
demonstrates the absent bridge; build-02 links it with the existing instrumented
`libhfs.a`, `libcommon.a`, `libhfs_lzfse.a` and inspected `libcrypto.a`, plus
`-lz -ldl -pthread`. Owned C keeps Wall/Wextra/Werror/Wconversion and the reader's
fatal sanitizer flags; external include roots are system headers, not edited or
blanket-warning-disabled source. The control itself uses O_EXCL regular outputs,
64-MiB image bounds, disabled cores and bounded native runtime/private logs.
No APFS image/content-store reads, firmware bytes, optional old CLI-copy smoke,
root-sized journal, metadata policy or complete-root acceptance is implied.
Continue with the actual root copier's node/link/fork integration and matched
bootstrap, rather than unrelated research or unchanged-input rechecks.

### Native namespace, explicit metadata and genuine hardlinks

`scripts/hfs-nodes.{c,h}` now creates the measured classes directly in the HFS
catalog, with their threads and independently allocated native CNIDs. It uses
ASCII POSIX leaf presentation, explicit UID/GID/mode/four classic-second dates,
checked parent/volume counts, exact bounded symlinks and modern native file
hardlinks. No firmware name becomes a host path. Source metadata is applied to
real files/backing inodes, never to the native link stubs.

The generated four-NUL `HFS+ Private Data` folder and `iNode<CNID>` names follow
the pinned kernel format, not a guessed APFS owner. Backing link count and
first-link ID, plus stub previous/next IDs, are real native fields. In particular,
stub owner/group words carry the sibling IDs; copying the source UID/GID there
would break the chain. Stub create dates match the private folder as required by
the kernel's lookup predicate. Source-visible original dates/ownership stay on
the backing inode. Directory hardlinks were not measured and are not implemented.

The first native write/reopen appeared successful but independent raw readback
correctly refused it: the candidate `flipCatalogFile` omits `reserved1` conversion.
First-link CNID 23 was serialized as BE **385,875,968** / LE **23**. Retain the
failed `hfs-nodes-control-01`; no fsck/namespace success is attributed to it.
`prepare-hfs-catalog-links.py` now accepts only that exact source digest and adds
one symmetric byte conversion in a fresh private library derivative. All other
archive members, original source/library, old importers and notices are retained.
The new root importer must select this exact derivative, not silently use the
old library whose self-reread concealed the error.

Fresh `hfs-nodes-control-02` now passes actual native write/reopen/path resolution,
independent reconciliation of **8 new nodes and their threads**, source-visible
metadata, kernel stub dates, sibling chains/link count, physical shared payload/
symlink target, every parent valence and volume counts. Read-only fsck and repaired
verification both pass without changing the full image hash. Original fixture,
JIB and complete journal are unchanged; no Apple input or ordinary content store
was accessed. See [native namespace evidence](evidence/2026-12-03-hfs-native-namespace.json).

Accepted private control:
`hfs-nodes-control-02/complete/INERT-native-nodes.img`. The reviewed private recipes
are `out/experiments/build-hfs-catalog-links.py`, `build-hfs-nodes.py` (build-03)
and `run-hfs-nodes.py`. Own code retains fatal sanitizers and strict warnings.
The exact-source transformer has two refusal tests; the actual private source
and native raw-readback failure/success supply its positive regression.
Removing the previous-link update is also detected by the unchanged native
control. All **348 Windows Python regressions** pass; no redundant full WSL
Python rerun was added to this Linux-native component slice.

Next, feed these primitives from a compact bounded complete-root program,
not the legacy host-tree importer or an increased 256-MiB manifest cap. The
unchanged root plan has **5,275** regular hardlink groups, **6,793,191 ASCII leaf
bytes** and **72,703 symlink-target bytes**. A preliminary 64-byte-per-node plus
name/target representation is about **39,996,262 bytes** before data/attribute
descriptors: compact serialization is viable under the existing 128-MiB local
planning budget. This is sizing, not a generated/accepted native program.
Full ResourceFork/xattr application, explicit decoded-data compression policy,
generated Cryptexes directory metadata, root-sized journal and matched boot/
restoration gates still require completion. The old optional CLI smoke stays
NOT RUN; these are actual copier components, not its retroactive acceptance.

### Native ResourceFork bridge

The separate `scripts/hfs-resource-fork.{c,h}` bridge now writes complete raw
ResourceFork ranges under the approved **512-MiB/value / 8-GiB aggregate** profile
using one-MiB buffers. It targets only an empty native resource fork of a regular
file/backing inode. Ordinary data and metadata are untouched; active compression,
native stubs, symlinks, wrong forks and existing extents refuse. A serial,
initially-zero whole-image counter reserves complete lengths; a started scan
failure poisons it and requires abandoning the partial image.

The actual control writes **2,097,183 generated bytes** onto the existing inert
hardlink backing inode, closes/reopens and resolves both paths. Independent raw
catalog checks establish that every other record/thread, all non-resource inode
bytes and ordinary payload remain identical. Physical resource hash, padding,
free-block delta, read-only fsck and repaired verifier pass; original image,
JIB/full journal stay unchanged. Wrong-hash and sink failures leave unaccepted
partials. Exact/next 512-MiB/8-GiB checks are **geometry tests**, with a small real
write at a deliberately seeded aggregate boundary, not a 512-MiB or 8-GiB write.

Private accepted control: `hfs-resource-fork-control-01/complete/INERT-native-resource.img`.
Recipes: `out/experiments/{build,run,mutate}-hfs-resource-fork.py`; build-01's
unused transitive-header failure is retained, build-02 reproduces missing APIs,
build-03 links the accepted endian-fixed library with fatal sanitizers/strict
owned-code warnings. See [ResourceFork integration evidence](evidence/2026-12-03-hfs-resource-fork-integration.json).
No Apple input or existing content store was accessed, no raw value was decoded,
and no full compression/xattr policy or iOS-root/phone acceptance follows.
Removing the scan-failure poisoning is caught by the unchanged native control;
348 Windows Python regressions pass. The unchanged WSL Python suite was not
redundantly repeated for this native-only slice.

### Inactive source attributes, not active compression

The measured attribute conversion now has a native primitive,
`scripts/hfs-source-attrs.{c,h}`. It hashes complete raw values before insertion,
refuses overwrites/active compression/unknown classes and checks actual inline
B-tree capacity. It preserves the exact raw decmpfs value under
`org.beyond2lte.source.decmpfs`, and the exact APFS symlink value (including its
optional terminal NUL) under `org.beyond2lte.source.symlink`. Original names,
flags and hashes stay in the authoritative private source sidecars. These are
**deliberately renamed inactive attributes**, not original runtime names or
active compression. ResourceForks use their separate native-fork bridge.

The root compiler must explicitly convert only `UF_COMPRESSED` to decoded-data
representation, retain the original flags in those sidecars and reject unknown
flags/classes. This helper itself does not clear source flags. It verifies
raw header magic/type/decoded length, and directly matches type-9 ordinary bytes
or symlink target bytes against the already written native data fork. Types
4/14 retain only their exact raw headers; no type-14 decoder is added or claimed.

All **14 actual-library controls** pass, including five positive 64-MiB images
(4/9/14, symlink without/with terminal NUL). Independent raw attribute-record
checks match every value; only the native has-attributes catalog flag changes.
Both forks' physical payloads, ownership/dates, hardlink fields/threads and
JIB/journal remain unchanged. All five positives pass read-only fsck/repaired
verification with unchanged hashes. Wrong hash/header/type/size/marker/data,
native stub/wrong kind/active compression/name/overwrite and capacity cases
refuse. No Apple input or existing content store was accessed.
Evidence: [inactive source attributes](evidence/2026-12-03-hfs-inactive-source-attributes.json).
Private recipes are `out/experiments/{build,run,mutate}-hfs-source-attrs.py`;
accepted positives are under `hfs-source-attrs-control-01/complete/`. Full input
joining, generated Cryptexes parent metadata, whole-root copying, root-sized
journaling, matched bootstrap and all live layout/restoration gates remain.
Removing the observed type-9 marker predicate is detected by the unchanged
native control; 348 Windows regressions pass. The unchanged WSL Python suite
was not redundantly rerun.

### Complete native root program

`scripts/hfs-root-program.py` now joins the complete accepted namespace, numeric
metadata and all five value-store indexes. Its explicit policy maps decoded
ordinary data to uncompressed HFS data forks, preserves complete raw forks and
inactive source attributes, retains original BSD flags and clears only the
compression representation bit in the runtime field. Unknown flag/protection/
FinderInfo/crypto/class/count/source/range/alias facts refuse. Source IDs remain
separate from later HFS CNIDs; the old importer and 256-MiB JSON cap are untouched.

The sole generated `/private/preboot/Cryptexes` now has a declared policy:
inherit its measured OS parent's UID/GID/mode/four seconds and explicitly mark
the record as generated. This does not invent an APFS counterpart or owner.
The existing nanosecond sidecar remains authoritative; classic-second native
metadata still has reduced runtime precision.

Actual private compilation and independent full readback now pass for all
**517,662 nodes / 491,798 source inodes / 485,862 ranges / 256,126 raw values**.
The **76,004,859-byte** program references the already accepted
**21,493,446,736 ordinary / 4,670,085,748 raw-fork bytes**, all 5,275 native
hardlink groups and 25,857 aliases. Every original timestamp reconciles with the
already accepted 41-byte exact-reconstruction projection. Eight focused tests
and a runtime-compression-bit mutation pass.

Private accepted pair: `root-native-program-01/complete/{program.bin,inputs.private.json}`.
The descriptor has explicit host blob paths and stays private. Reviewed recipes:
`out/experiments/compile-hfs-root-program.py` and `mutate-hfs-root-program.py`.
See [native program evidence](evidence/2026-12-03-hfs-root-program.json) and the
exact binary contract in SPEC.md. No source payload re-export/full-blob rehash,
APFS query, HFS mutation or phone operation occurred. Next is native execution,
complete populated-root readback and root-sized journal/matched boot/restore gates.
All 356 Windows and 356 WSL Python regressions pass.

### Native complete-program execution and the real formatting timeout

The actual native program executor now exists in `hfs-root-writer.{c,h}`, with
the host-only `hfs-root-copy.c` entry point. It checks the complete program
digest before mutation, preserves all tested primitive guards, preflights
metadata-tree capacity, writes only fresh O_EXCL regular outputs and emits a
private `B2LCNID1` map (12-byte header plus big-endian per-node native IDs).
Source/blob paths are explicit caller arguments, never firmware-derived host
paths. A successful exit remains READBACK_PENDING, never a flashable-image claim.

Six real 64-MiB inert programs now pass combined native construction, independent
raw node/thread/metadata/data/RF/inactive-xattr hashes, genuine hardlink chains,
the **entire allocation bitmap** and nonoverlapping extents, every parent/volume
count and unchanged complete journal. All six pass read-only fsck/repaired
verification with unchanged full hashes. Cases include identical inode numbers
from different components, generated parent inheritance, empty data, 2,097,183-byte
data/RF and two 2,065-byte tags forcing an attribute leaf split. Ten malformed/
digest cases and existing-output attempts refuse. Insufficient catalog reserve
refuses before changing any image byte; weakening that guard is detected.
See [native writer evidence](evidence/2026-12-03-hfs-root-writer.json).

Recipes/readers remain private in `out/experiments/{build,run}-hfs-root-writer.py`,
`extra-hfs-root-writer-controls.py`, `hfs-raw-reader.py` and
`verify-hfs-root-program.py`. Build-01 missing-symbol RED and build-02 actual
GREEN are retained; all existing primitives and the legacy importer are unchanged.
All 360 Windows working-tree Python regressions pass.

The next 32-GiB template has declared 512-MiB initial catalog/attribute metadata,
32-MiB extent metadata and a 16-MiB journal. The actual old formatter refuses
the newer manual's `-I`, while its checked `-c`/`-N` path reports exactly those
initial sizes. Its first real format hit the 300-second timeout (exit 124):
`root-native-template-01` remains an unaccepted retained partial. Journal
initialization and root population were NOT RUN. The separate
`hfs-root-journal.py` fixed-size empty-header profile passes four controls; its
sequence is explicitly bound because the source checksum excludes that field.
It does not replace full zero-ring verification or relax the old inert profile.

Measured host performance is now a concrete blocker: the completed 360-directory
control took at most about 39.6 seconds after compilation, and direct metadata
formatting exceeded 300 seconds. WSL's native filesystem advertises virtual free
space, but the backing C: has only about 8.7 GB free, insufficient to stage this
32-GiB image there. Do not consume that virtual capacity, move the distro, mount
new storage or drop image/metadata/sanitizer guards. Diagnose and batch only
the D:-backed regular-file I/O; no device/driver change or old partial reuse.

### Diagnosed host I/O batching and accepted full-sized template

The separate original `hfs-image-cache.{c,h}` owns a duplicate regular-file
descriptor and at most sixteen one-MiB pages. It checks access/identity/size/times
at real I/O and final flush, refuses unsupported flags, checks exact reads/writes,
poisons failures and refuses dirty closure. The root CLI now explicitly flushes
after `closeVolume` and before publishing its CNID map. No source scanner, HFS
primitive, metadata-reserve guard or old importer changes.

Standalone native RED/GREEN controls cover real eviction, page boundaries/tails,
read-after-write, complete physical byte comparison, malformed ranges/access,
allocation/short-read/write failures, changed size/flags and dirty closure.
Omitting real writeback is caught by the unchanged exact-byte control.
All five combined cached native programs are **entire-image byte identical**
to the previously accepted direct-writer images; full raw reconciliation,
read-only fsck/verifier, ten malformed/digest refusals and exclusive outputs hold.
Three paired 100-directory programs measured direct/cached medians **8.928 /
1.010 seconds (8.84x)**; even the slowest cached run beats the fastest direct
run. All six full images have the same hash. Windows Python suite: 360 PASS.

`hfs-formatter-cache.c` is a private process-local adapter for the unchanged
formatter's measured `pwrite64`/`__read_chk`/`close` imports, bound to one explicit
fresh image's device/inode/size. It preserves real checked reads and their
fortification abort, passes unrelated files through unchanged, refuses wrong
binding before mutation and requires an exclusive durable-flush receipt. Its
synthetic 64-MiB full-byte control passes; direct/cached inert formats have equal
geometry and unchanged-hash read-only checks, with a 3.10x measured speedup.
Formatter image hashes legitimately differ in generated dates/UUIDs.
All fatal ASan/UBSan/LSan settings remain enabled.
See [cache evidence](evidence/2026-12-03-hfs-image-cache.json).

Fresh `root-native-template-02` now formats in **36.58 seconds**, preserving
the timed-out batch-01. Actual geometry is 32 GiB, 4096-byte blocks/nodes,
512-MiB catalog/attribute files and 32-MiB extents. The independent raw reader
binds both journal catalog files to the JIB, checks the entire 16-MiB zero ring,
durably writes/readbacks its checked header with an explicit nonzero sequence,
then records initialized JIB flags 1 and rechecks the complete zero tail.
Read-only fsck and repaired verification pass with unchanged full image hash.
Accepted template: `root-native-template-02/complete/EMPTY-initialized-root-template.img`,
SHA256 `602ae1e7e13699cf3ffcec75d1709fa496f1bd73c88fe13346143c41eedf864a`.
See [template evidence](evidence/2026-12-03-root-native-template.json).
It is not a populated root, live handset geometry or kernel crash-durability test.

Private reproduction recipes remain `out/experiments/build-hfs-image-cache.py`,
`check-image-cache-mutation.py`, `{build,run}-hfs-formatter-cache.py`,
`run-hfs-root-writer.py 03 02`, `measure-native-root-cache.py` and
`format-native-root-template.py`. Native root build-03 SHA256:
`30244ddc19851f3684993c3bcce330e05a9d468d1ea2619036afcda5aa6a2fe0`.
Actual complete-program population has started in fresh `root-native-population-01`;
it must reconcile every node/range/native chain/allocation bit and the complete
journal before accepting any root. No phone flash has occurred.

### Matched 24B119 bootstrap inputs, not the legacy migration helper

The next integration cannot reuse the original generator's fixed iOS26 image or
old model/build helper. Four actual cache/signature values (2,653,467 bytes total)
are selected from the accepted program's ordinary-data ranges, individually
rehashed and privately read back without another APFS query/export. The real
launch cache matches the previous probe: 2,534,094 bytes, 86,930 objects and
732 daemons. Its 763,375-byte compressed size also rules out a single bounded
workflow input as a private-payload transfer.

The original pure `ios27-bootstrap-cache.py` instead adds only the opt-in
read-only diagnostic job locally, preserves every original entry and the exact
source handoff length, and fixes the real binary-plist offset-table position.
Six Windows/WSL tests, an owned-job mutation and complete actual-input dictionary/
length/trailer/readback reconciliation pass. Accepted private cache/job pair:
`root-bootstrap-cache-01/complete/{diagnostic-cache.plist,diagnostic-job.plist}`.
The derived cache has 733 daemons, SHA256
`ec0c259f4ab010b662efac29a6bde7902b13a6164af9db21987a4fbd65631670`.
It is not yet installed in an HFS image or handed to launchd.

The separate original `b2l-bootstrap27-core.h` verifies three actual read-only
streams against fixed role budgets, root-owner/mode/link/size/identity metadata
and complete hashes, requiring matching before/after timestamps and checked
closure even after errors. Its real-file host control uses the unchanged pinned
port hash provider; synthetic metadata is explicitly **not XNU vnode runtime**.
Actual reads/tails, metadata/open/short-read/read/end/change/digest refusals and a
digest-guard mutation pass with fatal ASan/UBSan/LSan. The kernel VFS adapter,
profile preparation and matched XNU build remain NOT RUN; there is no ready stub.
The first builder failed on the historical source checkout's missing Git refs;
the fresh checked pinned port from the earlier geometry workspace is reused,
with an explicit repository-root/HEAD guard. The original checkout is unchanged.

Actual detached-signature framing also measures a 980-byte SHA256 CodeDirectory
covering the 98,192-byte extension cache in 24 pages. Its size fits the legacy
allowlist, but both data/CodeDirectory digests differ. Any matched derivative
must address those exact measured pins explicitly, preserving all old profiles
and admission predicates; size alone grants no signature/trust compatibility.
No kernel admission was changed by this observation.
See [bootstrap input/core evidence](evidence/2026-12-03-ios27-bootstrap-inputs.json).
Windows full regression suite is now 366 PASS.

### First real root failure and global B-tree map repair

`root-native-population-01` failed after 2,620.08 seconds, last checkpoint
270,000 nodes, under fatal ASan: unchecked `updateCatalog` treated an 88-byte
folder search result as a thread and read 512 bytes. The entire partial/logs
remain private and unaccepted; complete root readback never ran.
See [retained failure](evidence/2026-12-03-root-native-population-refusal-01.json).

Source inspection identifies the allocator returning a local bitmap index once
it advances beyond the first map record. With 4096-byte nodes the header bitmap
covers 30,720 nodes, so later allocations can overwrite earlier live nodes.
Related mark/free code also confuses map offsets and global descriptor IDs.
The original exact-source `prepare-hfs-btree-maps.py` corrects those three map
paths in a fresh private one-member derivative, keeping the previous hardlink
endian repair and all other archive members byte-identical. Unrelated function
bytes, metadata reserves and fatal sanitizer settings are unchanged. This does
not add general metadata-tree growth support.

Native writer build-04 uses the repaired library. Five combined inert programs
again reconcile independently and match the earlier complete image hashes
exactly; read-only fsck/verifier, ten malformed/digest refusals and exclusive
outputs hold. The owner deferred the additional native map diagnostic; it remains
NOT RUN. A fresh `root-native-population-02` now runs the unchanged full program
on a new image. Only completed large-tree/payload/bitmap/journal readback can
accept that root, not the source-level diagnosis alone.
See [map-repair evidence](evidence/2026-12-03-hfs-btree-map-repair.json).

### Explicit matched-root profile, ready for native compilation

`prepare-ios27-root.py` is a separate derivative of the unchanged guarded-spawn
profile. It requires the actual compiled/signed/inspected arm64e diagnostic and
its complete hash before preparation, switches only the explicit profile header,
selects the new read-only VFS admission and derived-cache handoff, and records
three size/mode/hash pins rather than embedding Apple cache bytes.
All 59 patches, seven-GiB geometry, guarded spawn decoder and old profiles remain.
Failures retain FAILED receipts and existing owned files are never overwritten.
Eleven source/metadata/ownership/CLI tests pass.

The actual `b2l-ios27-root-bootstrap.h` body passes instrumented host compilation
with explicit VFS/kernel boundary doubles and real read-only file bytes.
Twenty metadata/I/O/allocation failures, eight unsupported attributes, all
bootstrap/diagnostic/development/HFS/read-write-root gates and partial-lookup
cleanup pass. Removing the link-count narrowing guard is detected.
These are not actual XNU vnode operations; native kernel compilation is pending.

The exact-source derivative also selects only the measured 24B119 extension
data/CodeDirectory digests. Both actual predicates pass natively while the old
predicates refuse, and changed data/directory values refuse. Every original
detached function-body byte is unchanged; old profiles and the migration helper
remain untouched. This is the existing gated development admission with updated
exact inputs, not Apple signature authentication or a broader trust bypass.
See [host/profile evidence](evidence/2026-12-03-ios27-root-profile-host.json).

`ios27-root-build.py` reuses the unchanged guarded builder's actual source and
native host controls once, compiles/signs/inspects the diagnostic, then applies
the matched profile before the original XNU build/parser checks.
`ios27-root-delivery.py` requires matching actual kernel/helper/cache receipts,
retains the established pinned age/PQ-recipient checks, and encrypts exactly
`kernel.age` plus `diagnostic.age`. The separate manual standard-runner workflow
uploads only those two ciphertexts with one-day retention; no Apple userspace
cache, plaintext component, private key or raw log is uploaded.
Old workflows and the single-kernel transfer remain unchanged.
Local full suite387 PASS and actionlint PASS. The producer's actual native run,
strict two-file receiver and local component acceptance remain pending; a green
upload alone will not accept a matched package or the still-unaccepted root.

The separate `ios27-root-transfer.py` receiver now accepts only an exact
two-member archive with independently expected sizes/hashes and fixed names.
It refuses extra/missing/duplicate/escaped/symlink entries and never extracts
archive-supplied paths. Both complete age decryptions, kernel size/hash/header
and full helper loading-metadata agreement must pass before an accepted pair
directory is created. The caller must bind expectations to one independently
verified matched native run; decryption alone does not establish that provenance.
The old single-kernel receiver is unchanged. Seven focused tests and all
394 Windows regressions pass. A real offline age roundtrip of original inert
fixtures is byte-identical; late helper tampering leaves 131,072 partial bytes
but publishes neither component. Weakening helper metadata equality is detected.
See [receiver controls](evidence/2026-12-03-matched-component-transfer-control.json).
Actual matched-component receipt, local parser acceptance and root integration
remain pending.

Actual run **47221638272**, source `c8d7a37`, now passes all **387 native Python
tests**, compiles/signs/inspects the diagnostic and builds the matched XNU,
including the real VFS adapter. The kernel is **18,979,296 bytes**; the arm64e
helper is **69,200 bytes**, minimum iOS27.0 / SDK27.1. Exact two-member archive,
complete age authentication, full size/hash/header/helper-metadata checks and
the actual local fatal-ASan/UBSan/LSan ten-segment EFI parser all pass.
The helper is not executed and ad-hoc inspection does not establish Apple trust.
Only that new verified ciphertext artifact was deleted, with DELETE204/GET404;
private identity and all plaintext remain local. See
[matched component receipt](evidence/2026-12-03-matched-root-components-received.json).
Root preinstallation, coherent EFI/FD/BOOT and live write gates remain separate.

`hfs-bootstrap.h` now supplies the essential fixed-path native preinstallation:
only `/usr/local`, its `libexec` child and the three original owned bootstrap
files. It authenticates all source ranges first, requires physical root-owned
0755 directory parents, refuses occupied destinations and keeps metadata/data
reserves. Generated records use declared root modes and inherit the measured
corresponding parent's four seconds; the original APFS/native program is unchanged.
Seven actual-library cases pass. Independent raw nodes/threads/bytes/metadata,
unchanged prior records except parent counters, complete journal, read-only fsck
and repaired verifier pass. The fresh-image driver reuses the unchanged tested
clone/cache helpers and produces an entirely byte-identical inert image; wrong
hashes refuse before image creation and existing outputs remain unchanged.
Weakening the parent-owner check is detected by the original native control.
The first raw check wrongly treated the formatter root's reserved offset84 as a
valid folder counter despite absent flag0x10. The retained failure is corrected
only in readback, reusing all seven successful native cases, not changing code.
The independent delta reader also passes its real inert positive and changed-hash
refusal; final acceptance retains every original complete-program predicate.
See [native installer controls](evidence/2026-12-03-hfs-bootstrap-install-control.json).
No actual-root preinstallation has run while the base population remains pending.

`prepare-ios27-efi.py` is the separate matched EFI source preparer. It first uses
the unchanged pinned kernel-only stager, preserves its receipt, then changes only
the exact loader profile guard/bootstrap token and adds one diagnostic token.
It reuses the already tested N104 DeviceTree transformation and shared explicit
root-profile header. Every final source hash is in `matched-efi.json`; failures
retain FAILED receipts. The old EFI preparer/source artifacts are unchanged.
Use `python scripts/prepare-ios27-efi.py --port-source <clean-pinned-port>
--output <fresh-B2LXnuPkg>`; this command neither builds nor flashes.
Six focused tests, source-digest guard mutation and all400 Windows tests pass.
The first native attempt stopped before preparation/compilation on its60-second
full Basecore Git-status limit (8,132 tracked entries). No Git child remained;
a separate64-entry stat sample took0.209s on this shared D:-backed tree.
The failed work area is retained. A fresh attempt keeps the complete unchanged
clean-source predicate with a bounded300-second check and native TERM/KILL
timeout, reusing already accepted BaseTools/LLVM read-only. Source/compile,
firmware and BOOT acceptance remain pending, not inferred from unit controls.
That second attempt passed the full clean-source predicate, then Windows refused
the retained `lld-link` Linux symlink (Errno22), still before source preparation.
A third fresh attempt hashes actual ELF targets through WSL with strict
approved-root containment before/after build; it retains the entire source check.
Both failed work areas remain intact; no verifier or pin was skipped.
See [matched EFI source controls](evidence/2026-12-03-matched-efi-source-control.json).

Actual EFI batch03 now succeeds with full before/after source/tool checks:
the 36,864-byte matched ARM64 EFI loader has the shared explicit root header,
one diagnostic token and the unchanged measured N104 DeviceTree body.
BootSurvey remains byte-identical. Two ignored optional PDB-copy errors remain
in private logs; no clock-skew warning or new suppression was observed.
See [real matched EFI](evidence/2026-12-03-matched-efi-build.json).

For the [eight null-product faults in the UFS boot](evidence/2026-12-05-ios27-ufs-read-sync-runtime.md#n104-product-id-correction-verified-on-the-pc),
pass `--n104-product-tree <private-decoded-N104-JSON>` to the same
`scripts/prepare-ios27-efi.py` command, with a fresh private output.
The input must match the [fixed 24B119 decode](evidence/2026-12-03-n104-profile-observed.json)
in size and SHA-256. The preparer checks it before staging and records
`n104_product_id: true` in `matched-efi.json` when selected. The generated
source and loader contain the binary property and stay private. Omitting
the option reproduces the previous tree.

For the minimum FD path, reuse the already verified compiled FFS components,
not another full unchanged driver build. Stage fresh copies; use the pinned
GenSec/GenFfs/GenFv/LzmaCompress tools and replace only the loader application.
Replay the original `GenSec --sectionalign 8` expanded stream before compression.
Use the already-relocated Sec bytes from the accepted FD, normalized only from
in-volume FFS state to standalone state, and `GenFv -F FALSE` to avoid rebasing
that code a second time. Retain the accepted 72-byte outer reset/header for the
same 4-MiB/base/block/Sec-placement geometry: native output must differ there only
in the blank reset vector, alignment bits and header checksum. Every other
header field, source input and module must remain unchanged.

The first control missed alignment and used a pre-relocation Sec intermediate;
the second matched all modules but differed at six outer-header bytes. Both
failed controls are retained. The final unchanged-loader control reproduces
the **entire old 4-MiB FD exactly**. With the new loader, all other inner FFS and
outer Sec bodies remain byte-identical. The independent FV/FFS/LZMA/exclusion/
exact-loader inspector accepts the real output; the old kernel-only entry point
still refuses bootstrap-on. A separate matched entry point additionally requires
the explicit loader digest, ARM64 EFI header, N104 traits and unique opt-ins.
Nine old/new inspection tests, digest-guard mutation and 404 regressions pass.
See [matched FD assembly](evidence/2026-12-03-matched-firmware-assembly.json).

The unchanged pinned packager now produces a real matched BOOT component from
that FD, actual authenticated kernel and matching loader. Its 23,552,800 bytes,
Android v1 metadata/image ID, complete payload, original112-byte shim, actual
embedded FD/loader and fresh private 256-byte seed pass independent readback.
Research and exact BOOT-only TARs also reopen identically. This is an offline
BOOT component requiring the separately accepted complete root, not an installer,
kernel-only substitute, tested Odin transport, runtime or flash clearance.
See [matched BOOT component](evidence/2026-12-03-matched-boot-component.json).

The **2026-12-04 00:00 UTC** minimal read-only refresh again matches the
authorized stock SM-G975F/beyond2/Exynos9820/unlocked-orange target. Unique live
BOOT=`sda14` / USERDATA=`sda31` aliases join the current kernel's `/proc/partitions`
capacities 57,671,680 / 119,126,622,208 bytes. Independent inspection of the actual
matched BOOT now fits the supplied reported capacity; 32 GiB fits USERDATA.
No previously denied sysfs/ioctl/lock-property query or stock-archive audit was
repeated. This supplies no raw start offsets, Download FRP/KG/reactivation state,
working restoration transport or phone-write clearance.
See [minimal live refresh](evidence/2026-12-04-minimal-live-capacity-refresh.json).

The second population has now completed all 517,662 nodes in 4,783.66 seconds.
Complete independent program/payload/metadata/bitmap/journal readback passes in
93.27 seconds; read-only fsck passes in 39.89 seconds. The final native verifier
then reaches its unchanged 900-second limit, without output or sanitizer marker.
Its failed receipt and complete image remain private and unaccepted; no bootstrap
mutation or phone operation follows. See the [retained timeout](evidence/2026-12-04-root-population-verifier-timeout.json).

Exact-source bounded profiling identifies one-record catalog-vector reallocations:
the last sample requests 90,897,924,096 cumulative bytes and spends 50.99 seconds
in large reallocations versus 5.54 in pread. A fresh exact-source derivative adds
only geometric catalog capacity using `hfs-verify-array.h`, retaining every original
predicate/refusal, the original allocation owner and fatal sanitizers. Native
750,000-item/content/error controls, count-capacity guard mutation and all 408
Python tests pass; source/binary compilation alone does not accept the large root.
The original corrupted first prefix is never reused. The fully written second
image may receive a new read-only raw/fsck/native validation with complete before/
after SHA256, preserving its failed receipt and the original verifier binary.
The same instrumenter and 60-second budget now complete the entire image in
40.53 seconds, with ten large reallocations/25,141,248 requested bytes and only
0.01364 seconds in those reallocations. All eleven old/new inert cases have exact
matching exit/stdout/stderr, including the original journal need-init refusal;
every input hash is unchanged. The new acceptance run keeps the original
900-second native limits and reruns the full raw/fsck/uninstrumented validation
read-only before any accepted name. See
[source/measurement/control evidence](evidence/2026-12-04-hfs-verifier-array-repair.json).

The new entirely read-only acceptance now succeeds: complete reconciliation in
87.48 seconds, fsck in 38.95 and uninstrumented native verification in 37.09.
Both native 900-second limits remain unchanged. The complete image SHA256 stays
`eada37269f729af17d9dc4a2add3854f7dd40b185a9f924c628d0f9e036492e1`;
original inputs and the failed timeout receipt remain unchanged. Fresh accepted
names live under `root-native-validation-03/complete`; the original first
corrupted prefix is never reused. See [complete base-root acceptance](evidence/2026-12-04-native-root-accepted.json).
The subsequent fixed-path bootstrap installer now passes on another fresh
32-GiB copy: 686.03 seconds to clone/preinstall, 99.58 for complete independent
original-program/delta readback, 35.52 fsck and 27.33 native verification.
Exactly two owned directories and three owned files are added with the declared
root modes/owners/link counts/inherited parent seconds. All original payloads,
hardlinks, allocation bits and full journal still reconcile; existing catalog/
attribute bytes change only at the declared parent counters. Complete final hash
is `d975c29ad1fd20b407f3c840c5fa71892a53095978da04b5696d2b0c239914c8`;
base/program/map/template/source identities are unchanged.
See [matched-root acceptance](evidence/2026-12-04-matched-root-accepted.json).

The private component collector binds that accepted root's helper/job/cache/
kernel receipts to the actual reopened BOOT and embedded FD/loader. A changed
kernel expectation refuses before output creation; the real pair passes and
is collected as same-file private aliases plus a NOT-FLASH-CLEARED manifest,
without another 32-GiB copy or redundant root rehash. Raw transfer must reconstruct
zero ranges as well as payloads. No unverified large-root Odin archive is created.
Current raw offsets, Download lock states and the available restoration/flash
transport remain mandatory; no BL/PIT/repartition/modem/NV/EFS write is proposed.
See [offline matched pair](evidence/2026-12-04-matched-component-set.json).

The owner's existing Odin/exact DLLs/INI are now copied unchanged into a private
readiness folder and opened asInvoker, with no elevation or original config
change. Only that launched process's UI is inspected. Its informational account/
model warning is dismissed, not treated as lock clearance or permission to remove
accounts. A full 364-control query refuses its 300-control cap; a narrower query
keeps that cap and reads 24 buttons/file fields/tabs/log controls instead.
All five BL/AP/CP/CSC/USERDATA filename fields are empty; no file is selected or
Start pressed. This proves an available interface, not a Download-mode session,
live PIT/GPT offsets, FRP/KG state, large-root transfer format or tested recovery.
See [existing Odin interface](evidence/2026-12-04-odin-interface-readiness.json).

The later owner screen and two Samsung USB interfaces confirm Download mode;
Odin shows one COM label and `Added!!`, not `SetupConnection`. No lock fields
are visible in the supplied screen, so no OEM/FRP/KG state is inferred or barcode
identifier transcribed. Cross-process `WM_GETTEXT` independently confirms all five
firmware fields empty; `GetWindowText` is not sufficient for another process's
Edit control. The original owner files/driver remain unchanged.

`odin-dvif.cs` is an original stateless four-byte information-capture body,
not a flasher or a permissive wrapper around the reference library. It has no
session/PIT/reboot API and keeps 8192-byte/64-read/five-second bounds. Its actual
body passes in-memory Framework controls for exact request bytes, response limits,
fragmentation, I/O/timeout/stream refusals and a detected command mutation.
Host-only reproduction, with no COM opening:

```powershell
Add-Type -Path @('scripts/odin-dvif.cs','tests/odin_dvif_test.cs') -ReferencedAssemblies @('System.dll','System.Core.dll')
[B2L.DvifTests]::Run()
```

The first live wrapper refused at unique current Download-modem discovery,
**before closing Odin, creating a serial port or calling the capture body**.
A subsequent bounded Windows snapshot showed Android/ADB-family interfaces,
not Download's product code. The cause of the transition is unverified and no
agent reboot/mode command was sent. At that point no DVIF request, protocol
session, PIT read or storage write had occurred; discovery was not broadened
to an arbitrary Android modem. See [host controls and preopen refusal](evidence/2026-12-04-stateless-dvif-control-and-refusal.json).

The owner then returned the handset to Download. A second screen establishes
SM-G975F, FRP OFF, OEM OFF(U) and Secure Download Enabled; the owner separately
reports KG OFF. No further photo is required. The unique expected modem returns
after reconnection. The second bounded DVIF query succeeds after closing only
the verified owned empty Odin window: one four-byte request, 173 private reply
bytes, no session/upload/reboot. An exact ASCII frame/field-set projection matches
SM-G975F/SAMSUNG/G975FXXUHHXJ1/profile0002 and passes eleven malformed/mismatched
controls. Identifier values and raw bytes are never published; DVIF supplies
no lock-state clearance. The first refusal remains unchanged.

At the owner's request, **do not run `out/experiments/read-live-pit.py`**.
The new C# PIT body passes host-only transcript/boundary/refusal controls and
rejects a reboot-request mutation, but actual PIT acquisition is NOT RUN and
deferred. Reuse the retained stock PIT, whose 6,224-byte hash still matches
the prior reference, with already observed live `sda14`/`sda31` aliases and
57,671,680/119,126,622,208-byte capacities. The matched BOOT/root fit those
capacities. No firmware archive was reopened or device query repeated for this
comparison. This selects existing BOOT14/USERDATA31 targeting, not measured raw
offsets or permission to upload/rewrite the PIT. The actual complete-root
transfer format remains unverified; no BOOT-only flash, driver change or
BL/modem/NV/EFS write is proposed. All 408 Python regressions passed in 27.336s.
See [stock-PIT selection and Download findings](evidence/2026-12-04-stock-pit-selection-and-download-info.json).

The next original host-only `odin-root-archive.py` streams the unchanged accepted
root into one fixed `userdata.img.lz4` member without another raw copy. It uses
the existing liblz4 1.9.4 with the measured stock frame parameters: one-MiB
independent blocks, explicit 64-bit raw size and enabled content checksum.
The compressed member must fit standard USTAR's 8,589,934,591-byte size field;
GNU/PAX extensions are refused. No sparse/DONT_CARE zero ranges or concatenated
frames are emitted. Complete input hashing and a reopened, checksum-enabled full
decode must reproduce the accepted root's exact 32-GiB length/SHA256 before a
candidate name can exist.

Five real-library Linux controls pass after a missing-body RED, including a
native 32-GiB **header-only** control, mixed-payload/zero roundtrip and short/hash/
limit/corruption/truncation/padding refusals. Removing the input hash predicate
is detected. Windows regressions remain 408 tests, now passed in 26.848s.
Native host reproduction, from the repository root in the existing Linux
environment:

```sh
python3 tests/odin_root_archive_control.py
```

The first actual archive command was incorrectly supervised by a 120-second
outer tool timeout, shorter than its unchanged 3600-second native limit. Its
1,326,537,447-byte partial remains unaccepted. An attempted process adoption
also failed: the initial diagnostic matched its own command text, not a surviving
worker. The corrected self-excluding snapshot establishes zero workers and no
native completion receipt. Neither failure accepts an archive or alters the
read-only source. Fresh batch02 uses a 4,000,000-ms outer tool timeout, the same
3600-second native budget and all original integrity/USTAR limits. It is still
pending; await its completion notification, not repeated progress queries.

The unchanged staged Odin is reopened asInvoker. Only its identical previously
reviewed informational warning is dismissed. Its Options tab is selected through
the documented native tab message: Re-Partition, Flash Lock and Nand Erase are
all unchecked. Auto Reboot/F. Reset Time retain their checked defaults; no option,
firmware field or Start action has been changed. Keep both firmware fields empty
until the complete root candidate passes; then bind it to the existing matched
BOOT-only transport TAR as one complete intended operation, never a BOOT-only
fallback. See [archive host controls](evidence/2026-12-04-root-archive-host-control.json).

Batch02 subsequently refuses `ustar_compressed_member_limit` at 02:25:48 UTC.
The compressed root exceeds the 8-GiB standard USTAR member ceiling. No complete
archive name, full decode acceptance or handset access occurred. Preserve both
partials; do not truncate the image, loosen the TAR guard or retry compression.

The separate original control-only session then rebinds the private DVIF identity
and returns capability word **0x00028000**, ending without reboot at 02:36:23 UTC.
The unchanged variant3-only helper does not declare a total on this response.
An earlier overlapping-placeholder render fails during PowerShell parsing,
before execution; its receipt is retained. The corrected wrapper performs
single-pass whole-token rendering and a parse-only check before execution.
Owned empty Odin02 is closed to release the port; no GUI remains running.

`odin-matched-stream.cs` is a new fixed USERDATA31-then-BOOT14 raw sender, not
an adopted external flashing library. It admits only that measured capability
and requires every one-MiB/legacy-reset/64-bit-total setup acknowledgement before
payload. The real caller binds the exact existing matched image hashes, keeps
Windows read-only/read-share file handles open for the entire operation and
rebinds the current private handset identifiers before upload.

Its actual body passes a 31-MiB-plus-17 root/two-sequence and one-MiB-plus-7 BOOT
transcript, including zero data, tail padding, all fixed fields and fragmented
responses. Both hash guards, response failures, callback failure and guarded
post-completion reboot are exercised. Wrong-root-partition and missing-hash
mutations fail. Separate arithmetic controls cover all 1093 sequences of 32 GiB
and the complete 34,383,291,168-byte 64-bit total; this is not a full-sized native
payload transfer. A real Windows FileStream control verifies read-share writer
denial and the actual PowerShell callback's durable root-then-BOOT progress.
Sources remain unchanged; no handset write follows from host controls alone.

The prepared actual driver `out/experiments/flash-complete-matched-pair.py` uses
an exclusively created private intent/output batch and never retries. It hashes
both locked complete files before COM opening, negotiates the measured profile,
streams every root byte before BOOT, and requests the authorized test reboot only
after both full-image and session-end acknowledgements. Protocol rejection before
payload remains a no-image-write result; interruption after an upload intent is
UNKNOWN unless native evidence establishes otherwise. Original images, stock
PIT/BL/modem/NV/EFS and driver bindings stay untouched. Successful acknowledgements
would still not be independent handset readback or iOS runtime.
See [direct transport controls](evidence/2026-12-04-direct-odin-transport-controls.json).

The actual first attempt stops at **03:02:41 UTC**, before calling the sender.
Both exact complete image hashes pass through locked read-only Windows handles;
the only durable progress entry confirms that preflight. COM opening succeeds,
but the four-byte DVIF query times out before a reply. Root/BOOT acknowledged
counts are zero, `PayloadWriteStarted=false`, sender stage `NOT_INVOKED`, and
no reboot is requested. The outer timeout did not cause this failure.

A single subsequent Windows metadata snapshot still sees two OK Download
interfaces and one modem, no Android/ADB interface; no port is opened by that
snapshot. The preceding no-reboot LOKE session may have left protocol state
unsuitable for a fresh DVIF request. This is a hypothesis, not a proven hardware
fault or a changed handset identity. The pinned Heimdall `Initialise(bool resume)`
explicitly distinguishes resumed protocol state from a new ODIN/LOKE handshake.
Do not guess at resuming or bypass the private identity guard after a timeout.
Require the owner to leave/reenter Download before another attempt. The next
driver batch is fresh and also revalidates the modem after the complete file
hashes. It uses a one-second DVIF read timeout, within the original capture
helper's unchanged one-second ceiling; all image/identity guards and source
files remain unchanged. No retry occurs before fresh Download entry.
See [actual prewrite refusal](evidence/2026-12-04-matched-pair-prewrite-refusal.json).

After the owner reports fresh Download entry, a host-only readiness check finds
zero OK Download interfaces/modems and no Odin process. A separate Samsung-family
snapshot also finds zero OK Samsung USB interfaces. Neither check opens COM or
sends a device request. Do not launch batch02 until the existing USB link is
available; reconnecting the data cable is the indispensable owner action, not a
reason to broaden discovery, replace drivers or repeat PIT tests.

The owner then reconnects USB. A new host-only snapshot sees two OK Download
interfaces and one modem, with no Odin process. The fresh complete-pair batch02
is launched with the reviewed post-hash presence check and one-second bounded
DVIF read timeout, no intervening control session and the same frozen sender.
At launch its outcome was pending; the actual failure is recorded below.

The second attempt has now **failed at 08:09:21 UTC during USERDATA upload**.
Both full source hashes and the fresh private identity binding pass. The sender
gets through its fixed setup checks and eight complete 30-MiB sequence
acknowledgements: **251,658,240 logical bytes / 240 MiB**. The next sequence's
unacknowledged state is unknown. These are bootloader acknowledgements, not
independent physical readback; treat USERDATA as partially overwritten and
unusable. BOOT never starts, and no reboot is requested. Do not infer the last
confirmed byte count is a safe resumption offset.

The native failure is an `IOException` reporting I/O terminated because of
thread exit or an application request. The last durable sequence record is
08:08:51.156 UTC, about 30.22 seconds before failure, consistent with the
configured 30-second serial write limit. The actual native Win32 error number,
stack and exact failing I/O handle were not captured. The same `Upload` call also
reads the source and invokes the durable file callback, so neither the stage nor
message establishes that serial writing failed. This is not proof of a specific
driver, source-disk or firmware cause.
Microsoft's `COMMTIMEOUTS` and `WriteFile` documentation describes communication
write timeouts and cancelled-I/O completion; no timeout is increased here.
The outer host/transfer deadlines were not reached.

A single host-only snapshot still sees two OK Download interfaces and one modem,
no Android/ADB. Bounded System-log queries for Kernel-Power, Power-Troubleshooter
and Kernel-PnP return no matching events in the attempt window. This does not
prove the handset transport stayed functional. No new COM opening, device query,
retry, reboot or stock restore is performed after the failure. Source images,
intent and complete private logs remain unchanged. Obtain the actual handset
screen/error before choosing further diagnosis or recovery; the existing stock
inputs remain available but recovery is not guaranteed.
See [actual partial-transfer failure](evidence/2026-12-04-partial-userdata-transfer-failure.json).

### Offline diagnosis after the partial device transfer

The owner reports **Downloading still visible, without an error**. This is an
owner screen observation, not an independently responsive session. No further
COM opening, device query, reset, resume or restoration is attempted.

Bounded failure-window System queries for disk, storahci, stornvme, Ntfs,
UASPStor, USBHUB3 and DriverFrameworks-UserMode find no matching events; StorPort
and USBSTOR queries are unavailable, not clean results. Source-volume metadata
reports NTFS on USB, Healthy/Online. These observations cannot rule out a source
I/O or shared USB-path failure. No archive audit, full source rehash, benchmark,
power-policy change or driver replacement is added.

The separate original `tests/odin_matched_stream_boundary_test.cs` passes against
the **unchanged failed sender** and unchanged original C# controls. It streams
270 MiB plus 17 bytes of generated source into an inert, bounded-memory sink,
then a one-MiB-plus-7 BOOT fixture. Independent Python fixture hashes agree with
the full transmitted bytes; fixed control fields, sequence/tail lengths, zero
padding, short source reads and fragmented replies are checked. Ten root
sequences cross both 240 and 256 MiB before BOOT starts. This rules out a
reproducible eight-sequence host cutoff for this fixture, not a handset limit,
real disk/serial failure or a full 32-GiB transfer defect.

Four separate injected I/O failures after eight sequence acknowledgements cover
source read, port write, port read and progress callback. All preserve the exact
exception, report the same coarse `FAILED_AT_UPLOAD_USERDATA31`, retain 240-MiB
root/zero-BOOT counts, and refuse reboot or reuse without another wire call.
The injected error number is synthetic, not recovered from attempt02.
An eight-sequence truncation mutation fails the new diagnostic. The first runner
incorrectly expected the inner refusal rather than the test assertion and is
retained as failed; correcting only that expectation yields the recorded pass.
No sender/test predicate is weakened. All 408 Python regressions also pass,
in 19.539 seconds; the C# controls are separate from that Python count.

Safe host-only reproduction on Windows, from the repository root:

```powershell
Add-Type -Path @('scripts/odin-matched-stream.cs',
  'tests/odin_matched_stream_test.cs',
  'tests/odin_matched_stream_boundary_test.cs') -ReferencedAssemblies @('System.dll','System.Core.dll')
[B2L.MatchedStreamBoundaryTests]::Run()
[B2L.MatchedStreamTests]::Run()
```

Pinned additional source inspection finds protocol-implementation differences,
not a validated fix: samloader-rs starts raw transfer per slice, while the
retained Heimdall model and Odin4 source start once per file. The Odin4 source
also has permissive resume/optional-total paths unsuitable for this project's
guards. Neither external flasher is built/run/adopted. Git blob identities,
licences and notices are retained under ignored
`out/experiments/odin-transfer-triage-source-01/`; only reviewed metadata and the
original host test are candidates for Git. Do not transplant a control sequence,
flow-control setting, ZLP behavior or timeout based on source comparison alone.

The actual root cause remains **NOT REPRODUCED / UNRESOLVED**. Before another
write can be considered, private diagnostics must distinguish each I/O boundary
and preserve native exception/stack and attempted-versus-completed operations,
without logging payload or identifiers publicly. That is a diagnostic
requirement, not an implemented recorder or permission for an automatic attempt03.
See [host diagnosis and limits](evidence/2026-12-04-partial-transfer-host-diagnosis.json).

### Owner-selected TWRP and VBMETA path

The owner authorizes TWRP/modified VBMETA and one subsequent complete Odin
attempt. The owner separately reports an update-error screen after a reboot,
and a BL flash that restored Download entry. The former attempt only requested
USERDATA payload; neither that receipt nor the message establishes BL corruption.
After the owner reports Download restored, Windows sees the matching interface
family again. The owner defers an additional standalone DVIF verification.

Use the [official TeamWin `beyond2lte` release](https://dl.twrp.me/beyond2lte/twrp-3.7.0_9-2-beyond2lte.img.tar.html)
and the AVB companion linked by the
[device maintainer](https://xdaforums.com/t/recovery-official-3-6-1-x-twrp-for-galaxy-s10-e-5g-exynos.4180287/post-83765687).
The recovery archive matches TeamWin's full SHA256 and verifies against the
published detached-signature key. The companion's standalone and archived
payloads match and declare AVB flags 2. A private standard AP TAR containing
only `vbmeta.img` and `recovery.img` and a matching-stock rollback AP both pass
complete readback. The first GnuPG import refusal (Win32 paths passed to the
MSYS build) is retained; relative paths allow the same authenticated bytes to
pass. The firmware archives were not reopened.

Two owned Odin GUI invocations refuse before Start: file chooser discovery,
then unsupported UI Automation value pattern. Bound parent notification and
native Edit set/readback resolve the respective host UI issues. The third
invocation is the **first actual write attempt** of these two images. The one
same private modem is bound to the existing Odin driver's COM label; only the
approved AP is loaded, unsafe options and auto-reboot are disabled. The native
log lists `vbmeta.img` followed by `recovery.img` and reports one success, zero
failures, at 09:16:28 UTC. Its PIT-for-mapping lookup is internal to Odin, not
a separate project PIT test or a PIT write. Close only the verified owned
terminal GUI. This is [Odin acknowledgement](evidence/2026-12-04-twrp-vbmeta-odin.json),
not independent stored-byte readback, TWRP runtime or `Secure Download: Off`.

The next complete-pair driver keeps the original sender and DVIF bodies
unchanged. Its passive I/O observer distinguishes source/serial read or write,
timeout property and durable callback operations; it retains the first
exception type/HResult/elapsed time and the underlying stack only privately.
Inert controls pass and an inverted write classification is detected. Two
earlier exact driver-source anchor mismatches are retained; the final host
control passes the original sender/transcript and transformed PowerShell
parser checks. Python regressions: **408 pass**. Require owner-observed TWRP
and fresh Download entry, then keep the original full locked-hash, target,
ACK and reboot gates. The owner replied “pronto” to the TWRP-to-Download
instructions, and Windows saw the same modem before the transfer. No
independent TWRP runtime probe was made.

### Post-recovery complete-pair result and ADB feasibility

[Attempt03](evidence/2026-12-04-post-recovery-odin-transfer-failure.json) started
USERDATA from byte zero with the accepted images locked and full-hashed, the live
DVIF bound inside the attempt, and setup acknowledged. Eight 30-MiB sequences
were acknowledged. During sequence nine the sender called `SerialStream.Write`
with a 1-MiB payload. It returned `IOException` after **30,002 ms** at a
configured 30,000-ms write timeout. The native stack includes `EndWrite`, and
HRESULT `0x800703E3` maps to Win32 `ERROR_OPERATION_ABORTED` (995). This
localizes attempt03 to serial output; it does not diagnose attempt02's exact
operation, establish a 240-MiB implementation limit, or explain why the write
stalled. The exact packet index and additional stored bytes are unknown.
BOOT and the guarded reboot were not reached. The handset's post-failure mode
was not checked, and the complete pair was not read back or booted.

Offline inspection of the authenticated TWRP ramdisk finds the recovery `adbd`
service, its USB configuration, a `shell_v2` literal, BusyBox `1.22.1`, and the
BOOT/USERDATA fstab aliases. An ADB recovery shell would avoid the Odin serial
session and the USTAR member limit. ADB sideload is an OTA-package service and
was not evaluated as a raw-image installer. A separate recovery test would
first have to verify the live recovery shell, target identity, aliases,
capacities, mount state and binary transport without writing a partition. Any
authorized transfer would need to account for every byte from zero, verify
USERDATA by destination readback before BOOT, and verify BOOT before reboot.
The post-failure diagnosis used local records and the recovery archive only;
no ADB session or further handset write was started.

### Live read-only recovery ADB check

The owner took over the requested reflash, then reported USB connected in
TWRP. The project did not observe the contents of that flash. The existing
Google-signed Windows ADB client bound one USB endpoint in `recovery`; its
shell returned TWRP `3.7.0_9-2`, `beyond2lte`, model `Galaxy S10+`, and effective
UID 0. The expected aliases resolve to `sda14` (BOOT, 57,671,680 bytes) and
`sda31` (USERDATA, 119,126,622,208 bytes). The shell's mount namespace showed
USERDATA mounted read-write at `/data`.

The Windows `adb shell -T` client truncated the 4,096-byte in-memory fixture:
the recovery counted 26 bytes, and its SHA-256 matched the exact prefix before
the first `0x1A`. Recovery-generated LF also arrived as CRLF on the host. A
separate byte-oriented connection to the same local ADB server selected the
same USB recovery and used raw shell v2 to echo all 4,096 bytes exactly and
return the expected remote exit status. See the [live read-only receipt](evidence/2026-12-04-twrp-adb-readonly.json).
No mount was changed and no partition contents were read or written in this
preflight. Its 4-KiB result did not validate the subsequent full-size transfer.

### Complete TWRP/ADB pair experiment

After the owner approved the complete attempt, the recovery's two bootloader
properties reported `G975FXXUHHXJ1`. Its unique ADB serial matched the Windows
Samsung USB parent privately. `/tmp` resolves to a dedicated tmpfs. The original
helper was compiled with the existing isolated Go 1.27.4 toolchain for
Linux/ARM64 without cgo or a dynamic interpreter. The device stream controls
pass exact extents, a short input, a wrong digest and refusal of a trailing
byte. Eight host controls pass the binary packet, short source, error and
root-before-BOOT gates. All 408 existing Python regressions also pass.

The one-shot wrapper holds the two accepted host files with `FileShare.Read`
and rehashes them completely. It stages the hash-pinned helper in recovery RAM
and requires a 270-MiB-plus-17 inert transfer before any mount change. It
permits only a normal unmount of the exact USERDATA mount. Linux
[`O_EXCL` on an existing block device](https://man7.org/linux/man-pages/man2/open.2.html)
and descriptor capacity checks guard both targets; [`BLKFLSBUF`](https://github.com/torvalds/linux/blob/v4.14/include/uapi/linux/fs.h)
and separate exclusive opens precede full readback. The target helper holds
the verified root open while it writes and checks BOOT. The host's progress
counts bytes sent to the local ADB server; only the separate matching readback
can authorize BOOT or reboot. The compiled helper, intent and raw logs stay
private; see `tasks/current.md` for the execution state.

Launch01 passed the **283,115,537-byte** inert transfer in 10.65 seconds after
the helper was staged, but [refused before unmount and before any partition
write](evidence/2026-12-04-twrp-adb-prewrite-mount-refusal.json). Both init and
the recovery shell show `/sdcard` as an ext4 bind of `/media/0` on the same
`sda31` as `/data`. The correction recognizes only this exact bind and checks
both mount tables before and after the normal unmounts. Unrelated, nested,
changed and duplicate mount fixtures still refuse. The one authorized write
continued from this proven prewrite result, with fresh source locks and hashes.

Launch02 passed the inert fixture, normally unmounted the exact `/sdcard` bind
and `/data`, and passed exclusive capacity and flush checks. It sent the
complete USERDATA from byte zero. The last host enqueue record precedes
device readback acceptance by **118.49 seconds**; host queueing was not the
acceptance gate. Recovery synced the write and rehashed **34,359,738,368 bytes**
from a separately reopened exclusive descriptor with the block cache flushed.
It then wrote, synced and rehashed the **23,552,800-byte** BOOT image. Both
hashes match the independently accepted host inputs. The host received the
successful shell exit before it requested system reboot.

The [terminal evidence](evidence/2026-12-04-twrp-adb-pair-readback.json) records
the accepted reboot command at 14:43 UTC. The 14:44 UTC Windows snapshot sees
no matching Samsung/Apple/Google USB interface. The
[pinned port's device notes](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/README.md#L124)
report USB/ADB only in Android recovery; the absence of that interface did
not identify the boot stage. The owner's subsequent photo did.

### First observed runtime: launchd abort

The [owner's display photo](evidence/2026-12-04-ios27-first-runtime-init-panic.json)
shows the B2L critical exit banner for PID 1 and XNU's `initproc exited` panic.
In pinned XNU,
[`kern.initproc_spawned`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/kern_exit.c#L1413-L1427)
starts at zero and can only be set by PID 1; the source describes it as
the marker that launchd reached `main()`. The
[panic branch](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/kern_exit.c#L1994-L2002)
distinguishes `initproc exited` from `initproc failed to start`. The verified
BOOT input contains both branches and the B2L marker strings. Namespace 2 is
`OS_REASON_SIGNAL` and subcode 6 is `SIGABRT`. The photo gives no abort
description or call site. The profile/version is tied to the installed pair;
the separate userspace identity diagnostic was not observed.

The exact compiled loader contains `b2l_system_log=1`. The pinned
[persistent-console contract](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/persistent-console.md)
requires both an appropriate SYSTEM/HFS auxiliary layout and an already
provisioned B2L log header. This project did not provision that region, and a
panic can prevent final in-memory log bytes from reaching disk. The BOOT
input also contains the PID 1 core-generation result strings. The later
video shows the outcomes of both diagnostic paths.

### Video: userspace boot tasks, PID 1 exit and black display

The [sampled video](evidence/2026-12-04-ios27-video-pid1-exit.json) shows
USERDATA mounted read-write as HFS, journal replay completed and the
preinstalled bootstrap admitted (`check=0 ready=1`). The helper's actual
execution remains unobserved. After a preboot lookup error, dyld reports a
mapped cache, the cache loader reports sending the matched cache to launchd,
and launchd reports `Early boot complete. Continuing system boot.`

At 199.00 seconds into the clip, the display logs `launchd[1]` exiting with
namespace 2, subcode `0x6` and no description. XNU attempts a core dump and
cannot open `/private/var/cores/launchd.core` (`ENOENT`). The installed root
image's offline HFS catalog lacks the `/private/var/cores` directory. The
[pinned exit path](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/kern_exit.c#L1983-L2028)
attempts the dump after the exit and before panicking, so the dump failure does
not identify the abort trigger. The display is black by the 199.25-second
sample and remains black in the later sampled frames. The clip begins with
the console already active, and the photo has no independent boot identifier.

At startup the console reports `SYSTEM auxiliary layout rejected error=22`.
The [pinned UFS path](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/dev/b2l_ufs_disk.c#L394-L419)
returns before starting the disk console in this case. Prioritize a bounded,
no-mount USERDATA check for already-persisted launchd or project diagnostic
files in recovery. The [upstream HFS recovery result](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0052.md#L107-L121)
shows that catalog/overflow reads can recover a launchd log on another
build; unreplayed journal changes may be missing. Its live exporter hardcodes
the author's transport and invokes the ADB CLI for binary reads. A live check
here requires the known recovery binding, the existing binary-safe shell v2
transport, and explicit limits on reads and selected outputs. No handset
command ran during video review.

### Read-only TWRP capture: UserEventAgent-System spawn transition

The owner re-entered TWRP. The [capture](evidence/2026-12-04-ios27-twrp-userdata-diagnostics.json)
bound the existing USB recovery endpoint, confirmed USERDATA unmounted in
both recovery mount tables and verified the installed diagnostic job and
helper hashes. The narrow binary HFSX catalog lookup reused the pinned port's
fork/B-tree reader and the local raw ADB shell v2 transport. Five host controls
and an offline matched-root lookup passed. The file capture read 270,336 bytes
of USERDATA in 47 requests with unchanged primary and alternate volume headers.

The three `launchd.log` files have identical text after removing event times.
One rotation matches three of the video boot event times. All end at
`WILL_SPAWN` / `spawn scheduled` / `spawning` for `com.apple.UserEventAgent-System`.
The separate cache-loader log reports successful delivery of the matched
cache. The selected job matches its original cache entry and its program is
a regular executable in the offline root. Job import and the last logged
spawn transition do not establish that the syscall reached XNU, that the
service started, or why PID 1 aborted. No core file or project diagnostic
output was found in the selected paths.

The active journal header was valid and nonempty. The first header probe
refused a 98,304-byte block-list header under its 64-KiB assumption; pinned
[HFS buffer sizing](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_journal.c#L1544-L1613)
accounts for the larger runtime size. The separate active-range capture read
774,144 bytes and validated six block lists and 45 payload checksums offline.
The first comparison also refused sector-zero payloads; six of them contain
the expected primary HFSX volume header. The last journal catalog entries
match all four captured files' live fork descriptors and none of the active
journal payloads target their data extents. This is a bounded comparison of
the declared active journal and selected files. No journal was applied.

The measured gap is the PID 1 abort call site and the outcome of the last
spawn attempt. The pinned port's existing selected-process crash trace
includes `UserEventAgent` and omits `launchd`; start from that gate and the
guarded spawn return path when considering a later diagnostic build. No
compatibility change is supported by the saved logs alone.

### 24B119 public Lockdown Mode query

The pinned HakiOS report documents a missing-query abort at the same boot
message on a different board. The actual matched `launchd` imports
`os_lockdown_mode_enabled`, and a bounded read of the accepted cache finds
that export and a code reference to the exact public name in
`libsystem_darwin`. The resolved `dispatch_once` block invokes the query
body. It calls the actual `sysctlbyname` export with an eight-byte output
length and no new value, then compares the 64-bit result to one. The
`-1` return branches to the error path that calls `abort_report_np`.
The [source and host evidence](evidence/2026-12-04-ios27-public-lockdown-state.json)
also verifies a single direct launchd call through the exact import stub;
the early-boot log message is in a separate function. The old linked kernel
contains the legacy OID and has no public OID. The saved handset logs still
do not establish when that call ran or that it caused `SIGABRT`.

The matched-root build accepts an explicit `--public-lockdown-state` flag
(or `public_lockdown_state` on the existing manual delivery workflow).
It adds one B2L-only registration in the exact pinned `lockdown_mode.c`,
reusing `sysctl_handle_int2quad` and the live `lockdown_mode_state`. The
legacy leaf, initial state, setters, dispatch checks and MAC policy are
preserved. The variant requires the exact 69,200-byte helper admitted by
the accepted root; the bootstrap pins, EFI profile and all 59 preceding
patches are the same as in the original build.

The local source comparison covered 6,245 prepared files. Only
`bsd/kern/lockdown_mode.c` differed. The reduced native host control
exercised the actual widening, userspace copy-out and write-check code
with boundary adapters under fatal ASan/UBSan/LSan. The original B2L
profile fails the expected-name lookup; the variant negotiates and
returns eight bytes for both states, reports `ENOMEM` for a short buffer
and refuses a write with `EPERM` before copy-in. The legacy 32-bit view
still returns both states and the non-B2L compile has no new leaf.

The same local USERDATA was rehashed in full and the helper, job and cache
were checked against their existing pins. The first readback attempt
stopped at a Windows path-stat versus descriptor-stat `ctime` difference.
Comparing `ctime` within each API and matching file ID, size and `mtime`
across the APIs allowed the full, unchanged SHA-256 to be checked without
mounting the image or repeating root population or fsck.

The [native delivery run](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47379613986)
passed 413 regression tests and built an 18,979,456-byte XNU. The real EFI
parser accepted the same ten segments natively and after local receipt.
Local Mach-O inspection resolved both OID symbols, and the delivered
69,200-byte helper is byte-identical to the one already on the accepted
USERDATA. Only the two authenticated ciphertexts were uploaded; their
temporary artifact was removed after verified receipt.

The new BOOT uses the prior Android prefix byte for byte, with a fresh
unpersonalized v2 header and the verified XNU trailer. The 23,552,960-byte
BOOT was reopened and compared against the kernel, embedded 4-MiB firmware,
loader and prior prefix. The firmware inspector rechecked the N104
profile and Windows UFP exclusions. The complete 32-GiB USERDATA is the
same accepted host file; its five bootstrap additions and prior fsck/native
acceptance are retained. The private pair has a fresh acceptance manifest.

At 17:09 UTC, the read-only TWRP binding confirmed both expected aliases
and capacities, USERDATA unmounted in both mount tables and the retained
stock rollback reference present. There was no mount change, partition
write or reboot. The owner then explicitly approved one complete write
via TWRP with full readback before reboot.

The existing sender and static ARM64 helper were staged in fresh paths
with the exact new BOOT length and hash. Twelve host controls and three
Go stream controls passed. The previous approval mode is refused. The
first local preparation stopped before any device access because the old
Go temp directory was absent; the fresh preparation used an owned temp
directory. Streaming, mount, exclusive-open, flush and reboot gates were
retained.

The [authorized installation](evidence/2026-12-04-ios27-lockdown-twrp-readback.json)
first verified the full source hashes under read-only file locks, passed
the 283,115,537-byte inert fixture and checked both target capacities and
exclusive access. Recovery wrote and independently read back all
34,359,738,368 USERDATA bytes at 17:43:02 UTC. Only then did BOOT proceed.
All 23,552,960 BOOT bytes matched the new image and the shell exited
successfully. The system reboot command returned success at 17:43:04 UTC.
These are preboot partition hashes. A host-only USB check at 17:43:23 UTC
did not establish a boot stage.

### Lockdown Mode runtime and the first measured framebuffer rejection

The [owner's photo, sampled video and TWRP captures](evidence/2026-12-04-ios27-lockdown-userspace-display.json)
show userspace continuing beyond the earlier PID 1 abort. The video shows
the console changing while services start or repeat work. Process names and
PIDs for `webinspectord` and `bluetoothd` agree with `launchd.log.1`. The
`DYLD shared region` warnings describe memory overhead, and the timed-out
`memorystatus` messages report idle-priority demotion. The pinned
[debugger change](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/patches/0047-b2l-null-safe-debugger-entry.patch)
can print its no-message fallback for a debugger entry. The photo alone
does not identify a panic or a stall.

After the owner re-entered TWRP, the existing binary-safe ADB reader
verified the recovery binding, observed USERDATA unmounted in both mount
tables and checked the matching diagnostic files. The first capture saved
731,800 bytes of selected files with both HFSX headers stable. Three
`launchd` sessions record successful `UserEventAgent-System` xpcproxy
creation. Two also record `UserEventAgent`, `SpringBoard` and `backboardd`
running past that transition. One rotation shows the diagnostic helper
running, but its captured output file is empty. The old PID 1 abort site
remains unknown. No journal replay was issued.

A second bounded read saved two `Persist` traces, one `Special` trace and
timesync. Those files were absent in the preboot root. The initial local
decoder timed out when writing directly to the host volume. Buffered output
completed within the same timeout, and the trace catalogs referenced both
string dictionaries. A separate read recovered the 193,637,849-byte
dictionary and 76 UUIDText files; the next present UUIDText file is 233,022
bytes against 21,004 bytes remaining in that selection budget. A small
follow-up matched three live dictionary ranges, the last selected UUIDText
file and the earlier timesync. Captured bytes and derived logs stay private.
The decoder still reported unresolved strings and one empty-string error.
Neither the boot clock nor a complete native log store was verified.

`IOMobileFramebufferOpenByName` reports a successful primary open. The
native `backboardd`/QuartzCore WindowServer messages show **8,001 and 4,949**
`swap_end` rejections across the two decoded boot groups. The low 32 bits of
the returned error are `0xe00002c2`, `kIOReturnBadArgument` in pinned XNU.
The same logs report an anomalous 16,383 × 16,383 mode; that is a userspace
reading, separate from the loader's panel geometry.

The exact 24B119 framebuffer framework's kernel-open path assigns the
`IOMobileFramebufferSwapEnd` callback that sends 1,760 in-band bytes from
client offset 24 to `IOConnectCallStructMethod`, selector 5, with no output
requested. The installed driver's selector 5 rejects any request size other
than 1,416 bytes before calling its CPU blitter. The actual 24B119 begin/layer
writers put the swap ID, four surface IDs, rectangles and masks at the same
wire offsets the driver reads. This is a static contract mismatch consistent
with the live error. A device trace of the kernel's incoming arguments was
not recovered.

The isolated host derivative accepts exactly those two record sizes and
checks the no-output shape for the 24B119 call. It leaves the bounded
scanout copy and its surface bounds intact. The actual unmodified dispatch
case and blitter reproduce the newer request's refusal in the host fixture.
The derivative copies the expected pixels for both shapes and still rejects
unknown sizes, descriptors, missing data and malformed 24B119 outputs.
ASan, UBSan and LSan controls passed, as did all 413 repository tests. The
prepared Lockdown Mode source stayed unchanged. This host result supplies
neither a linked derivative XNU nor a first visible iOS frame.

The opt-in `--ios27-swap-record` integrated the exact host-tested source
into the matched-root build. It implies the read-only Lockdown Mode variant.
A fresh preparation compared 6,245 files and preserved all 59 patches.
The only differences from the original matched profile are
`bsd/kern/lockdown_mode.c` and `iokit/Kernel/arm/B2LFramebuffer.cpp`.
The delivery gate matches the exact source receipt and installed diagnostic
helper. All 417 local tests and the pinned workflow linter pass.

Native [run 47408926557](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47408926557)
reached the BearSSL fetch and stopped before the source preparation or XNU
build. Git exited 128 in the RPC transport; there was no artifact. A
fresh local fetch from the same official URL retrieved
`7bea48e5e850ab4cafbe68d3765cdaba13a86d6f` and retained `LICENSE.txt`.
The runner's detailed transport error was not captured. The same pinned
build was dispatched separately as
[run 47410263728](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47410263728).
The whole accepted 32-GiB USERDATA and its three matched payloads passed a
fresh local readback.

Run 47410263728 had the same BearSSL RPC failure before compilation and
produced no artifact. The official fetch and the public `status-im` mirror
give the same pinned commit and tree. The two 4,106,240-byte `git archive`
streams and licence bytes match. Only the framebuffer variant now selects
that transport. All 418 local tests pass, and the mirror-backed
[run 47411221380](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47411221380)
uses the same BearSSL revision, compiler settings and encrypted-only
delivery.

That run passed 418 native tests and linked the 18,979,456-byte XNU.
Local inspection of the named framebuffer method finds the two size
comparisons, 1,416 and 1,760 bytes. The two Lockdown Mode OIDs and all ten
loader segments also pass. The diagnostic helper remains byte-identical.
Both encrypted files authenticated and matched their plaintext references.
The first receipt stopped after the deletion request returned HTTP 204
but the immediate GET still returned the old metadata. A fresh verification
reauthenticated the retained ciphertexts and confirmed that the exact
artifact now returns HTTP 404. The first receipt remains recorded.

The [verified complete pair](evidence/2026-12-04-ios27-framebuffer-swap-pair.json)
reuses the byte-identical 32-GiB USERDATA and Android/firmware/loader/DTB
prefix. The new BOOT has the verified kernel and a fresh seed. All
12 host and three Go transport controls pass for its exact image pins, and
the previous approval modes are refused. At 20:10:09 UTC the read-only
TWRP probe matched both aliases and capacities, found USERDATA unmounted
and confirmed the retained rollback reference. No new flash, mount or
reboot was requested. A first visible frame still requires a handset test.

The owner then approved one complete write. The
[TWRP installation](evidence/2026-12-04-ios27-framebuffer-twrp-readback.json)
passed the 283,115,537-byte USB fixture, current capacity and exclusive-access
checks. Recovery reread all 34,359,738,368 USERDATA bytes with the pinned SHA-256
at 20:57:25.316921 UTC; only then did BOOT proceed. All 23,552,960 BOOT bytes
matched and its shell exited at 20:57:27.736363 UTC. The reboot command returned
success at 20:57:27.936132 UTC. The journal was reconciled with the exact offline
pair and helper receipt. The screen was unobserved at transfer completion.

The owner later [reported an Apple logo and a full progress bar](evidence/2026-12-04-ios27-framebuffer-apple-logo.json),
with the screen staying there. The matched loader's rehashed `Progress.c`
and linked EFI application identify six labeled diagnostic rectangles.
The pinned port's separate iOS 26.6.2 trial later recovered a first-copy
record for its own owner-observed logo; that is a comparison, not this run's
first-copy evidence. The screen report prompted a fresh no-mount TWRP
capture using the existing bounded readers.

### Framebuffer runtime, measured startup and the setup hold

The [fresh recovery capture](evidence/2026-12-04-ios27-framebuffer-runtime.json)
retained 1,889,803 bytes of launchd and helper logs and 5,678,995 bytes of native
traces, timesync and selected strings. Recovery checked both HFS headers and
the installed diagnostic files with USERDATA unmounted. This time the live
helper returned its complete 225-byte receipt for `iPhone12,1` / 27.2 / 24B119;
`launchd.log.1` also records exit status 0. Both rotations show SpringBoard
and backboardd running; the `SIGABRT` lines name `chronod`.

The unfiltered decoder filled its 160-MiB output limit and timed out. The
bounded follow-up drained all three selected traces, counted 145,687 decoded
rows and retained 30,242 startup rows. It reuses the previously verified
large string dictionary by exact UUID, size and digest. Missing UUIDText
strings still limit negative conclusions. The old selection reproduces all
12,950 `swap_end` BadArgument reports; the new selection has none.

A PID-zero record in `Persist` matches the exact first-copy marker in the
installed XNU. The trace headers and timesync records agree on a 500/13 ns
timebase. Reversing the pinned decoder's clock offsets gives the first primary
framebuffer-open event at 584.435305 seconds and the first physical IOSurface
copy at 634.013542 seconds. Those are continuous-counter readings. The
49.578237-second interval includes intermediate work; it does not measure
the CPU time of one copy.

The same boot group records 3,521 setup-complete `NO` messages and 1,760
distinct Home-transition deferrals explicitly tied to incomplete setup.
The deferrals span 4,483.231667 seconds. A saved launchd session shows
`com.apple.purplebuddy.budd` running, but no completed setup session or
visible Home Screen is established. The reason setup fails to finish and the
CPU/storage cost of reaching the first frame remain unmeasured. The unusual
16,383 × 16,383 modes in both groups remain userspace reports.
The same native selection records the SYSTEM log sink refusing layout with
errno 22 in both boot groups and has no ARM64e cost snapshot. A final bounded
read checked the same live timesync data and found no selected setup-related
crash reports, including for the repeatedly exiting DeviceConfigurationAgent.

### Setup probe and HFS volume-attribute variant

The [same-boot setup evidence](evidence/2026-12-05-ios27-hfs-attributes.md)
records the bundle/executable check, 48 new hash-checked UUIDText files and
the bounded re-decode. The background `budd` service is observed by executable
UUID. The distinct Setup executable is unobserved, and `backboardd` repeatedly
reports Buddy PID zero and incomplete setup.

The fixed 24B119 CoreServicesInternal mask logic loses `REALDEVID` and `LINKID`
as a result of the HFS volume response. The original edit adds the existing
per-file values only to the extended **valid** mask for the B2L HFS root.
Use `--ios27-hfs-attributes` with `scripts/ios27-root-build.py`, or the
`ios27_hfs_attributes` Boolean on the existing manual delivery workflow. The
variant inherits the Lockdown Mode and framebuffer swap adapters and uses
the unchanged local helper and USERDATA. The native receipt binds all three
new source hashes and both linked startup markers before encryption.

After the owner returns the device to TWRP, the local ignored
`out/experiments/capture-ios27-hfs-attributes-runtime.ps1` checks the verified
installation receipt before reading the bounded log selection without mounting
USERDATA. `out/experiments/decode-ios27-hfs-attributes-runtime.py` runs in WSL
with the retained UUID- and hash-matched string data. Its host control from
the old capture reproduces all 145,687 decoded rows, first copy and 1,760
Buddy deferrals. The new combined decode hit its time bound;
`out/experiments/decode-ios27-hfs-attributes-trace-slices.py` checks each saved
trace separately while enforcing the original total row, decoded-input and
retained-output limits. Its `--with-new-uuidtext` mode requires the verified
same-timesync dictionary capture and checks exact executable UUIDs in all
decoded rows.

`out/experiments/summarize-ios27-hfs-attributes-startup.py` extracts
`before_init` and `scanout` alongside first-copy and Buddy events. These markers
record continuous ticks; compare only matching boot groups with their own
timebase. The scanout record includes sampled successful wrapper, VM and hash
nanoseconds. The new capture puts most of the measured delay after the
pre-`launchd` marker and the observed EDR Mach-send timeouts after first
scanout. LaunchServices' recorded registration of Setup does not clear
the incomplete-setup hold. Exact group timings are in the
[runtime evidence](evidence/2026-12-05-ios27-hfs-attributes.md#runtime-still-at-the-apple-logo).

### Neutral framebuffer scale on the DVFS baseline

Use `--ios27-brightness-scale` in `scripts/ios27-root-build.py` or the matching
`ios27_brightness_scale` input on the manual matched-component workflow. It
selects the DVFS lineage, pins the before/after framebuffer bytes and checks
the whole property name in the linked kernel. The source change is confined
to `AppleCLCD::start`; the N104 loader and USERDATA are not build inputs for
this edit. See the [consumer and host proof](evidence/2026-12-06-ios27-brightness-scale.md).

For a display check independent of iOS services, compile
`tests/ios27-framebuffer-scanout.c` with the pinned port's
`xnu-overlay/iokit/Kernel/arm` as an include directory. It needs only
`B2LBlit.h` and a C11 compiler. For example, from a Visual Studio x64
developer prompt in a scratch directory, with `REPO` and `PORT` pointing
to the research repository and the pinned port respectively:

```bat
cl /nologo /std:c11 /O1 /W4 /WX /Zi /fsanitize=address /I"%PORT%\xnu-overlay\iokit\Kernel\arm" /Fe:scanout.exe "%REPO%\tests\ios27-framebuffer-scanout.c" /link /INCREMENTAL:NO
.\scanout.exe
```

The installed **DVFS** boot is the control for a future handset test. For
each boot, match the `Persist` trace to its own boot UUID, kernel dictionary
and `timesync`. Count the `backboardd` / `IOMobileFramebuffer` missing-key
message before first physical copy and in the following 120 seconds (DVFS:
1 and 712). Record the layout, Buddy PID and any owner-visible Setup separately.

### Testing blending and panel brightness independently

Use the [matched 24B119 capability study](evidence/2026-12-07-ios27-blending-and-backlight.md)
and retain the installed DVFS boot as the control. `--ios27-native-edr-config`
selects BGRA/DVFS and the original-owner cache in `scripts/ios27-root-build.py`;
`ios27_native_edr_config` is the matching manual workflow input. The BGRA-only
profile expects a different root. The private component receipts bind both
cache digests to their respective kernels. Neither profile supplies panel
control on its own.

1. **Pixels.** Check the linked Boolean setters and neutral scale. On the
   integrated boot, match the primary display's blending report, first
   physical copy and layout to that boot's trace. Check a known overlap and
   its uncovered region against the expected final pixels. A layer-0
   submission, even at the correct strides, does not identify those pixels.
2. **Panel and EDR.** Use the live S6E3HA9 default panel selection and its
   calibrated normal range. Verify the DSIM command path, applied state
   readback and input units before advertising a writable backlight. Keep
   the original `backboardd` declaration in the physical job and cache.
   Record the selected registry service, successful container start and
   positive client result for display 1. Count retries in the first 120 s
   after scanout (DVFS: 6); their absence alone is inconclusive.
3. **Setup.** Match a foreground Setup PID and the owner's observation of
   «Ciao» to this same boot. A running `budd`, SpringBoard in front or an
   accepted reboot does not show that Setup was presented.

For the complete pair only, rebind the image hashes, rollback route, recovery
identity, named partitions, mount state and capacities immediately before the
write. Use the existing full USERDATA-first readback gate and verify BOOT
before reboot. The separate host layer-rendering experiment remains parked.

**Normal panel readback.** From an x64 Visual Studio developer prompt at
the repository root, set `PANEL_CAPTURE` to the private directory containing
the retained `receipt.private.json`, `mtp.bin`, `standard-gamma.bin` and
`nominal-inputs.json`. Run:

```bat
python -B scripts/ios27-panel-readback.py --panel-source out/sources/samsung-display-55f0426/drivers/video/fbdev/exynos/panel --calibration "%PANEL_CAPTURE%"
```

This compiles the pinned board calculation and checks all 25,501 normal
request values. With a fresh recovery capture, add `--sample <private.json>`
to compare its bytes. Record integer `request_before`, `request_after`,
`irc_mode_before` and `irc_mode_after` on the same recovery transport and
boot, bracketing the register reads. The `mtp`, `gamma`, `aor` and `irc`
fields contain the complete, successful `read_mtp` replies for `0xC8` (34
bytes), `0xCA` (34), `0xB1` (2) and `0x95` (28), each at offset zero. The
[recovery handler](https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/sysfs.c#L176-L249)
initiates a protected read on the selector write; reading the attribute
returns the buffered result and consumes it. Bind the panel identity and
normal table mode, and preserve the selector's success status for each
reply. The verifier checks the unit MTP, expected gamma row, interpolated
AOR and mode-specific IRC; it does not open ADB or alter the panel.

### Reproducing the completed Linux host checks

Use the already verified/extracted Clang 18 tools and sanitizer runtime, the
unchanged pinned port and the actual staged kernel workspace. Keep raw logs and
temporary binaries in an owned ignored directory. The significant command
settings are:

```sh
export UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
export ASAN_OPTIONS=halt_on_error=1:detect_leaks=1
export CC="$CLANG -DBR_LE_UNALIGNED=0 -DBR_BE_UNALIGNED=0"
```

For AES, the sole source-list adaptation is to add the actual XNU `cc_abort.c`
alongside `cccbc.c`, `cc_clear.c` and `cc_try_abort.c`; retain every original
assertion and all sanitizer flags. No error stub or `CC_PROVIDES_ABORT=0` is
equivalent. The unchanged script can be adapted in memory, preserving its
original `__file__`, without editing the input checkout:

```python
source = script.read_text()
old = "('cccbc','cc_clear','cc_try_abort')"
new = "('cccbc','cc_clear','cc_try_abort','cc_abort')"
assert source.count(old) == 1
sys.argv = [str(script), str(xnu)]
exec(compile(source.replace(old, new), str(script), "exec"),
     {"__file__": str(script), "__name__": "__main__"})
```

For MD5 on Linux, additionally pass `-DKERNEL=1 -idirafter <actual-xnu>/bsd`
through `CC`, so the real MD5 kernel-type branch and real BSD machine limits are
available. Run the unchanged `tests/test_md5_provider.py <actual-xnu>`.
This is a host fixture configuration, not a substitute SDK or production TU.
The default x86 unaligned path must remain a failing fatal-UBSan negative control;
do not accept exit 0 without checking sanitizer diagnostics.

[input-prepare]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/scripts/prepare-xnu.sh#L70-L96
[input-bootstrap]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/scripts/build-userspace-bootstrap.py#L9-L42
[input-persona]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/kern/b2l_persona_seed.c#L97-L106
[input-exec-cache]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/kern/b2l_exec_bootstrap_cache.h#L7-L20
[input-old-prepare]: https://github.com/orhunnx/beyond2lte-ios/blob/1e77ae3afa690e2ae0bb8b2af3bdf9152406c83d/scripts/prepare-xnu.sh
[input-availability]: https://github.com/apple-oss-distributions/AvailabilityVersions/blob/149b1777f3e8c2133042d8e188f72e3adf6a7110/CMakeLists.txt#L59-L137
[input-xnu-readme]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/README.md#L55-L109
[input-firehose-config]: https://github.com/apple-oss-distributions/libdispatch/blob/701f4d1a24ae9c6863901bbbb22624b7d1b87321/xcodeconfig/libfirehose_kernel.xcconfig#L23-L39
[input-xnu-link]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/makedefs/MakeInc.kernel#L224-L236
[input-xnu-tools]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/makedefs/MakeInc.cmd#L120-L144
[input-xcode-settings]: https://developer.apple.com/documentation/xcode/build-settings-reference
