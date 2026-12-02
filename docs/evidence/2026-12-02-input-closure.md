# Source-only build-input closure - 2026-12-02

**Outcome: two source-level ways around the private-cache preparation coupling
identified; neither was implemented, prepared or built here.**

[Detailed findings and proposed tests](../development.md#source-only-build-input-closure---2026-12-02) |
[Structured inventory](2026-12-02-input-closure.json) |
[Pinned references](../../SOURCES.md#7-source-only-dependency-closure)

The owner approved this source investigation after the completed macOS preflight.
No Apple binaries, SDK/KDK, firmware or IPSW were downloaded. No upstream
preparation/build script, new workflow or phone operation ran.

## New findings

| Finding | Source-level result |
| --- | --- |
| Current snapshot `9c6bae4…` | 59 referenced patches present; preparation unconditionally generates a private cache payload. |
| Complete current opt-out | Not found. Runtime boot arguments and the persona host-test macro do not close the compile-time dependency. |
| Required change on current snapshot | A shared explicit build profile must cover generator, seeder and exec-cache paths; design/tests documented, not implemented. |
| Historical control `1e77ae3…` | 52-patch pre-bootstrap source; no generator call or persona seeder include/call, but lacks later discontiguous-RAM patch 0055. Not selected or built. |
| Dependency root | Must contain generated AvailabilityVersions output, XNU headers, private firehose headers and a real iPhoneOS/generic-arm64 firehose archive. The ignored environment recipe remains missing. |
| Additional library input | XNU's real link command retains `-lcc_kext`; provider identity and compatibility remain unverified. |
| Version selection | macOS SDK selection and iPhoneOS 26.5 deployment flags are separate; an SDKVERSION override does not install an older SDK or port to iOS 27. |
| Firmware versus kernel | Mu/CLANGPDB tools and the six firmware-fixture failures are separate from standalone kernel compilation. |
| BearSSL | Official pinned commit and MIT licence now independently inspected. |
| Licensing | APSL/Apache/per-file obligations remain; AvailabilityVersions has no general licence file in its enumerated 19-file tree. No wholesale code import cleared. |

Public GitHub tree/history/source text and the official BearSSL commit/licence
were read. The older source control was inspected remotely only; the ignored
local checkout stayed on its original pinned revision.

## Verification actually performed

- Static file/reference inspection: all 59 current patch paths exist.
- AST inspection of the fixture dictionary, without importing/executing it:
  six test methods, missing RamManager input and missing `// DDR Regions` anchor.
- Thirteen reviewed local source files have SHA256 values in the JSON record.
- Git status confirms the upstream checkout remains clean. No failing upstream
  test was edited, skipped or relabelled; the prior six failures are historical
  execution evidence, not a fresh run in this continuation.
- This continuation adds documentation/evidence only. The preflight's 22-test
  project suite is distinct from the inspected upstream suites.
- Project regression command `python -m unittest discover -s tests -v`:
  **22 passed, zero skipped**. This did not execute upstream code or compile a kernel.

## Decision

Recommend a separately scoped **kernel-only source-preparation profile with
actual-source regression tests**, keeping the audited snapshot and its later
fixes. The older source control is a comparison option, not permission to
downgrade or flash. Authorized KDK input validation and real link closure remain
separate gates. No build, installed bytes or handset runtime is accepted.
