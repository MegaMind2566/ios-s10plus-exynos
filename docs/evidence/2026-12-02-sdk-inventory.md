# SDK provider metadata tooling - 2026-12-02

**Local tooling verified; native SDK inventory NOT RUN at this checkpoint.**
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
