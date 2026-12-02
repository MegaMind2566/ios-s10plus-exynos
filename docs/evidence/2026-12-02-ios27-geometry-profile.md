# B2L-only geometry source derivative - 2026-12-02

The [actual cache evidence](2026-12-02-ios27-cache-native-01.json) measured a
7,106,510,848-byte virtual cache/slide span. The new explicit
`kernel-only-ios27-geometry` profile selects **seven GiB** only when
`ARM64_BOARD_CONFIG_B2L` is defined. The original source/preparer/profile and the
non-B2L six-GiB path remain unchanged.

## Actual source preparation

`prepare-ios27-geometry.py` requires the exact reviewed evidence digest and the
unchanged pinned shared-region header before applying its one transformation.
It invokes the original kernel-only preparer with the same source pins and all
**59 patches**, keeps bootstrap disabled, preserves the APSL notice and couples
the nesting size to the selected region size.

Real preparation succeeded in a fresh owned output. Fresh clean input repos were
constructed from copies of the retained source-object packs, verified with Git
and pinned refs; the old source caches were not repaired or edited. An initial
staging attempt verified an index before its corresponding pack was copied;
that failure remains retained. The corrected fresh attempt verified complete
packs before checkout and left both new inputs clean after preparation.

- Original header SHA256:
  `386b5a7d1c11f2b3a8a2cbb28b4ee5b2265e73d1be7bd3e6eb608007852d4d1f`.
- Derivative header SHA256:
  `bcfd04643840c41abb2d83be8366f18ecdcc2d1bb2c29c9d10c0e9c43bac18ef`.
- Advertised-span margin within seven GiB: **409,681,920 bytes**.
- The actual patched build rule defines `ARM64_BOARD_CONFIG_B2L` for the
  `ARM64 B2L` target. Target, runtime link, signing and map-range checks are not
  changed by this derivative.

## Host verification, not a production kernel build

**221 project tests** pass, zero skipped; workflow lint passes. Tests cover
unexpected/already modified sources, exact evidence identity, fresh output and
failure receipts. A changed evidence-source identity with otherwise valid
geometry is caught by a deliberate digest-bypass mutation.

The old cached Clang path was absent. Instead of repairing tools or claiming
Clang ran, the already installed **GCC 13.3.0 on Linux x86_64** compiled C11
static assertions over the exact transformed macro block: B2L selects seven GiB;
undefined and other-board modes select six. Disabling the board selector in an
owned control fails the expected size assertion. This verifies the actual macro
block, **not complete production headers, ARM64 objects or kernel execution**.
The original Windows fixture's LF/CRLF hash mismatch was corrected in the
fixture, without weakening the source digest gate.

The build harness now has a preparation hook/factory; its default still invokes
the original kernel-only preparer. A separate public-only free native workflow
uses the derivative and repeats both macro checks with native Clang before the
existing full XNU build and fatal-sanitizer loader inspection. Every source pin,
provider/KDK/runtime/target flag and historical workflow remains unchanged.
Native derivative compilation is next, not yet a passed result.

No root image, bootstrap/helper identity, spawn ABI, firmware or phone was
changed. This is not an iOS 27 userspace package or flash clearance.
Private records: `out/experiments/ios27-geometry-source-01/`.

## Completed actual native kernel build

[Run 46955774360](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46955774360),
source **faad9343fac5a7196db53ca8f291505917b7144e**, completed successfully at
**20:03:06 UTC**. All **221 native tests** passed. Native Clang verified both
macro modes, all original provider/KDK/runtime stages passed, and XNU `make build`
returned 0 with all 59 patches and unchanged original input repositories.

The actual **18,978,872-byte** derivative kernel has SHA256
`fb8dae0095ef143ad6ed44b90523fd68af28c4d7d9036a8ba2f90102d0a50ef8`.
The pinned real EFI parser accepted **10 segments** under fatal ASan/UBSan.
Leak detection remains explicitly unsupported, not a passed check or a newly
disabled instrument. No source/target/runtime/provider/sanitizer gate was relaxed.

The local run watcher lost its GitHub API connection and exited 1. This was not
a failed build: a single status recovery query confirmed the existing run had
completed successfully. No replacement build was dispatched. The actual
metadata/log/report, watcher failure and zero-artifact response are retained in
`out/experiments/ios27-geometry-kernel-native-01/`; the
[reviewed result](2026-12-02-ios27-geometry-kernel-native-01.json) matches them.

This kernel existed in the no-export runner work area; it has not been received
locally, packaged into a new BOOT or executed. It is still the older XNU baseline
with one measured virtual-geometry adaptation, **not complete iOS 27 support**.
Spawn/cache handoff, helper/device identity, root/firmware and live recovery/
hardware acceptance remain open. No job remains running.
