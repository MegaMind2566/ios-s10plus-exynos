# iOS research on Galaxy S10+ Exynos

Independent research toward **iOS 27 on Samsung Galaxy S10+ SM-G975F/DS**
(`beyond2lte`, Exynos 9820). Not affiliated with Apple or Samsung.

## Status - 2026-12-02

**XNU kernel built and header checked; loader validation and flashing are NOT READY.**
EFI loader and 4 MiB firmware compiled. No iOS boot reproduced; no firmware provided.

The owner reports stock firmware, an unlocked bootloader and **Download/Odin
mode**, correcting the earlier recovery description. The initial Windows query
found Samsung USB interfaces and ADB found no transport. A later
[read-only query][current-device] found no matching Download-mode interface.
Model, firmware and partition layout remain unverified. No phone writes, mode
changes or driver changes were made.

An external project for this exact model reports partial **iOS 26.6.2** boot,
UI and touch. A separate Qualcomm project reports iOS 27.2 boot. Neither is
proof that iOS 27 works on this handset. See the [pinned sources](SOURCES.md).

## Next step

Resolve the remaining [audit blockers](docs/development.md): Apple build inputs,
remaining kernel dependencies, licensing and live target/recovery verification.
The original upstream preparation route still requires private image data.
Twelve packaging tests and one launch-cache model passed; none establishes a
working handset image.

The [source-only follow-up][input-closure] locates the private-payload dependency,
an older pre-bootstrap source control and the required kernel-only profile seam.
The [kernel-only preparer][kernel-only] is now implemented and exercised on real
pinned sources: **all 59 patches applied, no private iOS payload needed, 42 local
project tests passed**. This prepares source only, not a kernel or phone image.
A kernel build still needs runtime/dependency staging and cleared input use.
No money spent or phone writes performed.

The continuation has built real AARCH64 EFI applications and a 4 MiB firmware FD
in isolated local workspaces; [actual FD inspection][efi-firmware] matched the
selected loader and excluded Windows UFP applications. BootShim also built. **98
project tests passed**; six upstream firmware checks also passed with completed
fixtures, preserving their earlier failures. [Native KDK inspection][kdk-inspector]
passed but found no `libcc_kext.a`. [Actual SDK inventory][sdk-inventory] also
found no provider in Xcode's selected macOS/iPhoneOS SDKs. The corrected
[Clang runtime inventory][compiler-runtime] found both real runtime archives with
**generic arm64 and all four inspected profiling symbols**. The native follow-up
checked **291 / 182 arm64 object headers** and all six profiling members; all
**98 project tests passed** on that runner. `cc_kext` is compiler runtime support,
not cryptography. Full ABI/link validation, staging and permitted use remain open;
the earlier SDK/KDK-only searches did not establish toolchain absence.
Neither a firmware build nor these component files are an
iOS 27 flash package; do not flash the standalone FD or shim.

The owner reaffirmed private experimental use. The [compilation follow-up][private-compilation]
has generated the real pinned availability tool and completed strict AES/MD5 host
checks, preserving diagnosed failures. A new manual native compilation experiment
keeps every binary/input/raw log private and uploads no artifacts. The first run
completed real provider/runtime staging, KDK merge and **native XNU header export**,
then firehose failed on a missing SDK header. The follow-up built real ARM64
firehose and XNU `make build` returned 0, but the checker searched the wrong
output name/root. The third run found and hashed the real **18,978,872-byte
ARM64 kernel**, but the sanitized loader inspector aborted with `SIGABRT`.
The native diagnostic identified unsupported `detect_leaks=1`: the clean control
aborted, while supported fatal ASan/UBSan controls worked. Loader acceptance
remains unverified; the corrected-environment artifact check is next.
The separate BOOT-container checks passed **123 local project tests**; only its
real Android prefix exists locally, without a kernel trailer or flash archive.

A standard GitHub macOS ARM64 runner with Xcode 27.1 is a possible build host,
not a validated build route. The approved [metadata-only workflow][preflight]
[passed once][preflight-evidence]: actual ARM64/Xcode 27.1, SDK iOS 27.1,
7 GiB RAM and about 45 GiB free; **22 project tests passed**.
No build, firmware/KDK downloads, binary artifacts or phone access.

[Audit evidence](docs/evidence/2026-12-02-audit.md) |
[Approved scope](SPEC.md) | [Task status](tasks/todo.md)

Read [CONSTRAINTS.md](CONSTRAINTS.md) before contributing. No phone writes are
authorized by repository setup. No upstream code has been committed, and no
project licence has been selected yet; public visibility is not a licence.

[preflight]: .github/workflows/macos-preflight.yml
[preflight-evidence]: docs/evidence/2026-12-02-macos-preflight.md
[input-closure]: docs/evidence/2026-12-02-input-closure.md
[kernel-only]: docs/evidence/2026-12-02-kernel-only.md
[kdk-inspector]: docs/evidence/2026-12-02-kdk-inspector.md
[efi-firmware]: docs/evidence/2026-12-02-efi-firmware.md
[current-device]: docs/evidence/2026-12-02-current-device.md
[sdk-inventory]: docs/evidence/2026-12-02-sdk-inventory.md
[compiler-runtime]: docs/evidence/2026-12-02-compiler-runtime.md
[private-compilation]: docs/evidence/2026-12-02-private-compilation.md
