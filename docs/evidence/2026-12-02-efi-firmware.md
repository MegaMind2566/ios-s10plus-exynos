# Real EFI/firmware builds and artifact inspection - 2026-12-02

**AARCH64 EFI, 4 MiB firmware and BootShim built. No XNU kernel, BOOT package,
phone write or iOS runtime is established by this experiment.** Outputs and raw
logs remain ignored locally; no firmware or proprietary dependency is published.

## Inputs and preparation

- Port `9c6bae4dab4345ff537b1fc2c9de90ae01362c4b`; its 59-patch XNU baseline is
  unchanged. EFI source staging uses the original preparer from `a601515`.
- Candidate Mu root `fa64a442a9c98fdad6bd773b2d7e661afef3bb35` pins the exact
  documented Basecore `762a65dad79e2934cddbefa467b7e2c7b5ee4bc0`. This is a
  reproducible candidate, not proof of the upstream author's runtime workspace.
- Board overlay `f122c7024c5eeef2c8c78dfd08c62708c9ef823d`; other exact pins
  and licence boundaries are listed in [SOURCES.md](../../SOURCES.md).
- Clean pinned sources were retained separately from disposable outputs.
  Selected bytes were checked against Git blobs; 35 EFI/shared files were
  staged and 50 board/ACPI-declaration overlay files transferred.
- The EFI and kernel preparations have the same generated profile-header hash.
  The loader uses `b2l_userspace_bootstrap=0` and compile-time rejects bootstrap-on.
  This does not disable every runtime storage-write path.

Ubuntu Clang/LLVM/LLD **18.1.3** and dependencies were acquired through APT,
checked against package SHA256s and extracted locally with `dpkg-deb --extract`.
No system installation, maintainer script or upstream setup/launcher ran.
The twelve-package inventory and sanitizer-runtime inventory remain local.
Principal package hashes:

| Package | SHA256 |
| --- | --- |
| `clang-18`, `1:18.1.3-1ubuntu1` | `628b16701014ef7ad648380b20ea74b90dd543857f933b3e34d2fc042783de25` |
| `lld-18`, same version | `c574594d714bf445f4c2323fa99374c05b79be09a3899edbf9d4b7265c9ccc57` |
| `llvm-18`, same version | `139cb82e16e75fcdd4a56562804ff9bfb482b65d0929580d621d28088075a27e` |

## Real builds

The reviewed native BaseTools subset compiled first. The standalone
`B2LXnuPkg/B2LXnuPkg.dsc` then built for `AARCH64 / RELEASE / CLANGPDB`.
The first attempt failed because `MdePkg.dec` requires MIPI includes. Supplying
the actual pinned MIPI submodule resolved this; no placeholder directory was used.
An intermediate inline runner also failed with a Python substitution SyntaxError
before compilation; the corrected file-based runner and original logs are retained.

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| `XnuLoader.efi` | 36,864 | `3dff4ea39ae8eca1bc97b2dbe2785ce04a3d4dc04957ac17e46c19d6670a045e` |
| `BootSurvey.efi` | 11,264 | `1b34ef1ca40747ab63fe84d6296b0325c7c2bd22c49f316662e3ab6806d0108b` |
| `SILICIUM_UEFI.fd` | 4,194,304 | `a35dd30487ef4565506f2d1ce9839db4bc4d8cdd8550d63ad594dd756ef85dd3` |
| `BootShim.bin` | 112 | `00488bcd2f812ee7bb8f3c577d46b79e1a687ef3d2718d51df09e462cad67afc` |

Binary parsing and `llvm-readobj` confirm the EFI applications are
PE32+/AARCH64/EFI_APPLICATION. The selected loader contains bootstrap-off and
not bootstrap-on. These applications were not executed on the handset.

Firmware preparation ran against the actual candidate sources with that loader
and `--enable-touch`; a second preparation preserved all seven profiled source
hashes. The original source-only Windows-app policy from `d6f71be` excluded both
the UFP factory-OS binary and its launcher from DSC/FDF inputs. It does not claim
that every Windows-related source was removed or that all licences are cleared.

Firmware build parameters: `AARCH64 / RELEASE / CLANGPDB`, `FD_BASE=0xC9000000`,
`FD_SIZE=0x400000`, `FD_BLOCKS=0x400`, `ENABLE_SECUREBOOT=0`, `DEVICE_MODEL=0`.
The firmware build and native FV-tool build returned 0. No kernel was supplied
to a packager.

**The builds were not diagnostic-free.** RELEASE's optional PDB copy commands
reported ignored missing-file errors. The full firmware log also contains
`HwResetSystemLib` library-class declaration warnings and `/mnt/c` timestamp/
clock-skew warnings. Compiler/linker gates were retained; no blanket warning
suppression was added. These diagnostics are not erased by the successful build
or container inspection and remain relevant before hardware acceptance.

BootShim was assembled from the unchanged candidate source with
`REQUIRES_KERNEL_HEADER=1` and the same FD base/size, then converted to raw binary.
The ELF is AARCH64, has no relocation entries, and `_Payload` equals offset 112.
The raw image has the expected ARM64 magic, base/size fields and 16-byte alignment.
This is an assembled shim, not a phone boot test or a general licence clearance.

## Inspection of the actual FD

`scripts/inspect-firmware.py` reads supplied bytes only; it has no filesystem,
network, build or device side effects. It implements this compact profile, not a
general UEFI validator. Layouts outside its supported subset fail closed.

The actual 4 MiB FD passed FV/header/FFS bounds and checksum checks. Its guided
LZMA stream was decoded with memory/output limits and its nested FV parsed.
The inner volume contains **54 FFS entries**. The loader's FFS GUID identifies
one application whose PE32 section is **byte-for-byte identical** to the selected
36,864-byte loader, not merely a match in a neighboring build map.
Both excluded Windows application GUIDs are absent from outer and inner FFS
inventories. The inner FV SHA256 is
`75aac6ca39c77deda7768b137a92eae726a15f974781f9df1461d7d8bef13e67`.

The inspector's `VERIFIED` means this bounded artifact-identity check passed;
its report permanently retains runtime NOT_RUN and flash clearance BLOCKED.
It does not validate handset identity, reset behavior, partition capacity or an
arbitrary supplied loader's execution semantics.

## Host tests and negative controls

- Six EFI staging tests, two Windows policy tests and five FD inspection tests
  were added with RED/GREEN evidence. **67 project tests passed**, zero skipped.
  Deliberately enabling bootstrap, omitting Windows exclusions or bypassing the
  FFS exclusion gate was detected by the corresponding regression.
- The actual-source generated RAM-normalization function passed eight GCC
  ASan/UBSan cases: status/allocation errors, sorting, overlaps, clipping,
  full coverage and overflow. Disabling overflow protection caused the negative
  control to abort with exit `-6`. This is a host harness, not secure-world runtime.
- The GCC loader suite passed its first three checks, then rejected upstream
  `Arena.c` misleading indentation under `-Werror`; no warning was suppressed.
- With the intended Clang and ASan/UBSan, five loader checks completed before the
  aggregate 180-second harness timed out. Its partial sixth executable was
  rejected with `Exec format error`; it was not accepted as a passing test.
  Isolated recompilation of the final GIC check took 6.986 seconds and compilation
  and execution returned 0. This is **not** a single full successful suite run.
- The six unchanged upstream firmware-fixture tests were reproduced as six
  failures, then rerun with a fixture-only adapter supplying the actual pinned
  RamManager source and the exact missing `  // DDR Regions` anchor. **All six
  passed, zero skipped**, including compiled mock-MMIO GIC execution, with no
  assertion or original-source changes. The first adapter omitted the anchor's
  two leading spaces and still failed; that attempt is preserved separately.
  This diagnoses/repairs the fixture model, not the original checkout or hardware.
  Test-source SHA256:
  `64a77f4bfd8cfbc04de84b5f83462a6a6022112a56d92a4910d9c980d687065c`.

## Remaining gates

SDK/KDK trust and licensing, generic-arm64 `cc_kext`, providers/firehose and a
real kernel link are unresolved. The separate KDK inspection later passed native
installer authentication and payload inventory, but found no `libcc_kext.a`. See
[KDK evidence](2026-12-02-kdk-inspector.md).
The historical six fixture failures and the separately completed-fixture result
are both retained.
There is no iOS 27 userspace/ABI reproduction or validated flash archive.
Live model/layout/BOOT capacity and a concrete recovery route remain unverified.
