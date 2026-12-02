# Root and presentation contracts: source inspection only

Source: `orhunnx/beyond2lte-ios` at
**9c6bae4dab4345ff537b1fc2c9de90ae01362c4b**. Eight inspected files were compared
byte-for-byte with their committed blobs. No script was executed, image
created/mounted or handset accessed. Private receipt:
`out/experiments/ios27-root-contracts-source-01/source-receipt.json`.

## What must agree before a matched package exists

| Contract | Pinned baseline source | Required next evidence |
| --- | --- | --- |
| User-visible identity | `DeviceTree.c`: iPhone17,2, D94, artwork subtype 2868, scale 3; Samsung driver-compatible string remains separate | Actual n104ap resource/artwork/input profile from the selected 24B119 inputs; do not guess scale/subtype or impersonate Apple hardware/security capabilities |
| Helper runtime gate | `b2l-runtime-mode.h`: iPhone17,2, exact 23G90 and explicit bootstrap/compatibility boot tokens | A separate coherent 24B119 profile, not a string-only relaxation or disabled gate |
| Owned helper build | `build-userspace-bootstrap.py`: arm64e iOS 26 target; exact architecture/PAC-ABI gate; local older HFS source path | Real native helper build against the intended profile and actual root/cache, with verified output and original notices retained |
| Launch-cache handoff | Bootstrap generator preserves original entries and byte length while adding one owned job | New 24B119 derived cache with identical original jobs/length; accepted parsing alone does not establish a handoff |
| Root selection | Loader command line uses `rd=b2l-userdata`; USERDATA HFS root, not SYSTEM | Complete populated, verified 27.2 root; exact live target/size and explicit recoverable write plan |
| Native-code cache | `CacheEfi.c` reads optional `b2l-cache.bin` from SYSTEM, binds it to USERDATA volume metadata and stages only headers | Matching new-root volume identity/cache receipt, or a separately verified absent-cache path; never reuse an old cache blindly |
| Filesystem copying | Upstream root notes require case-sensitive Journaled HFS+, numeric ownership/modes, hardlinks/symlinks and decompressed ordinary data | Verify every copied content/metadata class, clean unmount and actual filesystem check before packaging |
| Root preparation | `prepare-ios-root.py` reads real account/version data and prepares runtime/preferences/cryptex links | Review each mutation against 27.x behavior; seeded setup/activation preferences are not proof of activation or a reason to fabricate identities |

The upstream notes describe **their** older 32-GiB filesystem and approximately
20.28-GB logical file payload. Those are not this project's image, a measured
27.x requirement or proof that a future root fits a particular runner. OS,
SystemOS and AppOS content, hardlink accounting, host scratch space and target
filesystem overhead must be measured for the chosen input.

The owner permits losing Android/user data; that does not remove EFS/calibration,
target verification, working restoration or complete matched-image gates.
Current stock USERDATA must not be interpreted as a prepared HFS root.

## Current conclusion

The kernel-only preparer deliberately excludes the generated userspace seeder.
The seven-GiB kernel therefore cannot become a full iOS 27 package merely by
changing its command line or putting it in the existing BOOT TAR. Bootstrap,
identity, root contents and optional cache must be assembled and checked as a
new matched profile after actual ABI evidence. No such root/package or runtime
is claimed here.

## Measured three-component archive footprint

A bounded local central-directory check used the retained hash-matched
BuildManifest and its unique `n104ap` Customer Erase identity. The first
one-shot refused an assumption that all three image members were ZIP-STORED;
its rejected numeric fields were not retained. The separate numeric diagnostic
identified **AppOS method 8 / DEFLATE**, not a corrupt member.

The [reviewed metadata](2026-12-02-ios27-root-image-metadata.json) records:
OS **7,985,954,816 bytes**, SystemOS **2,415,919,104 bytes**, both ZIP-STORED;
AppOS **8,962,415 compressed / 16,777,216 member bytes**, ZIP-DEFLATED.
Combined compressed inputs: **10,410,836,335 bytes**.

These are archive/image-member lengths, **not** populated filesystem payload,
decrypted APFS allocation, HFS free-space requirement or full input verification.
The diagnostic fetched **11,405 bytes in four ranges**, opened no member bodies
and extracted/mounted no image. Existing fixed SystemOS reader acceptance was
not weakened to accommodate AppOS. A future complete root input plan needs
explicit bounded DEFLATE handling plus image-digest/content/metadata checks.
Both failure and diagnostic records are retained under
`out/experiments/ios27-root-image-metadata-01/`.
