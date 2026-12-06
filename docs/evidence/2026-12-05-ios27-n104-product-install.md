# N104 product-ID trial on Galaxy S10+

TWRP installed the pair with the [20-byte product-ID correction](2026-12-05-ios27-ufs-read-sync-runtime.md#n104-product-id-correction-verified-on-the-pc)
for iOS 27.2 / 24B119. Both full readbacks matched, and the system reboot
command succeeded at **22:52:56 UTC**. The preceding UFS boot recorded
eight null-product faults and did not reach a visible native Setup screen.
The installed pair changes the EFI loader and keeps that trial's UFS kernel
and USERDATA. No screen observation or iOS log from the new boot was available
at reboot acceptance. The [December 6 recovery capture](2026-12-06-ios27-n104-product-runtime.md)
subsequently measured first scanout at 612.801656 s and zero null-product
faults; BackBoard still reported incomplete Setup at 4,488.896164 s.

## What was ready on the PC

| Component | Bytes | SHA-256 |
|---|---:|---|
| Corrected `XnuLoader.efi` | 36,864 | `d0c4838bb07fa4008751a78c0ca1cd73ade821034dea8939fe070b50e371910b` |
| Reassembled firmware | 4,194,304 | `8a178d4ded12c42948e2dbab6298d944399a8a059946a8fd109f33fd81da1ff0` |
| BOOT image | 23,553,184 | `ec1f2313f768c1d0046391bbdbe5ec09e3bfcaa7a3f17347139dc3726ebe45d6` |
| Complete logical USERDATA image | 34,359,738,368 | `1844fef49a6a7310a58428bbed4d79764b2f6e4d5588d88d5a8ac47142c1b7f6` |

Reassembly with the original control loader reproduced the entire reference
firmware byte for byte. The new firmware contains the corrected EFI application;
every other inner firmware file and the outer SEC module have identical bodies.
The host boot inspector recovered this same firmware and the 18,979,680-byte
[UFS kernel from run 47560230329](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47560230329).
The only differences from the previously installed BOOT are the firmware,
its Android component ID and the fresh 256-byte seed. The BootShim, Samsung
device tree, factory Wi-Fi metadata and kernel bytes match the preceding BOOT.

The PC rehashed the complete USERDATA image. A separate offline run through
the actual sender reproduced the lengths and SHA-256s of both images.
All 452 project tests, 12 recovery host controls and three stream tests passed.
The prior pair's authorization was rejected for the new pair.

## Recovery binding

At **22:29:25 UTC**, the existing TWRP `3.7.0_9-2` endpoint matched
`beyond2lte` / `G975FXXUHHXJ1`. Its BOOT and USERDATA aliases and capacities
matched the retained layout; neither appeared in either recovery mount table.
A fresh read of all 23,553,184 bytes of the *previously installed* BOOT
matched SHA-256 `6f0e32ea8cad3f7fbd5609ada570c7e3e4ab6a68f39cd8df7200fd0375ebfaf5`.
The retained stock recovery/VBMETA rollback archive also matched its host
SHA-256. At **22:29:33 UTC**, the owner's authorization for one complete
USERDATA-first installation was bound to this recovery check and the two
new image pins.

## Installation

The sender locked both source images against modification and finished their
full hashes at **22:31:06 UTC**. The real USB transport passed the
283,115,537-byte inert fixture at **22:31:16 UTC**. After checking exclusive
access and capacities, the sender recorded USERDATA write intent at
**22:31:16.503338 UTC** and started sending bytes.

| Journal event | UTC |
|---|---|
| Half of USERDATA queued by the host (16 GiB) | 22:41:12.632568 |
| All of USERDATA queued by the host (32 GiB) | 22:51:07.675603 |
| Entire USERDATA readback matched | 22:52:54.105276 |
| BOOT write intent, after the USERDATA match | 22:52:54.117680 |
| Entire BOOT readback matched and recovery shell exited successfully | 22:52:56.518286 |
| System reboot command returned success | 22:52:56.741366 |

TWRP wrote each image from partition byte zero, flushed it and reopened the
named block device for independent readback. The journal verifier reconciled
both byte counts and SHA-256s with the approved pair. From USERDATA write
intent to reboot acceptance was **21 min 40.238028 s**. The one authorized
attempt is complete.

## Owner's screen observation

The owner's photo shows a white Apple logo and an apparently full white
progress bar on a dark screen. Native Setup is not visible. The host reviewed
the photo at **23:06:41 UTC**, about **13 min 45 s after reboot acceptance**.
The time the photo was taken and how long the bar had looked that way are
unknown. No log from this trial was available to identify the boot stage.

The second photo, reviewed at **23:41:32 UTC** (about **48 min 36 s after
reboot acceptance**), also shows the Apple logo. Most of the bar is bright,
with a short, less bright segment near one end. Neither photo shows “Hello”.
The two host reviews were about 35 minutes apart; the photos do not show
whether the bar moved or the phone restarted between them.

## What would show an effect on the phone

The kernel is byte-identical across the two UFS trials, so its UUID alone
cannot identify a post-correction log. Bind any new capture to the new BOOT
hash and a fresh `timesync` boot ID, distinct from the four comparison boots.
In the preceding UFS trial, all eight null-product faults were in `Special`,
between **499.223535 and 1,337.728976 s**. A trace ending before those
processes run cannot show that the correction removed their faults. The
first physical copy, the migration worker's final reply and a visible native
Setup screen are separate observations.
