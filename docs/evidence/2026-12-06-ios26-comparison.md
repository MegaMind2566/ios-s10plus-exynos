# iOS 26.6.2 as a comparison for native Setup — 2026-12-06

The Apple restore for **26.6.2 / 23G90** exists for the same `iPhone12,1`
profile as our iOS 27.2 trial. The published S10+ port used a different
profile, `iPhone17,2`, and its owner [reported opening Settings][settings].
Its [root preparation][setup] marked Setup complete. That result does not
give a time to the native “Hello” screen.

## What the PC verified

The [iPhone12,1][n104] and [iPhone17,2][d94] index entries located the two
Apple CDN archives. Bounded HTTPS reads retrieved `BuildManifest.plist` and
`Restore.plist` from each. Each archive names one product and one board.
A second read matched the plist hashes and checked every distinct OS
`StaticTrustCache` referenced by its build identities.

| Apple product / board / platform | BuildManifest SHA-256 | Build identities | Referenced OS trust-list sizes (bytes) |
|---|---|---:|---:|
| `iPhone12,1` / `n104ap` / `t8030` | `9ba32b52907bff49525e974582b31c885b7fc1b3b599b586eb58bdfc3b0cc2a5` | 4 | 83,449 |
| `iPhone17,2` / `d94ap` / `t8140` | `257e447a1e0616feca97a0fc2cf7fa668e3597e8ce88b787616772bbe5681ce3` | 3 | 85,825 and 6,671 |

All seven identities set `Personalize=true` for their OS list. Each of the
three list files matched its referenced SHA-384 and consisted of one IM4P
payload with no IM4M manifest inside. The two index entries reported
`signed: false` on December 6; that describes ordinary iPhone restores and
does not determine whether an individual file is authentic. Neither full
archive was downloaded, and no personalization request was made.

## What a handset comparison could establish

For the owner's “Hello” goal, `iPhone12,1` keeps the reference iPhone model
constant while changing the iOS release. A useful comparison would keep
Setup and activation native and distinguish the second migration worker's
exit, Setup's first launch, and the first visible “Hello”. For comparison
with the upstream Settings result, `iPhone17,2` matches the
[published loader and helper profile][profiles].

The [kernel in the port's installed BOOT lacks the trust-list verifier][kernel]. None
of the 12 local pair summaries or seven private component manifests identified
a `23G90` BOOT/USERDATA pair. No iOS 26 candidate demonstrated an applicable
signed list and acceptance of the original launch cache with rejection of a
modified copy. This host check did not build images, access the handset or
use the authorized iOS 27 flash.

## Authorized iOS 26 flash: host result

The owner asked to proceed through a 23G90 flash. **No complete iOS 26 pair
qualified, and neither partition was written.** Two checks distinguish the
published success from a pair we could install:

- The author's [0099 installation record][0099] identifies a **25,896,280-byte
  BOOT** and its readback hash. They wrote BOOT alone over their existing
  USERDATA. None of the 12 local pair summaries or seven private component
  manifests matched that BOOT or the subsequent 0100 BOOT. The upstream
  [checkpoint tree][checkpoint] and our pin contained no named image pair;
  the [releases][releases] and [public Actions artifacts][artifacts] listed
  none on December 6.
- The [AMFI interface][amfi], trust-cache guard patch and upstream guard test
  in the commit that published the 0099 findings are byte-identical to their
  versions at our pin. That interface leaves the trust-cache callbacks empty.
  This is source evidence about the published port; we do not have the
  author's 0099 kernel binary to inspect.

**Inputs now available privately.** For the Customer Erase variant of each
profile, we retained and reread the OS trust list and DeviceTree against
their SHA-384 references. The same **14,680,064-byte AppOS** matches both
references. Bounded reads of the OS archives using the [pinned reader][reader]
recovered ten original files per profile: SystemVersion, `launchd`, `dyld`,
both XPC plists and their detached signatures, and Setup's executable,
Info.plist and CodeResources. Both SystemVersion files identify 26.6.2 /
23G90; both Setup bundles name `com.apple.purplebuddy` and executable `Setup`.

| PC measurement, Customer Erase | N104 (`iPhone12,1`) | D94 (`iPhone17,2`) |
|---|---:|---:|
| Original launch-cache bytes / daemon entries | 2,275,000 / 690 | 2,279,863 / 690 |
| Original launch-cache pages matching the detached SHA-256 slots | 556 / 556 | 557 / 557 |
| Sole page mismatch after changing the last byte in RAM (1-based) | 556 | 557 |
| Original extension-cache pages matching | 24 / 24 | 24 / 24 |
| `launchd` / `dyld` / Setup pages matching | 145 / 319 / 1,014 | 145 / 319 / 1,014 |
| Entries in the production OS trust list | 3,475 | 3,574 |

D94's launch-cache length and daemon count agree with the author's 0099
record. Each launch cache's SHA-256 CodeDirectory hash occurs in its own
OS list and is absent from the other profile's list. The nonzero special
slots for the three executables also matched, including Setup's Info.plist
and CodeResources. All five signature containers per profile had an empty
CMS payload. These checks cover file integrity, not the authority of the
list for the Galaxy.

**Why the flash stopped.** On the PC, the port's [missing-provider test][guard]
passed with fatal ASan/UBSan checks. We then replayed the prepared C guards
with each production OS list. With the trust callbacks absent, the original
and one-byte-changed lists both returned `KERN_NOT_SUPPORTED` (46); querying
the listed launch-cache hash and an unlisted control also returned 46.
No call reached a signature verifier. Neither restore specified an applicable
signed authorization in the ticket fields or archive names checked.

## The signature check is impossible in this port's boot configuration

The earlier handoff asked the next pair to prove signature enforcement on the
handset: accept the original launch cache and reject an altered copy. That
state cannot exist here, and this is a correction to our own wording rather
than a new 23G90 finding.

- The pinned [loader][loader] builds one fixed kernel command line. It contains
  `cs_enforcement_disable=1`, `launchd_unsecure_cache=1` and
  `b2l_unsealed_root=1` on every boot.
- The port's [build 0022 note][build0022] states that 0017 enabled the existing
  `cs_enforcement_disable=1` development option and that 0018 skips Mach-O
  signature attachment and the trusted-dyld requirement on B2L when global
  enforcement is disabled, adding: "No verified signature or entitlement is
  fabricated."
- The N104 kernel linked into the installed 27 BOOT exposes the AMFI
  trust-cache interface with **zero** populated callbacks. Our replay returns
  46 before dispatch. That is consistent with the configuration above; it does
  not show a 23G90 input defect.

Every accepted boot of this port, including the pair installed on 5 December,
therefore ran with code-signature enforcement off. A 23G90 pair built the same
way cannot demonstrate the requested enforcement test. Booting without that
option would re-enable the signature-attachment and trusted-dyld path that the
port disables for B2L; no saved evidence shows userspace starting in that mode.
The original/altered comparison exists only on the PC, where it passed:
556/556 and 557/557 pages, with the single changed byte detected in the last
page. Setup and activation still have to be native; nothing in this section
marks setup complete or simulates identity.

## Space

The private volume held **2.40 GiB free** after retaining the inputs. Its
64,042 files occupy **229.44 GiB of unique data**; many large names are
hardlinks to the same file. A 23G90 build needs roughly **70 GiB** free at
peak: 8.63 GiB OS and 5.75 GiB SystemOS plaintext, about 20 GiB of exported
content, a 32-GiB USERDATA image and overhead. The encrypted members alone are
6.75 GiB (N104) or 7.75 GiB (D94) plus 1.875 GiB SystemOS.

Deleting only failed or superseded artifacts, with every receipt kept, was
approved by the owner and performed on December 6. The six removed files were
the 32-GiB population-01 partial, the 32-GiB first template partial, the
8.00-GiB unaccepted package tar, the two superseded ciphertext partials
(7.44 and 2.25 GiB) and the 1.24-GiB earlier package tar. A seventh listed name
was a second hardlink to the retained complete fork copy, so removing it would
have freed nothing and it was left in place. Free space rose from 2.40 GiB to
**85.33 GiB**. The accepted root, the initialized template, the installed pair
and every JSON receipt were retained. Receipt:
`ios26-space-release.private.json`.

The owner also confirmed that the iOS 26 trial may use the same
enforcement-disabled boot configuration as every accepted iOS 27 boot, since
the on-device signature test cannot exist in this port. Acquisition of the two
remaining N104 members (OS and SystemOS) has started; this report will record
their verified ciphertext and plaintext identities when it completes.

No full USERDATA was built, and the flash authorization remains unused.
The host receipts are under `ios26-23g90-flash-preflight-01/` and
`ios26-23g90-root-inputs-01/` in the private workspace.

[n104]: https://api.ipsw.me/v4/ipsw/iPhone12,1/23G90
[d94]: https://api.ipsw.me/v4/ipsw/iPhone17,2/23G90
[settings]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/0099-userspace-findings.md#L1-L7
[setup]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/ios-userspace-root.md#L40-L45
[profiles]: 2026-12-02-ios27-loader-contracts.md#first-native-result-extraction-succeeded-cache-table-refused
[kernel]: 2026-12-06-ios27-n104-product-runtime.md#can-the-restore-package-and-installed-kernel-support-the-next-flash
[0099]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0099.md#installation-and-pending-runtime
[checkpoint]: https://github.com/orhunnx/beyond2lte-ios/tree/53abba664c46231ceb6b0a21c0825e154da61309
[releases]: https://api.github.com/repos/orhunnx/beyond2lte-ios/releases
[artifacts]: https://api.github.com/repos/orhunnx/beyond2lte-ios/actions/artifacts
[amfi]: https://github.com/orhunnx/beyond2lte-ios/blob/53abba664c46231ceb6b0a21c0825e154da61309/xnu-overlay/bsd/kern/b2l_amfi.c#L260-L278
[reader]: https://github.com/blacktop/ipsw/blob/b7c78d3da084aaab765a526bbda30dc6785eec20/internal/commands/extract/remote_files.go#L26-L45
[guard]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/tests/test_trustcache_unavailable.py
[loader]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/uefi/XnuLoader/XnuLoader.c#L377-L380
[build0022]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0022.md#observed-progression
