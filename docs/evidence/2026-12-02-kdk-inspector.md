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
