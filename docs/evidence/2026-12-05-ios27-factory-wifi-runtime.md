# Factory Wi-Fi runtime: registration advances, Setup is still not visible

The owner saw the Apple logo with the bar at about halfway and subsequently
returned the S10+ to TWRP. No “Hello” screen was reported. Neither the time of
that observation nor the reason for the second iOS boot is known. The bar is
not a measure of how much migration work remains.

## Which boots were recovered

At 16:50:12 UTC on 2026-12-05, TWRP matched the entire **23,553,184-byte BOOT
image** to `79dbae0381dddd708d741058fe6620753966b45ebfb9bf9bdc48165057585bf4`.
The [installation receipt](2026-12-05-ios27-software-edr.md#factory-wi-fi-pair)
binds it to the full 32-GiB USERDATA readback before the 14:16:52 UTC reboot.
The source root and kernel are the same as in the comparison without the MAC.
The BOOT seed and Wi-Fi field differ.

At 16:55:03–16:55:37 UTC, the read-only capture used the existing recovery
transport with BOOT and USERDATA unmounted. It checked the installed diagnostic
and both EDR plists. Both HFSX headers were stable across the three batches;
the clean-unmount flag was unset. No journal replay, phone write or reboot was
requested. The single timesync file contains **two** distinct boot IDs,
neither from the earlier EDR baseline. Every trace header matched 24B119 and
the 500/13 ns timebase; every decoded event matched its own trace's boot.
The two `launchd` rotations also match the respective SpringBoard, migrator,
worker and `chronod` PIDs. A diagnostic receipt identifies iPhone12,1 / 27.2 /
24B119. The on-device wall clock started in 1970; the times below use continuous
time, separately for each boot.

| Saved evidence | A: first timesync header | B: second timesync header |
|---|---:|---:|
| Clock synchronization records | 4 | 2 |
| `Persist` / `Special` / `Signpost` rows | 181,447 / 24,386 / 20,166 | 15,457 / — / — |
| Total decoded rows | 225,999 | 15,457 |
| `Error` / `Fault` rows | 19,813 / 183 | 1,584 / 0 |
| Last timed trace event (s) | 7,847.234449 | 807.085633 |
| Migration stackshots attributed by filename in `osanalyticshelper` | 6 | 2 |

These are **241,456 saved records**, not two equal observation windows. No
`HighVolume` trace or selected Setup crash report was found. Five initially
unreadable `Persist` messages are [now decoded](#five-recovered-network-messages).
One separate `Special` decoder diagnostic reported empty string input.

## Comparison with the EDR boot without a MAC

| Observation | Without MAC | Wi-Fi A | Wi-Fi B |
|---|---:|---:|---:|
| Kernel Wi-Fi metadata | absent | six bytes, 18.245595 s | six bytes, 9.055169 s |
| Before `launchd` (s) | 49.270281 | 49.258615 | 40.433699 |
| Before `launchd` → SpringBoard spawn entry (s) | 247.116526 | 247.043648 | 247.333036 |
| PID 1 SpringBoard spawn duration (s), success in all three | 0.576636 | 0.573979 | 0.587174 |
| SpringBoard spawn return → first scanout (s) | 341.840377 | 341.523849 | 161.886463 |
| First physical scanout marker (s) | 638.803820 | 638.400091 | 450.240372 |
| Before `launchd` → first scanout (s) | 589.533539 | 589.141476 | 409.806673 |
| Complete `lsd` Wi-Fi failure sequences | 239 | **0** | no `lsd` rows |
| Four-stage app registrations | 247 | 285 | none saved |
| Setup registration ends (s) | 5,695.716303 | **5,145.247351** | not observed |
| Distinct incomplete-Setup reports with Buddy PID zero | 58 | **2,357** | 11 |
| Events from the verified foreground Setup executable | 0 | 0 | 0 |

Both Wi-Fi kernels saw the metadata the loader was meant to supply. A has
12,350 `lsd` rows: **zero** “could not get wifi address” or “giving up waiting
for match” messages, versus 239 complete sequences in the baseline. The
479 fast-path messages and 239 `SysCfgDict` failures still present are not
those timeouts. Neither kernel metadata nor the absence of the old failures
demonstrates working Wi-Fi networking. A's first frame is only **0.404 s**
earlier than the baseline. B reached a frame in **7 min 30 s**, but had no
saved app-registration events. Its earlier scanout cannot be attributed to
the MAC from this comparison.

The remaining `SysCfgDict` errors can be distinguished by the **next
MobileGestalt event in the same `lsd` process and thread**. Without a MAC,
all 239 were followed by “could not get wifi address”. In A all 239 were
followed instead by “could not get bluetooth address”, **2.323–5.673 ms**
later (median 3.010 ms). Both sets of dictionary failures report error 9.
In A the 239 nonoverlapping intervals from the last fast-path message to
the Bluetooth error total **36.519260 s** (median 0.152946 s). These
are gaps between log messages. They establish neither a Bluetooth address
nor a cause for the separate `BTD2DPlugin` session-attach failure or the
missing Setup screen.

### Where the first-frame times diverge

The largest difference is **after the successful SpringBoard spawn**. The
following `Persist` messages match once per boot by executable identity,
library, subsystem, category and message text. Times are seconds on each
boot's continuous clock.

| Same observation or interval | Without MAC | Wi-Fi A | Wi-Fi B |
|---|---:|---:|---:|
| `backboardd` startup message | 510.782852 | 509.451708 | 327.579217 |
| SpringBoard `Initializing connection` | 522.875755 | 522.089585 | 335.144368 |
| SpringBoard spawn return → `backboardd` message | 213.819409 | 212.575466 | 39.225308 |
| `backboardd` message → scanout | 128.020968 | 128.948383 | 122.661155 |

Of the **179.637386 s** A/B difference from spawn return to scanout,
**173.350158 s** had accumulated by the `backboardd` message. That message
does not timestamp process creation. In each `launchd` rotation, the
`backboardd` spawn was already reported **2.740 / 2.775 s before** the
SpringBoard spawn report. Independently, subtracting `processUptime` from
each stackshot's capture time places the `backboardd` process at about
**297 s in A / 288 s in B**, consistent across all six / two samples.
The same estimate places SpringBoard at about **296 / 288 s** and `lsd`
at **551 / 360 s**. B thus has a sampled `lsd` process despite having no
saved messages emitted by it. The `launchd` differences above are between
entries in one rotation; the uptime estimates are not exact spawn times.

An earlier kernel message naming `backboardd` occurs at **310.996150 /
301.929419 s**. From there to `backboardd`'s own matched userspace
message takes **198.455558 / 25.649798 s**. Both processes already exist
in that interval. The available records do not identify what occupied it.

Earlier, the announcements for `init_featureflags` and the next boot task,
`auearlyboot`, were **72.346384 / 72.456014 s** apart. In A at 435.475389 s
the kernel reported that `logd_helper` had used more than 50% CPU over a
180 s window. This is a consumption warning, not a 180 s timeout.

At scanout the kernel had sampled 333,156 / 220,373 emulation calls in A/B.
The sampled wrapper time was 2.247051 / 1.479711 s, including 1.512574 /
0.711994 s in the VM check. Those counters omit unsampled calls and
exception entry/return; they cannot apportion the elapsed boot time.

### Like-for-like registration timing

All 247 timed baseline bundles also have four unique, ordered stages in A.
Comparing exactly those bundle IDs avoids attributing the 38 additional
registrations in A to a slowdown:

| Sum of nonoverlapping elapsed intervals, same 247 bundles | Without MAC (s) | Wi-Fi A (s) |
|---|---:|---:|
| Registration starts → building the bundle record | 3,940.970047 | 3,705.138794 |
| Building → bundle success | 476.987728 | 351.287842 |
| Bundle success → registration ends | 7.345723 | 5.518559 |
| **Start → end** | **4,425.303497** | **4,061.945194** |

The matched sum fell by **363.358303 s**; 142 of the 247 were faster, with
a median paired change of **−0.850662 s**. Setup's own registration ran
from 5,124.795732 to 5,145.247351 s: it finished **550.468952 s earlier in
the boot**, although its own registration took **longer** (20.452 s versus
17.893 s). Neither difference equals the 20 min 25 s summed between Wi-Fi
messages in the baseline.

### What happened after Setup registered

In A, BackBoard started migration at 643.944 s. The migrator reported showing
its progress window at 650.999 s. `ContainerMigrator` completed successfully
at 966.303 s and the migrator named `00LaunchServicesMigrator` at 966.378 s.
In both rotations `launchd` spawned two plugin workers and recorded one
successful exit, for the first worker. In A the migrator received `msgID 0`
from each worker at 761.919144 and 983.511997 s. `lsd` activated its rebuild
listener at 1,192.502338 s and its connection to the second worker at
1,192.869074 s. All 17 rows emitted by the wrapper itself in A (three in B)
belong to the first worker. The second worker's peer connection establishes
contact. Searching all 12,350 `lsd` rows for that exact peer name or its
connection handle in the same process found just the activation, with no
matching reply or close. The later query results do not identify this peer.

The worker's two plugin return addresses in all three late A stackshots match
the [baseline's collection enumerator](2026-12-05-ios27-software-edr.md#what-the-migration-worker-was-waiting-for).
At **2,019.318110 / 2,500.687548 / 4,868.674877 s** its wait chain reaches
`com.apple.lsd.LSDatabaseBlockingFetchServer` and then
`com.apple.lsd.registrationIO`. This time that final thread is **runnable in
all three samples**. Each userspace stack includes
`_TraverseDirectoryWithPostTraversal` and `__CFPropertyListCreateFiltered`.
The same registration thread accumulated **2,344.198243 s of CPU** (including
2,166.419417 s system time) over **2,849.356767 s**.

The **18,979,680-byte** kernel from the installed pair (SHA-256
`e6022e853c7ed85804f6ce9056e24e6230d98278e6b2011c316f9a6dc6542ef6`)
matches the native build receipt. Its Mach-O UUID and `__TEXT` base match the
`K` image in all eight stackshots and the six baseline controls. For a symbol
match, both the saved PC and its preceding instruction had to lie inside the
same executable function, bounded by the symbol, function starts and section.
Unattributed `A` frames were excluded. At the first two late A samples the
registration thread was inside `b2l_arm64e_compat_emulate` →
`b2l_compat_validate_pc` → `vm_map_range_sh_lock`. None of the four selected
kernel functions matched at the third. The stacks identify work to measure
during enumeration; they give neither a file identity nor the fraction of
the window spent on VM validation, plist parsing or I/O.

A records another **117** completed registrations after Setup. Its last
complete one ended at 6,804.066719 s; Voice Memos then started and reached
the build stage at 6,834.870596 s. All four kinds of registration marker
come from `Special`, whose last `lsd` row was at 6,835.960890 s. `Persist`
still has 222 later `lsd` rows, including extension-cache lookups. The missing
end marker does not establish that Voice Memos failed or stopped the rebuild.
Six registrations finished after the last of nine saved migration-queue
waits (6,716.966092 s).

Of the 2,357 incomplete-Setup holds, **1,173 come after Setup registered** and
445 after the last complete registration. The final hold is at **7,840.086944
s (2 h 10 min 40 s)**. SpringBoard is frontmost in all eight stackshots; none
contains Setup in its process table. Recovery confirmed the Setup bundle
identifier and its executable on disk. A fixed-path check of the native
migration preferences found `DMUserDataDisposition` in the mobile migration
plist but no plugin-result field there; this is the filesystem state *after*
both boots. Neither a return from the second plugin, overall migration
completion, nor a native decision to present Setup has been recovered. No
reason for the transition from A to B was established.
In B, the last of 11 holds was at 796.545501 s. There is no registration
timestamp against which to count later holds in that boot.

## Remaining errors and display cost

| Signature | Wi-Fi A | Wi-Fi B | Interpretation |
|---|---:|---:|---|
| `libEDR` unknown-service lookups (1102) / retries | 9,636 / 8,760 | 34 / 30 | Begin after first scanout in each boot. The older EDR send timeout remains absent. |
| QuartzCore `synchronize` timeouts | 190 | 0 saved | First in A at 2,149.420329 s, outside B's coverage. |
| `chronod` display-query abort | 1 | 1 | The display-server query fails **before** scanout, at 625.777487 / 436.451646 s. CoreBrightness also reports a null backlight service and failure starting the display path in both. |
| `terminusd` priority assertion / `SIGTRAP` | 3 | 1 | The same captures contain 10 / 4 kernel rejections stating that the requested NECP sessions require a platform-signed binary. These kernel messages do not identify every caller. |
| `DeviceConfigurationAgent` fatal `Development Mode` errors / `SIGTRAP` | 7 | 0 saved | First at 5,598.725501 s in A, after Setup's registration and the first hold. |
| `cfprefsd` “couldn't open … no such file or directory” | 6,461 | 898 | The native events redact the path. Both mobile and root Preferences directories exist; the missing object is unidentified. |
| Failed `launchd` service lookups | 2,771 | 34 | Include 1,464 / 24 EDR and 1,243 / 2 `corewifi-xpc` lookups. These are a separate observer from `libEDR`. |

A also records 668 SQLite messages about unsupported volume data protection,
267 fast disk-stat failures (`ENOTTY`) in `containermanagerd` between
582.131327 and 6,052.346003 s (all in `Special`), and 1,431
thermal-monitor messages about absent HID services. There is no captured
foreground Setup refusal tying these errors to the missing screen.

In both boots the optional SYSTEM log path rejected the layout (`error=22`,
48.844510 / 39.684642 s), the optional cache reported its provisioned file
unavailable (`error=-1`, 48.857498 / 39.697596 s), and software emulation
remained active. In the [storage driver][disk] the cache message comes
*after* the capacity and partition-layout checks. The log refusal combines
header reads and several HFS checks in one message; it does not identify
the failing predicate. Neither boot's saved traces show a UFS command failure. The
selected USERDATA root mounted and supplied userspace.

Both boots' first 16 logged layers were 1440 × 3040 BGRA, with 5,888 source
bytes per row and 5,760 at the panel. The interval from the first layer log to
the first copy log on the same thread was **15.309154 / 15.301000 ms**. The
first 16 swaps spanned **41.893553 / 23.581328 s**, with one layer per logged
swap and two surface IDs in each boot. This does not establish continuous
60 Hz copying or GPU/G2D acceleration. In the same late A window as the
registration thread, the primary display thread accumulated **2,424.493133 s
CPU**. It was in `AppleCLCD::swap` at the first sample and the emulation/VM
validation path at the third. These CPU counters are concurrent: adding them
or charging either thread's entire interval to the blit would overstate cost.

### Five recovered network messages

The original snapshot lacked two UUIDText dictionaries. The `launchd` job
PIDs and the 24B119 executable UUIDs independently identify the callers.
The *format* UUIDs match separate on-disk plugins. Two controls reconstructed
the complete original `configd` and `mDNSResponder` dictionaries
byte-for-byte from `__TEXT,__cstring` and `__TEXT,__oslogstring`. Using
the same sections from the UUID-matched plugins, the [pinned decoder][formats]
recovered all five messages. The original capture was preserved. Of 196,904
`Persist` rows compared in order, the other **196,899** were identical in
every retained field.

| Caller and format source | Recovered observations |
|---|---|
| `configd` / `IPConfiguration` | Two `Default` messages in each boot about IPv6 link-local configuration and power settings: A at 635.689068 / 635.693166 s, B at 407.994105 / 408.000396 s. |
| `mDNSResponder.reloaded` / `BTD2DPlugin` | One `Error` in A at 946.603469 s: `BTSessionAttachWithQueue` failed with status **9**. The record does not identify the cause of the Bluetooth session failure. |

These are recovered texts for already counted events. None records a
LaunchServices rebuild result, foreground Setup request or Wi-Fi radio test.

## UFS read synchronization: host replay

The hash-checked root plan selected all **214** direct
`/Applications/*.app/Info.plist` data forks, including Setup. Reads against
the verified logical USERDATA found contiguous binary plists of 712–4,159
bytes starting on 4 KiB boundaries. Of these, 212 occupy one block and two
occupy two. The SHA-256 of their **concatenated requested bytes** is
`0f96977907e33f147fac2dd1d470b43e9779b55aa9742bde32e1023fa63b4289`.
This is a file-data corpus. Catalog reads and the phone's actual `lsd` I/O
sequence are outside this measurement.

The host control verified six driver sources against the pinned port and
prepared XNU. It sent the same requests through the real BSD `b2l_strategy`
→ `b2l_ufs_read_view` → `b2l_ufs_read_bytes` → transport path. Both versions
returned every requested byte, with zero residual for each complete read.

| Per full pass | Original | Narrow read sync |
|---|---:|---:|
| UFS read commands | 216 | 216 |
| Transport payload copied into scratch (bytes) | 884,736 | 884,736 |
| Requested bytes copied to the caller | 369,876 | 369,876 |
| Cache-maintenance span per 4 KiB read, each direction (bytes) | 77,824 | 16,384 |
| Bytes synchronized, before and after all commands | 33,619,968 | 7,077,888 |

The [source variant](../../scripts/ios27-ufs-read-sync.py) limits cache
maintenance for `READ(10)` and `READ(16)` to the descriptor prefix plus the
declared payload. It retains full synchronization for controller takeover,
writes and flushes. Coalescing blocks within each file could save at most
two commands here. It would also lose the confirmed first block when a
two-block command fails. With per-block commands, an injected `EIO` on the
second block of an 8 KiB request left **4,096 bytes delivered and 4,096
bytes residual** at the BSD entry, with no retry. A failed single two-block
command delivered no bytes.

The RAM controller also exercised the driver's geometry probe with an initial
unit-attention response. `TEST UNIT READY`, `REQUEST SENSE` and both forms of
`READ CAPACITY` retained full synchronization; a mutation that narrowed
`READ CAPACITY(10)` was detected. A `WRITE(16)`, flush and `READ(16)` at a
block number above the 32-bit limit returned the original bytes with fatal
sanitizer checks enabled.

The variant reduced **synchronization work by 78.95%**. In ten alternating
host pairs of 64 passes per measurement, the median per pass went from
**1.052357 to 0.328992 ms**; the variant was faster in all ten pairs. The
controller and cache operations were modeled with RAM copies. These are
host timings, not seconds saved at boot.

The [native build](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47560230329)
at `62d27916ae554260567dde0ff14e5739ac293940` passed 434 tests. The
received 18,979,680-byte kernel has SHA-256
`8aa13a5ca573d79a11780934e5bbed4b1328a1bb4de95d6e6b2784185d6f453a`.
Both encrypted components authenticated; the local EFI parser accepted ten
kernel segments. Inspection of the linked kernel found that only `READ(10)`
and `READ(16)` select 12,288 bytes plus payload length for both cache
operations. Other commands and controller takeover retain the full
77,824-byte span. Neither the host replay nor the linked code measures an
on-device boot or Setup time.

The personalized BOOT retains the verified Wi-Fi metadata and has a fresh
seed. At 19:55:07 UTC its container, embedded loader and the complete logical
USERDATA had passed independent offline checks. The actual shell-v2 sender
then reproduced both image hashes on the PC:

| Image | Bytes | SHA-256 |
|---|---:|---|
| USERDATA | 34,359,738,368 | `1844fef49a6a7310a58428bbed4d79764b2f6e4d5588d88d5a8ac47142c1b7f6` |
| BOOT | 23,553,184 | `6f0e32ea8cad3f7fbd5609ada570c7e3e4ab6a68f39cd8df7200fd0375ebfaf5` |

### TWRP installation of the UFS read variant

The owner authorized one complete installation of this UFS pair. The first
read-only recovery check stopped on the PC: Windows listed zero Samsung USB
nodes and the existing ADB server listed zero endpoints. No recovery command,
partition write or reboot was issued by that check.

At **20:18:08 UTC**, after reconnection, TWRP confirmed the expected aliases
and capacities, both partitions unmounted, and a binding to the run, commit,
lengths and hashes above. Rereading the previous personalized BOOT on the
same transport reproduced its full hash. The authorization was bound to this
preflight at 20:19:27 UTC. After locking and hashing the source images and
verifying a 283,115,537-byte inert USB fixture, the host recorded the
USERDATA write intent at **20:21:24 UTC**.

TWRP wrote each image from partition byte zero, flushed it, then reopened
the partition separately and reread the entire image extent. Both lengths
and SHA-256 values matched the table above. The host journal records:

| Event | UTC |
|---|---|
| Complete USERDATA readback accepted | 20:43:05.927286 |
| BOOT write authorized after that readback | 20:43:05.942400 |
| Complete BOOT readback and successful shell exit | 20:43:08.453233 |
| System reboot command returned success | 20:43:08.673884 |

Elapsed time from USERDATA write intent to reboot acceptance was **21 min
43.860347 s**. The one authorized attempt is complete. These receipts do
not establish what appeared on the display or when native Setup started.

The owner subsequently reported that the Apple logo was still visible.
The PC recorded the report at **21:09 UTC**, about **26 minutes after the
reboot command**. The report did not describe the progress bar. No UFS
runtime logs were available to identify the boot stage or time the first
frame. For comparison, from 25:00 to 27:00 on the **previous Wi-Fi boot A's**
continuous clock, LaunchServices finished registering six distinct bundles
and BackBoard logged incomplete Setup ten times.

The owner again reported the Apple logo at the **21:31 UTC** host checkpoint,
**48 min 27 s after the reboot command**. Neither report establishes that
the bar advanced or that the phone stayed in a single boot. At 21:32 UTC the
PC had no ADB recovery endpoint; no logs from this UFS trial had been collected
at that checkpoint. The [subsequent read-only UFS capture](2026-12-05-ios27-ufs-read-sync-runtime.md)
at 21:38 UTC identifies one new boot and measures first scanout at 619.473103 s.

**Verification and limits.** The [host reader](../../scripts/ios27-migration-summary.py)
now parses multiple clock headers and rejects mixed-boot registration input.
All **446 host tests** passed; the UFS C controls also passed with fatal
sanitizers and the upstream BSD and protocol checks passed. The two pairs
of decoded kernel timestamps reconcile with their embedded ticks within
12 ticks. The next missing runtime evidence is the second worker's result,
the end of the LaunchServices rebuild or SpringBoard's decision to present
Setup. Native activation and Setup remain unchanged.

[disk]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/dev/b2l_ufs_disk.c#L394-L449
[formats]: https://github.com/mandiant/macos-UnifiedLogs/blob/09e6e6e43098a71d48250af552d732f630929208/src/chunks/firehose/message.rs
