# DVFS boot: first physical frame at 300.118 s; Setup still unobserved

On the Galaxy S10+ (SM-G975F/DS, Exynos 9820, `beyond2lte`), the first
IOSurface copy to the panel came **120.316 s earlier** than on the immediately
preceding software-render boot. Both boots ran 24B119 as `iPhone12,1`/N104.
Both produced a non-nil main-display layout. Neither established a time to
visible Setup.

## Which evidence belongs to this comparison

The control is the software-render build (`0bcacbb`, run `47666033556`).
The DVFS build (`6af5c12`, run `47698656080`) replaced only BOOT (`sda14`);
USERDATA was not restored between boots. The 23,554,736-byte BOOT matched
SHA-256 `efd4c88e6922d45ebee2c42ba47abb69a19517a7dd19eb97617c2d5e8251e848`
before reboot and again around log recovery. Recovery read unmounted
USERDATA (`sda31`); both HFS headers remained stable.

The **245,617 rows** cited in the [pre-flash design](2026-12-06-ios27-compositor-dvfs-attempt.md)
split into **208,865 / 18,945 / 17,807** across three boot IDs. Only the
third is the immediate control. Only `Persist/0000000000000004.tracev3`
belongs to the new, fourth boot; the saved `Special` and `Signpost` belong
to the first. Each selected `Persist` was decoded with its own kernel
dictionary and mapped through its own `timesync` (500/13 ns per tick).
The independent kernel timing markers agree within 12 ticks in the
control and 13 in DVFS. Each trace contains a loss record.

| Elapsed from kernel start (s) | Software render | DVFS |
|---|---:|---:|
| Before `launchd` | 49.549 | 49.364 |
| SpringBoard spawn returned | 288.018 | 212.817 |
| First physical copy | 420.434 | 300.118 |
| BackBoard shell ready | 425.229 | 304.966 |
| `cameracaptured` received non-nil main layout | 426.014 | 305.906 |
| DataMigrator snapshot: `unsupported screen class` | 568.397 | 396.762 |
| Last saved Buddy PID 0 / setup incomplete | 819.764 | 437.236 |
| End of `Persist` (rows) | 824.394 (17,807) | 439.395 (12,453) |

ACPM channel 5 reported a one-element, 16-byte buffer. The CL0/CL1/CL2
requests for **1,950,000 / 2,400,000 / 2,080,000 kHz** each logged `answered`
at 22.960 / 22.970 / 22.980 s. Those are protocol replies; there is no
effective-frequency readback. The **28.6%** first-frame improvement is a
comparison of two individual boots with reused USERDATA.

## What happened after scanout

In each boot, three main-display `publishing nil` timeouts preceded a
**720 × 1520** layout. Both layouts reported `backlightLevel = 0` and
`backlightState = 0`; neither field measures panel brightness. The driver
limits detailed layer-copy logging to 16 entries, so the end of those
messages cannot establish a rendering stall.

The first logged full-screen layer preceded the first successful copy on the
same thread by **15.304 ms** in the control and **15.348 ms** with DVFS. The
two-minute difference was already present when the first layer was logged.
These intervals include work around the copy. In each boot the 16 logged
layers had 16 distinct swap numbers and two surface IDs; the logs do not
reveal what was drawn. The [host pixel replay](2026-12-06-ios27-brightness-scale.md#full-screen-pixel-replay-on-the-pc)
uses the source and panel strides from these boots.

All `kern_CopyProperty key : Brightness_Scale not found` rows came from
`backboardd` / `IOMobileFramebuffer`. There were **1,370 / 953** in the two
complete decodes, **one in each boot before the first copy**, and **319 / 712**
in equal 120-second windows starting at that copy. The first misses were at
419.780 / 299.683 s. The [24B119 consumer and framebuffer test](2026-12-06-ios27-brightness-scale.md)
explain what the missing property changes.

In the first **120 s after physical copy** in each boot, EDR service lookup
failures / BackBoard `1102` errors / retries were **11 / 11 / 9** in the
control and **8 / 7 / 6** with DVFS. Both boots also logged a Metal
`_device` bail and a nil IOGPU. No event ties those observations to a Setup
launch refusal.

The `unsupported screen class` snapshots in both boots show SpringBoard in
front, LaunchServices and DataMigrator present, and no Setup process. The
first DVFS migration wrapper exited with status 0 at **398.104 s**; that
does not establish completion of migration. All three DVFS Buddy samples
had PID 0. Matched `launchd` text continues to **468.231 s** but gives no
later screen observation. The owner's Apple-logo/full-bar observation
after about 50 minutes belongs to the **earlier software-render trial**.

The [native BootUI follow-up](2026-12-07-ios27-native-boot-ui.md) ties the
logo presentation to BackBoard's renderer and the Home click deferrals to
its accessibility bundle. Neither records a decision to deny Setup.

The separate Fase 0a build at `6bf432f` was not installed. Raw traces,
timesyncs, process snapshots and the per-boot `comparison.private.json`
remain private.
