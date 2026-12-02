# Next actual iOS 27 input slice - 2026-12-02

The [complete offline BOOT](2026-12-02-complete-boot.md) is still the baseline.
This continuation prepares a separate, read-only investigation of the actual
27.2/24B119/iPhone12,1 userspace input; it does not retarget that kernel or enable
the old 23G90 runtime helpers.

## Actual Apple-hosted envelope metadata

Using the previously reviewed bounded original range reader and actual
BuildManifest paths, the OS and SystemOS prefixes were read from the fixed Apple
CDN archive. Both are stored ZIP members, so sparse reads need no whole-member
download:

| Component | ZIP member bytes | AEA metadata bytes | Prefix SHA256 |
| --- | ---: | ---: | --- |
| OS | 7,985,954,816 | 2,136 | `2ae9d042038dfd28dfd00657e50de19b5b667b0b4b629c22220b0dd14ebc8122` |
| SystemOS | 2,415,919,104 | 2,160 | `9348e73864d9f5970992a8750b8043ff8015de537d8dc04b5e903b9ca74a3e85` |

Both use AEA profile 1 and have five bounded metadata entries, an FCS wrapped
response and a key URL at the exact public HTTPS `wkms-public.apple.com` host.
Neither exposes an embedded symmetric-key field. The OS member's data starts at
archive offset **71**, allowing a fixed **2,148-byte** prefix/hash gate.

An initial overly narrow URL-path assumption rejected the real canonical
base64 identifier's `=` padding. That failure and its bounded shape diagnostic
were preserved. The final gate requires the exact host/path, no userinfo, query
or fragment, and a canonical URL-safe base64 identifier decoding to 32 bytes.
HTTP, lookalike/local hosts, credentials, traversal and short identifiers were
rejected by negative controls.

The successful two-prefix pass fetched **19,699 bytes in 10 ranges**; this count
does not include earlier failed diagnostic attempts. No full-member CRC, AEA
root/payload authentication or APFS seal was checked by prefix inspection.
No key was fetched/published, filesystem mounted or userspace file extracted
locally. The private evidence is in `out/experiments/ios27-envelope-01/`.

## Reviewed sparse extraction candidate

ipsw **3.1.758**, source **b7c78d3da084aaab765a526bbda30dc6785eec20**, has an
explicit `extract --remote --files --ranged` path. Reviewed its CLI/root/config,
ranged extraction/prefix pruning, HTTP range reader and AEA metadata/decryption
reader sources. This path rejects unsupported layouts rather than falling back
to downloading or mounting an entire image. It authenticates the AEA cluster
metadata and requested segments, not unread payloads or an external APFS seal.

The official macOS arm64 release archive was size/SHA256-verified locally:

- Archive: **38,739,555 bytes**, SHA256
  `82e994644123e88eb1f036d3f34bd08156916c3cd56f420c469f40c662be7a3a`.
- Selected CLI: **113,956,016 bytes**, SHA256
  `cc69a0bd27c0fd06b93dd249dbc2576a06566504224296b8d19fc8bcfd46cf53`.
- Its MIT notice exactly matched the source pin and was retained.

The initial 32-member inventory ceiling rejected its **249** documented
completion/manpage/config/CLI members. The final adapter bounds metadata and
expanded size but extracts **only** the exact CLI and licence, verifying both
digests; no completion/config/setup code was installed. That actual adapter was
exercised on the pinned archive. No native CLI execution or release-signature/
complete binary-audit claim is made at this preparation checkpoint.

## Separate no-export native experiment

`ios27-input-probe.yml` is manual, public-repository-only, read-only contents,
free standard `xcode-27`, with a ten-minute job limit and no artifact upload.
The original driver pins the OS prefix, validates the public FCS URL, keeps any
public restore-key material in private job files, and isolates the CLI's home,
configuration and child environment. The owner's age identity is never involved.

Only exact physical SystemVersion.plist and `sbin/launchd` paths are requested.
The child has a **16 MiB per-file output ceiling** and 300-second timeout;
post-read checks cap the plist at 64 KiB and program at 8 MiB. It neither mounts
the image nor executes launchd. It requires the actual 27.2/24B119 plist and
reports only bounded Mach-O header/hash metadata; ABI/runtime remain unverified.

Twelve focused tests passed after RED on the missing functions/workflow.
**163 full project tests** passed, zero skipped; all workflows passed lint.
Removing the explicit ranged-mode argument was detected by a deliberate mutation.
The real pinned-tool extractor and actual Apple prefix/URL gate also passed.
A real Linux POSIX control attempted a 17 MiB fixture write: the child failed and
the file stopped at exactly 16 MiB. That is not native macOS extraction evidence.
Native actual-file acquisition is the next experiment, not a completed result.

## First native failure and exact FCS redirect correction

[Run 46894378261](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46894378261)
used source **8f600c54a69104a5a61364f0221bb40f15565072** and completed at
**13:42:53 UTC**. All **163 native project tests** passed. The fixed AEA prefix
passed, then the original no-redirect policy refused the public FCS response:
`phase=public_restore_key`, `error=apple_redirect_refused`. Tool acquisition and
userspace extraction were never reached; the run had **zero artifacts**.
The [reviewed record](2026-12-02-ios27-input-native-01.json) preserves that failure;
the actual metadata, log and report remain under
`out/experiments/ios27-input-native-01/`.

A bounded local response-header diagnostic found HTTP **301** from the exact
`wkms-public.apple.com` URL to HTTPS **fcs-keys-pub-prod.cdn-apple.com** with the
same path/canonical key identifier, no userinfo, explicit port, query or fragment.
No key response body was read during diagnosis.

The correction permits only that exact **GET / 301 / one-hop** transition.
Unexpected status, host, scheme, port, path, key, query, fragment, request method
or second hop still refuses. The final response must equal the handler's exact
accepted URL. The original FCS URL must also be byte-canonical, rejecting leading
or trailing controls normalized by URL parsing. Archive-prefix redirects remain
forbidden. The source report exposes only the accepted HTTPS host/hop count;
key material stays in private job files.

Five new regressions first failed on the missing correction; **17 focused /
168 full tests** then passed, zero skipped, with all workflows lint-clean.
A mutation allowing arbitrary HTTPS redirect targets was caught. A real local
request using the corrected handler followed exactly one allowed hop to HTTP
**200**, without reading its body. That proves the observed redirect handling,
not key acceptance, native extraction or iOS 27 compatibility. One diagnosed
native follow-up is next; no full-image fallback or runtime guard changes.

## Completed native actual-file acquisition

[Run 46897164744](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46897164744)
used **fb80434be3454bf6898ea5737635b96cfbdbca7e** and completed successfully at
**13:58:28 UTC**. All **168 native tests** passed. The fixed prefix and exact
one-hop FCS policy passed; the pinned CLI extracted the two requested files with
exit **0**. Its digest was rechecked after execution. Actual file inspection
reported:

- SystemVersion.plist: **27.2 / 24B119**, **571 bytes**, SHA256
  `0d4e7a14fb34a28716c429b85555b14e2456e5ae37ec849d5c34caf42c6dea9d`.
- launchd: **639,568 bytes**, Mach-O ARM64e executable header, SHA256
  `0776cff26027264644dbf7a36049e8bc9c10fa296a787d1c62f174ccccaf40d3`.

The [reviewed native record](2026-12-02-ios27-input-native-02.json) matches the
actual retained report/log/metadata and **zero-artifact** API response under
`out/experiments/ios27-input-native-02/`. Native raw Apple files and public
restore-key material were not exported to this PC or GitHub artifacts. No
extracted Apple program was executed, image mounted or phone accessed.

This is actual sparse file acquisition and bounded version/header inspection,
not full archive/seal/signature validation, cache/spawn ABI compatibility,
first-process execution or a prepared root filesystem. The next slice must
inspect loading/launch-cache contracts before changing any baseline runtime gate.
