# Local root construction candidates: source inspection only

The measured 24B119 unique regular-file payload is **21,493,446,736 bytes**.
The host still needs a verified case-sensitive Journaled HFS+ construction/copy
route, not merely an APFS extractor or a compressed input archive.

## Pinned candidates, not accepted dependencies

| Candidate | Inspected immutable revision | Current finding |
| --- | --- | --- |
| `planetbeing/libdmg-hfsplus` | `7ac55ec64c96f7800d9818ce64c79670e7f02b67` | Historical public HFS library; not a new selected root builder. |
| `justtestingafewthings/libdmg-hfsplus` | `a220c95d4b5693bf52f2ff018d06e2c65814f635` | README advertises fresh HFS+/HFSX creation, native metadata interchange and read-only verification, but **fresh create is explicitly unjournaled**. Retaining an existing clean internal journal is not a journal creator. |
| `NSSpiral/libdmg-apfs` | `66c4edaf50d24a5a94ed3a04bd5b421b8b4da330` | Implements APFS, despite describing a compatible `hfsplus` command interface. It cannot supply an HFS root to this kernel. Native interchange excludes sealed volumes/auxiliary trees; applicable read-only metadata export would need separate verification. |

The newer candidates identify GPL-3.0 and separately licensed bundled LZFSE.
These are author claims/source observations, not this project's tests or file-
fidelity acceptance. No source was imported into Git and no candidate build,
installer, destructive cleanup target or test script was executed.

The APFS Makefile contains a blanket third-party `-w` rule and its test launcher
recursively removes a derived scratch path. The HFS CMake graph includes
additional subprojects/install targets. Execution needs a complete source/build
boundary review, owned scratch controls and the existing sanitizer/check floor;
do not run a README recipe blindly or infer permission to mount/install tools.

## Genuine journal formatter candidate

The [Debian hfsprogs manual](https://manpages.debian.org/testing/hfsprogs/mkfs.hfsplus.8.en.html)
documents `-s` for case-sensitive HFS+ and `-J` for a real internal journal.
This is a potential separate Linux userspace formatter/checker route, not a
downloaded/pinned/tested local tool or proof it accepts the intended regular-file
image. Do not mark an unjournaled image ready by changing only a volume-header
flag. Source/package provenance, notices, bounded private staging, actual blank
image tests and independent filesystem validation remain required.

## Existing host capability check

A fresh read-only isolated WSL query found GCC, make, CMake and pkg-config.
pkg-config advertises zlib **1.3**, but not json-c or OpenSSL development
metadata. This is **not** a claim that every corresponding runtime library is
absent. No package/global configuration was installed/changed, no filesystem
mounted and no phone accessed. Private record:
`out/experiments/ios27-userspace-filesystem-tooling-source-01/host-capabilities.json`.

The next dependency step may investigate private tool/source staging without
system installation. Any chosen copier must demonstrate numeric owner/mode,
supported flags/xattrs, hardlink/symlink, expanded ordinary-data and content
readback behavior on original fixtures before an actual populated image exists.

The HFS candidate's pinned source is now privately staged, not built. Its full
root/common/dmg/hdutil/hfs CMake graph has been read; no package script or
install/clean target was run. Existing runtime crypto/JSON libraries were found.
Private development-file staging first refused OpenSSL's legitimate copyright
symlink: its real notice is in the exact matching `libssl3t64` package. That
failure is preserved; fresh staging resolves only that known notice reference
from its checksum-pinned companion, rather than dropping licence checks or
overwriting the failed tree. The development packages themselves are reused
from their retained verified archives. No system installation is enabled.

The fresh [private development staging](2026-12-03-hfs-writer-private-dependencies.json)
now completed with 19 JSON-C and 141 OpenSSL selected header/static-library/
pkg-config/notice files. The exact runtime companion supplies only the full
OpenSSL notice; its binaries were not installed. All staged file hashes were
reverified before one isolated source-reviewed `hfsplus` target build.
That build is now in background with ASan/UBSan, fatal recovery, one job and
private build/log paths. No install/clean target, Apple image or phone operation
is involved. Compilation/runtime/copy acceptance is not claimed before results.

The isolated ASan/UBSan target build completed with unchanged source. Its
8,826,600-byte ELF is SHA256
`a18a6aa85aae64f54f4869b795bdc6cf13749a86a6dd55f0feb62b175086aa2a`.
No-image `manifest-version` startup returned zero. Read-only verification of a
fresh copy of the original inert HFSX fixture then rejected its expected journal
need-init state and LeakSanitizer reported **32 leaked bytes / four allocations**.
Both original and copy hashes remain unchanged. See
[retained failure diagnosis](2026-12-03-hfs-writer-runtime-diagnostic.json).

Source localization: `hfs/verify.c` allocates metadata-fork extent vectors in
`fork_parse/extent_add`, keeps five `Fork` values local inside the successful
`setjmp` branch, and frees them only on success. A later `require` uses `longjmp`
on journal rejection, skipping those frees. Other tree-local allocations also
need adversarial error-path coverage before a generic cleanup fix is accepted.
No sanitizer was disabled, journal flag cleared, source patched or failed
runtime check retried. The writer is **not accepted as a root copier**.
