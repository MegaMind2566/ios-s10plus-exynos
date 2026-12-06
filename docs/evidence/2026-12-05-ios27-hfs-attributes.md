# iOS 27.2 setup and HFS attribute compatibility

The [framebuffer installation](2026-12-04-ios27-framebuffer-twrp-readback.json)
still provides the runtime baseline. Its owner-observed screen stopped at the
Apple logo with a full progress bar.

## Same-boot recovery evidence

Read-only TWRP recovery matched the saved timesync file and the two unchanged
HFS headers. `/Applications/Setup.app/Info.plist` identifies
`com.apple.purplebuddy`; its declared `Setup` executable is present and
executable. The three other selected bundle locations were absent.
The matching offline root declares iPhoneOS, a minimum OS of 27.2 and
`SBIsLaunchableDuringSetup = true`, with no required device capability
entries. Those declarations do not establish that LaunchServices registered
the app at runtime.

The corrected UUIDText selector found 125 distinct missing IDs in 56,563
warning rows. It recovered and independently rehashed the 48 most frequent
files (2,772,618 bytes). The same bounded decode processed 145,687 rows and
retained 46,199 startup rows. Remaining UUIDText warnings fell to 3,323 across
77 IDs. No raw dictionaries, logs or boot identifiers are published.

The executable UUID identifies 76 events from the background
`com.apple.purplebuddy.budd` service. A count-only pass checks the `Setup`
executable UUID across all 145,687 decoded rows from the saved trace files
and finds no match. `backboardd` records `Buddy running: NO`, zero Buddy PID
and `setup complete: NO` together in 1,760 messages. This distinguishes the
running background service from the missing visible setup session. The saved
traces do not cover every event the handset could have emitted.

LaunchServices logs bundle-reference and registration failures, but the
retained records do not name Setup as the failing bundle. Both boot groups log
a missing `bootManifestHash`; its effect on presenting Setup is unproven. A
follow-up checked 22 fixed directory records and observed that native services
created the data and shared system-group container directories. No tested
directory absence was attributed to the setup hold.

## Verified compatibility gap

The HFS backend already includes `ATTR_CMN_FULLPATH` in the common volume
mask. The HakiOS canonical-path change for its environment does not establish
the same missing bit on this root.

Inspection of the private 24B119 cache shows that CoreServicesInternal calls
`getattrlist("/")` with `ATTR_VOL_INFO | ATTR_VOL_ATTRIBUTES` and
`FSOPT_ATTR_CMN_EXTENDED`. It intersects the returned valid extended mask with
its requests, including `0x240` and `0x110`. HFS reports a zero extended mask
although XNU can return `ATTR_CMNEXT_REALDEVID` (`0x40`) and
`ATTR_CMNEXT_LINKID` (`0x10`) through the existing per-file path.

The explicit `--ios27-hfs-attributes` variant adds those two bits to the valid
extended mask for the B2L HFS root and extended-volume queries. It preserves
the native mask, ordinary queries, other mounts, clone and extended-flag
advertisement, and both prior compatibility fixes. The actual edited volume
packing code passes the 24B119 mask control under fatal ASan/UBSan/LSan; the
unmodified and non-board controls reproduce the lost requests. A separate
source readback compared all 6,245 prepared files: only the three pinned
derivatives differ, and all 59 port patches remain applied. The 421 local
project tests and workflow lint passed.

The fix addresses a verified filesystem compatibility gap. Whether the gap
prevents Setup from starting remains a runtime question.

## Startup time

In the first-frame boot group, the earliest retained SpringBoard event is at
506.007649 seconds and the first physical copy at 634.013542 seconds, using
the same continuous counter. All 158 `Could not get wifi address` events from
`lsd` occur after the first frame; the earliest is at 1,142.141 seconds.
The saved launchd wall clock moves backwards, and the SYSTEM log sink fails
before its existing ARM64e performance worker can start. Neither Wi-Fi nor EDR
is established as the cause of the pre-frame delay.

The variant logs a continuous tick before PID 1 and at the first successful
copy. The latter also reports the existing sampled ARM64e wrapper, VM and
hash costs without depending on the SYSTEM log sink. Those samples exclude
exception entry/return and do not measure total CPU or storage time.
The actual scanout code passes the existing two-format, four-layer pixel and
refusal checks under fatal sanitizers. The new timing record is emitted once
after releasing the framebuffer lock, with no sample for a refused copy.

Native [run 47449265156](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47449265156)
completed successfully from `d8acc98be21b42c548790ae8466edf390ed7698d`.
The owner gave separate approval for one complete installation of this run's
pair, conditional on independent local verification and a fresh read-only
TWRP check.

## Native receipt and complete offline pair

All 421 native project tests passed. The local ten-segment EFI parser and
byte-identical helper check passed. The first receipt stopped when the linked
inspector mistook a decoder annotation for part of the mask instruction.
Reinspection confirmed the single `0x50` read/modify/write behind the
extended-query, root and HFS checks. Both retained ciphertexts were then
reauthenticated and GitHub confirmed deletion of that run's exact temporary
artifact with HTTP 204 followed by 404. The linked kernel also retains both
Lockdown Mode OIDs, both swap-record sizes and the two startup markers.

| Complete image | Bytes | SHA-256 |
| --- | ---: | --- |
| BOOT | 23,552,960 | `1fdf9b5943ae231ff1b6e069c696fa6324afa7d4123c14bfd9b84eaaa9f1207c` |
| USERDATA | 34,359,738,368 | `d975c29ad1fd20b407f3c840c5fa71892a53095978da04b5696d2b0c239914c8` |

BOOT uses a fresh seed and a byte-identical Android/firmware/loader/DTB prefix
from the installed framebuffer pair. The independently rehashed USERDATA and
its five bootstrap additions remain unchanged. The TWRP writer passed 12
host and three Go stream controls; the previous approval mode and a missing
approval receipt both refused before accessing the device.

At 00:17:37.577322 UTC TWRP matched the expected BOOT and USERDATA aliases and
capacities, with USERDATA unmounted in both mount tables and the retained
stock rollback reference present. The read-only receipt binds the two image
hashes to the same recovery endpoint required by the one-use writer.

## TWRP installation

The approved writer locked and rehashed both local images and verified the
283,115,537-byte inert transfer over the existing TWRP ADB connection. It
then wrote and independently read back the complete image extents:

| Event | UTC on 2026-12-05 |
| --- | --- |
| All 34,359,738,368 USERDATA bytes match before BOOT opens for writing | 00:41:11.435855 |
| All 23,552,960 BOOT bytes match and the recovery shell exits successfully | 00:41:13.833596 |
| System reboot command returns success | 00:41:14.070175 |

Both device SHA-256 values match the table above. This completes the one
approved write.

## Runtime: still at the Apple logo

The owner reports that startup remained very slow and the screen stayed on
the Apple logo. The owner returned the handset to TWRP. The 06:43 UTC
read-only snapshot verified the installed diagnostic files and both stable
HFS headers with USERDATA unmounted. It retained two launchd rotations, two
complete identity receipts for **iPhone12,1 / iOS 27.2 / 24B119**, two
`Persist` and two `Special` traces, and their timesync. Both launchd rotations
record `SpringBoard` and `backboardd` running; their `SIGABRT` events name
`chronod`. A same-timesync follow-up found the Setup executable and no
selected Setup or system-shell crash report in four locations.

The initial combined decode did not finish within its bound. Fresh
single-trace decodes retained that failure and checked all four saved files
within the original row, input-byte and retained-output limits. They decoded
318,788 rows and retained 103,586 startup rows. The trace headers and
timesync agree on 500/13 ns per tick in both groups. The kernel's four
embedded timestamps agree with the independently inverted trace timestamps
to within 11 ticks.

| Continuous time from the counter's zero | Group 1 | Group 2 |
| --- | ---: | ---: |
| Immediately before loading `launchd` | 49.221591 s | 49.509523 s |
| Earliest saved `backboardd` event | 518.093508 s | 341.337350 s |
| First physical IOSurface scanout | 648.320533 s | 463.573971 s |
| `launchd` marker to first scanout | 599.098942 s | 414.064449 s |

Most of the measured delay is after the `launchd` marker. Earliest saved
process events do not establish the exact time at which those processes
started. The earlier framebuffer pair reached first scanout at
634.013542 seconds; these two boots do not establish a consistent speedup.

The scanout marker records 333,013 and 218,790 successful ARM64e wrapper
samples. Time spent checking VM accounts for approximately 62% and 53% of
the sampled wrapper cost, respectively. These samples exclude exception
entry and return and do not apportion the elapsed boot time. The selection
has 2,929 and 2,780 distinct EDR Mach-send timeout records, beginning
18.752677 and 20.984526 seconds after first scanout. The actual
`backboardd` job declares `com.apple.libEDR.Notification`. The observed
EDR failures can explain a problem after graphics startup, not the measured
delay before the first frame.

In group 1, LaunchServices begins the explicitly named `com.apple.purplebuddy`
app registration at 5,435.784608 seconds and reports it registered at
5,452.750254 seconds, about 80 minutes after first scanout. The same group
records 1,514 further incomplete-setup reports with no Buddy PID, the last at
8,868.776698 seconds. Registration therefore does not clear the hold in
that boot. In group 2 there is no saved Setup registration message. The
captured logs do not establish why the foreground app does not start.

An additional read-only, same-timesync check recovered 48 hash-verified
UUIDText files. Their IDs accounted for 26,478 of the 26,816 remaining
warnings in the complete four-file decode. The augmented decode checks the
same 318,788 rows, retains 103,642 startup rows and leaves 338 warnings
across 35 IDs. Checking every decoded row against the exact executable
UUIDs finds 366 SpringBoard, 36,943 backboardd and 17,791 LaunchServices
events, and zero Setup events. This applies to the saved files only.

RunningBoard logs a brief initial `running-suspended` state for SpringBoard
in both groups, followed by `running-active` before first scanout. This
does not explain the persistent hold. In the retained selection,
LaunchServices logs 459 and 224 activation errors referencing
`mobileactivationd`; none of those messages names Setup. These errors and
the recorded missing `bootManifestHash` do not establish which condition
prevents the Setup launch.
