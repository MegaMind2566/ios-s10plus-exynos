# N104 loader source and owned read-only diagnostic

The measured 24B119 N104 properties now feed one original shared profile header,
`scripts/b2l-ios27-profile.h`. The DeviceTree transformer switches software
model/target/product/artwork/scale together while leaving Samsung compatibles,
actual framebuffer geometry, CPU/storage/security properties and all build
capacity/error guards untouched. Source P3 and current sRGB CPU transport are
separate constants; no P3/Metal capability is newly advertised.

The old source directory no longer contained independent Git metadata; Git
resolved its enclosing project instead. It was not altered or trusted as a clean
port repository. A fresh private checkout at the unchanged audited port revision
`9c6bae4dab4345ff537b1fc2c9de90ae01362c4b` supplied byte-verified source.

## Actually verified locally

- Three original Python profile/anchor/refusal tests.
- An original owner/model/version/build/boot-option C gate with bounded reported
  lengths, exact tokens and duplicate/conflicting-token refusal, under fatal
  ASan/UBSan/LSan.
- Actual original DeviceTree builder plus its unchanged baseline host test:
  compiled and ran successfully.
- Actual transformed builder plus a separate measured-value derivative of the
  test: compiled and ran successfully. All original assertions remained; only
  profile expectations and include location changed. Hardware, topology, entropy,
  capacity and boot-argument-layout checks were retained.

Private report: `out/experiments/ios27-n104-source-integration-01/result.json`.
Derived source SHA256:
`a4516dca123021cf81ee8cbbeb14d0c0281fcdd21483a0ab2d7fec6502f4c3ba`.
No EFI/FD/BOOT has been rebuilt with this source yet.

## Diagnostic is not the legacy migrator

The original SystemAppMigrator helper calls private interfaces verified only on
23G90. Its old gate/source remain untouched. The new
`scripts/ios27-runtime-diagnostic.m` only reads bounded SystemVersion/sysctl
metadata, checks the exact shared profile and explicit diagnostic boot token,
and writes a fixed allowlisted JSON receipt to stdout. It does not invoke
migration, seed preferences/activation records or claim a runtime/graphics result.

A separate manual public standard-runner workflow compiles, ad-hoc signs and
inspects the owned arm64e diagnostic with selected Xcode 27.1. No binaries,
inputs/raw logs/artifacts or device access are exported. No binary execution or
bootstrap enabling is performed. Native Objective-C results remain NOT RUN until
the actual job completes; host C checks do not replace them.

The first native run, **47094830199**, source
`070868b71035a28fe3b0ddb596a2a18621932f58`, stopped in the full 306-test suite
before compilation (three failures, two errors). Inert Windows decoder fixtures
had reached the real Windows-host/drive-path guards on macOS. WSL reproduced both
refusals locally. The correction isolates only those two test boundaries:
Windows flow fixtures retain real inert file/hash/proof checks, and command
construction uses explicit pure Windows paths. The operating decoder is unchanged.
No tests or assertions were removed/skipped. Added real non-Windows refusal and
drive/UNC controls bring the full suite to **308**, passing on Windows and WSL.
Removing the host gate in an in-memory mutation is caught by the new test.
Raw failure/reproduction logs remain private. Native compilation is still NOT RUN
at that checkpoint, pending a source-identified follow-up; see the separate
`2026-12-03-diagnostic-native-01.json` failure record.

The follow-up **47097112495**, source
`47bbd06711c39d2a0131ae0242f24fae250ec4c0`, passed all **308 native Python tests**,
actual iPhoneOS SDK 27.1 compilation, ad-hoc signing and native signature
verification. Its 69,200-byte owned Mach-O has arm64e subtype/ABI bits
`0x80000002`, iOS minimum 27.0, five segments and 22 load commands, expected dyld/
libSystem linkage and a 416-byte signature. SHA256:
`70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e`.
The parser's `signature_verified: false` is retained: it does not authenticate
signatures. The separate native command verified an **ad-hoc**, not Apple, signature.
The binary was neither exported nor executed; it is not locally delivered or
an accepted runtime helper. See `2026-12-03-diagnostic-native-02.json`.

Full root copying, journal handling, private API compatibility, matched kernel/
loader/root packaging and hardware restoration/write gates remain open.
