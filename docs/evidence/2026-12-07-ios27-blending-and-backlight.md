# 24B119: QuartzCore expects blending; CoreBrightness loses the primary display

The [native-config build](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47721566064)
combines the BGRA framebuffer capabilities with the original `backboardd` EDR
declaration for iOS 27.2 / 24B119 / N104. It has been built and received on the
PC. It still lacks the S10+ panel-control driver. The installed BOOT remains
the DVFS control; there are no new iOS scanout, EDR or Setup observations.

## What happened on the same handset

These are the [two matched boots](2026-12-06-ios27-dvfs-runtime.md), both
`iPhone12,1`/N104, iOS 27.2 (24B119). We rehashed the 17,807- and 12,453-row
decodes, checked every boot UUID and used each boot's own clock anchors. For
the userspace events below, the `backboardd` executable and the emitting
framework UUIDs were checked against the accepted root.

| Seconds from kernel start | Software render | DVFS |
|---|---:|---:|
| IOMobileFramebuffer: `IOMFBBlendDisabledKey not found` | 398.800332 | 285.657918 |
| QuartzCore, same thread: `CADisplay 1 Supports Blending: YES` | 398.800608 | 285.658104 |
| CoreBrightness adds built-in display 1 | 411.004 | 293.387 |
| `CBBacklightNode`: service null, then parser and capabilities null | 411.020 / 411.026 | 293.398 / 293.402 |
| CoreBrightness removes the failed display container | 411.103 | 293.462 |
| Kernel: first physical copy | 420.434 | 300.118 |
| First saved libEDR client retry | 434.124 | 302.710 |

After that first retry, the kernel logged **13 more layer submissions in the
control and 14 in DVFS**. All 16 detailed submissions per boot were distinct
swaps of **layer 0**, BGRA, 1440 × 3040. The driver logs these before checking
whether the copy succeeds and stops reporting detail after 16. This rules out
an immediate end to *submissions* at the first retry; it does not identify any
later frame's contents, physical copy rate or foreground app.

## Rendering: tell the compositor what the scanout can do

The pinned [swap path](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/iokit/Kernel/arm/B2LFramebuffer.cpp#L230-L263)
passes enabled BGRA layers to a [row copy](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/iokit/Kernel/arm/B2LBlit.h#L22-L29).
It does not alpha-blend one layer onto another. In the matched QuartzCore,
the consumer of `IOMFBBlendDisabledKey` requests `CFBooleanGetTypeID`, reads
the property through a type-checking `IOMobileFramebufferCopyProperty` helper,
and negates the converted flag for blending support. The enclosing function's
SHA-256 is `1212fac050a4fa7fe95ad9828272e8fdd29f38ad51ecd971493405fa431b48be`.

The host experiment added just `setProperty("IOMFBBlendDisabledKey", true);`
before the framebuffer registers. The [pinned XNU overload](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/iokit/Kernel/IORegistryEntry.cpp#L898-L912)
creates an `OSBoolean`. A Windows C++/AddressSanitizer fixture compiled the
actual registration statements with a recording registry and the original
`B2LBlit.h`. The DVFS control failed the Boolean-publication test (absent);
the one-line variant passed (Boolean true). The prepared framebuffer digest
changed from `02b044ad3e28ebfa35aada94c3b58c4f45b3a6375c124b11ab17df5eb39b2d8d`
to `b93475ad65d182106d229224431070e9836fd2b37531921c03f13d6baf1c603c`.

| Host input to the byte copy (BGRA order) | Observed destination, both builds |
|---|---|
| Opaque blue, then premultiplied half-red as a separate layer | `0, 0, 128, 128` — the second pixel replaces the first |
| The already composited pixel from that byte-domain source-over example | `127, 0, 128, 255` — preserved exactly |

The current build also declares packed YUV and YUV420 unsupported. It asks
QuartzCore for a composited BGRA surface. The handset prediction is `Supports
Blending: NO`; the linked setters do not show whether QuartzCore submits
different pixels. The existing layer-0 captures do not establish that
blending blocked Setup.

## Native builds and the two launch caches

| Private component delivery | Tests | Kernel SHA-256 | Cache in kernel |
|---|---:|---|---|
| [BGRA, `de7b093`](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47719400387) | 463 | `e60d715dffd2bbb43b0f6c841f93fca022d022794bf7d5be5daa9387f388b0ed` | EDR declaration removed |
| [Native config, `d922dd6`](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47721566064) | 465 | `19f9dbcd578e7e0c1664d7af6c35eee40fefb8de7cc0d5283616b2319ad5d11e` | Original EDR owner |

Both kernels are 18,981,232 bytes. Both encrypted transfers authenticated
locally and the EFI parser accepted all ten segments in each kernel. The
972-byte `AppleCLCD::start` bodies match byte for byte: on `this`, all three
capability keys call the Boolean setter with `true`; `Brightness_Scale` calls
the numeric setter with `65536`, width 32. The 69,200-byte diagnostic helper
is unchanged (`70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e`).
After receipt, deletion of temporary artifacts `16016909613` and `16018303355`
returned 204; each subsequent GET returned 404.

The PC reread all 34,359,738,368 bytes of the original-owner USERDATA
(`d975c29ad1fd20b407f3c840c5fa71892a53095978da04b5696d2b0c239914c8`).
Its cache (`ec0c259f4ab010b662efac29a6bde7902b13a6164af9db21987a4fbd65631670`)
matches the native-config kernel. The physical 1,682-byte `backboardd` job
(`263a78126dc14a8daddb687c9db5453ef2139f5a3ac15a251c88ba5b108319db`)
and the cache agree on the sole owner of `com.apple.libEDR.Notification`.
The earlier BGRA build instead expects cache `59ea527533555bbc4cc8c0c9e6f20cd337b0ad4edb931940f714ed7bcfbc40cf`.
Earlier boots with the original declaration [recorded send timeouts](2026-12-05-ios27-software-edr.md).

## What CoreBrightness expects

In both boots `com.apple.CoreBrightness.BLControl` says it failed to start
`<CADisplay:LCD primary>`. The two null messages belong to [different
`CBBacklightNode` initializers](2026-12-05-ios27-software-edr.md#post-flash-runtime-audit).
In the matched CoreBrightness image, `-[CBDisplayContaineriOS findBacklight]`
enumerates services matching `IOPropertyMatch = { backlight-control =
kCFBooleanTrue }` and checks `AppleARMBacklight` conformance on one branch.
The method is 420 bytes, SHA-256
`8cc0f949a17dbba6ad72414249193d8a4ac88ff79453ae48d0023b375ba2c0ec`.
`handleCBDisplayContainerStart` calls `findBacklight` on the built-in path,
then supplies `_displayService` and `[_brtCtl getBrightnessCapabilities]`
to `initWithService:andCapabilities:`. `handleDisplayArrival:` retains the
service and asks for its registry ID. `setupInternalModules` checks
`AppleARMBacklight` before constructing `CBDisplayModuleiOS` with the
service, display and context.

There are two container initializers. `initWithCADisplay:andSystemContext:`
clears `_brtCtl`; `initWithCBBrtControl:andSystemContext:` stores the supplied
controller and takes its display ID. The latter has a distinct start method
which obtains controller capabilities. In the CADisplay path a messaging
call to `getBrightnessCapabilities` can therefore return nil. On both saved
boots, the registry service and the fallback capabilities were missing. The
`CBDisplayModuleiOS` initializer taking a backlight, display and context
also clears its own `_brtCtl` and obtains `configuration` from its backlight
argument.

**Units on the registry-write path.** A 1,016-byte caller (SHA-256
`538ccce71c6898a6c903a3f985a589ccc99c4be1b8a9ba3500b2123187333e5f`)
converts its signed integer to float with a factor of `1/65536`. At four
call sites it boxes the current integer from the same stack slot for
`brightness-nits`, then reloads it for the level writer. The 280-byte writer
uses `numberWithInt:` and `IORegistryEntrySetCFProperty` for
`IOMFBBrightnessLevel`; its queued path captures that integer for an
88-byte writer. This identifies signed 16.16 **nits** on the traced path.
`Brightness_Scale = 65536` is a separate, dimensionless scale. For example,
a target of 2 nits encodes as `131072` on this path, while Samsung's
nominal 2-nit row uses request `0`.

**Native EDR startup.** `initialiseEDR` reads `EDRPotentialHeadroom`,
`EDRReferenceHeadroom`, `MaxNitsEDR`, `MinNits` and `MaxNits`. The matched
loader opens libEDR and resolves `EDRServerStartService` and
`EDRServerAddMainDisplay` into separate function slots. The start block
and main-display wrapper each test their respective slot, then call
through it on the non-null branch. Both backlight-based
`CBDisplayModuleiOS` initializers call the same 11,396-byte function. It
conditionally passes a display ID to the main-display wrapper. The separate
`CBEDRModule.start` path calls the **add-display** wrapper. Neither
successful startup nor a server reply for display 1 was captured.

## What this handset's recovery actually drives

TWRP `3.7.0_9-2`, kernel `4.14.113-g55f042627`, reported `SDC_A11013`.
The live `panel@0` selection is `s6e3ha9_beyond2_a3_s0_default` (DDI index 0);
`19080000.dsim` binds to `exynos-dsim`. The kernel release suffix matches
[`55f042627bb7`](https://github.com/corsicanu/android_kernel_samsung_universal9820/commit/55f042627bb7030c93550faafa117674d32b21d1).
The selected panel, dimming tables and `s6e3ha9.c` there are byte-identical
to the previously inspected [LineageOS board reference](https://github.com/LineageOS/android_kernel_samsung_exynos9820/tree/a412cfaf86b980ce35cae96a35f678c8ea551575/drivers/video/fbdev/exynos/panel/s6e3ha9);
the two trees' `panel_bl.c` and `panel_drv.c` differ. The citations below use
the recovery-matched revision.

* **Brightness:** requested `0`, maximum `48600`, `actual_brightness` `2`.
  All 90 sysfs intervals match the [board brightness and luminance tables][levels].
  They cover printed inputs 0–48599: 74 normal rows ending at request 25500
  (nominal 420), then 16 high-brightness rows ending at nominal 800. The
  [getter][brightness] looks up the requested level. The driver logs the
  mapped target **before** sending the sequence. Neither is optical or
  register readback; `800 / 420` is not a measured EDR headroom.
* **Calibration:** the recovery's `gamma_flash` status was `-1`. The retained
  kernel log contains the failed flash read, LUT gamma generation, and 14
  `dim:table` updates. This matches the driver's [early return before
  switching dimming type][flash]. A 34-byte panel MTP record agrees with the
  checksum reported for that record. All 90 main-display gamma rows had 34
  bytes and matched the luminance index. The 74 normal rows (2,516 bytes) and
  panel MTP were retained privately; the 16 HBM and separate 37 HMD rows
  are excluded from the normal table. These values belong to this unit.
* **What a write entails:** the normal [set-brightness sequence][sequence]
  includes gamma, AOR, temperature and voltage compensation, current limiting,
  IRC, panel compensation and the gamma-update latch. The [ELVSS
  initializer][elvss] takes the normal rows' compensation byte from the
  `elvss_temp_0` panel resource (`0xB5`, offset 56). This DDI lacks read
  GPARA; the [recovery read path][panel-read] requests the prefix from
  offset zero and selects the required byte.
  Recovery's `temperature` attribute prints a fixed list of examples, not the
  current panel temperature. Linux's [DSIM operations][transport] also guard
  the display power state and command queue. DSIM reported `suspended` in one
  recovery sample. The XNU loader's [display node][handoff] describes only
  the framebuffer memory. No equivalent DSIM command transport or applied
  brightness readback has been established in the XNU boot.

### Which display information reaches XNU?

The PC rehashed the earlier [N104 product-ID BOOT](2026-12-05-ios27-n104-product-install.md)
(`ec1f2313…`), then read its Samsung device tree from the end of the Android
kernel component. All 376,078 bytes at file offset 4,196,464 match the pinned
[board DTB](https://github.com/orhunnx/beyond2lte-uefi/blob/f122c7024c5eeef2c8c78dfd08c62708c9ef823d/mu-silicium-overlay/Resources/DTBs/beyond2lte.dtb)
(`f64aa61f7cac4366db56011cedee6ade1211f2d14f31d349f0e782870534d5df`).
Applying Samsung's [first matching ID/mask rule][panel-lookup] to the saved
`SDC_A11013` gives the default board table and DDI 0, `/s6e3ha9_beyond2`.

| Resource | Value in that BOOT's Samsung tree |
|---|---|
| `dsim0` controller | `/dsim@0x19080000`, `samsung,exynos9-dsim` |
| Controller, PHY, extra PHY regions (base / bytes) | `0x19080000 / 0x300`, `0x19161000 / 0x800`, `0x19160000 / 0x100` |
| Clock and interrupt | `aclk`, clock-controller argument 201; interrupt specifier `<0 190 0>` under the GIC |
| Selected panel configuration | 1440 × 3040, 60 Hz, four data lanes, DSC enabled with two slices |

The selected DDI declares raw HDR maximum / maximum-average / minimum
luminance fields of `4000000 / 1200000 / 5`. The DECON node has a different
maximum (`2500000`). The [common-panel parser][ddi-hdr] reads the DDI fields;
neither set is a measurement of this unit or a value to copy directly into
`EDRPotentialHeadroom`.

The [EFI loader builds a separate tree for XNU][loader-tree]. On the PC we
compiled the exact `DeviceTree.c` from the matched N104 loader preparation
(`743d8fa1b74f8cdb0cd116ff79b2267d94a1859cb6b6c9562949ace20d88e176`)
under AddressSanitizer and decoded its output. With a 1440 × 3040 framebuffer
at 5,760 bytes per row, it emitted 22 nodes: `/arm-io/disp0` and `/framebuffer`
described the same 17,510,400-byte scanout range, and no node described DSIM.
With the video base set to zero it emitted 20 nodes and omitted both displays.
These are host results from the N104 reference; the disconnected handset's
current BOOT was not reread for this comparison.

The recovery driver has a useful [bootloader handoff branch][dsim-link]:
in its initial state, an already selected link clock lets it skip link
reinitialization. The [caller][dsim-enable] still takes its power reference,
handles the PHYs and enables the interrupt. The [IRQ handler][dsim-irq]
signals command-header FIFO empty and RX data done separately. There is also
a reason to check the reply bytes: the [brightness sequence wrapper][seq-result]
logs a packet-sequence failure, sets `-EIO`, then returns zero at its common
exit. Its return cannot certify that the panel latched the requested state.

### Replaying the normal gamma table on the PC

The host replay hash-checked six files at the recovery kernel revision, then
compiled Samsung's MTP decoder, the selected board LUT and the original
`dimming.c` calculation with AddressSanitizer. It took the 34-byte MTP from
this panel and compared the generated rows with the independently captured
TWRP table. None of the captured gamma bytes were used to generate a row.

| Input | Different normal rows (of 74) | Different bytes (of 2,516) |
|---|---:|---:|
| This panel's MTP | 0 | 0 |
| All-zero MTP, same reference | 73 | 2,120 |
| This panel's MTP, one reference byte changed | 1 | 1 |
| Reference one byte short | Refused before calculation | — |

All 74 captured normal gamma rows are distinct on this unit. A fresh
34-byte gamma read can identify the selected row, but several brightness
steps can use that row. The [driver](https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/s6e3ha9/s6e3ha9.c#L943-L1039)
also computes AOR and IRC for the current step. The replay does not
establish which values reached the panel.

### What distinguishes the 512 normal brightness steps

The [host readback verifier](../../scripts/ios27-panel-readback.py) compiled
Samsung's step generator, luminance interpolation, AOR and IRC functions
from 12 hash-checked files under AddressSanitizer. The generated index
matched the board's static index. For every integer request from **0
through 25500**, the selected step, upper gamma row and interpolated
luminance agreed throughout that step. All 74 row endpoints matched the
independently captured recovery inputs. A second integer calculation
reproduced the reported hundredths of a nit and all 15 dynamic IRC bytes
for every normal step.

| Comparison at a fixed IRC mode | Host result |
|---|---:|
| Normal steps between gamma-row endpoints | 438 of 512 |
| Intermediate steps where copying the upper endpoint gives the wrong AOR | 438 of 438 |
| Intermediate steps where it also gives the wrong IRC | 320 of 438 |
| Distinct (gamma row, AOR, IRC) combinations | 512 of 512 |

For example, `2.50` nits is `163840` on the traced iOS path. Samsung
requests `300` and `400` bracket it at nominal `2.42` and `2.57` nits;
neither request is an optical measurement. At a known IRC mode the
register combination can distinguish the actual step even when gamma is
shared. All 1,024 *constructed* register samples (512 steps × two modes)
matched on the host. As a separate end-to-end control, the command accepted
the 420-nit endpoint using AOR and IRC bytes taken directly from the board
tables, then rejected the same sample with one AOR byte changed.
The [verifier change](../../scripts/ios27-panel-readback.py) passed **472
local project tests**; the native-config CI count remains 465. A fresh
recovery sample still has to exercise the real DSIM transaction.

## Handset decision

The last read-only TWRP check on `G975FXXUHHXJ1` found BOOT (`sda14`,
57,671,680 bytes) and USERDATA (`sda31`, 119,126,622,208 bytes) unmounted
in both mount tables. The installed 23,554,736-byte BOOT prefix still matched
DVFS (`efd4c88e6922d45ebee2c42ba47abb69a19517a7dd19eb97617c2d5e8251e848`).
This binds the control, not a future write. The subsequent USB-only ADB
check returned `error: no devices found`; Windows enumerated zero present
Samsung USB interfaces. No fresh panel-register sample was available.

The authorized installation is for one complete integrated BOOT/USERDATA
pair. Neither CI delivery implements the panel provider. No new flash or
reboot took place. [Handset acceptance](../development.md#testing-blending-and-panel-brightness-independently)
requires three separate observations on the same boot: correct composed
pixels, a successful primary-display EDR reply and foreground Setup visible
to the owner.

[levels]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/s6e3ha9/s6e3ha9_beyond2_a3_s0_panel_dimming.h#L504-L530
[brightness]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/panel_bl.c#L662-L725
[flash]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/panel_drv.c#L993-L1096
[sequence]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/s6e3ha9/s6e3ha9_beyond2_a3_s0_panel.h#L1454-L1469
[elvss]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/s6e3ha9/s6e3ha9.c#L1254-L1318
[panel-read]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/panel.c#L1561-L1586
[transport]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/dpu20/dsim_drv.c#L206-L326
[handoff]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/uefi/XnuLoader/DeviceTree.c#L192-L212
[panel-lookup]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/panel.c#L187-L270
[ddi-hdr]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/dpu20/dsim_drv.c#L2230-L2250
[loader-tree]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/uefi/XnuLoader/XnuLoader.c#L361-L374
[dsim-link]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/dpu20/cal_9820/dsim_reg.c#L2165-L2185
[dsim-enable]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/dpu20/dsim_drv.c#L795-L840
[dsim-irq]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/dpu20/dsim_drv.c#L496-L527
[seq-result]: https://github.com/corsicanu/android_kernel_samsung_universal9820/blob/55f042627bb7030c93550faafa117674d32b21d1/drivers/video/fbdev/exynos/panel/panel.c#L1275-L1307
