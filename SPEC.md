# Initial specification: source and reproducibility audit

Status: **read-only audit approved by the owner**, 2026-12-02.
The owner initially reported recovery, then corrected this to Download/Odin.
Approval covers source/dependency inspection and bounded, privacy-minimized
device reads, not flashing, formatting, mounting filesystems or mode changes.
The first audit result is recorded in `docs/evidence/2026-12-02-audit.md`.

## Objective

Determine whether the published `beyond2lte-ios` baseline is reproducible and
is a defensible starting point for iOS 27 research on the owner's S10+ Exynos.
Success for this first phase is an evidence-backed go/no-go assessment, not a
phone that already runs iOS 27.

## Scope and assumptions

- Target SM-G975F/DS / Exynos 9820, not a Snapdragon S10+.
- Treat stock firmware and an unlocked bootloader as owner-reported inputs
  until verified on the device. User-data preservation is not an objective.
- Prefer evaluating the existing 26.6.2 device baseline to inventing a port
  from scratch. This is a proposed starting point, not an accepted dependency.
- Inspect sources without executing upstream build/flash scripts.
- No upstream code import, binary redistribution, hardware writes or CI
  deployment belongs to this documentation bootstrap.

## Inputs and host

Use the immutable revisions in `SOURCES.md`. The upstream build notes describe
an Apple Silicon Mac, Xcode 27.1, Apple SDKs and KDK 26.5 build 25F71.
The current host is Windows; Git, Python and WSL were detected. A compatible
Apple build environment and the complete dependency set are **not verified**.
Do not assume WSL alone can reproduce the documented build.

## Structure and style

- `README.md`: actual project status and the current next step.
- `SOURCES.md`: pinned references and evidence limits.
- `CONSTRAINTS.md`, `AGENTS.md`: safety, publication and agent boundaries.
- Future detailed audit/build findings: `docs/development.md`.
- Future experiment records: `docs/evidence/YYYY-MM-DD-topic.md`.
- Future reusable code and regression tests: `scripts/` and `tests/`.

There is no implementation language or build recipe selected in this phase.
Use explicit paths and versioned citations. Example evidence wording:
`Upstream-reported runtime; not reproduced on the owner's handset.`
Follow upstream style and preserve licence notices if code reuse is approved.

## Current verification commands

Run from the repository root:

```sh
git status --short
git diff --cached --check
git ls-files
```

These are documentation/repository checks, not kernel or device tests.

## Acceptance criteria for the approved audit

- Inventory exact source, firmware, toolchain and proprietary input dependencies.
- Check licence notices and whether the documented UEFI/build inputs are public.
- Separate missing files, untested paths and placeholders from implemented code.
- Assess the ARM64e compatibility mechanism, CPU-rendered display path and the
  gaps between 26.6.2 and 27 without claiming universal instruction coverage.
- Record a reproducible build route or a concrete blocker; do not invent commands.
- Propose one bounded hardware experiment only after live model/layout checks,
  rollback prerequisites and a separate explicit write approval.

## Testing and approval boundaries

First review documentation links, exact revisions and publication contents.
New executable logic requires actual-code RED/GREEN tests before acceptance.
Host tests, a linked kernel, installed bytes and runtime remain separate results.
The owner approved this scope before planning. The audit is tracked in
`tasks/plan.md` and `tasks/todo.md`; any hardware-write experiment remains a
separate approval gate.

Open questions: compatible Apple build-host availability, complete upstream
dependencies, licence choice and exact current handset firmware/layout.

## Approved extension: metadata-only macOS runner preflight

Owner approval: 2026-12-02, including publishing and manually starting the
workflow. This does not authorize a kernel/firmware build or a device operation.

- Use the standard `xcode-27` ARM64 runner and select Xcode 27.1 through the
  job's `DEVELOPER_DIR`, without changing the runner's global Xcode selection.
- Trigger only with `workflow_dispatch`, with no user-provided inputs.
- Give the job only `contents: read`; pin checkout and do not retain credentials.
- Use a Python standard-library collector and `unittest` regression tests.
- Collect only OS/architecture, selected Xcode/SDK/compiler versions, numeric
  CPU/RAM/disk readings and allowlisted tool-presence booleans.
- Bound subprocess time/output and omit raw stderr, environment dumps, paths,
  hostnames and identifiers. Write only sanitized JSON and a job summary.
- Fail the core preflight for a wrong platform/Xcode, failed probe or malformed
  required reading. Report unavailable auxiliary tools and keep build clearance
  BLOCKED; successful metadata collection is not build/runtime acceptance.
- No package installation, firmware/IPSW/KDK download, upstream execution,
  build, secret access, device connection or binary artifact upload.

Verification: RED/GREEN collector tests, workflow lint and boundary checks,
then one real manual run tied to the published source commit. Record its ID,
conclusion and sanitized readings in dated evidence. Do not retry a failed run
without diagnosing the cause.

## Approved continuation: source-only build-input closure

Owner approval: 2026-12-02 (“procedi”), following the proposal to investigate
the iOS 26.6.2 recipe without downloading Apple material or touching the phone.
This is an investigation, not approval to implement or run a build pipeline.

- Trace the pinned preparation/build entry points, generated payload consumers
  and dependency installation paths. Keep the upstream checkout unchanged.
- Determine whether an existing, complete kernel-only mode avoids private iOS
  image data; otherwise describe the smallest real change and its required tests,
  without fake payloads, removed guards or a claim that the change already works.
- Separate public source pins, proprietary SDK/KDK inputs, firmware-only inputs
  and licensing/provenance gaps. Public source text and metadata may be read;
  no Apple binary, SDK/KDK, firmware or IPSW may be downloaded.
- Review the six known UEFI fixture failures at source level only; do not silently
  fix them, import third-party code or erase the earlier failing evidence.
- Deliver a source-linked dependency order and an explicit next experiment in
  `docs/development.md` and dated `docs/evidence/` records. Source inspection,
  host checks, future builds and runtime must remain distinct.
- No build/preparation/flash script execution, package installation, new Actions
  dispatch or device query/write belongs to this continuation.

## Approved implementation: kernel-only preparation, zero spending

Owner approval: 2026-12-02, including necessary device flashing if later required,
with an explicit **no spending** limit. The earlier read-only phase is historical.
Live model/layout, an identified validated artifact and a concrete rollback route
are still prerequisites to any write; none exists yet. No phone write is part
of this source-preparation implementation.

- Add an original, standard-library Python preparer requiring
  `--profile kernel-only`, `--port-source`, `--xnu-source` and `--output`.
  Inputs are clean local checkouts at the audited immutable revisions.
- Read the reviewed 59-patch series and apply it in a fresh, isolated output.
  Leave both input checkouts unchanged and never reuse/overwrite an output tree.
- Use one generated compile-time feature header to exclude the userspace seeder
  and exec-cache paths coherently. Do not generate a dummy payload, alter signing
  or trust decisions, drop board patches or modify the original bootstrap route.
- Emit an owned preparation receipt with pins, hashes and explicit build/device
  NOT_RUN/BLOCKED boundaries. Failure must not resemble a completed preparation.
- Test RED/GREEN with no network in the project suite, then exercise the preparer
  on actual pinned public XNU sources. Missing SDK/KDK production compilation
  remains BLOCKED, never replaced with an invented successful link.
- Public source retrieval and local host tests are authorized. Do not buy tools,
  use paid runners/services, acquire Apple binary inputs or dispatch new Actions
  jobs for this implementation. Keep third-party source/licences only in ignored
  local work areas; publish original code and reviewed evidence, not their trees.

## Approved continuation: work toward a flash candidate

Owner request, 2026-12-02: continue working until a package is ready to flash.
This approves continuing the dependency/build/package sequence already described
in `docs/development.md`, rather than stopping at each preparatory milestone.
The zero-spending limit and all privacy/recovery constraints remain in force.

- Resolve inputs, compile and inspect real artifacts in isolated work areas.
  Necessary free source/tool downloads and standard free public-repository
  runners are in scope; paid services, account purchases and paid runners are not.
- Retain exact revisions, upstream notices and actual failures. Do not execute
  unreviewed download/install/build scripts or import uncleared third-party code.
  Do not accept licence agreements or obtain credentials on the owner's behalf.
- Build independent components while other inputs are blocked. The standalone
  EFI loader needs no Apple SDK/KDK; the XNU link still requires verified inputs.
  `scripts/prepare-efi.py --profile kernel-only --port-source <pinned-port>
  --output <new-B2LXnuPkg>` stages only tracked, byte-verified EFI/shared sources,
  shares the kernel feature header and sets `b2l_userspace_bootstrap=0`.
  This does not disable all other storage-write paths or make a read-only boot.
- A kernel-only first-boot bundle is a prerequisite experiment, not an iOS 27
  installer. Do not silently substitute iOS 26 userspace or a kernel-only result
  for the requested iOS 27 outcome.
- Before calling a package flash-ready, verify its real kernel/EFI/firmware bytes,
  embedded-loader identity, profile/boot-argument agreement, container bounds,
  target layout/capacity and a usable recovery route. An untested archive is not
  ready merely because it has an Odin-looking filename.
- Firmware, proprietary inputs, generated images, identifiers and raw logs stay
  local and ignored, never in Git or public releases. Necessary hardware writes
  retain the previously stated live-identity/layout and rollback prerequisites.
- If an input genuinely requires owner action, record the exact missing item and
  continue independent work before reporting that blocker; never fabricate a
  completed build or package to satisfy the requested endpoint.

The KDK input check may use one manual `xcode-27` standard runner job in this
public repository. A fixed-size/SHA256-pinned mirror candidate may be downloaded
for inspection only: require a trusted Apple installer signature and the expected
26.5/25F71 layout before recognizing it as that input. A mirror digest alone is
not Apple authentication or licence clearance. Mount read-only, expand packages
without installing/running scripts, and unmount afterward. Publish only bounded
metadata/hashes, never package contents or binaries. No secrets, paid runner,
account sign-in, artifact upload, source build or phone access in this job.

After the first real job rejected the expected signature output, continue with
one diagnostic follow-up under the same zero-spending request: keep the exact
download pin and trust predicate, but retain sanitized status-word categories,
known-chain identities and phase booleans on failure. The original job's lost
native diagnostic must not be interpreted as either Apple authentication or
forgery. A local, hash-matched DMG/package may be inspected for certificate
metadata without executing/installing its contents. No trust relaxation, build,
licence acceptance, credentials or hardware operation is part of this follow-up.

The diagnostic run returned a successful native signature command and the exact
expected Apple chain, but a different Apple-specific status class. Correct the
parser's false-negative candidate by adding only the established exact
`Status: signed Apple Software` class, with unchanged chain/command-success gates
and explicit expired/unknown/duplicate-status negative tests. One post-fix native
validation may exercise that exact case; any other output still fails closed.
This corrects classification, not the trust or licensing requirement.

The post-fix job authenticated the installer but exposed a second fixture
assumption: its component payloads are relative to the signed `PackageInfo`
install location, not rooted under `Library/Developer/KDKs` inside `Payload`.
Support that explicit layout only when both the component identifier and exact
`/Library/Developer/KDKs/KDK_26.5_25F71.kdk` install location match. Keep XML reads
bounded and reject entities, unknown versions and escaped paths. One native
layout-validation run may follow the regression-tested correction, with the
same download pin, trust checks, free runner and no build/install capability.

## SDK provider metadata follow-up

The completed KDK inventory found no `libcc_kext.a`. Under the continuing
zero-spending request, inspect the already installed Xcode 27.1 macOS/iPhoneOS
SDKs in one separate, manual, free standard-runner job. Do not download/install
an SDK, accept licences, compile/link, upload binary artifacts or access a phone.
Reuse the verified host preflight and bounded native-command boundary. Publish
only selected SDK versions, relative provider paths, sizes/hashes, native archive
architectures and public-header presence. Text stubs and arm64e are not generic
ARM64 archive providers; architecture presence alone never grants ABI/link or
licence clearance. The historical metadata and KDK workflows remain unchanged.

## Clang kernel-runtime correction and metadata follow-up

The continuing zero-spending request covers one separate manual standard-runner
inventory of Clang's installed resource directory. `cc_kext` is compiler-rt
runtime support, **not corecrypto**; the earlier SDK/KDK absence findings cover
only their searched roots/names. Keep the existing port/XNU pins and `-lcc_kext`.

- Resolve `xcrun clang --print-resource-dir` only within the selected Xcode 27.1
  default toolchain. Inspect the exact macOS/iOS `libclang_rt.cc_kext*.a` names.
- Record relative paths, bounded sizes/hashes, native archive architectures and
  defined external symbols required by the pinned XNU profiling consumers.
  Probe `arm64` explicitly; `arm64e` is not a substitute.
- No staging, extraction, compile/link, download, install, licence acceptance,
  binary artifact upload, credentials or phone access belongs to this job.
- Required-symbol presence is metadata, not complete ABI/link/licence clearance.
  The original three workflows remain unchanged. Preserve failures and require
  RED/GREEN tests, workflow lint and a source-identified real result.

The first native inventory rejected its architecture list after all 88 tests
passed. The original error lost the exact rejected values. Official compiler-rt
rules show legitimate historical Darwin slices omitted by that classifier.
Recognize only the documented named slices, preserve the exact-arm64/symbol
gate, and retain bounded allowlisted failure observations. One native follow-up
may validate that regression-tested correction; unknown/duplicate lists still
reject and none of the build/staging/licence boundaries changes.

The corrected native inventory located both real archives and the four inspected
generic-arm64 symbols. Continue with one manual read-only member-header validation
using an original bounded FAT32/BSD-ar reader: inspect the selected slice entirely
in memory, check every object is Mach-O 64-bit `MH_OBJECT` / `ARM64_ALL`, bound
load commands and report only counts, a slice hash and six allowlisted profiling
object-presence booleans. Reject arm64e members even when container/native labels
say arm64. No files are extracted/staged, no archive data/member names exported,
and no full relocation, ABI, link or licence clearance is inferred.

## Private-output compilation continuation

Owner request, 2026-12-02: continue the experimental build for private use and do
not distribute the working image. Binary/input/raw-log non-publication is now
explicitly reaffirmed. Original tools and reviewed metadata remain public under
the earlier repository decision; no firmware, SDK/KDK, object, kernel or payload
is added to Git, Actions artifacts or releases.

- Continue with actual host cryptography checks and dependency generation, then
  one separate manual native compilation experiment on the same free standard
  public-repository runner. Historical metadata workflows remain unchanged.
- Keep all pinned source revisions, 59 patches, the kernel-only profile and the
  retained runtime link input. Stage only real inspected inputs, preserving notices.
- Download/authenticate/expand the already pinned KDK without installation or
  package-script execution. Merge only bounded, non-conflicting payload paths and
  contained relative symlinks; never overwrite a shared SDK.
- Stage libpthread/HFS/BearSSL with their explicit pinned sources and the selected
  installed SDK header; generate the DSL-embedded AvailabilityVersions tool;
  validate/stage the real Clang runtime; attempt XNU headers, generic-arm64
  iPhoneOS firehose and the standalone XNU `build` target with one job.
- Do not add blanket `-w`, remove assertions, suppress sanitizers, accept licence
  agreements, buy services, sign in, access secrets, upload binaries or access a
  phone. If the provisioned tools request an agreement, fail rather than accept.
- Capture command output only in the job's owned private working files. Publish
  fixed phase/exit categories, safe relative missing-header names and reviewed
  source/artifact hashes/counts, never raw build output.
- A free runner's files are ephemeral and are not a delivered flash package.
  Keep legal clearance unclaimed, iOS 27 userspace/runtime NOT_RUN and flash
  clearance BLOCKED even if a real baseline kernel eventually builds.

The first native experiment completed real source/provider/runtime staging, KDK
authentication/contained merge and XNU header export, then firehose failed on
`TargetConditionals.h`. Under the same private-compilation request, supply that
actual installed-SDK header through the already isolated kernel include root,
requiring byte identity with the staged providers' SDK copies. Keep `-nostdinc`,
all pins/target flags and no-export/no-phone boundaries unchanged. One
regression-tested native follow-up is authorized; the first failure is retained.

That follow-up compiled/inspected real generic-arm64 firehose and returned 0 from
the standalone XNU build command, but its artifact checker used a macOS filename
and installation root. Correct only the locator to the pinned iPhoneOS build
rule's canonical `TARGET/mach.development.b2l`; do not change targets or accept a
generic glob fallback. Distinguish make success from artifact-inspection failure.
One subsequent native validation may use the real pinned EFI Mach-O parser and
standalone inspector under fatal sanitizers against the actual artifact. Export
only bounded numeric metadata/hashes, not bytes, raw logs or a flashable image.

## Independent offline BOOT-container check

Before any real package is accepted, add a pure byte inspector independent of
the upstream pack command. Support only its audited Android v1/2048-byte-page,
empty-ramdisk/second/recovery, unpersonalized `B2LXNU02` profile. Require explicit
expected SHA256s for the Android component and plain ARM64 XNU payload; check
header fields, legacy image ID, padding, trailer bounds and complete file length.
An optional integer capacity is an offline comparison, not live target evidence.
Never return seed/identifier bytes, execute code, write files or grant flash
clearance. Synthetic fixtures test this inspector only; no fixture may be
packaged or described as a real kernel or phone image.

The iOS 27 continuation may identify public restore candidates and read bounded
Apple-CDN ZIP/BuildManifest metadata without fetching a complete IPSW or extracting
userspace. Keep this evidence separate from trusted full-input verification,
ABI changes and runtime. Preserve the baseline; do not relax old build/device
guards or adopt Qualcomm patches solely because external notes describe them.

The corrected native locator found real kernel bytes and a valid generic-ARM64
execute header, but the sanitized inspector aborted with signal 6. Before any
further full kernel retry, one separate manual free native sanitizer smoke may
diagnose clean startup and intentional ASan/UBSan failures with fixed metadata.
No SDK/KDK/third-party source downloads, kernel build, binary upload or phone
access in that diagnostic. Do not remove the production leak option or relax parser acceptance
based only on the suspected cause; record actual native observations first.

The native smoke has now measured the exact failure: `detect_leaks=1` aborts even
its clean path with an unsupported-option diagnostic. The same Apple executable
passes clean startup without that opt-in and its intentional ASan/UBSan faults
both abort with recognized diagnostics. One full native artifact-validation
follow-up may omit only the unavailable leak option, explicitly reporting leak
detection NOT RUN. Keep both sanitizer instruments, fatal recovery/halts, all
parser/source/target gates and no-export/no-phone boundaries unchanged.

## Owner steering: temporary encrypted GitHub delivery

The owner asked to do the work on GitHub and remove traces afterward. Deletion
cannot guarantee erasure of logs, caches, backups or external copies. The bounded
implementation may upload only a **previously encrypted** kernel artifact:

- Keep all old no-export workflows unchanged. A separate manual workflow accepts
  only an age post-quantum public recipient, never a private key or credential.
- First require the real baseline build, loader-parser acceptance and unchanged
  pinned inputs; recheck the selected kernel bytes/hash before encryption.
- Use a size/SHA256-pinned age 1.4.0 release with retained BSD/Go notices and
  `AGE_PQC_REQUIRED=YES`. No plugins, passphrases or home-made cryptography.
- Upload exactly `kernel.age`, not a directory, raw log, SDK/KDK or plaintext
  image. Pin upload-artifact; fail on missing file, retain one day, no overwrites.
- The private identity stays in an ignored owner-only directory on this PC.
  Download to a fresh owned output, authenticate completely and verify the
  expected plaintext hash/size/header before publishing a local kernel filename.
  Failed decryption may leave a partial file: it must never become an accepted
  kernel. Retain failure evidence privately.
- Remove only the new temporary encrypted artifact after verified receipt.
  Do not promise complete erasure or rewrite historical failures. No handset
  write, iOS 27 acceptance or spending follows from this transfer authorization.

## Owner-supplied stock reference and actual offline packaging

The owner identified the original currently installed firmware in the local
Downloads/Odin folder. Bounded read-only archive/component inspection is within
the continuing target/recovery work: retain the originals, verify complete
checksums, inspect only needed BOOT/recovery/vbmeta/S-Boot/PIT bytes, and never
execute/upload firmware or its bundled Odin/DLLs. Treat the installed-version
statement as owner-reported until live verification. An archive MD5 or expected
build string is not Samsung signature authentication.

The authenticated delivered kernel may be packaged offline with the verified
FD/loader/DTB and a fresh OS-generated seed. Independently check the real
container, component hashes, exact trailer and archive readback. A stock PIT
capacity calculation remains an **offline reference**, not live layout evidence.
Retain an explicit NOT-FLASH-CLEARED filename/status for transfer candidates.
Neither stock inputs nor a complete baseline package establish the requested
iOS 27 userspace/ABI/runtime, or authorize driver replacement/repartition.

## Next iOS 27 slice: actual files through bounded ranged reads

The continuing iOS 27 objective requires actual userspace input evidence beyond
BuildManifest. Use the already identified 27.2/24B119/iPhone12,1 Apple archive,
not an automatic latest-version selection. A separate manual standard free
public-repository job may inspect only its real SystemVersion.plist and launchd:

- Pin the reviewed ipsw 3.1.758 archive/executable/notice. Extract only its CLI
  and notice; never install completions/configuration or run setup scripts.
- Require its explicit remote **ranged** filesystem mode, exact anchored paths
  and fixed device. Unsupported ZIP/AEA/APFS layouts fail, never fall back to
  downloading/mounting a full image.
- First verify the fixed OS AEA-prefix hash and bounded metadata, then permit
  only the exact HTTPS public Apple FCS endpoint and canonical key identifier.
  Public restore-key material stays in owned private job files, never output or
  artifacts. This is not the owner's age identity, which remains only on the PC.
- Isolate tool configuration/home, retain strict TLS, bound command time and
  file outputs, and execute no extracted Apple program. Publish only allowlisted
  product/build/header/count/hash evidence. No artifacts, secrets, paid services,
  licence acceptance, disk-image mounts, device operations or kernel changes.
- Actual version/header checks do not prove complete archive integrity, an APFS
  seal, spawn/cache ABI compatibility, first-process execution or iOS 27 runtime.

The first native probe passed the fixed prefix but refused an actual Apple FCS
HTTP 301. Permit only one GET/301 redirect from the exact canonical
`wkms-public.apple.com` URL to `https://fcs-keys-pub-prod.cdn-apple.com` with the
identical path/key identifier. Refuse every other redirect, including archive
redirects, and require the exact accepted final-response URL. Record only the
host/hop count, never response material. Keep TLS, all pins and no-export
boundaries unchanged. One regression-tested native follow-up may exercise this
diagnosed correction; the failed run remains evidence, not an extraction result.

## Next slice: actual loader and launch-cache contracts

The successful two-file probe permits the next bounded input investigation under
the continuing iOS 27 objective. Extend only the fixed sparse selection with
`usr/lib/dyld` (8 MiB maximum) and `System/Library/xpc/launchd.plist` (4 MiB).
Keep the earlier plist/launchd hashes as exact reference gates, the fixed archive,
device, tool pins, redirect policy, child limits and zero-artifact workflow.

Inspect thin ARM64 Mach-O load-command bounds, file/VM segment spans, iOS build
version and fixed dylinker/libSystem identities without executing/disassembling
Apple code. Inspect the binary launch-cache's bounded structure/counts/hash,
without changing or publishing its jobs. Report code-signature presence only,
not authentication, shared-cache mapping, spawn layout or runtime compatibility.
Missing/unsupported files fail without a full-image fallback. This slice does
not enable bootstrap, change the baseline helper/model gates or prepare a root.

The first four-file native extraction returned 0 but cache-table validation
failed without retaining its rejected numeric fields. Add only bounded numeric
trailer/predicate observations and explicit partial checked metadata on failure.
Keep the 50,000-object ceiling and all other acceptance guards unchanged. One
native diagnostic may establish the actual cause; partial results remain FAILED
and never grant four-file, cache, ABI or flash acceptance.

After diagnosis measured 86,930 declared objects, the owner explicitly declined
the proposed 100,000-object / 500,000-visit expansion and selected **maintain the
current limits**. Retain the original 50,000-object / 100,000-visit / depth-32 /
4-MiB launch-cache budgets. No exception, bypass or unchanged-input native retry
is authorized by that decision. The actual launch-cache remains unaccepted;
independent source/ABI research is not complete root/cache or flash acceptance.

The owner subsequently asked to raise the limit imposed by our code, after
clarification that it was an arbitrary project parser budget rather than an
Apple/Samsung/format limit. Raise only the declared-object ceiling to **100,000**.
Keep the 100,000 traversal-visit, depth-32, 4-MiB, extraction/time, exact-input,
no-export and no-phone limits unchanged. Test a valid 86,930-object binary plist,
the exact new boundary, rejection above it and unchanged traversal limits.
One native four-file validation may follow publication of this tested change;
the earlier failures and owner decisions remain historical evidence.

## Shared-cache geometry continuation

Following the owner's request to continue, inspect only the main ARM64e shared
cache's first **64 KiB** from the fixed 27.2/24B119 SystemOS image. Keep the
existing four-file probe and launch-cache budgets unchanged. Use reviewed pinned
AEA/APFS readers, explicit ranged reads and physical regular-file paths only.
No whole-cache/image download, mount, Apple-program execution or binary/key export.
Bound sparse network reads to **256 MiB / 1024 requests** and each range to 4 MiB.
These are acquisition budgets, not claimed format limits.

The original inspector may report bounded header/mapping counts, hashes, numeric
shared-region/slide extents and their fit against the pinned six-GiB XNU baseline.
Do not infer authentication of unread data, all subcache mappings, signature,
spawn ABI, runtime or flash clearance. Pin any needed free Go toolchain/source
inputs, retain notices and isolate tool/module caches. A separate manual standard
public-only native job may build/run only this research helper and tests, with
no artifacts, credentials, paid services or handset operations.

## Measured B2L-only shared-region derivative

The successful native prefix probe measured a required 7,106,510,848-byte
cache/slide span, which the current six-GiB region cannot contain. Prepare an
explicit **kernel-only-ios27-geometry** derivative with a seven-GiB ARM64 shared
region only under `ARM64_BOARD_CONFIG_B2L`; keep the original preparer/profile
and six-GiB non-B2L path unchanged. Preserve all 59 patches, input pins, bootstrap
exclusion, runtime link/target/sanitizer flags and map-range checks.

Require the reviewed actual evidence/prefix identity, exact source anchors,
fresh owned output and an explicit derivative receipt. Exercise real pinned
source preparation and C preprocessor/compile-time checks for both board modes
before one separate no-export native kernel build. This changes virtual geometry,
not physical RAM, root data, signing policy, spawn ABI or the handset.

The owner also authorized working on GitHub without encrypting publishable
outputs. Do not promise repository deletion erases copies/caches. Firmware,
proprietary dependencies and secrets remain excluded from Git/releases, and
input-use/redistribution rights are not inferred from that steering. No extra
spending, driver change or unverified handset write is authorized.

## Cache-family metadata before process-ABI adaptation

The measured main header declares 79 subcaches. Extend the sparse investigation
in a separate mode to verify their physical regular-file identities, UUID
membership, bounded mapping/slide-info metadata and seven-GiB virtual fit.
Read at most 64 KiB of each cache header, a bounded referenced family table
(at most 64 KiB, currently 4,424 bytes) and fixed-size slide-info prefixes;
retain the 256-MiB / 1024-request / 4-MiB range acquisition budgets.
Do not copy cache bodies, export raw headers/code/keys, execute Apple programs
or modify kernel spawn structures based solely on another project's offsets.
Report only bounded numeric/count/hash metadata and distinguish all-header
checks from unread-payload, signature, ABI and runtime validation.

The owner explicitly reaffirmed continuing through a flash on the handset.
This is conditional write authorization for the requested experimental iOS 27
outcome, not a request to flash the existing kernel-only prerequisite. Live
target/model/SWREV/layout, complete matched image validation and a concrete
working restoration route remain required before any partition write. Do not
silently replace drivers, infer those facts from USB VID/PID or the offline
stock set, or present the current geometry-only kernel as the final system.

## Bounded actual spawn-function observations

The next process-ABI slice uses the same fixed 24B119 SystemOS input and verified
79-member family, in a separate opt-in mode. Retain all sparse HTTP budgets.
Use original VM-to-member translation rather than modifying upstream reader
internals. Select only `/usr/lib/system/libsystem_kernel.dylib`, through a
bounded physical main-file image table (at most 8192 entries).

Require bounded ARM64e dylib load commands, matching install identity,
file-backed executable `__text`, `__LINKEDIT`, export metadata (at most 1 MiB)
and explicit `LC_FUNCTION_STARTS` (at most 1 MiB). Resolve only fixed spawn
symbols; refuse reexports, resolvers, missing/ambiguous symbols, interior
function addresses and functions larger than 4096 bytes. No instruction-scan
fallback, dependency traversal, Apple execution or source-library patching.

Selected function bodies remain in process memory only. Publish hashes,
lengths and bounded numeric scalar memory-operand/move-wide observations,
never function bytes, disassembly or key material. Such observations do not
alone establish control flow, new-field semantics, ABI compatibility, first
process execution or flash clearance. Keep the existing prefix/family modes,
kernel, loader and handset unchanged. Require original RED/GREEN boundary tests,
regressions and one diagnosed native no-export experiment before adapting XNU.

The first native run observed all seven functions and a changed security-setter
store width/offset. The next bounded refinement may enumerate only exports
beginning `_posix_spawnattr_set` in that same libsystem image. Limit the traversed
prefix subtree to 8192 nodes / 128-byte names, at most 96 setters, 4096 bytes per
function and 128 KiB aggregate function reads. Keep every HTTP/image/family
budget and no-export/no-execution/no-phone boundary unchanged.

Recognize only a fully checked eight-instruction null-guard / argument-store /
return leaf pattern, with both null paths returning EINVAL. Publish derived
argument-index/offset/width facts only for exact matches. Unsupported bodies
remain explicitly unclassified, not guessed successful translations. Verify
the branch pattern against an original native assembler control first.
The security setter and unknown-field meanings remain separate requirements;
never infer permission to ignore a field from an unclassified setter.

After the native catalog identified task-security-policy and sanitizer APIs,
one separate manual free runner may inspect fixed candidate spawn headers in
the already installed Xcode 27.1 macOS/iPhoneOS SDKs. Bound each header to
128 KiB and require contained regular files. Publish only candidate presence,
size/hash, fixed-token presence, directly declared scalar field widths and
bounded literal policy-constant metadata. Do not copy headers, run an Apple
program, install/download an SDK, infer absent declarations as permission to
drop fields, modify SDK/kernel files or operate the handset.

The fixed SDK search found no selected private definitions. A separate bounded
native control may compile an original freestanding C implementation of the
legacy security-shim flag transformation, writing a 32-bit field at the
measured offset. Compare its entire function-text digest with the already
retained actual 60-byte 24B119 wrapper. Do not execute/link either function or
copy Apple code; exact byte equivalence is a strict experiment result, not a
modern-kernel policy proof. A mismatch remains FAILED with only numeric/hash
observations and no automatic retry or weakened comparison.

The original control now matches all 60 actual wrapper bytes. Implement a
separate **kernel-only-ios27-spawn-guarded** source/build experiment on top of
the unchanged seven-GiB derivative. Only B2L 64-bit attributes of size 0x100
use the measured 0xc8-byte prefix translation. Preserve the normal old 0xf8
path and the original 32-bit/non-B2L path and copy-in errors; refuse unknown
64-bit sizes in this new experimental profile.

Translate only the measured common prefix, known legacy security-option bits
and five shifted resource-limit fields. Refuse nonzero sanitizer selection,
unknown security/option bits and a changed old reserved/coalition sentinel,
rather than claiming those modern features are implemented. Keep extension
pointers in the separate descriptor path. Include compile-time old-layout
assertions and original host C error/boundary tests before touching real
prepared source or attempting a separate native build. Preserve all pins,
59 patches, bootstrap exclusion, target/link/sanitizer settings and the
original two preparers/profiles. This is not a full modern-policy ABI, userspace,
root, flash-ready image or permission to write an incomplete package.

## Explicit local AppOS input slice

The measured AppOS member is 16 MiB, ZIP-DEFLATED rather than STORED. Acquire
only that fixed component in a separate local input experiment, not as a
fallback in the existing sparse SystemOS reader. Pin its path, directory offset,
compressed/logical lengths and retained manifest SHA384. Retain the original
24-request / 16-MiB aggregate / 8-MiB individual ZIP-range budgets, exact HTTPS
206 validation, no redirects/proxies and no full-archive request.

Stream bounded DEFLATE output into a fresh private partial file, require exact
length, ZIP CRC and complete SHA384 before accepting its filename. Keep the
component local/ignored, never in Git, releases or Actions artifacts. Do not
mount/execute it, infer a populated root, or raise other acquisition budgets.

The owner approved checking only local fixed-volume capacity/format and
creating a fresh private workspace on another suitable volume. D: was selected
with about 250 GB free and a verified owner-only ACL. No personal/existing files
were read/deleted and no volume formatted. Keep private workspace paths and
ownership records out of Git/public metadata.

The next separate local **complete-input** stage may acquire the exact two
STORED OS/SystemOS AEA members for the eventual root build into that authorized
workspace. Pin member identities, offsets, lengths and manifest SHA384; bind
body requests to those two spans, at most 8 MiB each, with total bytes/request
counts derived from their fixed sizes. Metadata lookup retains the old bounded
reader. This is not a budget increase/fallback in any sparse probe.
Require full CRC/SHA384 and independent disk readback before accepted filenames.
Copy the already verified small AppOS locally rather than downloading it again.
Refuse existing output batches; preserve partials on failure without automatic
retry. No decryption, mount, Apple execution, phone write, large Actions upload
or paid storage/service is authorized by this input stage.

The owner clarified that the existing AI/client plan and connection are already
accounted for. Continue over that connection with **no additional spending** on
tools, subscriptions, runner/storage services or purchases. D: is existing local
capacity, not a purchase. Unverified paid/large-artifact delivery paths remain
blocked; this clarification does not authorize them.

The first full OS ciphertext transfer passed the ZIP CRC and exact length but
failed comparison with the manifest's `Digest`; independent disk readback and
the pinned OS prefix agree with the transfer. Keep the failed batch/partial,
unchanged expected digest and all acceptance checks. Do not redownload it or
freeze its observed ciphertext hash as a replacement reference.

A separate read-only-input diagnostic may use the same pinned ipsw source/
version's hash-pinned Linux x86_64 release, privately staged without installation,
to authenticate/decrypt this retained AEA and test the digest domain. Verify
the canonical FCS URL from the pinned prefix; fetch only its exact approved
one-hop key and pass explicit local PEM bytes, with embedded/online-key fallback
excluded. Keep key material/logs private; never print `--key`/`--fcs-key` output.
Use isolated configuration/home/temp, a fresh owned output, a 64-GiB per-file
diagnostic ceiling and bounded execution time. No mount, Apple-program execution,
root/module/driver change, phone operation or public binary upload. The manifest
domain remains UNVERIFIED until complete authenticated plaintext hashing proves
or rejects the hypothesis; a mismatch stays FAILED.

The completed OS diagnostic measured that its unchanged manifest reference is
the authenticated plaintext SHA384. Keep that evidence separate from SystemOS,
whose domain remains unverified. The next local layer may reuse retained OS
without another download and acquire/decrypt SystemOS once with the same exact
FCS, tool, private-output and bounded-execution rules. Require ciphertext
length/ZIP CRC/independent identity readback and pinned-decoder success bound to
that input and the complete plaintext SHA384 before accepting a component name.
An observed ciphertext hash is identity evidence, never a new manifest reference.
Default raw-only collection must refuse AEA before network/output; pending
ciphertext, unsuccessful decryption or a plaintext mismatch cannot yield a
ready-input batch. No filesystem mount, privilege escalation, cloud upload or
handset operation is added by this layer.

## Complete local APFS inventory before root copying

The three accepted plaintext components may now be traversed read-only through
the already pinned go-apfs reader, without mounting or modifying them. Use a
separate original local helper, not a budget increase or library patch in any
sparse remote probe. Keep exact source/module pins and notices; a privately
staged official Go 1.27.4 Linux toolchain may build this helper without global
installation, telemetry, inherited credentials or dependency setup scripts.

Bound each traversal to 750,000 entries, depth 64, 4096-byte paths/link targets,
255-byte individual names, 16-GiB individual logical files and 64-GiB aggregate
unique regular-file data and 128 MiB of private JSONL inventory output. These are
explicit local inventory budgets, not format
or hardware limits. Detect directory cycles/aliases, contradictory inode types,
duplicate child names and unsupported nodes. Keep path/inode/link inventories
private; publish only counts, lengths, hashes and explicit capability gaps.

Measure regular-file/hardlink/symlink footprints from physical entries. The
reader's public File API does not expose complete ownership/xattr metadata;
record that limitation rather than claiming copy fidelity or copying with guessed
metadata. No root image, HFS mount/creation, Apple-program execution, privileged
operation, cloud binary upload or phone write belongs to this inventory slice.

The initial 250,000-entry inventory budget refused OS. A separate read-only
volume diagnostic observed 487,998 declared objects, including 258,298
directories. On 2026-12-03 the owner explicitly approved **750,000 elements**.
Change only that entry ceiling; keep every depth/name/path/link/file/unique-byte/
output/time/readback/cycle/type/privacy gate unchanged. Require exact-boundary
and next-entry refusal tests. Preserve the failed OS partial and completed
SystemOS/AppOS inventories; use a fresh output for one OS-only continuation,
without downloading/decrypting images again or touching the handset.

## Local host formatter fixture, not an iOS root or phone format

The measured complete inventories permit the next isolated host-tool check.
The official Ubuntu noble hfsprogs 540.1.linux3-5build3 amd64 package is pinned
to 166,708 bytes / SHA256
`21aab68916cdba913b8571f1d83285f958878d2378255ee87a225575b917b77f`,
matching both the existing APT metadata and official HTTPS download page.
Only the two host binaries and full copyright notice were privately extracted;
no package/maintainer script or system installation is allowed.

After original bounded-inspector RED/GREEN tests, one fixture may format only
a freshly exclusively created **64-MiB regular file** in a new owned private
directory, never a device, existing volume, Apple input or path supplied by image
metadata. Reverify the workspace ACL and target's regular/no-symlink identity,
length and containment. Use exact source-reviewed `-s` / internal-journal options,
isolated environment, bounded runtime/private logs and no elevation/mount.
Read-only fsck must leave the entire fixture hash unchanged.

Inspect primary/alternate HFSX headers, raw geometry, binary catalog comparison
and in-volume journal-info/data bounds independently. The pinned Apple newfs
source sets `kJIJournalNeedInitMask` and zeroes a fresh internal journal; report
that state honestly rather than treating it as an initialized clean journal or
clearing flags to obtain acceptance. This original blank filesystem is not a
populated iOS root, image-copy proof or flash candidate. No actual Apple userspace
is copied/executed and no handset, driver or global configuration is changed.

## Read-only typed inode metadata sampling

The pinned go-apfs legacy public record APIs expose typed inode owner/group/mode/
flags fields absent from its modern File interface. A separate original helper
may sample at most eight explicitly selected physical inode IDs per accepted
component, with at most 256 records, 64 attributes and 1 MiB embedded attribute
data per inode. Hash embedded values rather than exporting their bytes; report
stream-backed attributes as unread, preserve raw flags and unknown record-type
observations without claiming conversion or dropping them.

Use the unmodified pinned module and existing isolated tool/cache environment.
Run original typed-record/error fixtures before a bounded actual probe. Read
only accepted image files; private ID-to-path selections come from reverified
inventories, never arbitrary host paths. Do not copy/apply metadata to the host,
run an extracted program, infer unsupported protection semantics, or claim
every-file/xattr/copy fidelity from this bounded sample.

The measured OS sample contains exactly two unread ResourceFork streams (1552
and 263751 bytes). A separate read-only stream helper may retrieve only these
two values into fresh private partial files: at most 1 MiB per stream / 256
extents, contiguous logical coverage, checked in-image physical ranges and no
overlaps, sparse/unknown-flag/encrypted fallback. Use only the same unmodified
public record APIs, original boundary/error tests and immutable source images.
Require independent complete output hash/length readback before recording value
acceptance. This changes no inventory/metadata-sample budget and does not apply
attributes, decompress/execute their data, populate a root or authorize flashing.

## Private HFS verifier error-unwind repair

The sanitized candidate's journal refusal leaked local allocation vectors because
its `require` longjmps past success-only frees. Stage a fresh private derivative
from the unchanged `a220c95...` source, retaining GPL notices and all failed
builds/fixtures. A hash-pinned original transformer may add per-check allocation
ownership, including realloc failure preservation and cleanup after longjmp.
Preserve every original `require` predicate and rejection string verbatim.

Require original malloc/calloc/realloc/failure/overflow/longjmp controls with fatal
ASan/UBSan and LSan, plus unchanged-data filesystem regressions at multiple error
stages and a legitimate positive inert filesystem. Journal need-init must still
refuse without a sanitizer error. Do not initialize a journal, clear flags, turn
off leak detection, modify Apple inputs or operate the handset in this repair.

After that repair passes, a separate copy smoke may use only a fresh duplicate
of the genuine unjournaled inert positive control, an original bounded payload
and fresh private output names. Run source-reviewed add/extract and read-only
verification with all sanitizers enabled; require exact payload readback and
independent read-only fsck with unchanged post-write image hash. This exercises
host copying only, not journal initialization, Apple-data copying, metadata-class
fidelity, a populated iOS root or any phone operation.

The owner subsequently asked to skip that copy smoke. It remains NOT RUN,
not PASS, and supplies no copying/flash clearance. Preserve existing tests,
sanitizer settings and all complete-package/write gates; continue independent
N104/profile investigation rather than silently accepting the untested copier.

The independent N104 slice may privately acquire only the metadata-pinned
45,289-byte `Firmware/all_flash/DeviceTree.n104ap.im4p` member from the fixed
24B119 restore. Reuse unchanged bounded ZIP ranges and exact method/offset/CRC/
compressed/logical-size/reference checks. Require the unchanged manifest SHA384
and complete disk readback before accepting its name; a mismatched reference
domain stays failed, not replaced with the observed hash. This small standalone
input stage neither raises other acquisition budgets nor changes any Samsung
hardware node, loader/helper profile or flash gate.

Once the complete IM4P reference matches, one local source-reviewed ipsw `dtree`
decode may run with isolated config/home/temp, no remote/key/OTA fallback,
60-second native timeout, disabled cores, 2-GiB address-space and 8-MiB per-file
limits. Keep its full JSON/tree/logs private. Validate resulting shape/depth/node/
property budgets before publishing only fixed software-presentation properties
from the root/product nodes. This is inspection, not executing Apple code,
verifying an Image4 signature or replacing Samsung hardware/security nodes.

## N104 source integration and read-only diagnostic

Stage a fresh derivative of the pinned DeviceTree source using a shared original
profile header: measured iPhone12,1/N104/iPhone 11, subtype1792 and scale2. Preserve
Samsung compatibles, CPU/storage/framebuffer geometry, security/trust properties
and all existing capacity/input guards. Keep current sRGB CPU transport and
GLES2 fallbacks; retain observed source P3 only as separate metadata, not a new
verified display capability. This is a source/host-build experiment, not full boot.

The legacy SystemAppMigrator helper remains at its old exact model/build gate:
its private 24B119 ABI is not verified. Do not retarget it by string replacement.
Prepare a separate original read-only diagnostic using public Foundation/sysctl,
bounded strings and exact owner/model/version/build plus unique explicit boot
tokens, including `b2l_ios27_diagnostics=1`. It must not invoke native migration,
write preferences/activation records, enable bootstrap automatically or run on
the phone at this stage. Native Objective-C compilation remains separate from
host C guard and real DeviceTree builder tests.

A separate manual public `xcode-27` standard-runner job may compile the owned
diagnostic against provisioned Xcode 27.1/iPhoneOS, target arm64e iOS 27.0,
ad-hoc sign/verify it and inspect actual Mach-O load commands/PAC ABI bits.
Keep stdout/stderr binaries and SDK material private to that ephemeral runner;
publish only reviewed command status and original binary/source hashes/header
metadata. No artifacts, extra services, licence acceptance, Apple input download,
program execution or phone operation. A build is not runtime/ABI acceptance.

## Complete root namespace composition

Under the continuing complete-system request, the next root-assembly slice may
consume only the three completed, independently rehashed private APFS inventories.
Compose OS as the base and SystemOS/AppOS under
`/private/preboot/Cryptexes/OS` and `/private/preboot/Cryptexes/App`. Plan missing
cryptex fallback entries using image-local symlink resolution; preserve every
existing OS counterpart, including broken terminal symlinks. Never resolve a
firmware path against the host filesystem or overwrite a conflicting mount tree.

Keep the 750,000-entry, depth-64, 4096-byte path/link, 255-byte name,
16-GiB file and 64-GiB unique-payload bounds. Each input and the fresh private
JSONL plan remains bounded to 128 MiB. Scope hardlink identities to their source
component; adding fallback aliases must not duplicate the logical payload.
Reject contradictory inode records, physical parents that are not directories,
escaped/cyclic image links and unsupported kinds. New required directories
without measured metadata are explicit unresolved actions, never guessed owners.

This writes only an original private namespace plan and a reviewed count/hash
receipt, not Apple contents, an HFS image or Setup/activation preferences.
Ownership/xattrs, ordinary-data readback, copier acceptance, journal handling,
bootstrap compatibility and flash clearance remain open. The deferred optional
copy smoke stays NOT RUN. Preserve original inventories/images/failure records;
no repeated APFS traversal, image download, mount, journal-flag modification,
cloud transfer, new spending or phone operation belongs to this slice.

## Private ordinary-data export for root assembly

The completed namespace plan may drive a separate ordinary-data export from
the same three authenticated local APFS inputs. Use only the unchanged pinned
go-apfs Reader, which returns decompressed logical data, and the isolated
official Go toolchain/module pins/notices. No new IPSW/image download or library
patch is required. Reverify complete source-image references before execution.

Select only canonical regular-file (component, inode) identities from the exact
hash-bound plan; do not turn firmware names into host filesystem paths.
Keep 750,000 records, 16-GiB files, 64-GiB total data, 128-MiB plan/index and
bounded one-MiB reads, with at most 3600 seconds for native export. Reject
duplicate identities, changed type/size, short/failed reads, short writes,
out-of-range data or output/index errors. Preserve zero-length files and hash
each file plus the aggregate stream. Create only fresh private partial blob/
index files; never overwrite/reuse an output or operate on a device.

First compare the fixed first-process input files with their previously measured
native-probe hashes; a mismatch is a retained failure, not a new reference.
Only after native export and independent complete disk/index/per-file hash
readback may the blob/index acquire accepted local names. Keep decoded ordinary
data, identifiers and raw logs private. Input file identities must remain
unchanged. This is a content store, not an HFS root or all-metadata/copy proof.
No APFS compression xattr is applied to decoded contents. Numeric ownership/
flags/xattr conversion, the deferred optional HFS copy smoke, real journal
handling, full bootstrap and every matched-package/write gate stay separate.
No mount, Apple-program execution, journal-flag modification, cloud binary
transfer, additional spending or handset operation is added.

## Whole-input numeric inode stat sidecar

The verified ordinary-data store permits a separate read-only numeric metadata
sidecar, keyed by source component and inode, for all identities in the three
completed inventories. Preserve the existing eight-ID sampler and its limits
unchanged. This new batch has at most 750,000 unique requests and 128-MiB request/
table files, with no firmware path materialized on the host.

Record lookups also return directory children and hardlink sibling references:
bound these separately to the exact child/path counts already established by
that physical inventory. Independently retain the 256 **non-namespace** record,
64-attribute and 1-MiB embedded-attribute bounds. Check every object identity,
inode type and physical child/link count. The measured OS has eight inodes with
over 250 regular paths, reaching 6131; do not silently drop those references or
increase the old sampler's cap to accommodate this separate whole-input adapter.
Export exact numeric UID/GID/mode/flags/protection class, parent/private IDs, four
raw nanosecond times, write generation, raw data-stream descriptors and bounded
32-byte FinderInfo. Preserve xfield/record type observations and flags; duplicate
xfield types or malformed FinderInfo/data-stream values fail. Other xfield
semantics remain unconverted. Do not truncate timestamps through float64.

Use the unchanged pinned typed record API and a versioned columnar JSONL header.
Each separately opened image may have its own bounded 256-node public-API cache;
never share a physical-block-address cache across source images.
Attribute values and other extended-field values are explicitly not exported or
converted by this sidecar; their counts/types and outstanding gaps must remain
visible. This is not a full metadata interchange format or HFS conversion.
Only fresh private partial output is allowed; native success, complete independent
table/request reconciliation and unchanged source hashes are required for an
accepted local name. Bound native execution to 3600 seconds, retain failures, and
leave all original inventories, data-store files, images, journal flags and the
handset unchanged. No repeated content export, mount, network, installer, extra
spending, preference mutation or HFS/flash clearance belongs to this slice.

After the first whole-stat refusal, one separately recorded diagnostic may
reselect only its exact failed request from the unchanged hash-bound request
file. Add fixed 16-bin record-type counts to failure output without changing
any projection guard. Run this one-request observation with a 60-second native
timeout, unchanged private-output/source-hash rules, and no accepted table name.
An expected refusal plus counters is diagnosis, not retry/metadata acceptance.

## Separate file-data integrity descriptor projection

The measured refusal is 8,029 FILE_INFO records, not an excess of inode/xattr
metadata. Keep the existing v1 projection, sampler and every existing test
unchanged. A distinct explicit profile may classify only FILE_INFO subtype 1
(file-data hash descriptors) before calling that same v1 projection for all
remaining records. Unknown subtypes and malformed descriptors still refuse.

Bound this separate class to 65,536 descriptors per inode (720,896 serialized
key/scalar-value bytes), additionally bounded by source image blocks and the
inventoried file size. Require 4096-byte container blocks, exact object identity,
positive in-image physical block spans, no overlap, supported consistent hash
sizes and an aggregate hashed length no larger than the rounded file size.
Read the pinned API's fixed descriptors only; its absent variable hash bytes
remain explicitly unexported/unverified. This profile does not validate APFS
hashes/seals, convert protection semantics or increase the 256-record budget for
the remaining non-namespace metadata.

Test descriptor bounds/unknown subtypes/overlaps and preserved v1 refusals before
a one-inode control and a fresh tail-only run. Derive tail requests and exact file
sizes from the original hash-bound request/inventory files. Preserve and reuse
the independently reconciled failed prefix without repeating those APFS reads;
any combined receipt must identify both parts and their distinct validation.
Keep the 128-MiB table, source rehash, no-overwrite, execution/privacy and no-phone
rules. Neither partial part nor native success alone accepts a complete table.

The first v2 one-inode control refused descriptor validation before any tail
run. A separate 60-second one-request diagnostic may retain only the rejected
subtype, declared length/hash size and two in-image span booleans. Keep every
descriptor predicate and original failure string unchanged; no address, digest
bytes, metadata acceptance or automatic tail retry is added by this diagnostic.

## Explicit logical-byte FILE_INFO control

The measured v2 refusal and the pinned `seal.c` source justify testing a separate
`--file-info-ranges` profile, not silently changing the physical-address v2
profile. Retain v1/v2 code, tests, budgets and failed outputs. In this new profile
the low key bits are a **file-relative byte offset** and only `hashed_len` is
multiplied by 4096. Require aligned, non-overlapping, gap-free subtype-1 ranges
covering exactly the rounded inventoried file size, with the same 65,536-record
and supported consistent hash-size bounds.

For inodes with such descriptors require a plain uncompressed, unencrypted
regular data stream whose size matches the inventory, a measured private ID and
a separate Fext mapping. Bound that mapping to 256 extents; require exact private
identity, zero unknown flags, positive in-image physical spans, no physical
overlap and contiguous exact rounded-file coverage. Sparse, compressed,
encrypted, partial and unrecognized representations still refuse. All remaining
records go through the unchanged v1 projection with its original limits.

First prove the unit distinction and all boundaries with RED/GREEN tests, then
one actual inode under a 60-second timeout, plus independent numeric readback
and full source hashes. Only a successful control may precede the already
specified tail-only run in a fresh batch. Keep the 128-MiB outputs, source and
prefix preservation, privacy and no-phone rules. Emit an explicit v3 schema;
geometry/Fext agreement does not export digest bytes or verify any APFS seal.

## Conversion-demand audit of accepted numeric rows

Before deciding HFS flag/time/xfield policies or value-export requests, inspect
only the accepted hash-bound numeric collection, not the APFS prefix again.
An original streaming audit may retain aggregate component/kind/xattr counts,
bounded raw flag/protection/type histograms, set-bit frequencies and raw-time
precision/range observations. Keep exact integer parsing, 750,000 rows,
128-MiB input and 64-KiB line bounds; limit each histogram to 1,024 distinct
values. Detect duplicate identities and malformed/inconsistent rows.

The HFS 8-bit owner/8-bit admin storage mask and classic 1904-second date range
are structural observations, not permission to discard bits/subseconds or adopt
a conversion mode. Expose unsupported bits explicitly. Keep identifiers,
FinderInfo and original timestamps private. Require original RED/GREEN tests and
full input-hash/readback before a sanitized count-only receipt. This audit applies
no metadata, reads no Apple data file and grants no HFS/flash clearance.

## Attribute-name and storage-descriptor catalog

Derive requests only for the 217,095 xattr-bearing identities in the accepted
numeric table, joined to unchanged original namespace requests/inventories.
Require original component/inode/kind/child/path counts and exact xattr/stream/
compression/ResourceFork counts. These rows have no FILE_INFO records; refuse
any newly observed integrity record rather than widening a projection budget.

Use the unchanged v1 stat projection and typed APIs in a separate original
read-only catalog helper. Retain all sampler/stat budgets, source pins, isolated
cache/tool settings and privacy rules. Export names, flags, lengths, embedded
SHA256s and raw stream IDs/data-stream scalars into private JSONL, not host paths
or attribute values. Embedded decmpfs may expose only its validated fixed
16-byte header's type/size scalars; require the declared logical size to match
the inventory. Symlink embedded values may expose only a bounded target
hash/length using the pinned reader's single-trailing-NUL rule, to cross-check
against the completed inventory. Unknown valid names remain present, not dropped.

Keep 750,000 requests, 128-MiB request/output, 64-KiB output lines, 3600-second
native execution, fresh partial names and full image/output readback. Inspect
no stream contents in this slice. Acceptance requires every request/count and
embedded symlink reference to reconcile, with source hashes unchanged.
An accepted descriptor catalog is not full-value export, compression conversion,
resource-fork disposal permission, metadata application or copier/journal/flash
clearance. Preserve previous accepted files and all failures.

## Small stream-backed decmpfs values

The accepted catalog measures exactly 1,771 unread decmpfs streams, all at most
2,065 bytes. A separate local batch may recover only those raw values, selecting
component/inode/stream ID/size from that unchanged catalog and logical size from
the accepted content index. Reuse `copyBoundedStream` unchanged: one MiB per
stream, 256 extents, contiguous logical coverage, positive in-image physical
ranges, no overlap, unknown extent flags or encryption.

Bound the batch separately to 4,096 unique inode requests, 8-MiB request/index
files and 16-MiB aggregate raw values. Require exact decmpfs name, zero declared
stream crypto, regular accepted inputs, 4096-byte container blocks and exact
stream identities in filesystem/Fext extent records. Refuse unknown record
classes rather than discarding them. Preserve all old sampler/stream tests.

Retain full raw values privately in a fresh partial blob plus versioned index.
Validate only the fixed compression header's magic and logical size; record the
type without claiming codec or HFS conversion support. Require per-value and
aggregate independent disk/hash/header/catalog reconciliation, full source
rehashing and no overwrite before accepted names. Keep 3600-second native
timeout, isolated environment, disabled cores and no-phone/no-mount/no-spending
rules. No ResourceFork or ordinary-data stream is selected; the large-fork
one-MiB refusal remains intact. Full values in this small class are not full
xattr/HFS fidelity or permission to strip compression/forks.

## Owner-approved separate full ResourceFork preservation

On 2026-12-03 the owner selected the separate-profile option after the catalog
measured 39,031 ResourceForks / 4,670,085,748 bytes, 765 above one MiB and a
256,771,285-byte maximum. This explicitly approves **512 MiB per fork / 8 GiB
aggregate** for a new raw-value preservation profile, not a raised limit or
chunking bypass in `copyBoundedStream`.

Select only exact ResourceFork component/inode/stream/size/zero-crypto facts from
the unchanged accepted catalog. Retain 750,000 request, 128-MiB request/index,
64-KiB line and 256-extent limits; require complete contiguous logical coverage,
positive in-image physical ranges, no overlaps, unknown record/extent classes
or encryption, and unchanged source images. Copy raw bytes with buffers no
larger than one MiB, without interpreting a fork as disposable compressed data.

Build a separate explicit-profile executable, preserving all old helper files,
guards and tests. Require RED/GREEN exact/next per-value and aggregate controls,
bounded-read/short-read/error/geometry controls and a detected mutation before
one 3600-second native batch. Create only fresh private partial blob/index files;
independently reconcile every catalog/request identity, range, length and
per-value/aggregate hash plus complete source-image hashes before accepted names.
Keep isolated tools/caches, source pins/licences, output ACL and no-phone/no-mount/
no-install/no-additional-spending rules. Preserving raw forks applies no HFS
metadata, changes no journal flag and grants no copier/bootstrap/flash clearance.

After the full-fork batch's first SystemOS refusal, one separately recorded
60-second observation may reselect only that exact request from the unchanged
original file. Preserve every lookup/extent predicate and old failure string;
add only a lookup-error boolean, record count, fixed 16-bin record-type counts
and Fext-tree-presence boolean to failure output. Keep all source/output/privacy
checks and no accepted filenames. Preserve/reuse the independently reconciled
36,597-value OS prefix; any future continuation is tail-only. No metadata budget
increase or unchanged-input full-batch retry follows from this diagnosis.

The diagnosis measured 2,067 FILE_INFO records, no filesystem extents, a successful
filesystem lookup and a present Fext tree. Correct only the namespace choice:
when Fext is present, query that tree directly, matching the pinned modern Reader.
Require a nonempty, at-most-256-entry, exact-private-ID/known-flags mapping; a
failed/empty/foreign/over-budget Fext result must not fall back to another tree.
When Fext is absent, keep the original filesystem-record and copy guards.

Test that the unrelated filesystem tree is not queried on the Fext path and
that all error/count/identity/crypto/geometry refusals remain. After one exact
failed-value control under 60 seconds succeeds with independent raw readback,
run only the 2,434-value tail under the original 3600-second timeout. Preserve the
old failure/prefix and distinguish inherited prefix validation from new tail
validation in any accepted collection. No APFS hash/seal validation is inferred.

## Exact original-hash embedded-value recovery

The accepted catalog measures 215,324 embedded attributes / 70,851,552 bytes,
with a 2,065-byte maximum. Recover supported fixed-header/type-9/symlink encodings
from the already accepted header/content/link facts only when the complete
candidate has the original raw length **and SHA256** from that catalog.
Never accept a format-plausible candidate, guess another marker or normalize
metadata after a mismatch.

Support only type-4/type-14 exact 16-byte decmpfs headers, type-9 header plus the
observed `0xcc` byte plus accepted logical data, and inventory symlink UTF-8 bytes
with only the single optional trailing NUL indicated by the measured raw length.
Unknown classes, extra padding, boolean/scalar errors and all hash mismatches
refuse. The `0xcc` profile is measured in all 1,771 fully recovered stream-backed
type-9 values, not assumed to be a universal format rule.

Keep the 65,535-byte value / one-MiB embedded-per-inode / 750,000-value bounds and
128-MiB fresh private blob/index outputs. Rehash catalog/index/inventory sources,
check selected ordinary-file ranges against their accepted per-file digests and
retain original file identities; explicitly disclose that the unselected
21.49-GB content blob is not rehashed in full by this slice. Require original
RED/GREEN tests, hash-mutation detection and complete independent output/catalog
readback before accepted names. No APFS query, ResourceFork read, metadata
application, image mount, journal change, extra spending or phone operation.
Exact raw-value recovery is not HFS conversion or copy-fidelity acceptance.

## Host-only HFS journal initialization and nonempty replay control

Use only a fresh private duplicate of the original 64-MiB inert HFSX fixture,
never a device, Apple input, content store or existing output. Keep the original
fixture (need-init flags 5), old inspector, deferred copier smoke and every
sanitizer/test unchanged. No mount, installation, privilege, handset operation,
binary upload or extra spending belongs to this slice.

An original, narrow little-endian fixture generator must construct a complete
512-byte journal header with the pinned kernel's 44-byte checksum coverage,
4096-byte block-list geometry and nonzero 24-bit sequence state. Independently
check the entire zero-initialized ring, geometry, header and byte checksums;
flush/read back the valid header before recording the JIB's initialized state.
Changing only the need-init bit cannot pass. This is a source-compatible host
initializer, not execution of the kernel's `journal_create`.

Compile the unchanged pinned `lib_fsck_hfs/fsck_journal.c` privately with original
Linux header/logging/byte-order adapters and a real isolated Blocks runtime,
retaining notices. Do not remove predicates, substitute no-op replay/checksums,
or disable fatal ASan/UBSan/LSan. Its writer must target only a fresh regular-file
copy and allow exactly the two expected 512-byte volume-header writes.

Generate one non-wrapping transaction updating only both headers' write counter;
require exact callback offsets/bytes, full output readback, repeat-replay
idempotence and unchanged out-of-scope bytes. Exercise header/block-list checksum
negatives and callback rejection, distinguishing reference exit status from
actual writes. The reference does not independently verify every payload
checksum; the original strict preflight must check them and retain that limit.
Only after durable verified writes may a fresh control checkpoint be marked
empty. Independent read-only fsck and the repaired verifier must accept the
initialized/checkpointed inert image without changing its complete hash.

Keep the profile bounded to 256-KiB–1-MiB journals, two 512-byte writes, one
4096-byte block-list header and fresh private outputs. General wrapped/multiple
transaction recovery, crash/power-loss durability, a root-sized journal,
faithful all-node copying and actual XNU/device journaling remain unverified.

## Measured ASCII-only HFSX name projection

The preliminary hash-bound complete namespace scan measures only ASCII leaf
names (maximum 157 UTF-16 units) and one colon-bearing name. Test a narrow original
planning-only projection for that measured class, not a general Unicode
normalizer. Reject all non-ASCII input rather than choosing a Unicode version
or silently changing names.

Keep POSIX presentation UTF-16 separate from actual HFS catalog-key UTF-16:
the pinned XNU decoder's `altslash=':'` maps POSIX colon to catalog slash, and
the candidate writer's catalog boundary implements the same exchange. Do not
confuse these representations when preparing its native manifest.
Preserve case, control/backslash bytes and ordering semantics without folding.
Require 1–255 UTF-16 units and reject NUL, input slash, empty/dot/dot-dot names.

Audit only the unchanged accepted root plan with its original path/parent/kind
checks, 750,000-entry/128-MiB/64-KiB-line bounds and exact input hash. Detect
duplicate paths and per-parent projected-key collisions, retain only sanitized
counts, and independently reconcile every projected name byte. No output host
tree, HFS mutation, symlink-target rewriting, ownership/time policy, new APFS
traversal, native copier or flash acceptance follows from this planning slice.

## Owner-selected exact-sidecar / HFS-second timestamp profile

On 2026-12-03 the owner selected **Sidecar esatto** after disclosure that HFS
reports zero nanoseconds. Retain the accepted full numeric collection, including
every original integer timestamp, as the authoritative exact sidecar. A separate
explicit `exact-sidecar-classic-hfs-seconds-v1` projection may map its four fields
to classic unsigned 1904-epoch HFS seconds using integer floor division only.
Retain every 0–999,999,999 remainder and independently reconstruct the original
value; do not round, clamp, use floats, overwrite the sidecar or claim native
nanosecond API fidelity.

Keep the original numeric audit and all its tests unchanged. Reject malformed/
boolean/non-integer timestamps, unknown/missing policy and classic-date overflow.
Test exact/next bounds, nonzero remainder reconstruction and a detected precision
mutation. Project only the hash-bound accepted table, at most 750,000 records and
128-MiB input/output, with 64-KiB input lines and fresh private output.

The fixed-width projection is a planning sidecar, not an HFS catalog: component
and inode are source identities, not allocated HFS CNIDs. Count each subsecond
conversion by field. Independently reconcile every identity/second/remainder
against the unchanged original table and full output hashes before accepting
names. No image, timestamp xattr, journal, kernel, host tree or phone is modified.
Other metadata/fork/link policies and every complete-package/write gate remain.

## Native ordinary-data blob reader before copier integration

The legacy HFS manifest importer requires matching host files/inodes and does
not implement blob ranges. Do not remove those guards or pretend that replacing
its content reader alone makes it a native root copier. First add an original,
separate Linux C ordinary-data range reader with no HFS/image write operation.

Its source is an explicitly supplied already-open **read-only regular file**,
not a firmware-derived path. Duplicate/own the descriptor, pin identity/size/
nanosecond mtime/ctime, and require the expected whole-blob size. Preserve
64-GiB blob / 16-GiB ordinary-file / one-MiB buffer bounds. Check ranges by
subtraction before arithmetic; reject writable/nonregular descriptors, source
changes, short/failed reads, wrong SHA256, callback failure and allocation errors.
Use documented existing OpenSSL EVP SHA256, retaining inspected dependencies.
Validate access flags on the **owned duplicate**, not a borrowed descriptor
number that could be reused during opening; require 64-bit native file offsets.

The streaming callback gets file-relative contiguous offsets and at most one
MiB. It may receive a partial value **before the final digest comparison**:
only a successful return accepts a value, and a future sink must write solely
to a fresh owned partial destination, never an existing image/device. Null sink
means read/hash-only. Empty values still require the exact empty digest. The
reader neither validates an unprovided aggregate blob hash nor accepts source
component/inode identity by itself; the caller must bind the accepted index.

Require native RED/GREEN exact/next geometry, bounded real reads, empty/hash/
callback/source-change/short-read/error/allocation controls, fatal ASan/UBSan/
LSan and a detected digest mutation. Exercise only bounded selected file ranges
against the already accepted content index with independent host readback;
disclose that this is not another full 21.49-GB blob hash or export.
The selected native readback control is bounded to 12 existing index values,
8 MiB each / 32 MiB aggregate, including the four original first-process
references, all three components, an empty value and an offset above 4 GiB.
Keep real glibc fortification in fault controls: intercept the emitted checked
read as well as `pread`, and verify that the intended hook was actually reached.
Preserve old readers/importer, all tests and source/content identities.
This first slice supplies no ResourceFork profile, HFS mutation, native metadata/
link/fork fidelity, whole-root journal integration, phone action or flash gate.

## Owner priority: essential path to the first real device test

The owner now requests only work essential to the experimental flash/real test.
Prioritize root writing and matched boot integration; defer extra research,
polish and redundant unchanged-input checks. Preserve existing tests, integrity
guards, private inputs and the complete-package/live-layout/restoration gates.

Connect the accepted ordinary-data reader directly to the pinned native HFS
data-fork API, without modifying the legacy importer. Require an empty ordinary
file fork, no active compression/native hardlink stub, checked allocation and
exact bounded writes. This is not a ResourceFork profile or compression policy.
The essential integration control may modify only exclusively created private
copies of the accepted 64-MiB initialized inert HFSX fixture. Check actual native
write/reopen/readback, empty files, wrong-hash/overwrite refusal and unchanged
non-fork metadata; independently check physical bytes and read-only fsck/verifier.
Retain the original fixture and journal/JIB bytes unchanged. The old optional
CLI-copy smoke remains NOT RUN, not a prerequisite or an accepted result.

The essential native namespace layer must create HFS catalog records and their
threads with independently allocated CNIDs, measured ASCII names, explicit
UID/GID/mode/classic-second metadata and correct parent/volume counts. Support
directories, ordinary empty files, exact bounded symlink targets and real file
hardlinks, not duplicated contents. Reject duplicate/invalid names and metadata
application to native link stubs.

Use the pinned kernel's modern file-hardlink layout: the native four-NUL
`HFS+ Private Data` name, `iNode<CNID>` backing files, explicit link counts,
first-link ID and previous/next IDs. Stub creation dates must match the private
directory, not the source inode; preserve source-visible metadata on the backing
inode. Kernel-format infrastructure metadata is generated, not attributed to
APFS. Keep directory hardlinks out of scope because none was measured.
Exercise the combined node/link layer once on fresh inert initialized HFSX
copies, with independent raw catalog/data reconciliation and read-only fsck.
This does not complete the root's attribute/compression policy or create a
phone-flash candidate.

The first actual namespace control passed the candidate's own reread but failed
independent catalog bytes: `flipCatalogFile` omits `reserved1`, the native
first-link CNID. Keep that failed image and the original libraries. A separate
hash-pinned private derivative may add only its symmetric byte-order conversion;
retain source notices, every other source byte and fatal sanitizer settings.
Require the unchanged native control and independent raw/kernel-field/fsck
checks to pass on a fresh output before accepting the namespace layer.

The next essential fork bridge is a separate native ResourceFork profile:
512 MiB per complete value, 8 GiB aggregate and one-MiB buffers. Use the existing
owned read-only range scanner and the file's actual `resourceFork`, never split
a value, redirect it into the data fork, decode it or change source flags.
Require an empty resource fork on a regular file/backing inode, no active
compression or native stub, and no existing inline extent descriptors.
The caller binds source identities/indexes, owns a fresh partial image and one
serial aggregate counter, initially zero. A started scan failure poisons that
counter and requires abandoning the partial, not resuming it or claiming rollback.
Exercise exact/next limits, >one-MiB real writes, both hardlink paths after reopen,
unchanged ordinary data/metadata, wrong-fork/compression/overwrite refusals and
digest/sink failure. Check serialized resource extents and actual bytes with an
independent reader, then read-only fsck/verifier. Do not silently apply decmpfs
metadata to decoded data or treat this bridge as a complete compression policy.

For the measured attribute classes, preserve raw decmpfs/symlink bytes in native
HFS inline attributes under explicit inert names
`org.beyond2lte.source.decmpfs` / `org.beyond2lte.source.symlink`. Original names,
flags and hashes remain in the authoritative private source sidecars; this is a
reversible representation mapping, not unchanged native xattr names. ResourceForks
remain native complete forks. Never install active `com.apple.decmpfs` metadata
on decoded ordinary data or enable `UF_COMPRESSED`; the eventual root compiler
must record that representation conversion explicitly and reject unknown classes.
Require source SHA256 before attribute insertion, no overwrite, actual B-tree
inline-record capacity, matching decoded file length/known raw header, and
byte-exact native symlink/type-9 payload agreement. Attribute insertion may set
only the native has-attributes flag on the owning file/backing inode; leave
ownership, dates, hardlink fields and both forks untouched. Refuse native stubs,
wrong kinds, unobserved classes, active compression and malformed payloads.
Check actual catalog/attribute records independently and retain the old importer.

## Complete native root program, separate from the legacy importer

The owner now explicitly requests continuous progress through the flash, without
stopping at individual implementation milestones. Continue the existing sequence;
only an indispensable owner action or a failed package/layout/restoration gate
may block it. This does not authorize an incomplete kernel-only substitute,
new spending, driver replacement, or weakening existing tests and integrity gates.

Compile the accepted plan, numeric sidecar and five accepted value-store indexes
into an original bounded native program. Keep all original inputs unchanged,
750,000 nodes, 128-MiB input/output files, 16-GiB ordinary files, 64-GiB ordinary
data, 512-MiB/8-GiB ResourceForks and one-MiB native read buffers. Bind every source
identity as (component,inode); allocate HFS CNIDs later, never reuse those numbers.
Require every node, regular alias, stat row, value range, expected attribute count,
source-blob coverage and projected second to reconcile. Unknown kinds/names,
extra/missing values, unsupported protection/flags/FinderInfo and crypto refuse.

The explicit representation policy is
`decoded-native-forks-inactive-attrs-parent-directory-v1`: clear only the source
`UF_COMPRESSED` runtime representation bit after decoded content is selected;
retain the original BSD flags in the program and authoritative sidecar. Preserve
all raw values with the tested native fork/inactive-attribute APIs. Other flags
are not silently cleared. For the sole generated `/private/preboot/Cryptexes`,
deliberately inherit measured parent UID/GID/mode/four seconds and mark it as
generated, not an APFS record. This is a declared construction policy, not a
claim that the source contained that directory or that runtime metadata is exact
to nanoseconds. Refuse any other unresolved generated path.

Native program v1 is big-endian: 72-byte `>8s6I5Q` header (`B2LHFS01`, node/range
widths 80/56, node/range/string counts, policy version 1 and five blob lengths);
then 80-byte `>IIQBBH3I4I3IHH4I` nodes, 56-byte `>IIQQ32s` ranges and a bounded
string arena. Blob IDs 0–4 are ordinary data, RF prefix, RF tail, embedded values,
small decmpfs values. Nodes carry parent/canonical program indices, source inode/
component/kind/mode/UID/GID/original BSD flags/four seconds/runtime flags, name/
target offsets and lengths, data/RF/inactive-attribute range indices and generated
policy marker. UINT32_MAX means absent; it is not an HFS CNID. ASCII leaf names
are NUL-terminated in POSIX presentation; symlink target bytes are exact/no NUL.
Ranges carry blob ID, zero reserved word, offset/length and complete SHA256.

The compiler emits no HFS/host tree or source payload. Require focused RED/GREEN,
mutation and complete independent program/input readback before accepted private
names. Then feed the program to the actual native node/fork/attribute writer on
fresh owned regular images, independently reconcile the populated root and
root-sized journal, and build matched bootstrap/kernel/loader/FD/BOOT. All live
identity/layout/capacity/locks and a concrete working restoration route remain
mandatory before the conditionally authorized handset flash.

The native executor must validate program framing and complete SHA256 before
mutating only a fresh exclusively created regular-file image. Retain all earlier
node/fork/attribute checks. Emit a separate private per-node native CNID map for
independent catalog/thread/chain/metadata/payload reconciliation. Refusal or scan
failure never accepts a partial or resumes it. Require preallocated catalog and
attribute capacity before population, rather than relying on unverified metadata
tree expansion; preserve the old library and legacy importer.

The next complete-root template is a fresh **32-GiB local regular file**, not a
device capacity or flash claim. Use the already pinned private formatter,
case-sensitive HFSX, 4096-byte blocks/nodes, initial catalog/attribute clumps of
512 MiB each, 32-MiB extent metadata and a 16-MiB internal journal. The actual
540.1 formatter refuses the newer manual's `-I`; its checked `-c`/`-N` path
reports the required initial sizes. Keep that refusal and verify actual geometry
before population; do not lower the writer's preallocation guard.

A separate fixed 16-MiB empty-root journal header profile may reuse only the
tested checksum algorithm; do not expand the original 64-MiB inert fixture
profile. Require a fully zero original ring and exact in-volume JIB/journal file
mapping, durable 512-byte header write/readback and complete zero-tail checking
before changing need-init to initialized. Bind the nonzero 24-bit sequence
separately because the pinned checksum excludes it. Read-only fsck/repaired
verification must accept the empty initialized template with unchanged full hash.
No general/wrapped transaction replay or kernel crash-durability claim follows.

The measured D:-backed small-I/O bottleneck permits an original **16-page
writeback cache, one MiB per page**, only for fresh owned regular-file images.
Keep source scanners, image sizes, exact read/write checks, digest/metadata
guards, old binaries and failed outputs unchanged. Own a duplicated read/write
descriptor; refuse devices, wrong size/access/append/direct-I/O flags and source
changes at real I/O/final flush. Bound every page/range, check all real reads/
writes, poison after any I/O/allocation failure and require explicit durable
flush before acceptance. Closing dirty/poisoned state must not claim success.
Test real eviction, page boundaries/tails, read-after-write, empty/bad ranges,
access/identity changes, allocation/short/error paths and lost-writeback mutation.

For the unchanged formatter only, a private original interposer may service its
actually measured `pwrite64`/`__read_chk`/`close` imports through that same cache,
bound to the explicit freshly owned image's Linux device/inode/size. Preserve
real glibc fortification and all fatal sanitizer settings; hard-fail flush errors
rather than accepting formatter exit alone. Never preload a flasher or arbitrary
program, alter global configuration, mount storage or execute external setup.
Measure the same bounded native/formatter work before and after; retain batching
only with exact independent-byte/fsck agreement and a material measured speedup.

## Matched first-test bootstrap without a private-payload cloud upload

The continuing matched-package work must not reuse the generator's fixed
`ios26-userdata.hfs.img` or retarget its old migration helper. The accepted
24B119 launch cache is 2,534,094 bytes; even compressed it does not fit a single
bounded workflow input. Avoid a new large/private-input delivery service.

Use a separate, explicitly named experimental-root profile: preinstall an
original read-only diagnostic, its original launch job and a locally derived
launch cache on a fresh derivative root. Preserve every original daemon entry,
the original launch-cache length/shared handoff, source signature files and
all source counterparts. Refuse existing owned destination paths. Do not invoke
SystemAppMigrator, fabricate activation/setup state or change the old helper.

The matched kernel may validate those three preinstalled regular files read-only
before enabling the existing opt-in cache-loader argument handoff. Require
explicit bootstrap/diagnostic arguments, the existing development-mode/HFS root
guards, root ownership, exact modes/link counts/sizes and full SHA256 of actual
vnode bytes. Missing, changed, short/error or mismatched data never marks ready.
Use bounded buffers and the already pinned hash provider, with original native
host positive/error/mutation tests and actual XNU compilation. An unconditional
ready stub, signature bypass or claim of 24B119 migration compatibility is not
an implementation. Preserve the baseline and both kernel-only derivatives.

The helper may be compiled with the matched kernel on the existing free standard
runner and delivered as a second small **encrypted-only** file beside the kernel,
using the established age tool/recipient/private-PC-identity boundary. Keep the
old single-kernel transfer untouched. Require exact two-file archive allowlisting,
independent complete decryption/hash/type checks and fresh private outputs before
local acceptance; no Apple cache/input is uploaded to the runner. Preserve all
artifact size/privacy/no-additional-cost limits and delete only that new temporary
artifact after verified delivery. Compiled/hash-bound components do not establish
runtime, modern spawn-policy/signature compatibility or flash clearance.

The measured base plan has no `/usr/local` or `/usr/local/libexec`. A separate
post-population derivative may create only those two owned directories and the
three fixed owned bootstrap files; keep the original program/policy untouched.
Directories are root:root0755; helper0755 and job/cache0644, one native link,
zero BSD flags. Deliberately inherit the four measured HFS-second fields from
the corresponding existing root-owned0755 parent (`/usr`, LaunchDaemons or db).
These are generated project records, never attributed to APFS source inodes.
Require all three complete source ranges to authenticate before insertion,
refuse occupied paths/symlink parents and insufficient preallocated metadata,
preserve every existing catalog/thread/attribute except required parent counters,
and independently recheck the complete original program, all payloads, allocation
bitmap and journal plus exactly the five additions before derivative acceptance.

The separate matched EFI source derivative must use the same explicit profile
header, enable bootstrap and add exactly one diagnostic opt-in token. Preserve
all other boot arguments, measured N104 traits and Samsung geometry; keep the
old kernel-only EFI preparer and artifacts unchanged. Require exact-source and
fresh-output tests, actual compilation and independent final firmware inspection.

## Essential-path steering and diagnosed native map repair

The owner prioritizes completing the root and matched BOOT, not accessory checks
or another stock-archive audit. The already inspected matching stock set and
existing restoration software remain the owner-provided rollback inputs.
Do not promise Download mode survives every fault; retain only the necessary
live target/layout/capacity/lock and available-transport checks before writing.
No bootloader, PIT/repartition, modem, NV or EFS write is added by this steering.

The first actual root population failed under fatal ASan after the 270,000-node
checkpoint. The pinned writer's `findFree` returns a map-local instead of global
node index beyond the 30,720-node header bitmap. A fresh exact-source derivative
may correct global map offsets in allocation/mark/free bookkeeping, retaining
the prior catalog endian repair, licences, old libraries and all failed images.
Keep unrelated function/archive bytes unchanged, metadata reserves, exact I/O,
fresh-file guards and fatal sanitizers. The additional native diagnostic is
deferred by the owner, NOT RUN rather than passed. Existing native image checks
and complete fresh-root reconciliation remain required; do not resume the failed
image, accept it because diagnostics were deferred or describe source repair
and small-image agreement as proof that the complete large tree now works.

## Final read-only verifier scalability after complete population

The second writer completes all 517,662 nodes; independent full raw reconciliation
and read-only fsck pass, but the last native verifier reaches its 900-second limit.
Keep that failure and all bytes. Diagnose the exact verifier before retrying;
do not rerun population, resume the first corrupted prefix, remove a validation
stage, extend its budget to conceal the cause or install bootstrap files yet.

If measured repeated catalog-vector reallocation is the bottleneck, a separate
hash-pinned private derivative may reserve geometric array capacity only for
catalog items. Keep every original parser/refusal predicate and string, per-check
allocation ownership, error cleanup, fatal sanitizers, all other arrays/functions
and original verifier binary unchanged. Require count/capacity/multiplication
overflow checks, unchanged capacity and retained owned contents on allocation
failure, native large-count/error controls and a detected mutation.

Compare exact-source native timing before/after under the same bounded conditions,
then require unchanged positive and malformed native filesystem outcomes. The
completed second image may undergo a new, entirely read-only validation run,
bound to its complete before/after hash and source identities. Require the full
original program/payload/bitmap/journal reconciliation, read-only fsck and repaired
native verifier before creating new accepted names and a separate success receipt.
Do not overwrite the failed run's receipt or treat an unmodified image as accepted
merely because its earlier write command completed.

## Stateless pre-flash device-information slice

After both complete matched components pass, use the existing Samsung serial
driver for one bounded metadata-only `DVIF` query if the current target is still
the unique expected Download interface. This is not a flash/session/lock bypass
or permission to change drivers, accounts, PIT, partition contents or boot mode.
Review/pin the source protocol reference and retain its licence without building
or running its broader flashing library.

The original helper may write only the fixed four ASCII bytes `DVIF`, once.
Require a caller-owned non-seekable read/write/timeout stream, 1–1000-ms I/O
timeouts, 8192 response bytes, at most 64 reads and a five-second receive window.
Preserve raw replies privately as unaccepted data; quiet capture alone is not a
valid frame, device identity, OEM/FRP/KG clearance or permission to flash.
Require real-body in-memory exact/next/fragmentation/error/stream controls and
a fixed-request mutation before any COM opening. No general command parameter,
session/PIT/write/reboot API or automatic retry belongs to this helper.

Bind any actual port to the unique live Samsung Download VID/PID and the known
owned Odin COM label. Require all five firmware fields empty and no begun Odin
session before closing only the staged owned GUI to release the port. Refuse
before opening a port if the target has left Download mode; never fall back to
an arbitrary Android modem or relax discovery to make a connection succeed.

## Owner-selected stock PIT reuse, without a separate live PIT session

On 2026-12-04 the owner states that the partition table remains the original
stock layout and explicitly requests reusing the existing firmware's PIT instead
of another device test. Do not execute the newly prepared live-PIT reader.
Its in-memory controls passed, but actual device execution remains NOT RUN,
not an accepted live PIT acquisition.

Use the already extracted, hash-matched `BEYOND2LTE_EUR_OPEN.pit` for the
BOOT14/`boot.img` and USERDATA31/`userdata.img` mapping. Combine it with the
existing live Android aliases/capacities and the successful Download DVIF model/
firmware observation; do not repeat archive checks or ask for another photo.
This is the selected evidence for targeting existing named partitions, not a
measurement of raw start offsets. Do not perform absolute-offset writes or
upload the PIT, enable repartition, or write BL/modem/NV/EFS.

The second owner screen shows FRP OFF and OEM OFF(U); KG OFF is owner-reported,
not a DVIF field. The stock reference does not establish a working large-image
transfer or guarantee recovery. Require a supported path for the entire accepted
32-GiB root, including reconstruction of zero bytes, and its matched BOOT before
the conditionally authorized write. A BOOT-only shortcut remains out of scope.

## Complete-root Odin transport candidate

Use the already installed liblz4 1.9.4 to encode the accepted root as one complete
frame: independent one-MiB blocks, explicit 64-bit content size, content checksum,
no dictionary/block checksum. These parameters match the retained stock frames.
Keep the raw root unchanged; do not emit sparse/DONT_CARE ranges or concatenate
frames. A fixed `userdata.img.lz4` member must fit standard USTAR's 8-GiB-minus-one
size field; refuse rather than silently using GNU/PAX size extensions.

Stream directly into a fresh private partial TAR, without another raw image or
compressed intermediate copy. Bound codec buffers, input length, output writes
and native time. Check the complete input hash during compression. Require an
independent complete checksum-enabled decode from the reopened TAR to reproduce
the exact accepted raw length/SHA256, including every zero byte, before accepting
a candidate name. Source identities must remain unchanged.

Real-codec host controls and a detected source-hash-guard mutation precede the
actual candidate. Host acceptance is not Odin parser/device acceptance or runtime.
Retain the complete matched BOOT and restoration inputs; never Start with only
the BOOT or use the PIT/repartition/BL/modem/NV/EFS fields as a workaround.

The actual compressed root exceeds standard USTAR's member ceiling; retain that
failure and do not truncate it, loosen the TAR guard or reuse the partial.
Investigate direct raw Odin transport over the existing serial driver instead.
Before a new uploader implementation, one original control-only session may
rebind the current private DVIF identity, begin the legacy session, observe its
capability and, only for variant3, negotiate one-MiB parts and declare the exact
34,383,291,168-byte complete pair using a 64-bit value. End without reboot.
Require actual-body transcript/error/mutation controls, fixed opcodes, finite
I/O and a 15-second session budget. This helper exposes no file-transfer/PIT API;
its acknowledgement is not actual partition-write or readback acceptance.
Close only the verified owned empty Odin window, preserve raw replies privately
and never execute the external broader flasher or change drivers.

The actual control session identifies the same private handset and returns
capability `0x00028000`; it ends cleanly without reboot. Preserve the variant3
control helper unchanged: this result did not acknowledge a 64-bit total.
For a separate original raw sender, admit only this measured capability. Ground
one-MiB packet negotiation and 30-MiB sequence framing in the pinned Heimdall
packet definitions, and the legacy reset/64-bit total declaration in the pinned
serial reference. Require every setup acknowledgement before any image payload;
unknown capability, packet-size or byte-count replies must refuse.

`MatchedStreamWriter.Prepare` hashes both bounded read-only seekable streams and
returns a single-use prepared pair. The real caller must bind the exact accepted
32-GiB root and 23,552,800-byte matched BOOT, hold Windows read-only handles with
`FileShare.Read` throughout preparation/transfer, rebind the current private DVIF
identifiers, and refuse other Odin instances. A caller-supplied digest is not
artifact provenance; the actual driver uses only the existing acceptance pins.

The sender may target only USERDATA31 then BOOT14, device8/phone destination,
with zero EFS/boot-update/reserved flags. Stream every logical byte, including
zero blocks, through one-MiB payloads; zero-pad only the last wire packet and
declare each sequence's exact effective length. Keep total/offset arithmetic
64-bit; independent host controls must cover the 32-GiB/1093-sequence geometry.
Verify every response type/index/status and abort without retry after any error.
Only after complete root acknowledgement may BOOT begin. Only after both
complete images and session-end acknowledgement may a separate guarded method
request reboot for the authorized test. No PIT/BL/modem/NV/EFS/repartition API.

Require actual-body inert transcript, both-hash/negative-response/progress-error
controls and detected wrong-partition/hash-guard mutations. Record durable
private intent and sequence progress; missing completion after an interrupted
write is UNKNOWN, never safe to retry automatically. Bound the raw transfer to
7200 seconds, sequence-end replies to 120 seconds and ordinary write timeouts to
30 seconds. The outer host supervisor must exceed its 8400-second child bound.
Bootloader acknowledgements, independent device readback and iOS execution remain
separate claims; the existing stock restoration route is not guaranteed recovery.

## Interrupted USERDATA transfer stop line

The actual second attempt receives eight 30-MiB sequence acknowledgements, then
fails with an I/O exception. Treat USERDATA as partially overwritten; additional
unacknowledged bytes are unknown. BOOT never starts and no reboot is requested.
The owner reports Download remains visible without an error. Do not infer this
is a responsive protocol session, a safe resume offset or permission for another
write. No automatic retry, BOOT-only fallback, timeout relaxation or stock restore.

Only offline diagnosis continues. Keep the failed sender and its original tests,
accepted image pins and complete private records unchanged. A passing synthetic
270-MiB transfer and injected-failure controls narrow the host-code hypothesis;
they do not reproduce the handset failure or establish a firmware fix. Before
considering another write, distinguish source-read, serial-write, serial-read and
durable-progress failures with private evidence, verify any proposed correction
offline, and obtain an explicit recovery/restart decision for the unknown partial
state. Do not replace the driver or revive the owner-deferred live-PIT reader.

## Owner-authorized complete TWRP/ADB attempt

The read-only TWRP probe reports a matching recovery shell and live aliases,
and observes USERDATA mounted read-write. Windows `adb shell -T` alters binary
data in this running client. Use the already observed binary-safe shell v2
connection through the existing local ADB server, bound to the single Samsung
USB parent and recovery transport. The owner authorizes normal `/data` unmount
and one full matched USERDATA-then-BOOT attempt from byte zero.

Hold both fixed accepted images with read-only sharing and require their
complete pinned hashes before any unmount. An original static ARM64 helper
may be loaded into a fresh recovery tmpfs directory after size/hash validation.
Require an inert actual-USB fixture and then confirm exclusive access with
matching capacities. If `/sdcard` is the measured bind of `/media/0` on the same
USERDATA device as `/data`, release that bind first using a normal unmount.
Reject unexpected aliases and verify the recovery and init mount tables agree.
Expose only the two exact named block devices. No forced
or lazy unmount, new driver, absolute disk offsets, BL/VBMETA/RECOVERY/modem/
PIT/NV/EFS write, format, repartition, append, resume or automatic retry.

Transfer all bytes, require source SHA256 and successful fsync, then reopen each
target separately for exclusive readback after a block-cache flush. The helper
must withhold BOOT until USERDATA readback matches and the host records it
durably. Require the exact BOOT readback and successful shell exit before
requesting a system reboot. Reboot acceptance and observed iOS runtime are
separate results. Keep identity data, payloads, and raw errors private.

## iOS 27 public Lockdown Mode state compatibility

The recovered `launchd` logs stop at the first saved system-service spawn
transition. A separately attributed 24B119 port records a launchd abort at
the same boot phase when `security.mac.lockdown_mode_state_public` is absent.
The installed-profile XNU pin has only the older integer leaf. Treat this
as a specific missing interface to repair; only a later boot can show that
it caused the handset's `SIGABRT`.

- In an explicit matched-root kernel variant, add one B2L-only, read-only
  64-bit leaf under the existing `security.mac` node. Use the existing XNU
  widening handler and live Boolean state. Preserve the legacy leaf, state
  initialization, setters, dispatch checks, and policy decisions.
- Require hash-pinned source, all 59 patches, the unchanged matched-root
  profile, and the already accepted helper identity in this variant. Verify
  byte-for-byte preservation of all other inputs and build through the normal
  native entry point. Preserve the default build and its delivery contract.
- Host controls cover exact scope, both state values, size negotiation and
  read-only dispatch. Any native delivery uses the existing free standard
  runner and encrypted-only transfer. A new complete pair may reuse the
  exact accepted USERDATA and firmware; a build, delivery, or package does
  not authorize a handset write.

## Owner-authorized Lockdown Mode follow-up installation

On 2026-12-04 the owner answered “si” to one TWRP/ADB installation of the
verified Lockdown Mode pair, with complete readback before reboot. Bind the
23,552,960-byte BOOT and the unchanged whole 32-GiB USERDATA to the
[offline acceptance record](docs/evidence/2026-12-04-ios27-public-lockdown-state.json).
Keep the first pair and its writer intact. The new sender and static helper
use the new BOOT length/hash and the prior USERDATA length/hash, with the
same transport, exclusive named-partition access, inert fixture, mount
checks, fsync, independent readback and USERDATA-before-BOOT gate.

Use the existing TWRP/ADB driver and retained rollback inputs. The approval
covers one full write from byte zero, followed by a system reboot only
after both readbacks and the terminal shell exit. It covers no resume,
automatic retry, BOOT-only fallback, repartitioning or other partition
write. Reboot acceptance does not establish that the userspace abort is
fixed; the next runtime observation remains separate.

## Measured 24B119 framebuffer swap compatibility

The [runtime logs](docs/evidence/2026-12-04-ios27-lockdown-userspace-display.json)
show a successful primary framebuffer open and repeated `swap_end` refusals.
The installed method expects 1,416 bytes. The exact 24B119 kernel-open
callback sends 1,760 in-band bytes to selector 5 with no output arguments.
The four surface IDs, rectangles, swap ID and masks used by the CPU copy
remain at their measured offsets.

- Use the explicit `--ios27-swap-record` variant on top of the public
  Lockdown Mode query. Pin both the original framebuffer source and the
  exact derivative exercised by the sanitizer host proof. Preserve the
  existing 1,416-byte path, accept the 1,760-byte request only with the
  measured argument shape and keep the bounded CPU copy.
- Preserve the baseline and Lockdown-only profiles, all 59 patches, the
  installed helper, exact USERDATA, and validated firmware/loader prefix.
  Use the existing free native job and encrypted-only receipt. Inspect
  both framebuffer size comparisons in the linked method before packaging
  the complete pair. A native build or private pair is not write approval.

## Owner-authorized framebuffer follow-up installation

The owner replied “Vai” to one TWRP installation of the
[verified framebuffer pair](docs/evidence/2026-12-04-ios27-framebuffer-swap-pair.json)
from native run 47411221380. Use the existing TWRP transport and retained stock
rollback reference. Keep the fixture, exact image hashes, exclusive access and
independent device readbacks from the Lockdown Mode attempt. Verify all
34,359,738,368 USERDATA bytes before opening BOOT for writing, then verify all
23,552,960 BOOT bytes before requesting a system reboot. The approval is for
one complete attempt from byte zero. A successful reboot command and a visible
iOS frame are separate results.

## Measured 24B119 HFS extended-attribute advertisement

The same-boot setup probe confirms that the native Setup application is present
and that its background daemon runs while `backboardd` sees no Buddy app PID.
The setup launch failure remains unassigned. The exact CoreServicesInternal
client filters extended file requests through the root volume's valid
attribute mask; HFS suppresses the existing `REALDEVID` and `LINKID` queries
by advertising zero. Add only those two bits in a separate
`--ios27-hfs-attributes` variant for extended-volume responses from the B2L
HFS root. Keep both prior fixes, the existing attribute data/authentication
paths, common and native masks, unimplemented capabilities and other mounts.

Record one continuous timestamp before launchd and one after first physical
scanout, with the existing sampled ARM64e costs at scanout. Capture the records
through existing kernel logging without enabling the auxiliary storage writer.
Keep the accepted complete USERDATA, unchanged helper and verified firmware
prefix. Use the existing encrypted native delivery and full offline readback
before a fresh read-only TWRP binding and separate approval for the exact pair.
Do not force Setup to complete or alter activation, identity or display-mode
discovery. A verified capability fix does not establish successful native setup.

## CPU-display EDR fallback and native launch observation

The two saved boots send to the exact EDR service advertised by `backboardd`
and record CoreBrightness display-start failures. Add a separate
`--ios27-software-edr` variant for the CPU scanout path. Remove only
`com.apple.libEDR.Notification` from the matched physical job and launch-cache
entry, and pin the independently verified derived cache. Preserve both file
lengths, the immutable base image and its filesystem metadata. A complete
logical image streamed from the base plus the two verified replacements is
acceptable only after two matching full independent hashes and a complete
sender check. Keep the existing per-read and device-write bounds.

Record bounded PID 1 `posix_spawn` entry and return observations for the fixed
Setup and startup paths when `b2l_diag=1`. Keep all native launch decisions and
the early diagnostic flag fallback. Preserve the existing first-frame clock
markers. The EDR fallback targets delays after scanout; native Setup and faster
startup still require handset evidence. Before installing, verify the linked
kernel and both encrypted deliveries, bind the exact full pair to a fresh
read-only TWRP check, and obtain separate owner approval for one complete
USERDATA-first write with both independent readbacks.

## Owner-authorized iOS 26.6.2 comparison

On 2026-12-06 the owner explicitly requested proceeding through a flash of
iOS 26.6.2 / 23G90. N104 is the proposed same-profile comparison for native
Setup; D94 is the reference for the upstream report that Settings opened.
The authorization covers one distinct, verified 23G90 BOOT/USERDATA pair.
The pinned loader fixes `cs_enforcement_disable=1`, so no pair from this port
can satisfy an on-device signature-enforcement test; keep the host page and
special-slot checks of the original Apple files and treat that conflict as an
owner decision before any write. Setup and activation stay native, and the
existing recovery, rollback and USERDATA-first full write/readback sequence
is unchanged. BOOT must pass its own full readback before reboot. No BOOT-only
install, resume or automatic retry. [Host preflight and current decision](docs/evidence/2026-12-06-ios26-comparison.md#authorized-ios-26-flash-host-result).
