# Pinned source survey

Retrieved 2026-12-02. The initial survey is followed by a
[scoped source audit](docs/development.md), not an independent iOS hardware
reproduction or a complete licensing/security clearance.

## 1. Exact-device baseline: beyond2lte-ios

Repository: <https://github.com/orhunnx/beyond2lte-ios>

Revision: `9c6bae4dab4345ff537b1fc2c9de90ae01362c4b`.

- [Device status and boot chain][b2l-status]: targets SM-G975F / Exynos 9820.
  Reports eight-core startup, native UFS, HFS root and partial SpringBoard/touch.
- [Userspace identity][b2l-version]: iOS **26.6.2, build 23G90**.
  This historical build note's failure is not the latest runtime status.
- [Build dependencies][b2l-build]: Apple Silicon Mac, Xcode 27.1, external
  SDK/KDK inputs and a separate beyond2lte UEFI firmware dependency.
- [Later runtime findings][b2l-runtime]: Settings opens according to the owner;
  icons/materials remain incorrect and native app staging rejects HFS.
- [Latest recorded findings at this revision][b2l-latest]: touch-profile
  selection confirmed in logs; rendering/assertion and migration gaps remain.

The README does not claim working Mali acceleration, Wi-Fi networking,
complete audio/telephony or suspend. Software ARM64e compatibility is not
hardware PAC security. No iOS 27 runtime on S10+ is established by these files.

## 2. Newer userspace comparison: HakiOS

Repository: <https://github.com/oosexgang/hakios-xnu-kernel>

Revision: `d07af09f92ab284d73f00969803dbda04d59b796`.

[Bring-up notes][hakios-boot] report iOS 27.2 userspace, build 24B119, reaching
Renoir's home screen on Snapdragon 780G in a RAM-only boot on 2026-11-10.
The recorded configuration uses software graphics (`gpu=0`) and has incomplete
UI effects. This is Qualcomm evidence, not Exynos device support. The notes
also identify working-tree/loader inputs that need a reproducibility review.

## 2a. Exynos Mali-compositor references (how the UI was reached)

Reviewed 2026-12-06 for the UI-feasibility decision
([2026-12-06-ios-ui-feasibility-decision.md](docs/evidence/2026-12-06-ios-ui-feasibility-decision.md)).
These are other authors' ports; results are theirs, not reproduced here. No
firmware, proprietary blob or IPSW is imported from them. Revisions should be
pinned and licences retained before any code is studied in depth.

- **ios-d2s** — <https://github.com/cappedcat1710/ios-d2s>. Galaxy Note 10+
  (SM-N975F, Exynos 9825, **Mali-G76**, iOS 16.7). GPU via **Mesa Panfrost**
  with Metal bring-up; reaches the iOS lock screen. Same GPU as the S10+ and an
  adjacent SoC; the closest compositor template. Shares 9820-class driver work
  (HSI2C).
- **ios-s9plus-exynos** — <https://github.com/danstronics/ios-s9plus-exynos>.
  Galaxy S9+ (SM-G965F, Exynos 9810, Mali-G72, iOS 16.5). Installed compositor
  is **OpenGL ES via Mesa/Panfrost** (EAGL route); SpringBoard and Settings run;
  Metal→Vulkan is separate WIP. Same Bifrost GPU family; the lower-risk GLES
  bridge reference.
- **y2sios** — <https://github.com/stormtroopxyz/y2sios>. Galaxy S20+ (SM-G986B,
  Exynos 990, Mali-G77 Valhall, iOS 16.5). Full **Metal-on-Mali** stack
  (RedwoodMetal → AIR→NIR → Mesa panfrost → RedwoodMali, Panfrost UAPI 1.3);
  reaches the lock screen. Different (newer) GPU family.

These three (all iOS 16.x) show the Mali GPU compositor route (GLES first, Metal
later). Note, however, that the S10+ SpringBoard/Settings success in section 1
is reached on the **CPU software-graphics path** (GLES2.0 artwork featureset, no
GPU) on iOS 26.6.2 / 23G90 — so a Mali port is a later performance upgrade, not
a prerequisite for first UI. See the
[UI-feasibility decision](docs/evidence/2026-12-06-ios-ui-feasibility-decision.md).
None of these ports adds Apple services, Secure Enclave, cellular or audio-out,
and none establishes an iOS 27.2 UI on Exynos.

## 2b. S10+ recovery panel and DSIM driver

The handset's TWRP kernel release `4.14.113-g55f042627` matches
[`corsicanu/android_kernel_samsung_universal9820` at `55f042627bb7030c93550faafa117674d32b21d1`](https://github.com/corsicanu/android_kernel_samsung_universal9820/tree/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos).
The [gamma and register comparisons](docs/evidence/2026-12-07-ios27-blending-and-backlight.md#replaying-the-normal-gamma-table-on-the-pc)
use the `panel/s6e3ha9` default `beyond2_a3_s0` tables, `panel_bl.c`,
`panel_irc.c` and `dimming.c`. The selected source and its GPL notices and
`COPYING` stay in the local checkout. DSIM behavior in `dpu20/dsim_drv.c`
is evidence for the recovery driver; it does not establish XNU transport.

## 3. Alternative framework: UniXNU

Repository: <https://github.com/UniXNU/UniXNU>

Revision: `137740473de6ce9026484f69eb3c5d1703cf77ee`.

The [ARM64e profile documentation][unixnu-arm64e] requires usable native PAC
on all enabled CPUs and explicitly limits supported profiles/devices. It is
not a drop-in solution for an Exynos target that needs instruction compatibility.

## 4. External S10+ UEFI dependency

Repository: <https://github.com/orhunnx/beyond2lte-uefi>

Observed `master` revision: `f122c7024c5eeef2c8c78dfd08c62708c9ef823d`.
This is an audit reference, **not an identified known-good dependency revision
of the XNU checkpoint**.

The [overlay README][uefi-readme] and [build guide][uefi-build] require an external
Mu-Silicium tree. Its [launcher][uefi-launcher] modifies that tree and includes
Windows/ACPI-related paths; it was inspected, not executed. No general licence
file was found in the enumerated tree. Source/derived-input provenance needs
per-file review before reuse.

## 5. Possible macOS build host

Official runner-image revision:
`c68f528d24b974ac5f3a3f9ddfc66126928482a8`.

The [xcode-27 ARM64 image inventory][runner-xcode] lists Xcode 27.1 by default,
macOS 27.0.1 and image version `20261123.0387.2`. The separate
[macos-26 image][runner-macos26] lists Xcode 26.6 by default, not 27.1.
These are published inventories, not results from a job in this repository.

[GitHub runner documentation][runner-docs] describes standard macOS ARM64
runners for public repositories; [billing documentation][runner-billing]
distinguishes free standard public-repository usage from paid larger runners.
No CI job, binary-input download or artifact publication was added/run in this
initial audit. The owner subsequently approved the metadata-only preflight in
`SPEC.md`; its [actual run evidence][preflight-evidence] is separate from the
published image inventories. This establishes host metadata, not build readiness.

## 6. Metadata preflight tooling

`actions/checkout` v7.0.1 is pinned to
`3d3c42e5aac5ba805825da76410c181273ba90b1`.
Reviewed [metadata][checkout-metadata], [README][checkout-readme] and
[source orchestration][checkout-source]: Node 24, minimum runner v2.327.1,
`contents: read` recommended, credentials removed before later steps when
`persist-credentials: false`. No LFS/submodules, alternate repository, global
safe-directory entry or destructive cleanup is requested. Its source is MIT
licensed; it remains an external Actions dependency, not copied project code.

Local-only workflow linter: [actionlint v1.7.12][actionlint].
The Windows amd64 release archive was checked against the GitHub release-asset
SHA256 `6e7241b51e6817ea6a047693d8e6fed13b31819c9a0dd6c5a726e1592d22f6e9`.
Its MIT licence and README were retained beside the executable under ignored
`out/tooling/`. This is a digest/provenance check, not a complete binary audit.
No linter or Python packages are downloaded/installed on the workflow runner.
The [pinned image-label table][runner-labels] and
[GitHub standard-runner table][runner-standard-source] list `xcode-27`;
actionlint's [v1.7.12 label table][actionlint-labels] does not. Its
[documented label-extension field][actionlint-config] is restricted to that one
exact label, with no ignored diagnostics.

## 7. Source-only dependency closure

The [source-only follow-up](docs/evidence/2026-12-02-input-closure.md) leaves the
audited checkout pinned and unchanged. It distinguishes a proposed kernel-only
profile from an older public source control:

- Bootstrap generator introduced at `53abba664c46231ceb6b0a21c0825e154da61309`;
  [path history][bootstrap-history] identifies parent
  `1e77ae3afa690e2ae0bb8b2af3bdf9152406c83d`.
  Its [preparation][old-prepare] has 52 patches and no generator call; its
  [persona source][old-persona] has no generated-payload include/call.
  It lacks later memory fixes and is **not selected or build-verified**.
- Apple XNU's [dependency instructions][xnu-dependencies] and
  [actual link rule][xnu-link] at the existing XNU pin establish header/firehose
  order and the retained `cc_kext` link input. They do not prove an authorized
  compatible KDK is present.
- AvailabilityVersions' [CMake source][availability-install] generates and
  installs the DSL-embedded program as `availability.pl`. The root wrapper is
  not the installed generated tool. No general licence file exists in the
  enumerated 19-file tree; reuse clearance is unresolved.
- [libdispatch kernel config][firehose-config] identifies iPhoneOS support,
  kernel flags, filtered headers and installation paths. Its
  [licence][libdispatch-license] is Apache 2.0.
- [XNU licence][xnu-license] and inspected
  [libpthread][pthread-notice]/[HFS][hfs-notice] notices identify APSL 2.0.
  These are per-component observations, not blanket port/Apple-OS clearance.
- BearSSL's [official commit record][bearssl-commit] now independently resolves
  `7bea48e5e850ab4cafbe68d3765cdaba13a86d6f`; its [pinned licence][bearssl-license]
  is MIT. Source text/metadata only; no provider was staged.

## 8. Kernel-only preparation implementation

The [preparation evidence][kernel-only-evidence] records the original local
preparer at `6e2252e0833cdb06fa5042d18e7a6097b7ca568b`, real source pins,
receipt/profile hashes and explicit build/device non-acceptance.
No third-party source tree or patch files were committed: the existing 59-patch
series and overlay were consumed only in ignored local work areas, preserving
source notices and XNU's `APPLE_LICENSE`.

The [Git clone documentation][git-clone] describes local cloning,
`--no-hardlinks` and `--no-checkout`; [Git apply][git-apply] documents the
check-before-apply operation. Commands were also exercised with real Git on the
host and in isolated regression fixtures, not inferred from documentation alone.
No package dependency, paid runner, new Actions dispatch or Apple binary input
was added. The original source-audit checkout and original bootstrap path remain
unchanged.

## 9. Candidate EFI/firmware workspace actually built

The [build evidence](docs/evidence/2026-12-02-efi-firmware.md) distinguishes
successful local compilation and FD inspection from hardware runtime.
The Mu root was selected because its Basecore gitlink exactly matches the port's
documented pin, not because it is the latest revision.

| Source | Immutable candidate revision |
| --- | --- |
| `Project-Silicium/Mu-Silicium` | `fa64a442a9c98fdad6bd773b2d7e661afef3bb35` |
| `microsoft/mu_basecore` | `762a65dad79e2934cddbefa467b7e2c7b5ee4bc0` |
| `microsoft/mu_plus` | `2bd2104047c8e45e185e5020b21cfb044ceb0c93` |
| `microsoft/mu_oem_sample` | `841317731fb907cd366222d831a96ab0974b4101` |
| `Project-Silicium/Silicium-ACPI` | `e8e16b124ae78e82cc52c0ae87a837704589e76d` |
| `openssl/openssl` | `67b5686b4419b4cb8caa502711c41815f5279751` |
| `MIPI-Alliance/public-mipi-sys-t` | `370b5944c046bab043dd8b133727b2135af7747a` |
| `google/brotli` | `e230f474b87134e8c6c85b630084c612057f253e` |
| `DMTF/libspdm` | `98ef964e1e9a0c39c7efb67143d3a13a819432e0` |
| `devicetree-org/pylibfdt` | `cfff805481bdea27f900c32698171286542b8d3c` |

The board overlay remains `f122c7024c5eeef2c8c78dfd08c62708c9ef823d`. Full trees
and notices are retained only in ignored local workspaces. Mu/EDK II notices
identify BSD-2-Clause-Patent, MIPI/libspdm BSD-3-Clause, Brotli MIT, OpenSSL Apache
2.0 and libfdt's dual GPL/BSD terms. These observations do not clear every board
file, BootShim, DTB provenance or binary redistribution right.

The root's unused `Binaries` dependency was not fetched. Its embedded UFP
application is separately licensed as Microsoft Windows System Kit for Windows
Factory OS, not covered by an assumed blanket Mu licence. Both that application
and its launcher were excluded from our isolated firmware profile; no relicensing
or iOS-use clearance is claimed.

The original FD inspector was grounded in the pinned
[`PiFirmwareFile.h`](https://github.com/microsoft/mu_basecore/blob/762a65dad79e2934cddbefa467b7e2c7b5ee4bc0/MdePkg/Include/Pi/PiFirmwareFile.h)
and
[`PiFirmwareVolume.h`](https://github.com/microsoft/mu_basecore/blob/762a65dad79e2934cddbefa467b7e2c7b5ee4bc0/MdePkg/Include/Pi/PiFirmwareVolume.h),
then exercised against the real generated FD. The online UEFI PI page returned
403; it was not claimed as a successfully retrieved reference.

The [provider follow-up](docs/evidence/2026-12-02-provider-staging.md) fetched and
staged the already pinned official BearSSL source with its MIT notice retained.
It also records the failed AES host-link recipe and additional per-file
corecrypto licensing notices; neither source staging nor a root APSL file is
treated as complete link/licence closure.

The [actual KDK inspection](docs/evidence/2026-12-02-kdk-inspector.md) authenticated
the fixed mirror bytes with native Apple installer verification and exact signed
package identifiers/install locations. No `libcc_kext.a` was found. The separate
[native SDK inventory](docs/evidence/2026-12-02-sdk-inventory.md) likewise found no
`libcc_kext.a`/`.tbd` in the selected Xcode 27.1 macOS/iPhoneOS SDKs. Neither
successful metadata job grants build, runtime, licence or redistribution clearance.

## 10. Corrected compiler-runtime identity

LLVM `llvmorg-18.1.3` is the annotated tag
`ae96967dcb2001160069230bbb94d549384b28c1`, pointing to commit
`c13b7485b87909fcf739f62cfa382b55407433c0`. Official
[Clang Darwin driver source][clang-kext] identifies `cc_kext` as compiler-rt
support under Clang's resource directory, not corecrypto or an SDK-root archive.
The [Darwin runtime build rules][compiler-rt-kext] include compiler builtins and
six profiling sources with `-mkernel` / `KERNEL_USE`.
The [compiler-rt licence][compiler-rt-license] contains Apache 2.0 with LLVM
exceptions, legacy notices and per-file third-party exceptions; it does not
relicense Apple's installed toolchain archives or XNU/corecrypto.

The existing UniXNU pin's [Linux runtime recipe][unixnu-runtime] uses the
profiling sources with separately installed XNU/Libc headers. It was reviewed as
a reference only: its truncated builtins set, different target/LLVM revision and
warning suppression were not adopted; its setup/launcher was not executed.
The earlier SDK/KDK observations remain valid only for the searched roots/names.
The [first native compiler-runtime inventory](docs/evidence/2026-12-02-compiler-runtime.md)
rejected an architecture list; it did not establish absence. The source-backed
Darwin-slice classifier correction retained the exact-arm64/symbol gate, and the
native follow-up found both real runtime archives with generic arm64 and all four
inspected defined profiling symbols. No archive was staged/exported or licensed
input use cleared.

For the source ABI comparison, LLVM 21.1.0 tag
`827731c0bf12b0ce8d70e15ebf9f731e7961fe51` resolves to
`3623fe661ae35c6c80ac221f14d85be76aa870f1`. Its
[`InstrProfilingInternal.h`](https://github.com/llvm/llvm-project/blob/3623fe661ae35c6c80ac221f14d85be76aa870f1/compiler-rt/lib/profile/InstrProfilingInternal.h#L22-L42)
has the XNU-shaped 12-pointer size helper and 9-pointer writer. LLVM 18's size
helper has only eight parameters under the same exported name; symbol presence
alone is insufficient. Neither source revision is asserted to be Apple's exact
installed runtime provenance.

The original in-memory runtime-member reader uses pinned XNU's
[`fat.h`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/EXTERNAL_HEADERS/mach-o/fat.h),
[`loader.h`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/EXTERNAL_HEADERS/mach-o/loader.h)
and
[`machine.h`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/mach/machine.h)
for FAT32/Mach-O/ARM64 subtype layouts. Official LLVM's
[`Archive.h`](https://github.com/llvm/llvm-project/blob/3623fe661ae35c6c80ac221f14d85be76aa870f1/llvm/include/llvm/Object/Archive.h)
and
[`Archive.cpp`](https://github.com/llvm/llvm-project/blob/3623fe661ae35c6c80ac221f14d85be76aa870f1/llvm/lib/Object/Archive.cpp#L317-L349)
document the 60-byte ar header, bounded BSD inline names and even member alignment.
These are format references, not copied parser code or redistributed libraries.
The [actual native member report](docs/evidence/2026-12-02-runtime-members.json)
checked 291 macOS / 182 iPhoneOS generic-arm64 object headers, the six profiling
objects and four defined symbols. All 98 project tests passed on that runner;
no archive was staged, executed or exported.

## 11. Private-output compilation references

The [private compilation continuation](docs/evidence/2026-12-02-private-compilation.md)
actually generated/installed AvailabilityVersions at its existing pin, preserving
the template headers' APSL notices and without publishing generated files.
The installed DSL stops at iOS 17.3; its successful generation is not a newer
target-version or SDK claim. CMake's documented out-of-source
[`--build --target install`](https://cmake.org/cmake/help/latest/manual/cmake.1.html#build-a-project)
workflow and the pinned component's own CMake rules were followed.

BearSSL's pinned `src/config.h` / `src/inner.h` document portable byte access
versus the autodetected x86 unaligned path. Strict host checks selected the
portable path that the same source already selects for ARM64, rather than
suppressing UBSan or modifying provider data/assertions.

The selected
[`libfirehose_kernel` Xcode target](https://github.com/apple-oss-distributions/libdispatch/blob/701f4d1a24ae9c6863901bbbb22624b7d1b87321/libdispatch.xcodeproj/project.pbxproj#L2095-L2110)
has only sources/frameworks/headers phases, no shell phase/custom build rule or
target dependency. The already reviewed xcconfig supplies inherited kernel flags;
the new experiment does not execute the ignored upstream environment launcher.

Artifact-location correction is grounded in the existing XNU pin's
[`MakeInc.def`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/makedefs/MakeInc.def)
(`mach` prefix for non-macOS),
[`MakeInc.cmd`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/makedefs/MakeInc.cmd)
(configuration-to-object-directory mapping), and
[`MakeInc.kernel`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/makedefs/MakeInc.kernel)
(TARGET build products versus separate symbol-install rules). The next native
artifact check uses the real pinned port's `tests/inspect_kernel.c` and
`uefi/XnuLoader/MachO.c`, already reviewed as actual loader/host-parser sources;
they are not imported into this repository.

The independent BOOT inspector follows the official
[Android boot-image header v1 layout](https://source.android.com/docs/core/architecture/bootloader/boot-image-header#boot-image-header-version-1),
the Mu pin's `Resources/Scripts/mkbootimg.py`, and the selected port's
`scripts/package-boot.py`, `uefi/XnuLoader/BootPayload.c` and `BootMetadata.h`.
Only the selected unpersonalized profile is supported. These are format
references, not imported implementations. Actual DTB bytes were compared with
the board-overlay pin's `mu-silicium-overlay/Resources/DTBs/beyond2lte.dtb`;
they are not a tracked Mu-root input or proof of the connected handset's layout.

The [iOS 27 metadata check](docs/evidence/2026-12-02-ios27-input-metadata.md)
used IPSW.me only as a public archive locator, then read bounded ranges of the
Apple-hosted 27.2/24B119 archive itself. Its BuildManifest product/build/board
identity was checked; no full archive hash, payload signature, extracted userland
or Exynos ABI/runtime was verified. The baseline pins and build target remain
unchanged. External HakiOS compatibility observations are attributed to that
project, not treated as this project's successful port.

The [actual Apple sanitizer diagnostic](docs/evidence/2026-12-02-native-sanitizer-01.json)
is more specific than generic LLVM platform documentation: this selected Apple
runtime rejects `detect_leaks=1` even for a clean program, while actual fatal
ASan/UBSan controls work without that opt-in. Leak detection is explicitly
unavailable, not a passed check or a reason to disable either sanitizer.

For the newly authorized encrypted-only delivery route, age
[`v1.4.0`](https://github.com/FiloSottile/age/releases/tag/v1.4.0) is pinned to source
`27282b6f4feedd127d810e21e119d1ca61fcbadb`. Reviewed the versioned CLI manuals,
[`pq.go`](https://github.com/FiloSottile/age/blob/27282b6f4feedd127d810e21e119d1ca61fcbadb/pq.go)
and current PQ policy, retaining its BSD-style age/Go notices with the verified
local tools. The [transfer evidence](docs/evidence/2026-12-02-encrypted-transfer.md)
records archive hashes, actual hybrid-encryption/tamper checks and the observed
partial-output failure. No third-party implementation was imported into Git.

`actions/upload-artifact` v7.0.2 is pinned to
`cf430e030ddbb5b0abf93d22962f4752f3646cd9`. Reviewed its action metadata, upload
orchestration and MIT notice: Node 24, exact path selection, explicit missing-file
failure, one-day minimum retention and immutable artifact behavior when overwrite
is false. It is an external pinned action, not imported code. Artifact access and
deletion are not confidentiality/erasure guarantees; only pre-upload encryption
protects stored kernel content. The new job is restricted to public repositories
and a standard runner under the official GitHub Actions billing rules.

For the reconnect/layout investigation only, Heimdall upstream
`3997d5cc607e6c603c6e7c0d07e42e9868c62af2` was inspected at
[`DetectAction.cpp`](https://github.com/Benjamin-Dobell/Heimdall/blob/3997d5cc607e6c603c6e7c0d07e42e9868c62af2/heimdall/source/DetectAction.cpp),
[`PrintPitAction.cpp`](https://github.com/Benjamin-Dobell/Heimdall/blob/3997d5cc607e6c603c6e7c0d07e42e9868c62af2/heimdall/source/PrintPitAction.cpp)
and `BridgeManager.cpp`. Their MIT notices were read; no code was imported,
binary acquired or command executed. Enumeration-only detection does not prove
model/layout. Device PIT reading starts an Odin session and reboots by default
unless explicitly prevented; verbose USB output can expose serial numbers.
This preliminary source review does not establish a safe complete acquisition
recipe or compatible Windows driver binding, and grants no flash clearance.

The owner-supplied G975FXXUHHXJ1 stock set is an offline reference, not a new
redistribution dependency. Its actual archive/RBS-MD5 and bounded component/PIT
checks are recorded in the [stock evidence](docs/evidence/2026-12-02-stock-recovery-reference.md).
The PIT field layout was compared with the same Heimdall pin's
`libpit/source/libpit.h` and `libpit.cpp`; no implementation was imported and
no universal UFS sector size or live geometry was assumed.

Existing Linux liblz4 1.9.4 decoded complete standard frames using its documented
`LZ4F_createDecompressionContext` / `LZ4F_decompress` API with default checksum
verification. Its installed BSD-2-Clause notice was retained; no new binary was
downloaded or installed. Current official LZ4 frame documentation and real
round-trip/error/size controls were used; Context7 lacked a separately indexed
1.9.4 manual, so no exact-version documentation retrieval is claimed.
The [actual complete package](docs/evidence/2026-12-02-complete-boot.md) used the
previously reviewed unchanged port packager and Mu mkbootimg pins. No proprietary
component, image or third-party source was committed or added to a public release.

For actual iOS 27 input acquisition, ipsw v3.1.758's annotated tag
`c74e29769367f72a540f70344ff4db80c62eb2ef` resolves to
`b7c78d3da084aaab765a526bbda30dc6785eec20`. Reviewed the versioned
`cmd/ipsw/cmd/root.go`, `extract.go`, `fw/aea.go`,
`internal/commands/extract/remote_files.go`, `remote_prefix.go`, relevant Search
driver, `internal/download/range_reader.go`, and `pkg/aea/{aea,reader,decrypt}.go`.
The explicit ranged path is a source-backed candidate, not native execution or
whole-image authentication. Source/release notices identify MIT; the release
archive's notice matched the pin. Hashes, real envelope observations, rejected
assumptions and actual adapter controls are in the
[ranged-input evidence](docs/evidence/2026-12-02-ios27-ranged-input.md).
Context7 supplied current documentation, not a separately indexed 3.1.758 manual;
the exact pin was inspected directly. No code tree or key material was imported.

The first native probe's actual FCS HTTP-301 response identifies the same-key
Apple CDN migration, not an arbitrary redirect policy. Its
[diagnosis and exact exception](docs/evidence/2026-12-02-ios27-ranged-input.md)
retain the original failure. Python's official
[`HTTPRedirectHandler.redirect_request`](https://docs.python.org/3/library/urllib.request.html#urllib.request.HTTPRedirectHandler.redirect_request)
and `ProxyHandler({})` documentation informed the original restricted handler;
the real local request followed one permitted hop without reading key material.

The next [loader-contract slice](docs/evidence/2026-12-02-ios27-loader-contracts.md)
uses the existing XNU pin's `EXTERNAL_HEADERS/mach-o/loader.h` definitions of
`MH_DYLINKER`, segment/dylinker/build-version/entry/linkedit commands. Its original
bounded inspector does not import Apple implementation code. Binary-plist parsing
uses Python's documented `plistlib.loads(..., fmt=FMT_BINARY)` behind explicit
size/object/table/depth bounds. The unchanged port's cache/seed generator remains
an inspection reference, not a reused 27.x payload or authorization to change it.

For the [shared-cache geometry continuation](docs/evidence/2026-12-02-ios27-shared-cache.md),
Apple's dyld **fd8d0c4d52320ebf64db34f3cb280310d905c5ae**
[`include/mach-o/dyld_cache_format.h`](https://github.com/apple-oss-distributions/dyld/blob/fd8d0c4d52320ebf64db34f3cb280310d905c5ae/include/mach-o/dyld_cache_format.h)
defines the declared cache-set span, maximum slide and mapping fields. Its APSL
notice was retained privately; only original inspector code and metadata are
published. Prefix inspection is not validation of unread cache/subcache data.

The sparse helper uses Go **1.27.4**, since the pinned ipsw module requires Go
1.27 rather than the runner inventory's default 1.26. Official archive pins:

- `go1.27.4.darwin-arm64.tar.gz`, 68,231,011 bytes, SHA256
  `91a44a2b8a716600ad94a4f143e156116620db8828086a6e3602291be9bd0bb4`.
- Local standard-library tests: `go1.27.4.windows-amd64.zip`, 79,077,744 bytes,
  SHA256 `178ab98950ac69ab25069307dc6ade79f3816e414cce95b4da166a115cde1e7e`.
- Complete-input local inventory: `go1.27.4.linux-amd64.tar.gz`, 70,680,823 bytes,
  SHA256 `7226736c2339719cda28fbf3a54d71aa63bcefe376e98cef00034268dab24840`.

Pins came from the [official release index](https://go.dev/dl/?mode=json).
Go's BSD notice and PATENTS are retained with the isolated tools. The
[official telemetry documentation](https://go.dev/doc/telemetry#configuration)
backs `go telemetry off`; only the owned tool configuration is changed.
No global tool installation or telemetry upload is enabled.

The ipsw pin requires go-apfs **v1.0.33**, annotated tag
`6973be2ceac525f81d5b38c14067b9738b15bc79`, resolving to
**7276edc9498844cb9bc19708372f50b6af5983b8**. Its
[`reader.go`](https://github.com/blacktop/go-apfs/blob/7276edc9498844cb9bc19708372f50b6af5983b8/reader.go)
provides bounded `OpenReader`, physical directory/inode reads and `ReaderAt`
access; SHA256 `531b73b203a582e235875b335bc076ff83d211847275445bcc6ca1e60ad7b3a9`.
Its licence is **Apache-2.0**, not assumed to be the ipsw CLI's MIT licence.
These sources/notices remain private external dependencies, not imported code.

The [family-metadata continuation](docs/evidence/2026-12-02-ios27-cache-family.md)
uses the same pinned Apple cache-format structs and AEA/APFS APIs. The external
HakiOS pin's `kernel/patches/0006-bsd-process.patch` was inspected as a process-ABI
lead: its comments attribute the 24B119 attribute-size/tail offsets to selected
libsystem setters. No patch/code was imported and no new field semantics,
copy-in compatibility or Exynos runtime was inferred from that external account.

The original spawn-function reader follows the same pinned cache-format
`imagesOffset/imagesCount`, 32-byte `dyld_cache_image_info` and per-member mapping
fields, plus pinned XNU's
[`loader.h`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/EXTERNAL_HEADERS/mach-o/loader.h)
segment, export and `LC_FUNCTION_STARTS` layouts. The ipsw pin's
[`image.go`](https://github.com/blacktop/ipsw/blob/b7c78d3da084aaab765a526bbda30dc6785eec20/pkg/dyld/image.go)
independently distinguishes VM member selection from linkedit-relative offsets.
No new third-party dependency or reader-registration patch is used.

Numeric operand observations use LLVM **3623fe661ae35c6c80ac221f14d85be76aa870f1**
[`AArch64InstrFormats.td`](https://github.com/llvm/llvm-project/blob/3623fe661ae35c6c80ac221f14d85be76aa870f1/llvm/lib/Target/AArch64/AArch64InstrFormats.td):
`BaseLoadStoreUI`, `BaseLoadStorePairOffset` and `BaseMoveImmediate`.
Only those scalar offset/move-zero encodings are recognized; all other words
remain explicitly unclassified. The original nine-instruction assembly control
must produce the expected encodings using native Clang before actual acquisition.
No LLVM implementation, external disassembler or Apple instruction bytes are
published.

The guarded-leaf refinement uses the same LLVM pin's `BaseCmpBranch` and
`BaseBranchReg` encodings for CBZ/RET. Its entire eight-word pattern is checked,
not inferred from a store operand alone; native assembly of an original control
is still required before recognizing actual setter bodies. Prefix traversal
remains within the already bounded export metadata of the selected image.

The original security-wrapper control references pinned XNU's
[`posix_spawnattr_set_use_sec_transition_shims_np`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/libsyscall/wrappers/spawn/posix_spawn.c#L934-L970)
and the same pin's `bsd/sys/spawn_internal.h` legacy security-option values.
Its 32-bit output offset and expected function hash come from this project's
actual 24B119 observations, not the old header. Byte equivalence of an original
compiled control is not a newer XNU policy implementation or runtime proof.

The separate AppOS byte-input stage uses Python's documented
[`ZipFile.open`](https://docs.python.org/3.14/library/zipfile.html#zipfile.ZipFile.open)
member stream and
[`os.link`](https://docs.python.org/3.14/library/os.html#os.link), with original
bad-CRC and intervening-destination tests on the actual local standard library.
It does not call `testzip`/`extractall` across the restore archive. Component
offset/length/method and SHA384 come from the already inspected fixed manifest
and ZIP metadata, not a new unpinned firmware locator.

For the retained-ciphertext diagnostic, the same ipsw **v3.1.758** source pin's
`cmd/ipsw/cmd/fw/aea.go` explicit PEM/decrypt flags and
`pkg/aea/{aea,decrypt}.go` key selection, root/cluster/segment/padding HMAC and
full-output-size checks were inspected. The Linux x86_64 release archive is
46,506,187 bytes, SHA256
`e093ace2423bfb1f3274915014c7042d2ed194b48e97dfbe60460bb10563386f`;
its 137,090,040-byte ELF executable is SHA256
`4a0c30a7c8124429d82a19e3a63277e6d0a5413607c67114d1bd2715f2a15268`.
The original MIT notice is retained privately. Release digest/provenance checks
are not a complete binary audit or image-signature/permission clearance.

The reusable local decoder uses that same command/source contract, including
the pure-Go output name rule (remove only the input's final extension, so a
retained `.aea.partial` produces `.aea` plaintext in the new output directory).
Native process limits follow GNU's
[`timeout` invocation](https://www.gnu.org/software/coreutils/manual/html_node/timeout-invocation.html)
and Python's
[`resource.setrlimit`](https://docs.python.org/3/library/resource.html#resource.setrlimit).
The timeout/resource binaries were found locally; no system package was installed.

The local APFS inventory uses go-apfs v1.0.33's same physical Reader API. Its
public File exposes logical size and Go mode bits, **not** complete owner/group/
xattr metadata, so it is not selected as a verified copy-fidelity implementation.
The module archive/go.mod h1 sums were cross-checked with the existing pinned
ipsw `go.sum`. Its existing lzfse-cgo **v1.3.0** annotated tag
`533947f6259aab8d6d8e6d59f918a5990d6c773e` resolves to
`0cd09c4d42f6c87a2757c3dede3c8dc030265274`. Reviewed Cgo include directives and
the MIT wrapper notice; notices for its bundled codec sources remain separate.
No external setup/install script or reader-library patch is used.

For the inventory refusal diagnostic, the same go-apfs pin's `types/apfs.go`
`ApfsSuperblockT.NumFiles/NumDirectories/NumSymlinks/NumOtherFsobjects/NumSnapshots`
and read-only `apfs.Open` path were inspected. The original counter helper emits
only those scalar counts and an overflow-checked sum, not volume UUIDs/names,
paths, a completed traversal or permission to raise the entry allowance.

For N104 presentation research, the retained fixed manifest and a bounded ZIP
directory query identify `Firmware/all_flash/DeviceTree.n104ap.im4p`; see the
[metadata-only record](docs/evidence/2026-12-03-ios27-n104-profile-metadata.json).
The same ipsw pin's `cmd/ipsw/cmd/device_tree.go` and
`pkg/devicetree/{image,devicetree,props}.go` were inspected. The local IM4P path
parses/decompresses data without executing it; that does not make its generic
recursive/property allocation path a project-bounded parser. Remote/OTA fallback
is not selected. Subsequent bounded local inspection matched the complete IM4P
reference and observed the fixed software traits; see
[measured N104 presentation](docs/evidence/2026-12-03-n104-profile-observed.json).
The full tree stays private; no Samsung hardware/P3 capability or image signature
authentication is inferred from these Apple source traits.

New userspace filesystem-tool candidates remain source-inspection-only:
`justtestingafewthings/libdmg-hfsplus` at
`a220c95d4b5693bf52f2ff018d06e2c65814f635` and `NSSpiral/libdmg-apfs` at
`66c4edaf50d24a5a94ed3a04bd5b421b8b4da330`; the historical upstream reference is
`planetbeing/libdmg-hfsplus` at `7ac55ec64c96f7800d9818ce64c79670e7f02b67`.
Their README/build/test/license boundaries and the Debian hfsprogs `-s`/`-J`
manual were inspected, not executed or accepted as a faithful root builder.
See [specific capability gaps](docs/evidence/2026-12-03-userspace-filesystem-tools-source.md).

The official Ubuntu noble hfsprogs package metadata/download SHA256 and original
notice were checked for a private host-tool-only fixture; see
[exact staged files and limits](docs/evidence/2026-12-03-hfsx-host-fixture.md).
The already pinned Apple HFS `core/hfs_format.h` defines HFSX, volume/journal
masks, packed volume/JIB and catalog-header layouts. Its
`newfs_hfs/makehfs.c:WriteJournalInfo` explicitly sets the need-init mask and
zeroes the fresh journal; do not treat that source observation as an actual
initialized journal or change its flag to obtain readiness.

The bounded inode projection separately source-checks the existing go-apfs pin's
`types/{j,dstream,omap,btree}.go` public typed inode/xattr fields and exact-object
record lookup. This is a second public API path, not a claim that the modern
File interface acquired UID/GID support or that all stream/xfield data is copied.
Raw protection/flag values remain observations, not an implemented policy mapping.

The bounded raw xattr reader follows the same pin's typed filesystem/Fext extent
records and public `GetFextRecordsForPrivateID`, as also used by its private
resource-fork lookup. Our adapter adds explicit geometry/budget/crypto/flag and
exclusive-output/readback gates without modifying the module. Raw fork bytes
remain private and are not an execution or all-metadata/copy proof.

The original root namespace composer follows only the pinned port's
[`ios-userspace-root.md`](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/ios-userspace-root.md)
cryptex placements and
[`prepare-ios-root.py`](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/scripts/prepare-ios-root.py)
counterpart-preservation/fallback rules. Those sources were inspected, not
executed. Their preference/activation mutations and host-mount assumptions are
not adopted. All original OS/cryptex inventory references remain explicit;
missing directory metadata and full copy/journal fidelity remain unverified.

The ordinary-data packer uses that same unmodified go-apfs pin's `reader.go`
`OpenReader`/`OpenFileID`/`File.ReaderAt` logical-data contract, including bounded
decmpfs decoding. The public File API still does not expose complete numeric
ownership/xattrs. Blob/index readback therefore does not imply metadata fidelity,
an APFS seal or a ready HFS image. The original module sum file and the pinned
reader SHA256 remain unchanged in the accepted private helper build.

The separate whole-inode numeric-stat adapter uses the same pin's
[`types/btree.go`](https://github.com/blacktop/go-apfs/blob/7276edc9498844cb9bc19708372f50b6af5983b8/types/btree.go)
`GetFSRecordsForOid` and per-image `EnableNodeCache(256)`, plus typed
`JInodeVal`/`Xfield`/`JDstreamT` fields in `types/{j,xf,dstream}.go`.
`pkg/disk/dev.go:Open` uses read-only `os.Open`. Directory-child and hardlink
sibling records are separately bounded by the hash-bound physical inventories;
the original eight-inode sampler remains unchanged. This projection exports
selected numeric/FinderInfo/data-stream observations, not all xfield/xattr values
or an HFS mapping. Context7 returned no indexed go-apfs API manual; the actual
unchanged module source was inspected directly, not replaced with another reader.

The FILE_INFO refusal diagnostic also inspected Apple's
[APFS format reference](https://developer.apple.com/support/downloads/Apple-File-System-Reference.pdf),
2020-06-22 edition, pages 155–158. The privately retained 532,193-byte PDF is
SHA256 `74c3db584971aea2b11549ca25799ead824e1bd8994e94cd3f8665ce5aea79cc`.
The PDF describes `info_and_lba` as a physical block address and `hashed_len` as
a block count. Applying that address interpretation to the fixed 24B119 input
has now failed a real control; the description must not override measured input
evidence. The unchanged go-apfs pin's
`types/sealed.go` exposes these unexported record types with exported scalar
fields, but its hash array has zero length; `types/btree.go` reads that fixed
descriptor, not the variable hash bytes. Descriptor geometry is not hash/seal
verification. No PDF text, third-party source or file hash bytes are published.

The already listed `NSSpiral/libdmg-apfs` pin's `apfs/seal.c`,
`root_hash_adjust_file_info`, instead uses `off = lba` directly as a file/dstream
**byte offset**, while multiplying the declared length by the container block
size. This is a source lead for the unit mismatch, not accepted as a universal
format rule or this project's native proof. Verify actual descriptor coverage
against the inventoried file and separate Fext mapping before correcting the
experimental projection. No candidate code was imported or executed.

The subsequent original v3 control and tail now measure agreement with that
file-relative byte-offset interpretation on the fixed inputs: 332,293 fixed
descriptors across 298 tail inodes match exact rounded-file coverage and 298
independently queried Fext extents. The prior physical-v2 refusal remains
preserved. This is measured descriptor/mapping agreement, not independent
verification of variable digests or a universal newer APFS format rule.
See [actual numeric collection](docs/evidence/2026-12-03-root-inode-stats-03.json).

The same unchanged `types/j.go` names internal bits 14/15/18 as has-resource-fork,
no-resource-fork and has-uncompressed-size, and BSD bit 5 as compression. Those
are the only measured internal/BSD bits in the accepted numeric collection.
`types/xf.go` identifies the observed xfield types 4/8 as name/data-stream.
These source names guide an explicit conversion policy; they do not prove
unexported xattr contents or authorize silently stripping metadata.

The separate original xattr catalog follows the same pin's typed
`JXattrValT`/`JXattrDstreamT` and `types/decmpfs.go` fixed little-endian 16-byte
header layout. It does not invoke that decoder or read stream values.
`reader.go:Readlink` removes exactly one trailing NUL; our bounded embedded
symlink hash uses that same rule, preserving the original raw embedded digest
separately. The header's declared compression type is an observation, not an
accepted codec or permission to discard a ResourceFork.

For the full-fork refusal, the same pin's `reader.go:531` selects the physical
extent tree whenever `extentRoot` is present. Its legacy
`apfs.go:resourceForkExtents` also permits Fext fallback after a filesystem lookup
error. This project's first large-fork adapter instead stopped on the wrong
filesystem-record count before querying Fext. The actual failed request returns
2,067 FILE_INFO and no filesystem extents, with Fext present; counts do not
export/verify variable hash bytes or any APFS seal. A tested namespace correction
must keep every per-tree count, identity, flag, crypto and geometry bound.

For exact embedded-value recovery, the unchanged reader's `decodeInline` path
skips one leading payload byte for compression type 9; the legacy decoder notes
that this byte's general meaning is unconfirmed. This project measures `0xcc`
in all 1,771 fully read type-9 stream values. The original recovery function
supports that candidate only when the complete original embedded length and
SHA256 match; no alternate marker or metadata guess is accepted. Type-4/type-14
header and symlink candidates are likewise bound to the previously measured raw
value hashes. No third-party decoder or firmware bytes are published.

The original inert-journal byte controls follow the existing Apple HFS pin's
`core/hfs_journal.c:journal_create`, `size_up_tbuffer`, `write_journal_header`
and `core/hfs_journal.h` layouts. The current checksum covers 44 header bytes,
excluding the sequence field; block-list checksum coverage is 32 bytes.
Transaction flag 1 additionally requests payload checksums in kernel replay.
The pin's userspace `lib_fsck_hfs/fsck_journal.c` does not enforce those payload
checksums, so the original strict preflight must not inherit that omission.
The narrow control is little-endian/non-wrapping only, not a general recovery
engine, native `journal_create` execution or proof of crash durability.

For private reference compilation only, official Ubuntu
`libblocksruntime-dev 0.4.1-1.1build1 / amd64` is 7,606 bytes, SHA256
`487088c7e001777d4eb35b8c900836fcc2f5fe00cb68f33b3fc46626b4bc5e31`,
matching retained APT metadata and the official archive. Only regular data
members were extracted privately, retaining its copyright; no package scripts,
installation or symlink fallback were used. Clang's official
[Blocks specification](https://clang.llvm.org/docs/BlockLanguageSpec.html),
[ASan](https://clang.llvm.org/docs/AddressSanitizer.html) and
[UBSan](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html) document
the native compilation boundary. Context7 has no exact 18.1.3/HFS API manual;
current Clang documentation and the exact HFS source were checked separately.

The private native reference now passes initialization/nonempty replay controls.
Only original harness/adapters are published under `scripts/hfs-journal-control/`;
no Apple reference source or binary is imported. The type-only UUID adapter uses
the existing XNU pin's `bsd/sys/_types.h:101-102` 16-/37-byte declarations, with
compile-time assertions against the actual HFS header/JIB layout. The HFS root
`APPLE_LICENSE` is an older 1.2 text; inspected source files carry APSL 2.0
notices, and both those notices and the existing XNU APSL 2.0 text are retained
privately. No blanket licence or Apple-input-use clearance is inferred.

The complete root name audit is deliberately **ASCII-only**, matching every
measured leaf name. Apple's archived
[TN1150 Unicode subtleties](https://developer.apple.com/library/archive/technotes/tn/tn1150.html)
describes HFSX decomposition and binary case-sensitive comparison; no general
Unicode normalizer is implemented or claimed by this profile. Its privately
retained 303,567-byte HTML is SHA256
`fd1ca22de7ec38c044bcc726b5bc14b5b0ee63f1b242039f8bc4f3728e247cb5`.
The existing XNU pin's `bsd/vfs/vfs_utfconv.c:583-589` and the private writer
pin's `hfs/catalog.c:catalogKeyRead/catalogKeyWrite` distinguish POSIX colon
from the disk catalog slash. The writer's `manifest.c:nodename` expects its
in-memory presentation, not blindly copied raw disk key bytes. Source inspection
and complete planning-byte reconciliation are not native copier acceptance.

The original ordinary-data blob reader uses the existing inspected OpenSSL
3.0.13 development archive, not a new provider. Its documented
[`EVP_DigestInit_ex`/`EVP_DigestUpdate`/`EVP_DigestFinal_ex` contract](https://docs.openssl.org/3.0/man3/EVP_DigestInit/)
and [3.0.13 source manual](https://github.com/openssl/openssl/blob/openssl-3.0.13/doc/man3/EVP_DigestInit.pod)
require checking success returns and freeing the context on every path.
Context7 supplied current documentation, not separately indexed 3.0.13 text.
POSIX's [`pread`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pread.html)
keeps the descriptor's cursor unchanged; short/error reads intentionally refuse.
The glibc [fortification documentation](https://sourceware.org/glibc/manual/latest/html_node/Source-Fortification.html)
and [2.39 checked declaration](https://github.com/bminor/glibc/blob/glibc-2.39/posix/bits/unistd-decl.h)
explain the actual emitted `__pread_chk` symbol. Context7 returned current glibc
documentation rather than a separately indexed 2.39 manual. The native fault
control wraps both forms without removing the real bound check or disabling
fortification. No glibc/OpenSSL implementation source is imported into Git.

The essential native data-fork bridge uses the exact private writer pin's
`includes/hfs/hfsplus.h`, `hfs/rawfile.c:allocate/rawFileWrite/openRawFile`,
`hfs/catalog.c:newFile/updateCatalog` and `hfs/volume.c:closeVolume`.
Context7 supplied current historical upstream API documentation, not the
selected fork/revision; the actual pinned source and previously built library
sources/sanitizer flags were checked directly. The original bridge calls those
external APIs without copying their implementations. Existing GPL notices and
host libraries remain private. Fresh inert-file native readback and independent
serialized-field/physical-byte/fsck agreement are not full-root or phone proof.

For native namespace/hardlinks, the same writer's `catalog.c` record/thread
APIs are checked against the pinned Apple HFS
[`hfs_format.h`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_format.h),
[`hfs_link.c`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_link.c)
and [`hfs_catalog.c`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_catalog.c).
`hl_firstLinkID` aliases `reserved1`; stub previous/next IDs alias owner/group
fields, not source ownership. Kernel hardlink lookup additionally requires the
stub's create date to match the volume or native private-directory date.
Preserve source-visible ownership/times on the backing inode and distinguish
kernel-generated infrastructure metadata from APFS source metadata.

The actual first namespace control exposed an external writer defect missed by
its own reread: `catalog.c` SHA256
`160f5e01a3d4a0a3de509e96b3e57c9716e44627278c179ce465a43886fc5c11`
omits byte conversion of `reserved1`. The original exact-source transformer
adds only that conversion in a new private derivative, retaining the GPL notice
and byte-identical other archive members. Patched source SHA256:
`6cc7da851ddef7d3096ef98b4bb8809686bd0b532dbe0933fbb0ab020f8808ff`.
The original source/library, old importers and failed image are unchanged.
No Apple/writer implementation is imported into Git.

The separate native ResourceFork bridge uses the same pinned `rawfile.c`:
`forkType` selects the native resource namespace (0xff) from the actual
`HFSPlusCatalogFile.resourceFork` pointer. It does not reinterpret raw bytes or
set compression metadata. Current Context7 historical upstream documentation
confirms the `openRawFile`/`allocate` ownership API; the selected fork's actual
resource/data selection and serialization were inspected directly and exercised
with independent physical readback. This is not a full-image compression policy.

The inactive source-attribute bridge uses the same pin's `xattr.c:setAttribute`
inline-record API and `hfsplus.h` attribute key/data layouts. Attribute values
remain exact, while the two explicitly renamed native keys are original project
policy, **not** Apple-defined aliases or unchanged runtime names. `kHFSHasAttributesMask`
is the native catalog-presence flag, not `UF_COMPRESSED`; the latter and the
active `com.apple.decmpfs` name are refused. Type-4/type-14 fixed headers are
preserved, not decoded. Actual native/raw/fsck controls do not establish type-14
decoder support, whole-root source reconciliation or runtime compatibility.

Native complete-program execution reuses those same inspected HFS APIs and exact
endian-fixed private archive. The independent raw HFSX reader uses the pinned
format layouts, not that archive's readback, and reconciles every allocation bit
and native thread/chain on six inert programs. This still is not full-root proof.

The pinned Apple `newfs_hfs/newfs_hfs.8` describes separate `-I` initial sizes,
but the actual private Ubuntu 540.1 formatter **refuses that newer option**.
Its own allowlisted `-c`/`-N` execution reports the required initial clumps.
The first actual 32-GiB format timed out and is unaccepted; no newer-manual
assumption is substituted for native geometry. The separate 16-MiB empty-header
profile reuses the already tested checksum, explicitly binding its excluded
sequence field. It supplies no general/wrapped replay or kernel durability proof.

The original host-only image cache follows glibc's documented
[`pwrite`](https://sourceware.org/glibc/manual/latest/html_node/I_002fO-Primitives.html)
exact-count contract and
[`fsync`](https://sourceware.org/glibc/manual/latest/html_node/Synchronizing-I_002fO.html)
completion/error contract, preserving the existing checked-read fortification.
Context7 supplied current documentation, not separately indexed 2.39 text.
Only the measured formatter imports are privately interposed; its binary is
unchanged. Actual cache/ABI/error/mutation controls, paired byte-identical root
programs and a fresh full-sized template now pass. This does not establish a
populated root, kernel crash durability or any handset write clearance.

The matched-bootstrap cache derivation uses Python's documented
[`plistlib` binary loads/dumps](https://docs.python.org/3.14/library/plistlib.html),
the existing bounded cache inspector and the pinned port's
`scripts/b2l_launch_cache.py` shared-handoff layout as a format reference.
Only original derivation code and reviewed hashes are published; source/derived
Apple caches and signatures remain private. The read-only admission host core
links the unchanged port pin's `common/cache/{CacheCore.h,CacheSha.c}` privately,
retaining its BSD notice. Real host byte/hash controls and synthetic metadata
tests are not the future XNU vnode adapter or a changed trust/signature policy.
The actual 24B119 extension CodeDirectory has the old admitted 980-byte size but
different exact data/directory hashes; no kernel admission change is inferred.

The actual first full-root failure is retained separately from successful inert
controls. The same pinned writer's `hfs/btree.c` has a global/local bitmap-index
defect in `findFree` and related mark/free bookkeeping. Its exact source is
SHA256 `3771fa0701d66fa6cb5595c33b98f9b099a7938f3e0568a7cee0f937b819b387`.
A private one-member derivative retains the previous catalog fix, source licence
and byte-identical other archive members. The original source/library stay
unchanged. Five small native images remain byte-identical; the additional native
diagnostic is owner-deferred and complete large-tree validation is still pending.

The new matched-root adapter uses the same pinned XNU `bsd/sys/vnode.h`
`vnode_lookup`/`vnode_getattr`/`vn_rdwr` contracts and the port's existing root
mount/type predicate. Requested attributes, residual reads and vnode references
are checked explicitly. Its real adapter body is tested with declared host
boundary doubles; actual XNU compilation/runtime is not inferred from that test.
The new profile changes only the measured detached data/directory pin arrays;
the original implementation bodies and all old profiles remain byte-identical.

The completed second root writer passes independent raw reconciliation and fsck,
but its final native verifier times out. Exact-source profiling measures repeated
catalog-array reallocations, not another writer sanitizer failure. The separate
array-capacity derivative is grounded in glibc's documented
[`realloc` copying/failure contract](https://sourceware.org/glibc/manual/latest/html_node/Changing-Block-Size.html):
failed realloc preserves the old allocation. Context7 returned current docs,
not separately indexed 2.39 text. The existing per-check owner is unchanged;
all original verifier predicates/refusal strings are retained. Native 750,000-item
growth/error controls and mutation pass; whole-root read-only acceptance remains
separate from those helper controls and the successful source compilation.

The pre-flash serial-format reference is `Alephgsm/SharpOdinClient` revision
`b5faccff3d325185edd9b0e609d20f692a1b675f`: its `Odin.cs:DVIF`, `Port/device.cs`
and `Cmd.cs` distinguish a four-byte stateless information request from session,
PIT and flash operations. Selected source and GPL-3.0 notice are retained only in
ignored work areas; the library/commercial successor is not built, run or adopted.
The new DVIF-only body is original and uses no third-party implementation.
Its broader source's delays, permissive reads, flashing methods and reboot calls
are not inherited. Microsoft's
[`SerialPort` documentation](https://learn.microsoft.com/en-us/dotnet/api/system.io.ports.serialport)
defines bounded binary reads/writes and disposal. Context7 returned no relevant
SerialPort library, so the official API page was fetched directly; actual
Framework-host compilation/control results are recorded separately.

The original complete-root archive adapter uses the existing liblz4 1.9.4,
whose public API and frame-format reference are pinned at
[`5ff839680134437dbf4678f3d0c7b371d84f4964`](https://github.com/lz4/lz4/tree/5ff839680134437dbf4678f3d0c7b371d84f4964).
Reviewed `lib/lz4frame.h` and `doc/lz4_Frame_format.md`; retain both notices and
`lib/LICENSE` privately. Context7 supplied current documentation, not indexed
1.9.4 text; exact pinned declarations were inspected separately.
One-MiB independent blocks, explicit 64-bit content size and content checksum
match the already extracted stock BOOT/recovery frame headers. Original host
controls prove native codec roundtrip and refusal behavior, not Odin/device
acceptance. No third-party implementation or new library install is included.
Microsoft's [TabCtrl_SetCurFocus documentation](https://learn.microsoft.com/en-us/windows/win32/api/commctrl/nf-commctrl-tabctrl_setcurfocus)
also documents the owned GUI's tab-selection notification behavior. Selecting
Options and reading its checkboxes is not a Start/flash action.

The direct raw sender uses the same pinned Heimdall `BridgeManager.cpp` and
`FileTransferPacket`/`FlashPartFileTransferPacket`/`EndPhoneFileTransferPacket`/
`SendFilePartResponse` definitions for one-MiB parts, 30-MiB sequences, effective
tail lengths, fixed phone/device/partition fields and indexed acknowledgements.
Its old `SendFile` casts file size to 32 bits and is **not reused**. The pinned
serial reference's `Cmd.cs` separately describes the legacy zero-total setup
and 64-bit total field. Only original code is compiled; both external broader
flashers remain unexecuted, with notices retained. The actual `0x00028000`
session response is recorded as a capability word, not independent proof of
large-image transfer support. See [scoped controls](docs/evidence/2026-12-04-direct-odin-transport-controls.json).

For the actual interrupted transfer, Microsoft's
[`COMMTIMEOUTS`](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-commtimeouts)
and [`WriteFile`](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-writefile)
documentation distinguishes configured serial write limits from cancelled-I/O
completion. Context7 supplied the current official API text. A roughly 30-second
failure interval is a diagnostic observation, not proof of root cause or
permission to raise the limit and retry an unknown partial handset state.

The later offline triage also inspects `topjohnwu/samloader-rs` at
[`9d6cfeb5667c3c87cedf75a800675b7b258bf925`](https://github.com/topjohnwu/samloader-rs/tree/9d6cfeb5667c3c87cedf75a800675b7b258bf925):
`odin/src/{protocol,session}.rs` and `odin/src/usb/serial.rs`, retaining its
Apache-2.0 and MIT notices privately. `MhAhmadAli/odin4`
[`7c4447404b9b19c789356886be2de42180df7b4f`](https://github.com/MhAhmadAli/odin4/tree/7c4447404b9b19c789356886be2de42180df7b4f)
`src/DownloadEngine.cpp`, MIT licence and third-party notices are retained too.
Selected bytes match their pinned Git blob IDs. These implementations differ
on initialization and teardown; neither is executed, imported or accepted as a
fix. Their authors' hardware claims are not this project's runtime evidence.
Microsoft's [`SerialPort.BaseStream`](https://learn.microsoft.com/en-us/dotnet/api/system.io.ports.serialport.basestream)
and [`WriteTimeout`](https://learn.microsoft.com/en-us/dotnet/api/system.io.ports.serialport.writetimeout)
pages document the stream boundary and timeout property. Context7 again returns
no matching .NET SerialPort library; the official pages are read directly.
Attempt02 lacks the native stack/handle. Attempt03 records `SerialStream.Write`
and `EndWrite` with `0x800703E3` (Win32
[`ERROR_OPERATION_ABORTED`, 995](https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--500-999-)).
That identifies the failed operation; it does not identify why it stalled or
why Windows returned the cancellation.

The owner-selected recovery experiment uses the [TeamWin `beyond2lte` release
page](https://dl.twrp.me/beyond2lte/twrp-3.7.0_9-2-beyond2lte.img.tar.html)
and companion referenced in the [maintainer's device
thread](https://xdaforums.com/t/recovery-official-3-6-1-x-twrp-for-galaxy-s10-e-5g-exynos.4180287/post-83765687).
The SHA256, detached signature and published key are checked privately, with no
mirroring or redistribution. The companion controls AVB; it is not evidence of
an S-Boot Secure Download toggle. Microsoft's
[`BN_CLICKED`](https://learn.microsoft.com/en-us/windows/win32/controls/bn-clicked),
[`WM_SETTEXT`](https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-settext) and
[`WM_GETTEXT`](https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-gettext)
define the owned Odin control path after the file-dialog/UIA refusals.

For the offline recovery alternative, AOSP ADB revision
`1cf2f017d312f73b3dc53bda85ef2610e35a80e9` documents
[non-PTY shell and OTA sideload](https://android.googlesource.com/platform/packages/modules/adb/+/1cf2f017d312f73b3dc53bda85ef2610e35a80e9/docs/user/adb.1.md)
and [separate shell v2 streams and exit status](https://android.googlesource.com/platform/packages/modules/adb/+/1cf2f017d312f73b3dc53bda85ef2610e35a80e9/docs/dev/services.md).
The same reference's [transport selection](https://android.googlesource.com/platform/packages/modules/adb/+/1cf2f017d312f73b3dc53bda85ef2610e35a80e9/client/adb_client.cpp)
and [shell frame definitions](https://android.googlesource.com/platform/packages/modules/adb/+/1cf2f017d312f73b3dc53bda85ef2610e35a80e9/shell_protocol.h)
guided a live, inert ADB test. On the existing Windows client, a separate
diagnostic measured input truncation at Control-Z and output LF-to-CRLF
expansion. The local server's raw shell v2 stream preserved all 4 KiB and the
remote exit status. These results do not validate a full-size transfer.

For the PID 1 follow-up, the pinned [HakiOS 24B119 bring-up notes](https://github.com/oosexgang/hakios-xnu-kernel/blob/d07af09f92ab284d73f00969803dbda04d59b796/Documentation/darwin26-boot.md#L143-L153)
attribute their launchd abort at early boot completion to a missing
`security.mac.lockdown_mode_state_public` query. The [patch at that pin](https://github.com/oosexgang/hakios-xnu-kernel/blob/d07af09f92ab284d73f00969803dbda04d59b796/kernel/patches/0006-bsd-process.patch#L1551-L1575)
documents the 64-bit userspace result. No HakiOS implementation was imported.
The [pinned XNU state and legacy OID](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/lockdown_mode.c#L38-L54),
[`SYSCTL_PROC` declaration](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/sys/sysctl.h#L527-L546),
and [existing widening handler](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/kern_newsysctl.c#L1500-L1539)
support the B2L compatibility leaf. Its write access remains governed by
[unchanged sysctl dispatch](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/kern/kern_newsysctl.c#L1852-L1857).
The [pinned dyld shared-cache pointer layout](https://github.com/apple-oss-distributions/dyld/blob/fd8d0c4d52320ebf64db34f3cb280310d905c5ae/include/mach-o/fixup-chains.h#L275-L299)
informed the second pass at locally resolving the caller's block and stubs.
Apple's [open-source Libc reference](https://github.com/apple-oss-distributions/Libc/blob/71bbe350ab79eef58113991d817ccc6165061a64/stdlib/FreeBSD/abort.c#L178-L192)
records `abort_report_np` calling `abort`; this public revision is a reference,
while the call into that symbol was observed in the actual 24B119 cache.
Context7 was unavailable due to quota; these sources were checked directly.

For the [Lockdown Mode runtime and display diagnosis](docs/evidence/2026-12-04-ios27-lockdown-userspace-display.json),
Mandiant's `macos-UnifiedLogs` [v0.7.0](https://github.com/mandiant/macos-UnifiedLogs/releases/tag/v0.7.0)
resolves to `09e6e6e43098a71d48250af552d732f630929208`. The Linux x86-64
example iterator archive is 1,582,297 bytes, SHA-256
`7192a187f93c6fb8eafdad9885522e73dc2ae7a9a5000f5957edd4fcd0ca1c82`.
Its Apache 2.0 notice is retained locally. Reviewed the exact example CLI,
logarchive provider and shared string parser. Only the local archive reader
ran, with bounded output and runtime; no on-device or online decoder was
used. Context7 was unavailable due to quota, so the pinned source and the
official [LLVM command reference](https://llvm.org/docs/CommandGuide/llvm-mc.html)
were checked directly. The already staged LLVM 18.1.3 decoder verified
selected AArch64 wrapper bodies after an original instruction control.

The existing port pin's [framebuffer driver](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/iokit/Kernel/arm/B2LFramebuffer.cpp)
and [iOS 26 swap offsets](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0061.md#L18-L31)
are the comparison baseline. Pinned XNU's
[`IOReturn.h`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/iokit/IOKit/IOReturn.h#L136-L154)
and [`device.defs`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/device/device.defs#L93-L99)
identify the return code and in-band bound. The 24B119 record size and
field positions come from the privately inspected, accepted iOS 27 cache.

After two native BearSSL transport failures, the framebuffer variant
fetches `7bea48e5e850ab4cafbe68d3765cdaba13a86d6f` from the
[status-im mirror](https://github.com/status-im/BearSSL/commit/7bea48e5e850ab4cafbe68d3765cdaba13a86d6f).
The official and mirror Git tree IDs both match
`a8f933a27b14eaf3a348fe9b294bf4262dbb216c`. Their identical complete Git
archives have SHA-256
`a50dd8ae1eb20fc850c60cae6404f7426fd3f252e295f528d0ed59a6d9164124`;
the verified `LICENSE.txt` remains part of the staged source. Only the
fetch transport changes for this variant.

The [framebuffer runtime timing](docs/evidence/2026-12-04-ios27-framebuffer-runtime.json)
uses the pinned decoder's
[`header.rs`](https://github.com/mandiant/macos-UnifiedLogs/blob/09e6e6e43098a71d48250af552d732f630929208/src/header.rs)
and
[`timesync.rs`](https://github.com/mandiant/macos-UnifiedLogs/blob/09e6e6e43098a71d48250af552d732f630929208/src/timesync.rs).
Context7 was unavailable due to quota. The trace headers and timesync agree
on the measured 500/13 ns ratio; the selected events have a unique inverse
through the pinned decoder's offset calculation. No decoded wall-clock
timestamp or time from the power button is inferred. The earlier B2L
[0092 measurements](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0092.md)
identify a specific VM metadata cost in their own build. The current kernel
already has their range-lock path, and the fresh selection has no emulation
cost snapshot identifying the present slowdown.

For the [setup follow-up](docs/evidence/2026-12-05-ios27-hfs-attributes.md), the
HakiOS pin's [canonical-path and EDR observations][hakios-boot] are comparison
leads. The pinned HFS
[`hfs_vfs_getattr` masks](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_vfsops.c#L4242-L4264)
and pinned XNU's
[`attr.h`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/sys/attr.h#L567-L580)
distinguish the already advertised `ATTR_CMN_FULLPATH` from the missing
extended-volume mask. The same pinned
[`vfs_attrlist.c`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/bsd/vfs/vfs_attrlist.c)
builds the per-file link and real-device values. Only the exact private
24B119 client inspection establishes its mask intersection and requested
bit groups. Context7 returned a quota error; the exact public sources and
[LLVM 18.1.3 command reference](https://github.com/llvm/llvm-project/blob/c13b7485b87909fcf739f62cfa382b55407433c0/llvm/docs/CommandGuide/llvm-mc.rst)
were checked directly. No HakiOS implementation or Apple client code is imported.

## Decisions not yet made

For the Exynos 9820 ACPM DVFS clock-pin driver (the `--ios27-compositor-dvfs`
build variant), the protocol is adapted from y2sios
(<https://github.com/stormtroopxyz/y2sios>, `kernel/xnu/files/bsd/dev/redwood_exynos_acpm.c`),
itself a port of Samsung's `acpm_ipc.c` / `cal-if/acpm_dvfs.c`. Only the
protocol logic (SRAM channel-descriptor parse, buffer-channel IPC with a bounded
20 ms wait, `FREQ_REQ`) was re-expressed as original project code in
`scripts/ios27-root-build.py` (`transform_dvfs`); no source file was imported.
Every mailbox/SRAM address, channel id and domain index is confirmed identical
between the Exynos 990 (y2sios) and the Exynos 9820, and the per-cluster top
OPPs come from the 9820's own device tree,
[`ianmacd/d2s` `arch/arm64/boot/dts/exynos/exynos9820.dts`](https://github.com/ianmacd/d2s/blob/master/arch/arm64/boot/dts/exynos/exynos9820.dts)
(`cpufreq` domains: CL0 1,950,000, CL1 2,400,000, CL2 2,080,000 kHz;
`acpm-ipc-channel`, `cal_id` CPUCL0/1/2). The driver asks ACPM for the top row
once at the end of SMP bring-up; every loop is bounded and every SRAM offset
range-checked, so a layout mismatch changes no clock rather than blocking boot.
This is other authors' protocol evidence (Exynos 990 and a sibling 9820 board).
The [S10+ runtime comparison](docs/evidence/2026-12-06-ios27-dvfs-runtime.md)
now records all three ACPM replies; the resulting clocks were not measured.
HakiOS's own `gpu=0` record
([`darwin26-boot.md`](https://github.com/oosexgang/hakios-xnu-kernel)) further
describes their software-rendered 24B119 UI on different hardware. Its
changes do not establish which requirement prevents Setup on this handset. See
[2026-12-06-ios27-compositor-dvfs-attempt.md](docs/evidence/2026-12-06-ios27-compositor-dvfs-attempt.md).

Third-party checkouts remain under ignored `upstream/` and `out/`; no third-party
code was committed. These references are evaluation inputs, not endorsed
dependencies. Public source availability
does not establish complete licensing, build reproducibility or permission to
redistribute Apple/Samsung binaries. Those checks remain open.

[b2l-status]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/README.md
[b2l-version]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0015-arm64e.md
[b2l-build]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build.md
[b2l-runtime]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/0099-userspace-findings.md
[b2l-latest]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/0100-userspace-findings.md
[hakios-boot]: https://github.com/oosexgang/hakios-xnu-kernel/blob/d07af09f92ab284d73f00969803dbda04d59b796/Documentation/darwin26-boot.md
[unixnu-arm64e]: https://github.com/UniXNU/UniXNU/blob/137740473de6ce9026484f69eb3c5d1703cf77ee/docs/porting/arm64e.md
[uefi-readme]: https://github.com/orhunnx/beyond2lte-uefi/blob/f122c7024c5eeef2c8c78dfd08c62708c9ef823d/README.md
[uefi-build]: https://github.com/orhunnx/beyond2lte-uefi/blob/f122c7024c5eeef2c8c78dfd08c62708c9ef823d/BUILD.md
[uefi-launcher]: https://github.com/orhunnx/beyond2lte-uefi/blob/f122c7024c5eeef2c8c78dfd08c62708c9ef823d/yap.sh
[runner-xcode]: https://github.com/actions/runner-images/blob/c68f528d24b974ac5f3a3f9ddfc66126928482a8/images/macos/xcode-27-arm64-Readme.md
[runner-macos26]: https://github.com/actions/runner-images/blob/c68f528d24b974ac5f3a3f9ddfc66126928482a8/images/macos/macos-26-arm64-Readme.md
[runner-docs]: https://docs.github.com/en/actions/reference/runners/github-hosted-runners
[runner-billing]: https://docs.github.com/en/billing/concepts/product-billing/github-actions
[checkout-metadata]: https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/action.yml
[checkout-readme]: https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/README.md
[checkout-source]: https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/src/git-source-provider.ts
[actionlint]: https://github.com/rhysd/actionlint/releases/tag/v1.7.12
[runner-labels]: https://github.com/actions/runner-images/blob/c68f528d24b974ac5f3a3f9ddfc66126928482a8/README.md#available-images
[runner-standard-source]: https://github.com/github/docs/blob/main/data/reusables/actions/supported-github-runners.md
[actionlint-labels]: https://github.com/rhysd/actionlint/blob/v1.7.12/rule_runner_label.go
[actionlint-config]: https://github.com/rhysd/actionlint/blob/v1.7.12/docs/config.md
[preflight-evidence]: docs/evidence/2026-12-02-macos-preflight.md
[bootstrap-history]: https://api.github.com/repos/orhunnx/beyond2lte-ios/commits?sha=9c6bae4dab4345ff537b1fc2c9de90ae01362c4b&path=scripts%2Fbuild-userspace-bootstrap.py&per_page=30
[old-prepare]: https://github.com/orhunnx/beyond2lte-ios/blob/1e77ae3afa690e2ae0bb8b2af3bdf9152406c83d/scripts/prepare-xnu.sh
[old-persona]: https://github.com/orhunnx/beyond2lte-ios/blob/1e77ae3afa690e2ae0bb8b2af3bdf9152406c83d/xnu-overlay/bsd/kern/b2l_persona_seed.c
[xnu-dependencies]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/README.md#L55-L109
[xnu-link]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/makedefs/MakeInc.kernel#L224-L236
[availability-install]: https://github.com/apple-oss-distributions/AvailabilityVersions/blob/149b1777f3e8c2133042d8e188f72e3adf6a7110/CMakeLists.txt#L59-L137
[firehose-config]: https://github.com/apple-oss-distributions/libdispatch/blob/701f4d1a24ae9c6863901bbbb22624b7d1b87321/xcodeconfig/libfirehose_kernel.xcconfig#L23-L39
[libdispatch-license]: https://github.com/apple-oss-distributions/libdispatch/blob/701f4d1a24ae9c6863901bbbb22624b7d1b87321/LICENSE
[xnu-license]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/APPLE_LICENSE
[pthread-notice]: https://github.com/apple-oss-distributions/libpthread/blob/1f4f5265b319111142f1bf3a27d4484ef5a98314/kern/kern_synch.c#L1-L27
[hfs-notice]: https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_vnops.c#L1-L27
[bearssl-commit]: https://www.bearssl.org/gitweb/?p=BearSSL;a=commit;h=7bea48e5e850ab4cafbe68d3765cdaba13a86d6f
[bearssl-license]: https://www.bearssl.org/gitweb/?p=BearSSL;a=blob_plain;f=LICENSE.txt;hb=7bea48e5e850ab4cafbe68d3765cdaba13a86d6f
[kernel-only-evidence]: docs/evidence/2026-12-02-kernel-only.md
[git-clone]: https://git-scm.com/docs/git-clone
[git-apply]: https://git-scm.com/docs/git-apply
[clang-kext]: https://github.com/llvm/llvm-project/blob/c13b7485b87909fcf739f62cfa382b55407433c0/clang/lib/Driver/ToolChains/Darwin.cpp#L2669-L2699
[compiler-rt-kext]: https://github.com/llvm/llvm-project/blob/c13b7485b87909fcf739f62cfa382b55407433c0/compiler-rt/cmake/Modules/CompilerRTDarwinUtils.cmake#L419-L499
[compiler-rt-license]: https://github.com/llvm/llvm-project/blob/c13b7485b87909fcf739f62cfa382b55407433c0/compiler-rt/LICENSE.TXT
[unixnu-runtime]: https://github.com/UniXNU/UniXNU/blob/137740473de6ce9026484f69eb3c5d1703cf77ee/scripts/linux/prepare-xnu.py#L106-L129
