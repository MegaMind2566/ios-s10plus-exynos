# CPU scanout, EDR, and native Setup launch evidence

The [installed HFS-attribute variant](2026-12-05-ios27-hfs-attributes.md)
still shows the Apple logo. The first physical IOSurface copies occur at
648.320533 and 463.573971 seconds on the continuous clock. EDR send timeouts
start 18.752677 and 20.984526 seconds after those copies, respectively.

## What the two saved boots establish

BackBoard's own named EDR lookup returns one remote port name per boot.
Matching within the same process, all 2,929 / 2,780 distinct send timeouts
target those exact names. The verified 733-daemon cache and the physical
`backboardd` job agree, and `backboardd` is the only declarer of
`com.apple.libEDR.Notification` in the checked cache. CoreBrightness runs
inside `backboardd` and reports display startup failures in both boots.
The installed Samsung driver exposes CPU scanout. HakiOS reports a separate
software-display EDR fallback; its activation handling and timing are not
results for this handset.

The EDR failures are a post-frame issue. `SpringBoard` becomes active, and
BackBoard records its system shell connection and readiness. One saved boot
registers Setup without subsequently observing its PID. Neither that
registration nor the background `budd` job explains the lack of a foreground
Setup process. No retained request or executable event establishes where the
launch is stopped. On the reconciled continuous clock the first retained
no-Buddy-PID holds occur 33.123 and 29.264 seconds after scanout, after EDR
timeouts begin. That ordering does not establish that EDR caused the hold.

The pinned ARM64e wrapper takes at most one sample per 1,024 attempts. Its
successful sample counts imply at least 341,004,289 / 224,039,937 attempts
by the two first-frame markers. Mean sampled wrapper cost is 5.896 / 6.096 µs,
of which 3.674 / 3.249 µs is the existing execute-map check. Samples exclude
exception entry and return and do not establish total CPU usage or which
processes account for the delay.

## Candidate and offline verification

`--ios27-software-edr` inherits the two earlier kernel compatibility changes,
the HFS attributes and the original startup markers. It pins the alternate
cache whose only job change is to remove this service advertisement. The
physical `backboardd` plist receives the same change; both retain their exact
file lengths. The original root is immutable. Two independent complete
logical readbacks of **34,359,738,368 bytes** yield SHA-256
`1844fef49a6a7310a58428bbed4d79764b2f6e4d5588d88d5a8ac47142c1b7f6`.
The HFS catalog reader reopens both replacement data forks in that stream;
no other logical bytes differ from the accepted base.
With the real helper and job, the actual read-only admission code accepts the
new cache and refuses the equal-length old cache. That host test uses kernel
VFS boundary doubles and retains the prior metadata and read-error controls.

The diagnostic gate reads the native boot option after tunables, preserving
its early fallback. A host control verifies zero additional option parses
across 10,000 calls after initialization. This removes repeated work in the
selected syscall and IPC diagnostics; it does not measure a device speedup.
The diagnostic also records continuous ticks and the native result at the
entry and return of the first four matching PID 1 `posix_spawn` calls per
target. The fixed targets include Setup, `budd`, `logd`, `runningboardd`,
`lsd`, `backboardd` and `SpringBoard`. Its records distinguish early rejection
from reaching image activation, but do not cover launch requests that never
reach these syscall/path checks. No activation state is changed.

All **428 local tests**, workflow lint, and the actual-source C checks with
fatal ASan/UBSan and leak detection pass. The candidate is in the isolated
`fix/ios27-software-edr` branch at `ba5ea0b60c4d7a9e3cb746b26ed9aa639b29c7e5`.
Native [run 47495238725](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47495238725)
passed all 428 tests and completed the existing encrypted two-component
delivery. The local receiver authenticated both files, checked the
byte-identical helper and all ten EFI segments, and confirmed DELETE 204 /
GET 404 for the exact encrypted artifact. The linked kernel retains the HFS
guard, both swap-record sizes, both Lockdown Mode OIDs and both existing
startup markers. It contains the exact new three-file pin table and both
spawn markers.

## Exact pair and read-only recovery

| Complete image | Bytes | SHA-256 |
|---|---:|---|
| BOOT | 23,553,184 | `497973cac6ee0701eec297d797d877d53f24681abdc3abf0dbb9fa2d5ce5c81e` |
| USERDATA | 34,359,738,368 | `1844fef49a6a7310a58428bbed4d79764b2f6e4d5588d88d5a8ac47142c1b7f6` |

BOOT has a fresh seed and the byte-identical installed Android,
firmware/loader and DTB prefix. The first writer preparation refused its
offline stream because Windows path and handle `stat` returned different
`st_ctime` values for the same file. The exact
[CPython 3.14.2 path implementation](https://github.com/python/cpython/blob/v3.14.2/Modules/posixmodule.c#L2285-L2296)
copies creation time to that field. The corrected host check matches
creation time across both APIs and also verifies that the handle's actual
change time remains stable. Context7 was unavailable; the pinned source and
local results were checked directly.

The fresh writer passed 12 host and three Go controls. Its real shell-v2
sender produced all **34,359,738,368 bytes** to a host-only digest sink with
the exact USERDATA hash above. A previous pair's approval mode and a missing
approval both refuse before device access.

At **08:08:31 UTC** on 2026-12-05, the final read-only check bound both hashes to
the same TWRP endpoint observed at 08:03:46 UTC. It confirmed BOOT
`sda14`, USERDATA `sda31`, the expected capacities, no mount of either
partition in either mount table, and the retained stock rollback input. No
phone write was requested during the check.

## TWRP installation

The owner authorized one installation of the exact pair above. The writer
locked and fully rehashed both source images, verified the 283,115,537-byte
inert USB fixture, and passed the exclusive capacity and flush checks.
TWRP independently reread the entire USERDATA image before BOOT opened for
writing, then independently reread the entire BOOT image. Both lengths
and SHA-256 values match the table above.

| Event | UTC on 2026-12-05 |
|---|---|
| All 34,359,738,368 USERDATA bytes verified, before BOOT write | 08:35:57.884459 |
| All 23,553,184 BOOT bytes verified and recovery shell exited successfully | 08:36:00.304873 |
| System reboot command returned success | 08:36:00.550473 |

On the host clock it took **21 min 58 s** from USERDATA write intent to
the successful reboot command (1,204.650 s to the last USERDATA enqueue,
110.325 s to its readback acceptance and 2.666 s for the remainder).
This excludes offline preparation, the recovery check, owner approval and
iOS startup. This consumes the approval for one write.

## Owner screen observation

The owner initially saw the Apple logo with slowly advancing progress.
The screen later stayed at the logo, and the owner returned the handset to
TWRP. Neither report gives an elapsed time or a visible Setup, Lock Screen
or Home Screen.

## Read-only recovery capture

At **10:58:06–10:58:16 UTC** on 2026-12-05, the binary-safe recovery
reader confirmed USERDATA unmounted in both mount tables. Both captures
matched the two changed plists and the installed diagnostics. The HFSX
headers were stable; the clean-unmount flag was unset. Recovery did not
replay the journal, mount USERDATA, write to the phone or reboot it.

The capture retained one `launchd` rotation, the cache-loader log, and
the complete diagnostic receipt for **iPhone12,1 / iOS 27.2 / 24B119**.
`launchd` records the helper exiting with status zero and spawning
`SpringBoard`, `backboardd`, and the background `budd` job. It also
records a `DeviceConfigurationAgent` `SIGTRAP`, a `chronod` `SIGABRT` and
three `terminusd` `SIGTRAP`s. The foreground Setup name is absent from
that rotation. No selected GUI crash report was captured.

The one `Persist` and one `Special` trace both identify the same boot
as the saved timesync and carry the expected build and 500/13 ns per
tick. The snapshot was saved in a protected local directory while the
original private disk was unavailable. The verified trace bytes were
then copied to that disk for offline decoding when it was reconnected.

## Post-flash runtime audit

The owner saw the Apple logo throughout. In the one recovered boot the
kernel copied an IOSurface to the physical display at **638.803820 s**
(10 min 39 s). That is within the **463.573971–648.320533 s** range of
the preceding two boots. A physical copy does not identify the image
that was shown. There is no verified improvement in time to first frame
and no evidence that foreground Setup ran.

The two main trace files yielded **203,585 decoded rows** (177,564 `Persist`,
26,021 `Special`), including 21,177 `Error` and 196 `Fault` rows. The
startup selection retained 76,659 rows; retaining migration events as well
gave 78,195 from those same files. A third, same-boot `Signpost` trace
contained 20,110 rows, bringing the total to **223,695**. The checked
`HighVolume` directory supplied no trace. The worker and crash-process
selections below revisit the main files and do not increase that total. The
offline reader initially assumed a single shared-cache string dictionary.
It now distinguishes the retained matching dictionary from the second
one in this capture. A same-timesync recovery read supplied 36 of the
38 missing UUIDText dictionaries. The two completed decodes have the
same row count; unresolved UUIDText warnings fell from 9,750 to three.
These counts apply to saved records, not everything emitted during boot.

| Event in this boot | Seconds on the continuous clock |
|---|---:|
| Before loading `launchd` | 49.270281 |
| PID 1 enters `posix_spawn` for SpringBoard | 296.386807 |
| SpringBoard spawn returns (errno 0, `exec_done=1`) | 296.963443 |
| First saved `backboardd` / SpringBoard / `runningboardd` events | 510.783 / 511.616 / 515.735 |
| `chronod` display-server query fails | 626.437 |
| CoreBrightness reports failure starting the primary display container | 632.412 |
| First physical IOSurface copy | 638.803820 |
| First saved `libEDR` lookup failure | 642.175 |
| BackBoard reports the system shell ready | 643.851 |
| First saved `libEDR` retry | 647.869 |
| First to last saved incomplete-Setup hold with Buddy PID zero | 672.807–1,746.205 |
| First saved QuartzCore `synchronize` timeout | 2,143.248 |
| `DeviceConfigurationAgent` Swift fatal error | 5,434.016 |
| LaunchServices reports Setup registration finished | 5,695.716303 |

These are elapsed times from the recorded counter's zero, using 500/13 ns
per tick. The two kernel startup markers are **589.533539 s** apart.
SpringBoard's measured spawn accounts for **0.576636 s** of that gap. The
four timesync records reproduce the pre-`launchd` and scanout markers to
within 17 and 11 ticks respectively. At scanout, 333,529 emulation samples
total 2.035850500 s **inside the sampled wrapper**, including 1.239662615 s
in the VM check. Those figures omit unsampled work and exception entry/return;
they do not account for the 589.5 s. A process's first saved event is also
not its start time.
The 16 saved layer reports describe a 1440 × 3040 BGRA surface. The data
does not identify the contents of that surface or warrant a mode change.

### EDR, QuartzCore and Setup

The old EDR send-timeout signature has **zero** matches. In its place,
`libEDR` in `backboardd` records **9,878 distinct failed lookups** and
**8,980 distinct retry records**. The first offline summary missed the
parentheses in `unknown error code (1102)` and incorrectly counted zero
lookup errors. The corrected classifier passed four controls; its
`runtime-summary-audited.json` supersedes that field in `runtime-summary.json`.
Apple's [bootstrap error definition][bootstrap-error] identifies 1102 as
`BOOTSTRAP_UNKNOWN_SERVICE`. The installed framework names the endpoint
removed from the two plists. The separate `launchd.log` records **1,489**
failed lookups from `backboardd` for that name; the two counts describe
different views of the calls and must not be added. QuartzCore's **221**
`synchronize` timeouts are a third signature, starting much later.

BackBoard reports incomplete setup and no foreground Buddy PID **58**
times, all **before** Setup's registration in this boot. A search by the
installed executable identities in `Persist`/`Special` finds **47,584**
`backboardd`, **208** SpringBoard and **12,065** `lsd` events. There are
**zero** events from the Setup executable across all three traces. The bundle and executable
were present in the same-boot recovery check. LaunchServices registering
the bundle does not establish a launch. The background `budd` job ran;
even its PID 1 spawn marker is absent from the saved slices. There is
no captured foreground launch request, refusal or Setup crash. On the
[previous pair](2026-12-05-ios27-hfs-attributes.md#runtime-still-at-the-apple-logo)
the hold persisted even after registration. Neither the EDR lookup
failure nor late registration establishes why the logo stays on screen.

### What the migration worker was waiting for

The migrator receives the request at 650.700 s, identifies `backboardd`
as its client at 650.710 s, starts migration at 650.792 s and reports
opening its progress window at 656.670 s. All 19,404 QuartzCore
`Transaction.Stalls` signposts from `com.apple.datamigrator` fall between
671.265 and 4,107.036 s. Neither the window event nor the signposts
identify the pixels that reached the panel.

`ContainerMigrator` completes at 969.275 s. The next plugin,
`com.apple.-0LaunchServicesMigrator` (`00LaunchServicesMigrator` on disk),
is named at 969.352 s; its plist declares `DMUserAgnostic=true`.
`launchd` spawns two instances of the wrapper, and the `msgID 0` exchanges
identify the corresponding peer PIDs. Only the first has a saved exit
with status zero. A second decode by executable/plugin image identity
finds 17 wrapper rows, already included in the main traces. `lsd`
activates its rebuild endpoint at 1,205.013 s, its connection to the
second worker at 1,205.338 s and the mapdb endpoint at 1,211.763 s.
Connection activation does not establish a rebuild reply.

The 12:36:48 UTC TWRP read matched the same timesync, found USERDATA
unmounted and left both HFSX headers unchanged. It read 6,463,488 bytes
to recover **all six** referenced `stacks+com.apple.datamigrator` reports
(3,665,313 bytes). All six identify type 288 and build 24B119. Only
SpringBoard is marked frontmost; Setup is absent from every process
table. The first three captures are at 796.754328, 895.843740 and
984.533579 s. The other three are precautionary reports for the second
plugin; their request, actual sample and first logged path are distinct:

| Request (s) | Capture (s) | First path reference (s) | Dependency at capture |
|---:|---:|---:|---|
| 1,270.525 | 2,039.285987 | 2,561.947924 | `lsd.registrationIO` is in the `libMobileGestalt` Wi-Fi lookup |
| 2,171.149 | 2,562.662179 | 2,900.065003 | `lsd.registrationIO` depends on `launchservices.rebuildWorkPipe` (`TH_RUN`) |
| 4,871.281 | 4,871.366153 | 5,093.542924 | The dependency reaches `containermanagerd` (`TH_RUN`) |

In all three, the 24B119 plugin frame resolves to `performMigration` →
`populateLSDatabase` → **`countByEnumeratingWithState:objects:count:`**.
The enumerator waits for a Mach reply through CoreServices/Foundation/XPC.
The dependency passes through `com.apple.lsd.LSDatabaseBlockingFetchServer`
to `com.apple.lsd.registrationIO`. The suspended call is enumeration,
rather than a direct call to either private database-rebuild selector.
These are three samples; they do not establish continuous blocking or a
permanent deadlock.

### LaunchServices registration and Wi-Fi lookup timing

The [registration reader](../../scripts/ios27-migration-summary.py)
uses the decoded `message`: none of the 989 matching rows has the bundle
action in its `raw_message` format string. There are 248 distinct bundles
in the build stage and 247 with matched start/end events. All 247
pairs are nonoverlapping: median **16.939160 s**, sum **4,425.303497 s**.
For Setup the stages are start **5,677.823606 s**, build 5,693.393615 s,
bundle success 5,695.699685 s and end **5,695.716303 s**. Another 79
registrations end after Setup. Of the 247, 38 end after the last of nine
saved migration-queue waits (6,502.233438 s); the last end is at
**7,139.217808 s**. No saved event establishes the second worker's return,
the end of the rebuild or a native decision to present Setup. The last
bundle registered is not a substitute for any of those events.

In a single `lsd` instance, **239** complete nonoverlapping Wi-Fi
sequences each have two fast-path messages and three final failure
messages on one thread, with the match abandoned on another. From the
second fast-path message to abandonment the range is 5.026622–6.909043 s,
median 5.089871 s, sum **1,225.499126 s**. From abandonment to the Wi-Fi
error the sum is **46.389383 s**. Of the 239 full sequences, 130 lie
inside 112 registrations, 85 cross a registration boundary and 24 lie
outside. Intersecting the timelines gives **923.040753 s** and
**31.983774 s**, respectively, *within* registration. These are elapsed
intervals between messages, not CPU time, proven blocked time or a
predicted saving. The first starts at **1,146.996565 s**, after scanout.
Setup's own sequence is 5,689.520755 → 5,694.569129 → 5,694.716952 s.

The 2,039.285987 s worker sample falls inside another of these intervals.
The matched Wi-Fi code references `IODeviceTree:/chosen`, `mac-address-wifi0`
and `IONetworkController`. The kernel reports missing Wi-Fi metadata at
18.183 s. The installed BOOT has an empty metadata field; the verified
loader already supports `B2LWIFI1`. The upstream authors' [iOS 26.6.2
experiment][wifi-reference] is a comparison, not a timing result for 24B119.

The optional offline pair profile `--with-verified-factory-wifi` uses that
existing loader path. The [BOOT inspector](../../scripts/inspect-boot.py)
compares all 32 metadata bytes with an independently supplied address; its
default still requires an empty field. The packager checks the original
prefix and kernel, generates a fresh seed and verifies the full logical
32-GiB USERDATA. The metadata and N104 DeviceTree host controls passed
under sanitizers, as did the pinned packager tests. Before the handset
record was recovered the entry point correctly stopped at
`VERIFIED_FACTORY_WIFI_INPUT_REQUIRED`.

### Factory Wi-Fi pair

At **13:41:08 UTC**, TWRP supplied the existing `/efs/wifi/.mac.info`
record from this handset. The [Exynos driver source][wifi-record] identifies
that path. The USB target and a sector containing the installed BOOT's seed
matched the earlier installation. EFS was unmounted in both mount tables.
Two reads of ten selected ext4 ranges returned identical bytes (**36,450
bytes** total). On the PC, `debugfs` independently resolved the same file
from those ranges in memory. Four host fixture tests covered the fixed path,
wrong types, malformed inputs and read limits. Only the verified address
was retained as private packaging input. No EFS image, recovery interface
address, filesystem mount or handset write was needed.

At **13:42:47 UTC** the full USERDATA stream and complete personalized BOOT
passed offline verification. Compared to the installed EDR BOOT, only the
seed and optional Wi-Fi metadata field differ. The inspector matched the
entire 32-byte field to the private input. USERDATA is the same logical
image as in the previous installation.

| Image verified on the handset | Bytes | SHA-256 |
|---|---:|---|
| USERDATA | 34,359,738,368 | `1844fef49a6a7310a58428bbed4d79764b2f6e4d5588d88d5a8ac47142c1b7f6` |
| BOOT | 23,553,184 | `79dbae0381dddd708d741058fe6620753966b45ebfb9bf9bdc48165057585bf4` |

At **13:44:38 UTC**, a new read-only TWRP check bound **both candidate
hashes** to the connected recovery, checked both aliases and capacities,
found both partitions unmounted and confirmed the retained rollback input.
The exact sender passed 12 host and three Go controls and reproduced the
full USERDATA digest offline. The previous EDR approval mode and a missing
approval were refused. At **13:53:51 UTC** the owner's separate approval
was bound to this pair and precisely that read-only check, after verifying
the current TWRP endpoint, capacities and unmounted state again.

TWRP completed the one approved installation. The journal and terminal
receipt agree on the following order (UTC, 2026-12-05):

| Time | Confirmed event |
|---|---|
| 14:16:50.118704 | All 32 GiB of USERDATA independently reread; SHA-256 matched before BOOT was opened for writing. |
| 14:16:52.567076 | All 23,553,184 BOOT bytes independently reread; SHA-256 matched and the recovery shell returned success. |
| 14:16:52.785649 | System reboot command returned success. |

Elapsed time from USERDATA write intent to reboot command acceptance was
**21 min 19 s**, including both readbacks. This consumes the one-write
approval.

The owner's photo after reboot shows `launchd` running boot tasks, including
`select-boot-mode`. The owner then reported that the screen progressed slowly
from console text to the **Apple logo**, and that the bar beneath it was
advancing very slowly. The host noted the report at **14:31:07 UTC**, about
14 minutes after the reboot command succeeded. The owner later reported the
bar at about halfway and returned the handset to TWRP without seeing Setup.
There is no timestamp for the halfway observation. The [Wi-Fi runtime
audit](2026-12-05-ios27-factory-wifi-runtime.md) separates the two new boots:
the kernel saw the metadata in both. In the longer one `lsd`'s 239 address
failures dropped to zero, Setup registered at 5,145.247351 s, and BackBoard
still reported no foreground Buddy PID 1,173 times after registration.

### Other errors

These counts refer to the earlier EDR boot without factory Wi-Fi metadata.

- The 24,468-line `launchd` file records 2,849 failed service lookups,
  including the 1,489 EDR lookups and 1,275 for `com.apple.private.corewifi-xpc`.
  The five signal exits are one `DeviceConfigurationAgent` `SIGTRAP`,
  one `chronod` `SIGABRT` and three `terminusd` `SIGTRAP`s. The agent's
  Swift fatal error mentions `Development Mode`; it occurs after the first
  Setup hold. Reselecting the three executable identities across both main
  traces recovered 656 rows and matched the exiting PIDs to their `launchd`
  spawn/exit records:
  - At **626.437024 s**, `chronod` logs that QuartzCore could not query the
    displays from the server. In the 24B119 QuartzCore routine, the call
    that logs this exact error is immediately followed by `abort()`. This
    explains the `SIGABRT`; the reason the server query failed remains open.
    A second `chronod` instance subsequently emits events.
  - For all three `terminusd` instances, `libsystem_networkextension`
    reports an invalid NECP session result (13), NetworkExtension reports
    that opening the session failed (“No such file or directory”), then
    `terminusd` reports the failed assertion
    `self.policySession.priority == NEPolicySessionPriorityControl1` at
    **676.626048 / 1,156.261218 / 1,576.412252 s**, respectively. These
    messages explain the repeated traps. They do not identify the kernel
    operation that first failed or establish that 13 is its errno.
- CoreBrightness in `backboardd` reports the broadcaster failure at
  628.913 s and selects the legacy path at 628.915 s. The two nullable
  arguments are now localized by matching the log formats, executable
  references and Objective-C method lists in the same 24B119 library.
  `Service is null` at **629.974925 s** is in
  `-[CBBacklightNode initWithService:andCapabilities:]`; the parser/capabilities
  message at **629.981693 s** is in the separate
  `-[CBBacklightNode initWithParser:andCapabilities:]` initializer. The
  underlying provider is still unidentified. `DisplayBrightnessAuto` is
  unready at 630.060 s and `com.apple.CoreBrightness.BLControl` fails at
  632.412 s. ProgressUI reports a 1440 × 3040 display/framebuffer at
  scale 2, with product type and screen class both −1.
- Across the six reports, 5/7/9/8/8/8 sampled `backboardd` threads
  contain `libEDR` frames. Only one of these 45 stacks also contains
  QuartzCore. Its 2,562.662179 s sample resolves to a call from QuartzCore
  to **`EDRGetDefaultMinScalingFactor`**. None of the samples contains
  `EDRCreateClientForDisplayWithTimeoutAndCallback` or its verified
  248-byte QuartzCore caller. The sampled query does not identify what
  originally enabled the EDR client or explain the pre-scanout delay.
- The auxiliary SYSTEM console is refused with `EINVAL` at 48.817 s.
  The native cache file is unavailable at 48.830 s, and the port keeps
  software instruction emulation at 49.100 s. Several storage predicates
  share that refusal before the console writer starts. The logs do not
  identify the individual predicate or measure the total emulation cost.
- `mobileactivationd` reports a missing `bootManifestHash` at 621.179 s;
  no saved event links it to a Setup launch refusal.
- Of 725 `host_statistics64` requests logged with count 104 against 62,
  723 are from `cameracaptured` and two from `PerfPowerServices`. Only
  one precedes the first frame. The [pinned code][vm-stats] returns the
  supported count; the warning alone does not demonstrate an overrun.
- The 206 container errors, 238 activation-record copy failures, 171
  extension-point lookups and 42 `bundleRef` errors do not name Setup as
  the failed bundle. The eight `ReportCrashService` watchdog timeouts
  concern the crash-reporting service itself; they are not eight Setup
  crashes.

**Verification:** all 438 local Python tests passed, including the ten BOOT
inspection tests and eight registration/timing tests. Replaying the
hash-checked real traces reproduced all 239 intervals and both kernel
marker comparisons. This is separate from the 428 native tests of the
installed pair. No subsequent kernel or root change has been installed.
Raw events, reports and identifiers remain private.

[bootstrap-error]: https://github.com/apple-oss-distributions/launchd/blob/launchd-842.92.1/liblaunch/bootstrap.h#L315-L328
[vm-stats]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/host.c#L821-L968
[wifi-reference]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/docs/build-0071.md
[wifi-record]: https://github.com/LineageOS/android_kernel_samsung_exynos9820/blob/a412cfaf86b980ce35cae96a35f678c8ea551575/drivers/net/wireless/broadcom/bcmdhd_100_15/dhd_custom_cis.c#L46-L56
