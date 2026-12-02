# SDK provider metadata tooling - 2026-12-02

**Native SDK inventory completed; no `libcc_kext` provider was found.**
Scope correction: the later [Clang resource-directory inventory](2026-12-02-compiler-runtime.md)
found real `libclang_rt.cc_kext*.a` candidates. This historical SDK-root result
does not establish their absence from the toolchain.
The preceding [KDK inventory](2026-12-02-kdk-inspector.md) authenticated the
installer but found no `libcc_kext.a` archives. This check asks whether the
already installed Xcode SDKs supply that separate input.

The pinned prepared XNU `MakeInc.def:919-925` searches SDK
`usr/local/lib/kernel` and `usr/local/lib/kernel/platform`, plus the isolated
dependency root and KDK platform directory. `-lcc_kext` remains unchanged.
SDK inspection is therefore a source-derived next step, not a plan to remove the
missing link input or invent its functions.

`scripts/sdk-inventory.py` reuses the original host preflight and bounded
command/hash helpers. It requires the selected Darwin/arm64/Xcode 27.1 host, then
uses `xcrun --show-sdk-path` without printing the returned absolute paths.
Only SDK roots inside the selected developer directory are accepted.
It inventories relative `libcc_kext.a`/`.tbd` paths, sizes and SHA256s, and native
`lipo -archs` for archives. Exact `arm64` is distinct from `arm64e`; a text stub is
not counted as a real archive. `TargetConditionals.h` presence is only a boolean,
not header validation or permission to use it.

The separate manual `.github/workflows/sdk-inventory.yml` has the historical
metadata workflow's exact read-only boundary, changing only the job name and final
collector command. No SDK/KDK download, installation, licence acceptance, source
build, secret, binary upload or phone access belongs to this job.

Initial RED: collector absent. GREEN: five new original-fixture/boundary tests;
**75 project tests passed**, zero skipped, and all three workflows passed
actionlint. Successful inventory still keeps build and licence clearance blocked.

## Actual runner result

[Run 46796939205](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46796939205)
completed **successfully** on source
`78045441e70b63368f3c5cbe4607cf5cca805dad`, 2026-12-02
02:41:21–02:41:40 UTC. All **75 project tests passed** on the actual runner;
artifact count was **zero**.

Observed Xcode **27.1 / 27A9275**:

| Selected SDK | Version | `TargetConditionals.h` present | `libcc_kext.a` / `.tbd` matches |
| --- | --- | --- | --- |
| macOS | 27.0 | yes | none |
| iPhoneOS | 27.1 | yes | none |

Neither selected SDK supplied a generic-arm64 archive. Combined with the actual
KDK inventory, the inspected binary inputs do **not** close XNU's retained
`-lcc_kext` dependency. This is a concrete missing-input result, not a reason to
delete the link requirement, manufacture a library, relabel arm64e as arm64 or
claim a successful kernel link.

Next build prerequisite: a real, compatible generic-arm64 provider with verifiable
origin, contents and permitted use, plus the remaining staged providers/firehose
and licensing closure. No SDK installation, binary redistribution, compilation,
new licence acceptance or handset operation occurred. An SDK from an unverified
mirror or a user assertion alone would not satisfy artifact validation.
