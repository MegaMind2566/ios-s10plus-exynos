# Development audit - 2026-12-02

## Verdict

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
| BearSSL | `7bea48e5e850ab4cafbe68d3765cdaba13a86d6f` | Pin declared in `scripts/stage-bearssl.py`; not independently fetched. |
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
