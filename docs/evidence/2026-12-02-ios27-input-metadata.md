# iOS 27 input identification, not userspace integration - 2026-12-02

The requested outcome remains iOS 27, not just the separately built 26.x kernel
baseline. No complete iOS restore image or userspace has been obtained here.

## Candidate and actual Apple-hosted metadata

The public [IPSW.me device index](https://api.ipsw.me/v4/device/iPhone12,1?type=ipsw)
lists iPhone 11 (`iPhone12,1`) 27.2 / **24B119**, the exact version reported by the
external pinned HakiOS experiment. It also lists newer 27.2.1 / 24B156. The index
is a third-party locator, not Apple authentication or an Exynos support claim.
Its signed/unsigned status does not establish Samsung compatibility.

For comparison with that external experiment, a bounded original local reader
requested only ZIP-directory and `BuildManifest.plist` ranges from the fixed
[Apple CDN archive](https://updates.cdn-apple.com/2026FallFCS/22a2de9b-5ef9-44b7-9ace-62f861167fd8/iPhone12,1_27.2_24B119_Restore.ipsw).
It required exact HTTP 206/Content-Range totals, rejected redirects/full-download
responses, bounded request/byte/member sizes and used Python's ZIP CRC check.
Local negative controls rejected a 200 response, wrong total and excessive read.

Actual result, retained privately in `out/experiments/ios27-metadata-01/`:

- **7 range requests / 52,138 compressed bytes** fetched from the
  **10,977,446,442-byte** archive; no full IPSW download.
- ZIP index: **122 entries**. Decompressed manifest: **637,298 bytes**.
- Manifest SHA256:
  `8de323d663b8fcb69b7bc852be5a43cecfe5a3235577c81fcd4c56cba62289b2`.
- The actual manifest reports **27.2 / 24B119**, supports `iPhone12,1` and has
  four `n104ap` build identities. This verifies those metadata fields, not
  Apple's complete image signature or the full-archive digest.
- OS and SystemOS paths end in `.dmg.aea`; AppOS is a `.dmg`. Their manifest
  digest fields are 48 bytes, but **no image bytes were extracted or verified**.

No licence was accepted, account used, paid service invoked, binary published,
image installed or handset accessed. The raw manifest remains ignored locally.

## Concrete compatibility work still required

The existing Exynos preparation/build was not retargeted or relabeled:
Darwin 25.5.0, iPhoneOS SDK target 26.5, the same source pins and all 59 patches.
The pinned HakiOS notes are external Qualcomm results, not transferable patches
or our own runtime evidence.

Source inspection identifies at least these interfaces to verify using actual
27.x userspace before proposing a change:

| Interface | Current inspected source fact | Required evidence |
| --- | --- | --- |
| Shared cache mapping | Prepared XNU `osfmk/mach/shared_region.h:90-93` uses a 6 GiB ARM64 region | Real 27.x cache end, slide bounds and address-space checks; external HakiOS notes report needing 7 GiB |
| Spawn attributes | `bsd/sys/spawn_internal.h:253-259` places crash-count fields immediately after `psa_sec_flags` | Real 27.x attribute layout/copy-in semantics; external notes report an additional eight-byte field |
| Runtime helpers | Port `userspace/b2l-runtime-mode.h:13-15` requires `iPhone17,2` and original build `23G90` | Exact new device/build contract, not replacing the allowlist with a permissive check |
| Display/filesystem | The existing framebuffer and HFS adapters were developed for the older userspace | Actual 27.x swap/layout, canonical-path and installation contracts, plus runtime |

No compatibility guard, security decision or kernel ABI was changed based only
on these metadata or another project's notes. No 27.x system/root filesystem,
launch-cache handoff, first process or UI runtime has been reproduced.
