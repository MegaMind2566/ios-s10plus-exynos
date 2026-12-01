# macOS metadata preflight - 2026-12-02

**Result: metadata checks PASS; build clearance remains BLOCKED.**

[Actual run](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46773756786) |
[Structured evidence](2026-12-02-macos-preflight.json) |
[Approved scope](../../SPEC.md#approved-extension-metadata-only-macos-runner-preflight)

## Run identity and observed result

- Public repository: `MegaMind2566/ios-s10plus-exynos`.
- Workflow: `.github/workflows/macos-preflight.yml`, manual `workflow_dispatch`.
- Source commit: `8c96454a88f530f799719aab94ff7c079cf54b82`.
- Run `46773756786`, attempt 1; job `143093761088`: completed, success.
- GitHub UTC timestamps: created `2026-12-01T23:52:02Z`, job started
  `2026-12-01T23:52:10Z`, finished `2026-12-01T23:52:28Z` (18 seconds).
  This record is dated 2026-12-02; the server's UTC dates are retained verbatim.
- Label `xcode-27`; actual image `xcode-27-arm64`, version `20261123.0387.2`;
  runner `2.338.2`, satisfying checkout's documented minimum.
- Setup, checkout, project tests, collector, checkout cleanup and completion
  steps all reported success. `gh run watch --exit-status` returned 0.
- Artifact API count: **0**. No second attempt or rerun was dispatched.

| Metadata actually read | Observation |
| --- | --- |
| OS / architecture | macOS 27.0.1 / arm64 |
| Selected Xcode | 27.1, build 27A9275 |
| Selected SDKs | macOS 27.0; iPhoneOS 27.1 |
| Selected Apple Clang | 21.0.0 |
| Logical CPUs | 3 |
| RAM | 7,516,192,768 bytes (7 GiB) |
| Free workspace disk | 48,716,140,544 bytes (about 45.37 GiB) |
| Filesystem total | 203,486,658,560 bytes |
| Found on PATH | git, make, cmake, ninja |
| Not found on PATH | iasl, llvm-lib, llvm-rc, lld-link |

Tool-presence booleans are not version/execution tests or a complete filesystem
search. RAM and disk readings are not minimum-build thresholds. No KDK inventory
or Apple-input validation was performed.

## Verification and publication boundaries

The collector was tested RED/GREEN; an inverted Xcode acceptance condition was
caught and restored. A real Windows invocation returned 1 with only the generic
`unsupported_host` report. The workflow/config checks also started RED before
their files were added.

**22 project tests passed locally and on the runner; zero skipped.**
actionlint v1.7.12 passed. Its initial unknown-label diagnostic was traced to an
outdated built-in table; the one-label extension is documented in
[development notes](../development.md#manual-workflow) and covered by tests.
A misspelled label still failed lint. No lint diagnostics were ignored.

Before dispatch, all 17 project files were read back byte-for-byte at the source
commit and public visibility was checked. The completed run's API identity and
conclusion were checked separately from its sanitized collector JSON and test
result. Only parsed allowlisted readings were retained; no raw logs, environment
dumps, host paths, identifiers, secrets or binaries were committed.

## What this does not establish

- No firmware, IPSW or KDK download; no package installation or upstream execution.
- No kernel/firmware build, image packaging, installed-byte readback or iOS runtime.
- No phone access, query, mode change, flash or write in this experiment.
- No proof that iOS 26.6.2 or iOS 27 runs on the owner's S10+.
- The prior six upstream UEFI-fixture failures remain unresolved and separate
  from this project's 22 passing tests.

The runner is available and the selected host toolchain can be queried.
Apple input provenance, private-image preparation coupling, full firmware pins
and licensing remain build blockers. The next proposal is a source-only
input/dependency closure investigation, not a build or hardware-write approval.
