# KDK inspection tooling - 2026-12-02

**Tooling verified locally; the first real job failed its strict signature check.**
The official download endpoint returned HTTP 403. No account login, licence
acceptance, package installation, Apple build or phone operation was performed.

[Run 46791572635](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46791572635)
used source `0c6f4df158716f2b38a3a57b2eacfb2d73e0798a`. All **62 project
tests passed on the actual runner**; inspection stopped with
`signature_not_apple_trusted`. No source build or binary upload followed.
This is rejection by our expected trust-output check, not proof of forgery.
The first inspector did not retain the native status/chain diagnostic needed
to distinguish an output-parser mismatch from a trust failure.

## Diagnosis before any retry

The same fixed DMG was subsequently downloaded locally for certificate-only
inspection and matched the size/SHA256 above. The package was streamed out with
a locally extracted, hash-verified Ubuntu 7zip package; no image was mounted on
the host and no installer/script ran. The first tooling probe expected `7zz`;
the actual package provides `usr/lib/7zip/7z`. This naming failure was diagnosed,
not solved with a system installation or a different binary source.

The XAR table of contents contains three certificate subjects matching the
expected Apple chain. Their DER SHA256s are:

1. Software Update:
   `e074d204ac2498e9dc904a7bc7ced8464119b79d05668028920583b1e896ebb4`.
2. Apple Software Update Certification Authority:
   `1299e9bfe776a29ff452f8c4f5e55f3b4dfd2934349dd1850b8274f35c71745c`.
3. Apple Root CA:
   `b0b1730ecbc7ff4505142c49f1295e6eda6bcaed7e2c68c5be91b5a11001f024`.

The embedded subjects and current validity dates do **not** verify package
signatures, payload contents or macOS trust. They narrow the remaining question
to the native trust/output interpretation. The strict acceptance predicate was
left unchanged. A diagnostic-only follow-up will retain bounded, allowlisted
status words/known-chain categories and stage booleans even on failure, rather
than losing all useful observations. Unknown words/subjects are redacted; raw
native output, paths and installer contents remain unpublished.

The new CLI regression first failed because failure reports lost their phase
metadata (RED), then passed after preserving only the sanitized owned report.
It still rejects the deliberately nonmatching trust output. **68 project tests
passed**, zero skipped; both workflows passed actionlint. No acceptance predicate
or workflow capability was broadened.

## Actual diagnostic run and classification correction

[Run 46793601447](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46793601447),
source `6cc4fdd9c2ac356d77d8a81013a0f9833c44b1d7`, passed all **68 tests**.
The mirror size/hash verified, the native signature command returned 0 and the
three chain names matched exactly; detach succeeded. Our parser still rejected
the status. Its allowlisted status words were `Status`, `signed`, `Apple`, `OTHER`;
no trusted timestamp was mentioned. No package expansion or kernel build ran.

The initial test fixture modeled the generic `signed by a certificate trusted
by macOS` result, but omitted `signed Apple Software`, an Apple-specific class
shown in independent published `pkgutil` examples:
[TidBITS](https://tidbits.com/2019/10/28/redownload-archived-macos-installers-to-address-expired-certificates/)
and [Ask Different](https://apple.stackexchange.com/questions/283781/validate-signature-on-apple-updates).
These corroborate the literal class, not this DMG's authenticity. Apple's CLI
manual remains the source for the native command's validity/trust operation.

The correction adds **only that exact status class**, while retaining successful
native signature verification and the exact Apple Software Update chain.
Expired, unknown, suffixed and duplicate status messages still fail. The new
positive-class regression first failed against the old parser (RED). Native
post-fix inspection is still required; none of these host fixtures authenticates
the candidate or authorizes use of its contents.

Local verification after the correction: **69 project tests passed**, zero
skipped, including both native-success classes and all earlier rejection cases.
Both workflows passed actionlint; workflow capabilities and the exact Apple chain
were unchanged.

## Native authentication passed; real payload layout identified

[Run 46794502497](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46794502497)
used `1b68973d1673a83ca662d8ec8523a4a9cd24eea5` and passed all **69 tests**.
The exact native `signed Apple Software` class and expected chain passed.
The authenticated installer SHA256 is
`77a1d5cf816ba191165651cc56eb692e31ce2350c6b2c6f09ec8ec0e21649b8e`.
Expansion then succeeded, but inventory failed `kdk_version_layout_missing`;
detach succeeded. This establishes native installer authentication, **not**
payload compatibility, use rights or a successful kernel build.

The locally retained package matched that authenticated installer hash.
Bounded XAR metadata inspection found both exact install locations:
`/Library/Developer/KDKs/KDK_26.5_25F71.kdk`, with identifiers
`com.apple.pkg.KDK.25F71` and `com.apple.pkg.KDK_SDK.25F71`.
Their package versions are respectively `1.0.0.0.1777575334` and
`1.0.0.0.1777575071`. The payload roots are relative to that signed install
location; the original rooted-directory fixture had modeled a different layout.

The initial 7zip metadata extraction did not support this XAR octet-stream
encoding. Direct bounded TOC reads then rejected an overly small 64 KiB limit
and an unnecessary XML-declaration assumption; KDK's valid `PackageInfo` is
188,856 bytes and has no XML declaration. No installer or payload script ran.
The production correction allows at most 1 MiB of XML and requires exact
component identifiers/install location, not an arbitrary unversioned payload.
Wrong identifiers/versions, entities and excessive XML have regression coverage.
The new install-relative fixture failed the old implementation (RED); **70
project tests passed** after correction, zero skipped. Native archive-architecture
inventory remains pending; no generic-arm64 provider is inferred yet.

## Completed native inventory

[Run 46795631566](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46795631566)
completed **successfully** on source
`179768fb30557088948be9da53476441da587055`, 2026-12-02
02:30:56–02:32:13 UTC. All **70 project tests passed** on the runner.
Both payloads validated as install-relative with the exact signed package
metadata. Mirror size/hash and native Apple installer authentication passed;
detach succeeded. Artifact count was **zero**.

The inventory found **no `libcc_kext.a` archives** in either expanded KDK payload;
`generic_arm64_cc_kext_found` is false. This does not establish that no provider
exists in an SDK or another authorized source. SDK inventory is the next bounded
metadata check. Kernel build stayed NOT_RUN, build clearance BLOCKED, licence
clearance false and phone access false. The earlier failed runs remain recorded,
not relabeled successful.

7zip package `23.01+dfsg-11` SHA256:
`0f79450d81e64326a862a8645ae1613890e486115101e51e41ca07d929388d87`;
its notices remain local. This is a package-integrity observation, not a complete
security audit. [Apple PKI](https://www.apple.com/certificateauthority/) identifies
Apple's Software Update and root authorities; it does not authenticate a mirror
merely because those names occur in an archive.

The approved manual job uses the free standard `xcode-27` runner in this public
repository. It downloads only this fixed mirror candidate:

- Release: <https://github.com/dortania/KdkSupportPkg/releases/tag/25F71>
- Release ID `317538603`, asset ID `412239373`.
- File: `Kernel_Debug_Kit_26.5_build_25F71.dmg`, **1,179,313,408 bytes**.
- SHA256: `90ed319cd1ba6e23d1eefcee89fa1b10743f4cf60b85208ae52aa9f45543c7aa`.

The size/hash were observed in GitHub asset metadata, not authenticated as Apple
bytes. The inspector additionally requires successful native `pkgutil` signature
verification, trusted status and the exact chain `Software Update` → `Apple
Software Update Certification Authority` → `Apple Root CA`. Unexpected status or
chain stops before package expansion; mirror integrity alone cannot pass.

`scripts/inspect-kdk.py` mounts the image read-only without Finder auto-open,
requires `KernelDebugKit.pkg`, expands it with `pkgutil --expand-full` rather than
installing it, and requires `KDK.pkg`, `KDK_SDK.pkg` and the expected
`KDK_26.5_25F71.kdk` version layout. It inventories only `libcc_kext.a` paths,
sizes, SHA256s and native `lipo -archs` results. `arm64e` is not counted as generic
`arm64`. A successful inventory still reports build clearance **BLOCKED** and
licence clearance false. It does not merge, link or redistribute these inputs.

Normal/error paths attempt to detach the owned mount; detach failure makes the
inspection fail. Timeouts/cancellation can prevent Python cleanup, so this job
uses an ephemeral runner and no persistent mount or follow-on build. The job
uploads no binary artifacts. Installer scripts are not executed or accepted.
Raw native command output is not printed; failure messages are fixed codes.

## Verification

- Initial RED: inspector absent; later RED: missing orchestration/inventory.
- GREEN: eleven inspector tests plus the exact workflow boundary test; **62
  project tests passed**, zero skipped. Fixtures contain original metadata only,
  not Apple material or usable link inputs.
- Actual local subprocess boundary exercised small-output acceptance, excessive
  output rejection and nonzero diagnostics; timeout tested by fault injection.
- A deliberate removed Apple-chain check was detected by its regression.
- actionlint v1.7.12 passed both workflows. The historical metadata workflow and
  its recorded run remain unchanged; this new job has no automatic trigger,
  secrets, installation/build step, artifact upload or paid runner.

## Sources and limits

- [Apple KDK guidance](https://developer.apple.com/documentation/apple-silicon/debugging-a-custom-kernel-extension)
  directs users to Apple Developer downloads; public mirror availability does
  not grant a licence.
- [Apple signature-check guidance](https://developer.apple.com/documentation/security/resolving-common-notarization-issues)
  documents `pkgutil --check-signature`.
- Mirrored Apple CLI manuals:
  [pkgutil](https://keith.github.io/xcode-man-pages/pkgutil.1.html),
  [hdiutil](https://keith.github.io/xcode-man-pages/hdiutil.1.html).
  Runtime option/layout verification remains part of the actual job.
- [GitHub standard-runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
  explicitly lists `xcode-27` and free public-repository standard usage. Public
  visibility must be checked again before dispatch; larger paid runners are not
  authorized.
