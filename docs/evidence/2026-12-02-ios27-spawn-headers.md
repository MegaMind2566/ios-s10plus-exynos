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
