# iOS research on Galaxy S10+ Exynos

Independent research toward **iOS 27 on Samsung Galaxy S10+ SM-G975F/DS**
(`beyond2lte`, Exynos 9820). Not affiliated with Apple or Samsung.

## Status - 2026-12-02

**Initial source audit completed: build and flashing are NOT READY.**
No kernel compiled or iOS boot reproduced by this project. No firmware provided.

The owner reports stock firmware, an unlocked bootloader and **Download/Odin
mode**, correcting the earlier recovery description. Windows detects Samsung
USB interfaces; ADB sees no transport. Model, firmware and partition layout
remain unverified. No phone writes, mode changes or driver changes were made.

An external project for this exact model reports partial **iOS 26.6.2** boot,
UI and touch. A separate Qualcomm project reports iOS 27.2 boot. Neither is
proof that iOS 27 works on this handset. See the [pinned sources](SOURCES.md).

## Next step

Resolve the [audit blockers](docs/development.md): Apple build inputs, a
private-image dependency in source preparation, incomplete dependency pins and
licensing, and six failing upstream fixture tests. Twelve packaging tests and
one launch-cache model passed; none establishes a working handset image.

The [source-only follow-up][input-closure] locates the private-payload dependency,
an older pre-bootstrap source control and the required kernel-only profile seam.
It also identifies a retained `cc_kext` link input. Next proposed experiment:
implement/test that explicit profile, not build or flash. No profile change or
build has been performed; firmware-only failures remain separate from the kernel.

A standard GitHub macOS ARM64 runner with Xcode 27.1 is a possible build host,
not a validated build route. The approved [metadata-only workflow][preflight]
[passed once][preflight-evidence]: actual ARM64/Xcode 27.1, SDK iOS 27.1,
7 GiB RAM and about 45 GiB free; **22 project tests passed**.
No build, firmware/KDK downloads, binary artifacts or phone access.

[Audit evidence](docs/evidence/2026-12-02-audit.md) |
[Approved scope](SPEC.md) | [Task status](tasks/todo.md)

Read [CONSTRAINTS.md](CONSTRAINTS.md) before contributing. No phone writes are
authorized by repository setup. No upstream code has been committed, and no
project licence has been selected yet; public visibility is not a licence.

[preflight]: .github/workflows/macos-preflight.yml
[preflight-evidence]: docs/evidence/2026-12-02-macos-preflight.md
[input-closure]: docs/evidence/2026-12-02-input-closure.md
