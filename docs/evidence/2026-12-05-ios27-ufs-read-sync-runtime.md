# First UFS read-sync boot: the Apple logo, migration and the missing N104 product ID

The Galaxy S10+ copied its first iOS frame to the panel at **619.473 s
(10 min 19 s)**. The owner still saw the Apple logo about 26 and 48 minutes
after the reboot command. None of the five same-boot process samples contains
Setup; only SpringBoard was frontmost. The logs identify a missing DeviceTree
property behind eight MobileGestalt faults. Its correction has passed host
tests and an ARM64 EFI build. The [separate installation](2026-12-05-ios27-n104-product-install.md)
followed this capture; all timings and faults below precede that installation.

## What was captured

The [installation receipt and image hashes](2026-12-05-ios27-factory-wifi-runtime.md#twrp-installation-of-the-ufs-read-variant)
identify [run 47560230329](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47560230329).
TWRP reread all 32 GiB of USERDATA before opening BOOT and verified BOOT
before accepting the reboot at **20:43:08.673884 UTC**. The later recovery
read (21:37:44–21:38:06 UTC) rehashed the installed BOOT, checked the EDR
job and launch cache, and read the unmounted HFSX volume. It did not rehash
the whole post-boot USERDATA. Both volume headers stayed stable across the
reads; the clean-unmount flag was unset. No journal replay was performed.

One new `timesync` boot ID with two synchronization records matched both
24B119 trace headers. It differs from all three comparison boots. Elapsed
times below use **500/13 ns per tick** on that boot's continuous clock; the
owner's observations use host time from the reboot command. The decoder
reused the matching shared-cache string dictionary and the two
[verified plugin dictionaries](2026-12-05-ios27-factory-wifi-runtime.md#five-recovered-network-messages).

| Saved trace | Rows | `Error` | `Fault` | Timed coverage (s) |
|---|---:|---:|---:|---:|
| `Persist` | 71,098 | 7,938 | 0 | 15.954070–2,993.951137 |
| `Special` | 7,870 | 1,748 | 164 | 492.984664–1,791.967884 |

No `Signpost` or `HighVolume` trace was listed. One `Loss` record is in
`Persist`; the number of unrecorded events is unknown. All **9,686 errors
and 164 faults** have timestamps. The private inventory groups them into
**827 error and 42 fault families** by process, provider, subsystem, category
and format, retaining counts, trace, first and last occurrence. The decoder
could not name the process path for 3,534 records. PID zero and both image
UUIDs match the linked **UFS** kernel in all 3,534 (3,381 `Default`, 153
`Error`); the separate `Loss` record was not attributed to the kernel.

## First frame and native Setup

| Same-boot observation | Continuous seconds |
|---|---:|
| Kernel marker before loading `launchd` | 49.276484 |
| PID 1 enters / returns from SpringBoard spawn (`errno=0`) | 285.654906 / 286.238794 |
| Same `backboardd` startup message used in the Wi-Fi comparison | 491.283495 |
| `chronod` fails its display-server query | 605.602382 |
| First physical IOSurface copy log / kernel scanout marker | 619.473075 / 619.473103 |
| BackBoard reports the system shell ready / starts data migration | 623.255506 / 623.429840 |
| Migrator reports its progress window / first Buddy PID-zero hold | 630.933334 / 654.319777 |
| `ContainerMigrator` reports success / migrator names `00LaunchServicesMigrator` | 948.007212 / 948.079249 |
| `lsd` activates the rebuild listener / connection to the second worker | 1,156.682601 / 1,156.999128 |
| First / last complete bundle registration saved | 1,454.504160 / 1,788.244356 |
| Last saved BackBoard hold: no Buddy PID, setup incomplete | 2,990.364465 |

SpringBoard's spawn took **0.583888 s**. Another **205.044701 s** elapsed
before the matched `backboardd` message, then **128.189608 s** to scanout.
The [preceding scanout markers](2026-12-05-ios27-factory-wifi-runtime.md#where-the-first-frame-times-diverge)
were 638.803820 s without the Wi-Fi record and 638.400091 / 450.240372 s in
Wi-Fi A / B. This boot falls **between** A and B. The [78.95% reduction in
bytes synchronized on the PC](2026-12-05-ios27-factory-wifi-runtime.md#ufs-read-synchronization-host-replay)
is not a measured boot-time saving on the phone.

`launchd` spawned two migration workers and recorded a clean exit for the
first. The migrator received `msgID 0` from each at 748.600963 and
957.302097 s. All 17 messages emitted by the wrapper itself came from the
first worker. Among all 2,987 saved `lsd` rows, the second worker's exact
rebuild peer name or connection handle occurs only at connection activation.
There is no saved final reply or rebuild completion.

The 21 bundles with all four registration markers took **412.702526 s** in
summed non-overlapping intervals, versus **423.665147 s for those same 21**
in Wi-Fi A. Eighteen were faster; the median paired difference was
**−0.506923 s**. Wi-Fi B has no saved comparable registrations. No Setup
registration stage appears in this UFS capture. `Special` ends just after the
next registration starts; `Persist` has **1,059 later `lsd` records**.
BackBoard reports 414 incomplete-Setup holds, **338 after the last saved
registration end**. These counts do not show where enumeration stopped.

## What the migration worker was waiting for

`osanalyticshelper` references all five captured stackshots, at 772.825455,
875.268072, 954.696442, 1,997.302335 and 2,512.615345 s. Each kernel image
matches the UUID and text base of the installed UFS kernel (SHA-256
`8aa13a5ca573d79a11780934e5bbed4b1328a1bb4de95d6e6b2784185d6f453a`).

In the last two samples the second worker is waiting in the same migration
plugin enumerator as in the [preceding boot](2026-12-05-ios27-factory-wifi-runtime.md#what-happened-after-setup-registered).
Its wait reaches `LSDatabaseBlockingFetchServer` and then the thread on
`com.apple.lsd.registrationIO`. That thread was waiting in the first sample
and runnable in the second. Both user stacks show directory traversal; the
second also shows property-list filtering and the kernel path for emulated
instructions, program-counter validation and a VM shared-range lock.

| Thread, measured on the same thread ID in each interval | Elapsed (s) | CPU (s) | Of which system (s) |
|---|---:|---:|---:|
| `lsd` main thread, first to third sample | 181.870987 | 181.508021 | 163.747336 |
| `lsd` registration, fourth to fifth sample | 515.313009 | 352.989410 | 325.224353 |
| `backboardd` primary display, same fourth to fifth sample | 515.313009 | 424.743351 | 402.072090 |

The last two rows cover **the same wall-clock interval**. They cannot be
added to estimate a boot delay. The samples demonstrate CPU work during
enumeration; they do not measure time per file, per disk read or per emulated
instruction. One of the 235 selected shared-cache user frames fell outside
the image text table and was left unattributed.

## Errors and faults

| Observations in the saved UFS boot | What the evidence supports |
|---|---|
| **8** MobileGestalt `invalid product id '(null)'` faults, 499.224–1,337.729 s | One each in `nfcd`, `backboardd`, `audiomxd`, `CommCenter`, DataMigrator, `routined`, `sleepd` and `identityservicesd`. The installed tree lacks the property the reader requests; see the verified change below. |
| **3,365** `cfprefsd` opens with `ENOENT`, 497.085–2,971.942 s | All use one format and redact the path. No other saved `cfprefsd` row names an absolute path under the standard system or data roots checked. Neither the missing object nor whether all opens target the same object is known. |
| **2,619** `libEDR` unknown-service lookups (`1102`), **2,377** retries; **29** QuartzCore synchronization timeouts | Lookups start at 625.804 s and retries at 633.491 s, both **after** first scanout. Both are `Default` messages, outside the 9,850 error/fault total. The first QuartzCore timeout is at 2,328.326 s. No examined option establishes a supported way to suppress client creation. |
| `chronod`: **1** `SIGABRT`; `terminusd`: **3** `SIGTRAP` exits | `chronod`'s display query failed before first scanout. CoreBrightness also reported a null service and failures starting the primary display container. `terminusd` recorded three invalid NECP sessions and three priority assertions. The kernel recorded ten platform-signing rejections; those messages do not identify every caller. No Setup crash was captured. |
| **72** `lsd` `SysCfgDict` failures; **156** `bluetoothd` device-tree match failures | Every `lsd` failure was followed on the same thread by a Bluetooth-address error, within 2.203–3.842 ms. The kernel saw the factory Wi-Fi metadata; `lsd` recorded zero of the former Wi-Fi failures. The Bluetooth plugin also reported session-attach error 9. These observations do not supply a Bluetooth driver or address. |
| **604** SQLite volume data-protection errors; **65** fast disk-stat errors (POSIX 25); **466** thermal HID service errors; **903** power-metric eligibility failures | The clients report unavailable capabilities. None is evidence of a failed UFS block read or of a foreground Setup refusal. |
| **171** `lsd` errors looking up app extension points; **21** failures copying an activation record (`com.apple.MobileActivation.ErrorDomain`, −1) | Twenty of the activation errors occurred **inside** registrations that subsequently completed. Bundle registration, device activation and the decision to launch Setup are different events. Native activation is unchanged. |
| **121** kernel scheduler spin fail-safes; **6** long migration-update waits | The boot was under load, and registration subsequently progressed. Message counts are not lost time and do not identify a hang. |

The separate `launchd` log has 696 failed EDR service lookups and 382
`corewifi` lookups reporting no such process. These are a different observer
from `libEDR`. The private inventory retains every family. Its signature
checks leave 3,966 errors and 113 faults outside their named categories,
including CoreData, Spotlight and identity-service diagnostics. The table
also includes the separate, targeted checks of `lsd` and `launchd`.
The only corrected source defect in this audit is the missing product ID.
In Wi-Fi A up to the same 2,993.951 s
cutoff there were already 3,356 missing preference opens, 2,607 EDR lookup
failures, 464 thermal HID errors and ten null-product faults. Trace retention
differs between boots, especially for `Special`.

The UFS messages show device readiness, root selection and a mounted HFS
root. No failed UFS command was found in the selected traces. The separate
optional SYSTEM log layout rejected with error 22, the optional instruction
cache file was unavailable, and software emulation remained active. Sixteen
logged layers were 1440 × 3040 BGRA; the 16,383 × 16,383 userspace mode
report does not establish a physical panel mode. TWRP's own log separately
reports **three** failures to mount `/data` (`No such device`); no block I/O
error was found there. Neither that recovery message nor an unset
clean-unmount flag establishes filesystem corruption.

## N104 product-ID correction: verified on the PC

The 24B119 MobileGestalt reader looks up `IODeviceTree:/product` and the
`product-id` key and checks for **CFData of exactly 20 bytes**. The existing
loader already supplies `iPhone12,1`, N104, the product name “iPhone 11” and
the [measured artwork traits](2026-12-03-n104-profile-observed.json). Those
are separate properties. The installed loader supplied no `product-id`.

The [matched EFI preparer](../../scripts/prepare-ios27-efi.py) now accepts
`--n104-product-tree` for the private, hash-pinned decode. A second reader
verified the original 45,289-byte IM4P against its manifest reference,
decompressed its 234,920-byte tree, and found precisely the same 20 bytes
at that node. With the actual C builder under fatal ASan/UBSan, both
serialized trees passed capacity and topology checks. The previous tree
has 168 properties; the corrected tree has 169. All 168 other entries
match in path, order and value. The default preparation still generates
byte-identical `DeviceTree.c`.

The linked `XnuLoader.efi` is a 36,864-byte PE32+ AARCH64 EFI application,
SHA-256 `d0c4838bb07fa4008751a78c0ca1cd73ade821034dea8939fe070b50e371910b`.
The key and its binary value each occur once. `BootSurvey.efi` remained
byte-identical. Two optional debug-symbol copies failed as in the baseline;
the build and both executable inspections succeeded. **452 local project
tests passed.** No new BOOT or USERDATA was installed during this audit.
The [subsequent product-ID trial](2026-12-05-ios27-n104-product-install.md)
records the separately authorized installation. Its [post-correction runtime
report](2026-12-06-ios27-n104-product-runtime.md) compares the eight faults
and traces the still-incomplete native Setup.
