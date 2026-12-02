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
