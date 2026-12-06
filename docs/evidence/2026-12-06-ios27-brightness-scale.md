# 24B119 framebuffer: publish the brightness scale QuartzCore already assumes

The [software-render and DVFS boots](2026-12-06-ios27-dvfs-runtime.md)
both logged repeated failed framebuffer reads, including **319 and 712**
respectively in the first 120 s after physical scanout. The new
`--ios27-brightness-scale` variant adds one numeric property to the DVFS
framebuffer. Its expected effect is a successful lookup with the same
multiplier as before. Panel luminance and presentation of Setup remain
separate handset observations.

## What 24B119 reads

- The matched arm64e shared cache has one direct reference in QuartzCore
  text to the constant string object for `Brightness_Scale`. The enclosing
  3,548-byte function has SHA-256
  `56fca1062b761752fcc924f4fa6e43a8c656ee81911b42a41c05358404803ee5`.
  The calls resolve to `IOMobileFramebufferCopyProperty`, `CFNumberGetValue`
  and `CFRelease`. Only export metadata was needed from CoreFoundation.
- The caller stores `1.0f` before the lookup. A null result skips the
  conversion and leaves that value in place. For a number, it requests
  type 9 ([`kCFNumberIntType`](https://github.com/apple-oss-distributions/CF/blob/CF-1153.18/CFNumber.h)),
  converts the signed 32-bit result to float and multiplies by `1 / 65536`.
  Thus **65536 produces exactly 1.0**. This finding applies to the traced
  caller; panel luminance was not measured in either boot.
- The 144-byte `kern_CopyProperty` backend calls `IORegistryEntrySearchCFProperty`
  on the `IOService` plane with options zero. The [pinned
  framebuffer](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/iokit/Kernel/arm/B2LFramebuffer.cpp)
  did not set the key. Neither `Brightness_Scale` nor `main-screen-class`
  occurs as a property name in the [hash-checked N104 device-tree decode](2026-12-03-n104-profile-observed.json).

## Driver and host result

`AppleCLCD::start` sets `Brightness_Scale` to `65536ULL`, 32 bits, before
registering the service. In [the pinned XNU overload](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/iokit/Kernel/IORegistryEntry.cpp#L914-L930)
the third argument is the `OSNumber` bit width. Removing that one statement
reproduces the DVFS framebuffer byte for byte:

| `B2LFramebuffer.cpp` | SHA-256 |
|---|---|
| Installed DVFS variant's prepared source | `02b044ad3e28ebfa35aada94c3b58c4f45b3a6375c124b11ab17df5eb39b2d8d` |
| Neutral scale variant's prepared source | `8dc13e3af6b9f1f9fe6b199e93fc63ffd5bae8460d411a346dfce4b335d07d37` |

A Windows C++ fixture compiled and ran the actual property-setting block
from each prepared source with a recording registry. The control reported
`absent`, factor 1, and failed the publication assertion. The variant
reported `number`, 32 bits, 65536, factor 1, and passed. The Python suite
passed **461 tests**, including refusal of a changed source, a nearly
matching linked name and a delivery receipt without the DVFS chain.

### Full-screen pixel replay on the PC

In both matched boots the 16 logged layers had 1440 × 3040 BGRA pixels
and 5,888 source bytes per row; the panel registration gave 5,760 bytes
per row. The [standalone test](../../tests/ios27-framebuffer-scanout.c)
passes those dimensions to the port's CPU copy routine. Each pixel has a
distinct color derived from its position; the second frame inverts the color
at every position. The [copy routine](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/iokit/Kernel/arm/B2LBlit.h)
used on the PC matched the public blob at `9c6bae4d` (SHA-256
`2b22a9963c96b8e71cc3f1179903ce84228692fad56ae411c4ab743aae85cb6c`).

With the logged source stride, both frames matched: **8,755,200 pixel
comparisons** in the Windows AddressSanitizer run. Substituting the smaller
panel stride for the source stride made the comparison fail at `(0, 1)` in
frame 0: the first pixel of the second row came from the padding. The test
verifies the copy in host memory; the saved handset logs do not contain
the source pixels.

## Native build and private receipt

[Run `47710065951`](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47710065951)
passed at `08bcee49873c4ed2649c04660fdef11d53817979`, including all 461 Python
tests. The native receipt matched the installed DVFS build's source revisions,
framebuffer, software-render, clock-request and helper records, with the
separate neutral-scale edit applied. Fase 0a was not selected.

| Component | Bytes | SHA-256 |
|---|---:|---|
| DVFS kernel (control build) | 18,981,232 | `82097f97bb80e39fea36f1bb5867829366aa78cf5a24df9614956b45cfd0858b` |
| Received neutral-scale kernel | 18,981,232 | `5ca24026a31a382d8f60e481222c21735478a867bcb604fd22d0e36f1889cba3` |
| Received diagnostic (unchanged) | 69,200 | `70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e` |

Both encrypted components authenticated on the PC and matched their expected
sizes and digests. The linked `AppleCLCD::start` references `Brightness_Scale`
and passes **65536, 32** to the same numeric setter used for
`DisplayPipePlaneBaseAlignment`. The port's EFI parser reported the same ten
segments, virtual range and entry on the native runner (ASan and UBSan) and on
Windows (ASan). The local Linux parser was not run: WSL was unresponsive.

After receipt, the temporary encrypted artifact `16014450066` was removed
(DELETE 204, subsequent GET 404). The neutral-scale build has not been
installed. Lookup counts, physical brightness and visible Setup on this
variant are unmeasured.

## Separate lead: DataMigrator's `unsupported screen class`

In the matched ProgressUI binary the `mainScreenClass` method calls
`MGGetSInt32Answer` for `main-screen-class` with **−1 as its default**.
The [earlier software-EDR
trace](2026-12-05-ios27-software-edr.md) explicitly logged product type −1
and screen class −1 with a 1440 × 3040 framebuffer at scale 2. Neither
of the two later selected `Persist` decodes contains that numeric ProgressUI
message; both migration snapshots do give the textual reason.

In the DVFS snapshot at 396.762 s a DataMigrator thread was already in
ProgressUI's `_drawProgressLayerInContext:`, between CoreGraphics and
QuartzCore. The sampled PC and method list agree in the UUID-matched shared
cache. This is drawing a progress layer; it does not identify which pixels
were visible or reveal the getter's return value. The MobileGestalt
answer and the framebuffer brightness multiplier have different consumers;
no wrong N104 property or class value has been identified that would justify
changing the identity. There is still no observed decision to launch or
refuse foreground Setup in these two boots.
