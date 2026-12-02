# Installed SDK spawn-header metadata experiment

The actual 24B119 setter proofs identify modern task-security policy and
sanitizer fields. Their translation is not defined by the old XNU header.
An official XNU tags/branches query still identifies the existing
`xnu-12377.121.6` / `ac9718fb1af618d5ce8678d0dc6e8a58f252216f` as the newest
listed release family; `main` is an older release. No newer XNU is adopted.

The next separate manual metadata job inspects eight fixed spawn-header
candidates in each already installed macOS/iPhoneOS SDK. It requires the
verified Xcode 27.1 host, contained regular files, bounded reads of at most
128 KiB per header and no SDK download/install/modification.

Only candidate indexes/presence, byte lengths/hashes, eight fixed token-presence
booleans, directly written scalar-field-width candidates and up to 64 bounded
literal policy constants per header are published. Header text, functions,
SDK files and source excerpts are not copied/exported. Lexical observations
are **not** preprocessor/type/semantic verification. Expressions, octal values,
conditional availability and unknown declarations are not evaluated or guessed.
No found/missing header can itself authorize discarding a policy field.

**239 Python tests** pass locally, including five original header/workflow
fixtures. The path-containment removal mutation is caught. Workflow lint and
staged whitespace checks pass. Go remains at the previously verified 31 tests;
this metadata-only script does not use or change the cache helper.

Manual workflow: `.github/workflows/ios27-spawn-headers.yml`.
Command: `python3 scripts/ios27-spawn-headers.py`.
It uses the same standard free public `xcode-27` runner and pinned
read-permission checkout. No binary upload, credentials, extracted Apple
execution, image mount, kernel change or handset operation is added.

Actual installed-header results are **NOT RUN** until a source-identified
native report is retained. The complete iOS 27 root, semantic adapter and
flash-ready package remain unproved.

## Completed installed-header result

[Run 46982482030](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46982482030),
source **9fc32b5125a26d55644ee8514da81bcafbc84973**, completed successfully at
**22:12:39 UTC**, with **239 native Python tests** and zero artifacts.
The host reported Xcode **27.1 / 27A9275**, macOS SDK **27.0** and iPhoneOS SDK
**27.1**. The SDK versions are not the fixed 24B119 OS version.

Both SDKs contain only candidate 0, `usr/include/spawn.h`, among the eight
checked candidates. Each is **8793 bytes**, SHA256
`2d90f16beec60b2080553613234f004b58f384003feaa5eb809fe5e91b42b884`.
All eight selected token booleans are false, with no selected scalar-field or
literal-policy declarations. The seven private/internal candidate paths are
absent from each inspected SDK.

This closes this exact search, not every possible SDK/header location. It does
not supply the missing security-policy/sanitizer semantics and does not permit
dropping those fields. Actual report/log/metadata are retained under
`out/experiments/ios27-spawn-headers-native-01/`; the
[reviewed result](2026-12-02-ios27-spawn-headers-native-01.json) contains no header
text. No SDK/source/binary was exported or modified and no phone accessed.
