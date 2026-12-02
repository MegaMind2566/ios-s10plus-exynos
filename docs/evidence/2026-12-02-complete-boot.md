# Real offline baseline BOOT package - 2026-12-02

**A complete baseline kernel-only image and local TAR containers now exist.
They are NOT flash-cleared and do NOT contain iOS 27 userspace.**

## Actual build and independent readback

The reviewed pinned port's `scripts/package-boot.py` ran locally with the actual
delivered kernel from [run 46881723402](2026-12-02-kernel-delivery-01.json), the
previously built 4 MiB FD and its matching EFI loader. Packager, BootShim,
mkbootimg and board DTB bytes were first compared with their immutable Git blobs.
No input/source checkout was edited.

The existing Linux Clang 18 tools rebuilt the real shim; its 112 bytes matched
the previous hash exactly. The Android prefix matched all **4,573,184** retained
bytes. A fresh OS-generated 256-byte seed and the real received XNU were appended
using the unpersonalized `B2LXNU02` profile. The seed was not printed/exported.

- **boot.img: 23,552,376 bytes**, SHA256
  `9ab56709a36b34dfa235d3245b29fd083c08895df54fbd99cd0d9a420632d463`.
- Embedded XNU: **18,978,872 bytes**, SHA256
  `08915eeb3ba29059519d87c49e339b6bbd73cb89d13761679ee615f3ac393872`.
- The independent BOOT inspector checked exact profile/header/image ID, padding,
  complete lengths and both component hashes against the actual image readback.
- The FD inspector again matched the embedded loader, kernel-only bootstrap
  argument and Windows UFP exclusions. The XNU trailer bytes exactly matched the
  authenticated local kernel, already accepted by the actual EFI parser.

The supplied **32 MiB** packager ceiling was an offline ceiling, not a claim about
the handset. The later [stock reference comparison](2026-12-02-stock-recovery-reference.md)
supports a 57,671,680-byte reference BOOT; the image fits, but live capacity is
still unverified.

## Two containers, neither called Odin-tested

The upstream-generated research TAR contains `boot.img` plus `manifest.json`;
both members were independently read back and matched the files exactly.
TAR size **23,562,240**, SHA256
`104936159a2fd07c40433e2f01e4c70e725821c05732699e3d091745a6d17afa`.

A separate USTAR transfer candidate contains **only `boot.img`**, matching the
stock reference PIT's flash filename. It has zeroed ownership/time metadata and
was reopened for exact member/type/length/payload readback:

- File: `baseline-BOOT-only.NOT-FLASH-CLEARED.tar`.
- Size **23,562,240**, SHA256
  `4c2e4054b4a6c7ddc7eb55c4e2f591a8243b304ff3d8aaee58d37f94f4da1dfe`.

Odin/handset acceptance of either TAR is **NOT RUN**. Neither was uploaded to
GitHub. The files remain only under the owner-only ignored directory
`out/private-transfer/recipient-01/offline-boot-01/`.

## Remaining boundaries

The kernel-only build intentionally excludes the original userspace bootstrap.
It is a prerequisite boot experiment, not iOS 27, a root filesystem or a working
UI. The profile does not make every kernel storage path read-only.

No live model/SWREV/PIT match, restored stock boot, kernel execution, device
readback, iOS 27 userspace/ABI integration or hardware runtime has been verified.
Input-use/licensing clearance is still unclaimed. No phone was flashed.
Private build/readback records are in `out/experiments/complete-boot-01/`.
