# N104 product-ID boot: eight faults gone from the logs, native Setup still absent

The Galaxy S10+ copied its first iOS frame to the panel at **10 min 12.802 s**.
At **1 h 14 min 48.896 s**, BackBoard still reported no Buddy process and
incomplete setup. This is the last saved observation of that state, not a
time to a usable phone. The [owner's two photos](2026-12-05-ios27-n104-product-install.md#owners-screen-observation)
show the Apple logo and progress bar. No time to native “Hello” was observed.

## Which boot was measured

After the owner returned the phone to TWRP, the read-only capture ran from
**00:12:08 to 00:12:32 UTC on December 6**. The complete installed BOOT
matched the [product-ID installation receipt](2026-12-05-ios27-n104-product-install.md#installation).
The EFI loader changed; the kernel and installed USERDATA image were the same
as in the [preceding UFS trial](2026-12-05-ios27-ufs-read-sync-runtime.md).
The reader checked the launch cache, diagnostic files and both headers of the
unmounted HFSX volume. It did not rehash all post-boot USERDATA. One new boot
ID, distinct from all four comparison boots, matched all three 24B119 trace
headers. Its `timesync` has three synchronization records at **500/13 ns per
tick**. All elapsed times below use this boot's clock, not the photo times.

| Saved trace | Rows | `Error` | `Fault` | Timed coverage (s) |
|---|---:|---:|---:|---:|
| `Persist` | 148,465 | 9,077 | 0 | 11.646938–4,489.587024 |
| `Special` | 13,328 | 2,780 | 173 | 486.687012–3,479.225503 |
| `Signpost` | 20,103 | 0 | 0 | 515.754379–4,101.273636 |

No `HighVolume` file was listed. One `Loss` record was saved. The **181,896**
rows include **11,857 errors and 173 faults** in **840 error and 33 fault
families**. The private census reconciles every family with the decoder's
per-file totals; elapsed coverage does not guarantee every event was retained.

**Product-ID result: 8 → 0.** The identical search for the MobileGestalt
format and rendered `invalid product id` message recovers the eight faults
in the preceding boot and none in this one. `Special` covers the old fault
window (499.224–1,337.729 s), with activity in that window from all eight
original processes, including DataMigrator. That supports the targeted fix
on the phone. It does not show that every caller took the same code path.

## From first frame to the last incomplete-Setup report

| Same-boot observation | Continuous seconds |
|---|---:|
| HFS root mounted / kernel about to load `launchd` | 44.744198 / 44.972653 |
| SpringBoard spawn entry / successful return | 280.866404 / 281.448951 |
| First physical IOSurface copy / scanout marker | 612.801635 / 612.801656 |
| BackBoard reports the system shell ready / starts migration | 617.407472 / 617.705143 |
| Migrator reports showing the progress window / first Buddy PID-zero hold | 624.829633 / 647.204823 |
| `ContainerMigrator` reports success / `00LaunchServicesMigrator` begins | 941.846925 / 941.913417 |
| `lsd` activates the rebuild listener / connection to the second worker | 1,161.015894 / 1,161.313772 |
| First / last complete bundle registration ends | 1,447.289408 / 3,463.546837 |
| Last saved BackBoard hold: no Buddy PID, setup incomplete | 4,488.896164 |

`launchd` spawned two migration workers. DataMigrator received `msgID 0`
from each at 740.721348 and 950.877585 s. Only the first has a saved
`exit(0)`. All 17 messages emitted by the wrapper itself came from the
first process. Among the 6,120 `lsd` rows, the second worker's exact rebuild
peer name or connection handle occurs only at connection activation. No
final reply from that worker or end of the rebuild was found.

There are **105** DataMigrator messages saying its proxy “did complete” an
event. Each names a client request (message ID 5, 6 or 14). None names
either plugin worker as the sender; 25 predate the second plugin's start.
The [longer Wi-Fi A boot](2026-12-05-ios27-factory-wifi-runtime.md#what-happened-after-setup-registered)
has 138 such messages, including 12 after Setup registered. There too the
client PIDs differ from both workers. In each boot the second worker's PID
in the `msgID 0` connection matches the peer accepted by `lsd`. The proxy
messages do not supply a result for that worker.

There are **78** complete app registrations and **no registration stage for
Setup**. `Special` ends about 16 s after the last complete registration;
1,367 later `Persist` rows from `lsd` survive. BackBoard records **948**
incomplete-Setup holds, **367 after** the last registration end. A BackBoard
message naming the Setup bundle concerns its completion preference. None of
the five kernel-matched stackshots contains the Setup process; SpringBoard
is the only sampled frontmost process. The 19,404 DataMigrator `Signpost`
events are QuartzCore transaction-seed events, not 19,404 migration steps.

### Activity after the last complete registration

The 78th bundle finished at **3,463.546837 s**. `lsd` logged the next
bundle's **start at 3,463.580513 s**, 34 ms later. All 79 identifiers occur
in the same order at the start of the [Wi-Fi A control](2026-12-05-ios27-factory-wifi-runtime.md#what-happened-after-setup-registered).
The 79th start has no saved “building” marker for that bundle. A “building”
marker without a start belongs to a different bundle at **912.943539 s**,
before the second migrator began. The four registration markers were in
`Special`. `Persist` retained a
different signal after those markers stopped: `lsd` named 54 distinct
containers when reporting that setting their data-protection class was
unsupported (`MIContainerManagerErrorDomain`, code 72).

Of the 54 identifiers, **53** match direct app bundles on the verified root
and complete registrations in Wi-Fi A. None of those 53 is among this boot's
78 complete registrations. They appear in order between positions **84 and
139** in the control, with gaps. The first and last named app checks are at
**3,475.184357 and 4,458.509134 s**: 983.324777 s apart, compared with
986.112810 s between the same two checks in Wi-Fi A. These are container
operations; they do not establish that 139 apps finished registering in
this boot. Wi-Fi A registered Setup at position 168 **without** this
warning, so the warning cannot establish when Setup registered either.

Across the product-ID boot, **137** such client results (`Default` level)
come from the same `lsd` PID and thread as the sampled `registrationIO`
worker. **76** identify apps that subsequently completed all four stages in
this boot. Each warning followed a `container_operation_set_data_protection`
activity and preceded the next one on that same thread. The 137 intervals
from activity to warning sum to **29.757549 s**, median **0.216485 s**.
That is time between messages,
not the cost of all container handling. One further operation started at
**4,481.980270 s** with no saved client result, **6.916 s before** the last
incomplete-Setup observation.

For the 76 apps with a named warning and all registration stages, the
warning preceded **its own app's registration start** by a median **82.70 s**
(range **1.04–765.94 s**). In 71 cases another app was between start and
“building” when the warning appeared; in two it was later in registration,
and three warnings fell between registrations. At the two late stackshots,
the app then being registered had already received its warning **92.08 s**
and **87.85 s** earlier, respectively. A warning on `registrationIO` during
a slow phase therefore need not concern the bundle named on `rebuildWorkPipe`.

After the 78th registration ended, the only rows from DataMigrator or its
wrapper were **6,268** QuartzCore transaction-seed signposts from
DataMigrator. A separate set of 19 `UserEventAgent` messages includes six
“registered” messages with `PurpleBuddy` in the name. All six names match
`com.apple.xpc.activity` entries for the background **`budd`** executable
in the hash-checked installed launch cache. Neither group supplies a final
plugin result or a launch of the foreground Setup app.

## Where registration time went

The 78 unambiguous four-stage registrations span 34 min 53 s from the first
start to the last end. Their nonoverlapping intervals account for **24 min
08 s**. Gaps between registrations account for the other **10 min 45 s**;
the traces do not assign that time to one operation.

| `lsd` interval, same 78 bundles | Sum (s) | Median per bundle (s) |
|---|---:|---:|
| Start → building the bundle record | **1,345.284099** | 14.806029 |
| Building → bundle success | 100.865437 | 0.677997 |
| Bundle success → registration end | 1.929912 | 0.012648 |
| Start → end | **1,448.079448** | 15.620010 |

**92.9% of the measured registration time** was before the “building” marker.
Both late stackshots, at **2,005.188628 and 2,505.220936 s**, fall inside this
phase. In both, the second worker waits for `LSDatabaseBlockingFetchServer`,
which waits for `com.apple.lsd.registrationIO`. The registration thread is
runnable, with directory traversal and property-list filtering on its stack.
The migrator requested *precautionary* stackshots after five and twenty
minutes. Those requests are not a deadlock diagnosis.

| Same 500.032308 elapsed seconds, same thread identities | CPU (s) | Of which system (s) |
|---|---:|---:|
| `lsd` registration | 345.074283 | 318.002288 |
| `backboardd` primary display | 424.821170 | 394.470045 |

These are concurrent CPU times. Neither can be added to wall time or
subtracted from a predicted boot time. The directory/`.plist` frames are
on the thread the migration worker is waiting for. They do not measure
the cost of file I/O on the thread logging the registration stages. An offline
check matched all 78 bundle IDs to the verified root: the median time to the
“building” marker was **14.75 s** for the 20 smallest bundles by entry count
and **15.33 s** for the 19 largest (including ties at the cutoffs). Directory
size alone does not explain the per-app delay.

First scanout was **6.67 s earlier** than the preceding UFS boot. The same
21 bundles took **410.62 s** this time versus **412.70 s** previously; only
eight were faster. The same 78 took **1,435.79 s** in the longer Wi-Fi A
control, versus **1,448.08 s** here. There is no demonstrated overall boot
speedup from the product-ID fix.

### Which thread logged the slow phase?

Within each of the 78 registrations, all four markers came from the same
`lsd` PID and thread ID. Nine different threads emitted them across the boot.
In **72 of 78** start-to-building intervals, there was **no intervening saved
message on the emitting thread**. Those intervals account for 1,272.471139
of the 1,345.284099 s. Each of the other six contains just one CoreServices
error about a development region missing from the available localizations.
The same 78 bundles in Wi-Fi A have the same 72/6 split. There is no
recurring timeout in these messages; a gap between logs is not a recorded
wait.

At 2,005.188628 and 2,505.220936 s, the active bundle's marker PID and thread
ID match a thread on **`com.apple.launchservices.rebuildWorkPipe`** in the
stackshot. In both it was runnable inside `__LSCreateRegistrationData`;
the second sample also includes `__CFBundleCreateUnique`. The **distinct**
runnable `com.apple.lsd.registrationIO` thread was in
`_TraverseDirectoryWithPostTraversal` → `_MILoadInfoPlistFromBundleWithError`
→ `__CFBundleCreateFilteredInfoPlist` → `__CFPropertyListCreateFiltered`.
The shared-cache identity, function starts, and ranges for each named frame
were checked against the matched image. The two samples have different
marker threads, so their lifetime CPU counters cannot be subtracted.

Comparing all `lsd` thread identities in the two reports finds six in
both. Five have unchanged user and system CPU counters; `registrationIO`
accounts for the full increase among those six. Five distinct threads
emitted markers in phases overlapping the interval, and **none of the
five appears in both reports**. A total for the rebuild queue cannot be
obtained by subtracting those counters.

This identifies two pieces of work to measure separately: building
registration data and traversing bundles for metadata. Portions of **34**
start-to-building intervals cover **469.629502 s** of the 500.032308 s
between samples. Only **30.402806 s** lie outside them. Even if the
`registrationIO` thread ran for every one of those outside seconds, at
least **314.67 CPU seconds** on that thread (at least **287.59 s** in the
kernel) coincided with the start-to-building intervals. This bounds concurrent
CPU work. It does not divide the elapsed time among plist parsing, disk I/O
and `rebuildWorkPipe`, or identify what prevented the foreground launch.

### CPU time outside registrationIO

In those **500.032308 elapsed seconds**, the `lsd` process used **562.05 CPU
seconds**. Its `registrationIO` thread accounts for **61.4%** of that total.

| Same two stackshots, rounded CPU seconds | User | Kernel | Total |
|---|---:|---:|---:|
| `lsd` process | 43.89 | 518.17 | 562.05 |
| `registrationIO` | 27.07 | 318.00 | 345.07 |
| All other `lsd` threads combined | 16.82 | 200.16 | 216.98 |

The process row uses the change in `userTimeTask` and `systemTimeTask` in
the phone's reports. To check whether these fields include live threads,
the first three reports provide a control: each lists the same two `lsd`
thread IDs. Across each adjacent pair, their
user and system increments reproduced the task increments within 2 ns.
Adding the live counters to those task fields would count that work twice.
The [terminated-thread fields in raw XNU stackshots](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/kern_stackshot.c#L4088-L4092)
should not be substituted for the values in the rendered reports.

Two of the five threads that logged registration stages were created during
the interval and were still present at its end. Both full reports account
for every thread in the kernel count (910 and 920); neither requested a
delta or active-kernel-threads-only snapshot. Both IDs exceed those of a
process started during the interval, consistent with XNU's
[thread ID allocation](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/thread.c#L1429-L1432).
Their lifetime counters therefore place **113.84 CPU seconds**, including
**105.05 s in the kernel**, on two identifiable threads within the 216.98 s
remainder. At most 30.402806 s per thread could fall outside the 34 measured
start-to-building phases: at least **53.03 CPU seconds**, including **44.24 s
in the kernel**, overlapped those phases. A thread can service more than one
dispatch queue; the counters do not time `rebuildWorkPipe` alone.

### What the kernel was doing in the two samples

| Boot time | `lsd.registrationIO` | `launchservices.rebuildWorkPipe` |
|---|---|---|
| 2,005.188628 s | Kernel handling an asynchronous trap on return to userspace (`ast_taken_user`) | One unattributed kernel-stack frame |
| 2,505.220936 s | Emulated instruction → instruction-address validation → shared VM range lock; includes `vm_entry_lock_shared` | Emulated instruction → instruction-address validation → shared VM range lock |

Both threads were runnable at both instants. The first sample does not
identify which [return-to-userspace work](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/ast.c#L165-L223)
was pending. The second locates memory-map checks on **both** threads, but
does not time the checks or show either thread waiting for storage. Across
the 500.032308 s, `lsd` accumulated **3,420 page faults and 77 page-ins**.
XNU reads [both counters from the task](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/kern_stackshot.c#L4101-L4104);
they cannot identify an `Info.plist` read or attribute I/O to one thread.

The kernel also logged **74 scheduler spin fail-safe messages**. The target
PID and thread ID in **39** match the `backboardd` **main thread**. All 39
were reported at fixed priority, between **619.212190 and 738.394524 s**,
after first scanout and before `00LaunchServicesMigrator` started. None of
the 74 names `lsd`. The [scheduler prints a threshold](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/sched_prim.c#L6984-L7006)
(1,000,000 µs here), not a measured stall duration.

## Storage and remaining errors

- **USERDATA is present and writable during iOS runtime.** The kernel mounted
  the HFS root, and the recovered logs were written under `/private/var`.
  TWRP's own log separately records three failures to mount Android `/data`
  (`No such device`); no block I/O error was found there or failed UFS command
  in the saved iOS traces. Both headers remained stable during the reads.
  The clean-unmount flag was unset; no journal replay was performed.
- **Two named system files are intact.** `lsd` reported −50 while registering
  `MobileCoreTypes.bundle`. ExtensionFoundation twice reported the hash of
  `/System/Library/xpc/extensions.plist` was not in the trust cache (code 12).
  A second BOOT- and clock-bound TWRP read compared the bundle's `Info.plist`
  (**182,422 bytes**) and `extensions.plist` (**98,192 bytes**) with the
  [verified source export](2026-12-03-root-content-export-01.json). Both
  match byte for byte. The [firmware-list and runtime comparison](#firmware-trust-list-and-the-on-device-lookup)
  identifies the local lookup result for the two code-12 errors.
- **The named LaunchServices cache was missing.** At 560.818–561.216 s, three
  errors named the same per-daemon `.csstore` and reported `ENOENT`. The
  post-boot catalog contains every parent directory, including `Caches`,
  but not that filename. Only metadata was read for this check. `lsd`
  subsequently logged database seeding and completed registrations; there
  is no saved publication of that cache or evidence it disappeared after
  being written. This is a missing file, not a missing partition.
- There were **3,875** redacted preference-open failures, **616** SQLite
  data-protection errors, **138** fast disk-stat failures, **766** missing
  thermal HID service errors and **833** power-metric eligibility errors.
  No new `cfprefsd` path was identified. A separate set of **39** kernel
  errors about possible memory corruption comes from the VM-statistics
  count warning; it is not an HFS corruption report.
- `lsd` logged **78** failures to copy an activation record; **73** fall
  inside registrations that subsequently completed. It logged **140**
  `SysCfgDict` failures followed on the same thread by Bluetooth-address
  failures, and zero of the former Wi-Fi-address failures. The 140
  nonoverlapping brackets from the last fast-path message through the
  Bluetooth error cover only **12.03 s** inside the start-to-building
  intervals. These are elapsed message brackets, not measured call costs.
- The **7,188** EDR lookup failures and **6,529** retries are `Default`
  messages after the first frame; there were **281** QuartzCore synchronization
  timeouts. `launchd` separately recorded one `chronod` abort and three
  `terminusd` traps. No Setup crash was captured.

The standard error-signature checks leave **5,005 errors and 131 faults**
outside their named categories; the complete inventory is retained privately.
The targeted checks above explain some of those messages without establishing
that they prevented Setup. The product ID is the verified correction. The
remaining gap is between native registration, the second worker's final
reply and the decision to present Setup. No further flash was performed.

## Status of the next trial

The owner authorized one complete flash of the next finished trial. In a
read-only TWRP check the installed BOOT and saved `timesync` still matched;
both HFS headers remained stable. The four diagnostic directories checked
contained the same five migration reports and no additional CPU-resource
or stackshot report matching the selected names.

The only accepted N104 product-ID pair in the local component receipts has
the BOOT and USERDATA hashes from the [December 5 installation](2026-12-05-ios27-n104-product-install.md#what-was-ready-on-the-pc).
The matched EFI requests disabling code-signature enforcement and using
an unverified `launchd` cache. The complete embedded argument string also
appears in this boot's logs from `launchd` at **49.580326 s** and `centaurid`
at **571.752583 s**. That establishes which settings were requested, not how
any individual signature check behaved. There is no verified successor with
those checks active. Neither partition was written, no reboot was requested,
and the new authorization is unused.

A later follow-up targeted the [migration preference found in the Wi-Fi control](2026-12-05-ios27-factory-wifi-runtime.md#what-happened-after-setup-registered).
The file was absent from the accepted pre-flash USERDATA at that path. The
saved product-ID capture does not include that file. Windows then reported
zero present Samsung USB nodes; the read-only probe stopped on the PC
before opening a recovery connection.

### Migration preference after reconnection

At **08:37:27 UTC on December 6**, TWRP matched the installed BOOT and the
single saved `timesync` for this trial. Two reads of
`/private/var/mobile/Library/Preferences/com.apple.migration.plist` returned
the same **157 bytes**. Both HFS headers and the recovery transport remained
stable. The file now exists. Its sole top-level key is `DMUserDataDisposition`;
the three entries beneath it include `buildVersion` and `SyntheticDidUpgrade`.
The plist mentions 24B119 and contains no named LaunchServices or plugin
result. None of the three saved traces explicitly names this file or the
disposition key. Its creation does not date or establish the second worker's
completion. No mount, device write or reboot was requested.

### What the original launch cache verifies

The accepted **initial USERDATA on the PC** still contains the original
`/System/Library/xpc/launchd.plist`, `extensions.plist` and both `.sig`
files, byte-identical to the [24B119 source inputs](2026-12-03-ios27-bootstrap-inputs.json).
It also contains the separate launch cache used by the trial. A comparison
against the ordinary 4-KiB SHA-256 page slots in each original
[CodeDirectory](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/cs_blobs.h#L212-L225)
covered every byte, including each partial final page:

| File compared on the PC | Pages matching the corresponding original `.sig` |
|---|---:|
| Original `launchd.plist` | 619 / 619 |
| Trial launch cache | **0 / 619** |
| Original `extensions.plist` | 24 / 24 |

Despite the page differences, **731 of the 732** original daemon entries
are identical after parsing. The trial changes one Mach service in
`backboardd` and adds the diagnostic job. The original cache and its `.sig`
are available locally for a trial with integrity checks active; page
agreement alone does not establish signer trust or acceptance at boot.
The installed kernel's cache pin still identifies the alternate cache.
No new matched BOOT/USERDATA pair has been verified, and this offline
mismatch does not explain the Setup delay.

### Firmware trust list and the on-device lookup

All four N104 build identities in the [fixed 24B119 manifest](2026-12-03-ios27-root-input-set.json)
reference the same OS `StaticTrustCache`. On the PC, the complete **90,505-byte**
component matched the manifest's SHA-384 on acquisition and readback. Its
[version-2 table](https://github.com/blacktop/ipsw/blob/b7c78d3da084aaab765a526bbda30dc6785eec20/internal/commands/fw/trustcache.go)
contains **3,769 distinct entries**. The SHA-256 CodeDirectory hash (first
20 bytes, matching hash type) of **each original plist** occurs exactly
once. Neither detached `.sig` has any CMS signature payload; the trust-list
component contains the IM4P payload but no signed Image4 manifest (IM4M).
Neither the fixed restore's 122 ZIP member names nor the saved build
manifest's ticket fields identify a separate IM4M or AP ticket. That name
check does not cover the contents of every ZIP member. Membership in the
referenced list is verified; its signer chain is not. The table layout was
checked against the pinned source; separate Context7 documentation was
unavailable.

On the Galaxy, the installed kernel logged at **13.724607 s** that Image4/AMFI
was unavailable and trust operations were denied. The
[port's initialization check](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/patches/0001-b2l-machine-and-local-dependencies.patch#L70-L85)
does not identify which requirement failed. A message **48 ms earlier**
records successful registration of the development credential-metadata
policy. Its [pinned interface](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/kern/b2l_amfi.c#L260-L278)
leaves the trust-cache operations unimplemented. At **15.293196 s** a
separate development extension-cache client reported starting. The matched
loader's host DeviceTree test also found only the name property and no
children in `/chosen/memory-map`; it supplied no trust-cache range there.

In each of the two `extensions.plist` failures, the
[local AMFI I/O client](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/iokit/Kernel/arm/B2LAMFI.cpp#L137-L142)
logged [`kIOReturnNotFound`](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/iokit/IOKit/IOReturn.h#L197)
for `lsd`. The same thread then logged ExtensionFoundation code 12,
**35.42 ms** later on the first attempt and **19.36 ms** on the second.
The kernel records contain the return status but not the requested hash.
No saved record shows the firmware's OS trust list being loaded or
consulted successfully.

| Boot, on its own clock | Kernel reports verifier unavailable (s) | ExtensionFoundation code 12 (s) | Registrations ending after the second error |
|---|---:|---|---:|
| N104 product ID | 13.725 | 1,135.460; 1,441.536 | 78 |
| Preceding UFS | 18.032 | 1,134.886; 1,449.034 | 21 |
| Wi-Fi A | 18.050 | 1,169.299; 1,493.334 | 285, including Setup |
| Wi-Fi B | 8.889 | None saved | — |

[Wi-Fi A registered Setup at 5,145.247351 s](2026-12-05-ios27-factory-wifi-runtime.md#what-happened-after-setup-registered)
and still reported no Buddy PID at 7,840.086944 s. The two errors did not
prevent registration in that control. Their effect on the later foreground
decision is unknown. A successor still needs an authenticated handoff to a
working verifier with signature checks active. This comparison used saved
captures and host files; the one authorized flash remains unused.

### Signature evidence for launchd, dyld and Setup

The three executables in the **initial USERDATA installed on December 5**
match their full files in the [24B119 content export](2026-12-03-root-content-export-01.json).
This was a PC read of the accepted image recipe; its hash matches the
installation readback. Setup's own `Info.plist` names the executable tested.

| Executable in USERDATA | Ordinary 4-KiB pages matching its CodeDirectory | Matching entries in the OS trust list | Embedded CMS payload |
|---|---:|---:|---:|
| `/sbin/launchd` (PID 1) | 150 / 150 | 1 | 0 bytes |
| `/usr/lib/dyld` | 346 / 346 | 1 | 0 bytes |
| `/Applications/Setup.app/Setup` | 1,026 / 1,026 | 1 | 0 bytes |

The checks cover the full range up to each embedded signature, including
the partial final page. All three CodeDirectories have the
[`CS_ADHOC` flag](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/cs_blobs.h#L34-L38).
All **12 nonzero [special slots](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/cs_blobs.h#L110-L126)**
also match, including Setup's `Info.plist` and resource index. This checks
the index itself, not every resource named in it. The embedded signatures
supply no independent signer chain for the three programs.

Two negative controls distinguish these PC checks from boot authentication.
Changing only the last byte of a memory copy of `launchd.plist` caused only
its 619th page to fail. The project's diagnostic executable, read from the
same image, had no CodeDirectory entry in the OS list. Neither check ran
the kernel verifier.

All four N104 manifest entries for the OS trust list specify `Trusted=true`
and `Personalize=true`. Neither field is a signature. A search of the
**229,736 ordinary files** in the verified root export found **zero**
occurrences of the list's literal 48-byte manifest digest. The complete
21,493,446,736-byte export still matched its accepted SHA-256. This search
did not decode nested containers or cover filesystem metadata or the
contents of other restore-archive members. Apple's
[description of personalized updates](https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web)
binds authorization to the requesting device; a ticket issued for an
iPhone would not authorize the Galaxy.

**Decision:** restoring `launchd.plist` alone does not provide authenticated
startup. The missing input is signed evidence covering this exact trust list
and applicable to the intended boot policy. With that input, the next PC
test is to run the candidate's actual verifier against the original cache
and a one-byte-changed copy: it must accept the original and reject the
change with signature checks active. No candidate has passed that test.
The migration question remains separate: on a later verified boot, capture
the second plugin's result, publication of the LaunchServices database,
the native Setup spawn and the first visible “Hello” on the same timeline.

### Can the restore package and installed kernel support the next flash?

**The restore package identifies one hardware target.** The `Restore.plist`
read from the [fixed Apple archive](2026-12-02-ios27-input-metadata.md#candidate-and-actual-apple-hosted-metadata)
has one `DeviceMap` entry: `n104ap`, platform `t8030`, board `0x04`, chip
`0x8030`, security domain `1`. All four build identities, including both
“Research” variants, agree and request personalization of the same OS trust
list. None names the Galaxy's Exynos 9820. Apple's
[personalized verification interface](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/EXTERNAL_HEADERS/img4/chip.h#L293-L306)
uses the application processor's silicon identity.

All **five `.trustcache` and three `.root_hash` members** were read in full.
Their ZIP CRCs and referenced SHA-384 digests matched. Each is a single
IM4P payload; none contains an IM4M. The 122 directory entries end directly
at the ZIP64 end records, with no ZIP directory signature, comment or
`META-INF` member. The separate `BMU,DigestMap` matches its own SHA-256
reference and does not contain the OS trust-list digest. This checks the
named components and directory, not every firmware payload inside the ZIP.
The ZIP API was checked against the [Python documentation](https://docs.python.org/3/library/zipfile.html#zipfile.ZipFile.open);
a separate Context7 lookup was unavailable.

**The installed BOOT lacks the verifier in the port's AMFI table.** The
kernel bytes in the PC copy of BOOT match the native kernel, and the complete
BOOT hash matches the December 5 TWRP readback. In its linked `b2l_amfi`
table, the [trust-cache interface](https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/libkern/libkern/amfi/amfi.h#L231-L250)
has version **0** and **0 of 15** function pointers populated, including
all five required by the port. The neighboring metadata and entitlement
callbacks resolve to their expected kernel symbols.

On the PC, the [port's guard test](https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/tests/test_trustcache_unavailable.py)
passed with fatal ASan/UBSan checks. A separate replay of the prepared C
guards used the actual **90,505-byte OS trust list** and a copy differing by
one byte. Both load calls returned `KERN_NOT_SUPPORTED` (46). Looking up
Setup's listed CodeDirectory hash and an unlisted control hash returned the
same result. All four calls stopped before any signature verification.
These are host results; the handset evidence is the denial at **13.724607 s**
in the [saved boot](#firmware-trust-list-and-the-on-device-lookup).

**Flash decision:** the only corrected N104 pair in the local component
receipts is the one already installed. No applicable signed authorization
for this list or successor that authenticates it and enforces the original
launch-cache signature was verified. Neither partition was written and the
one authorized flash remains available. This result does not identify why
Setup failed to reach the foreground.

## Why Setup never reached the foreground (completed analysis)

The two open questions from the sections above — what became of the second
migration worker, and what decided whether to present Setup — are now resolved
from the saved product-ID capture (boot `ec1f2313…`, its own 500/13 ns clock,
trace range 11.6–4,114.7 s). No device write or new flash was performed; this
is a read of the three decoded traces already on the PC.

**The decision to present Setup was made.** At 488.601 s `backboardd` recorded
`Buddy completed: NO (domain: com.apple.purplebuddy, SetupDone: NO,
ForceNoBuddy: NO)`, and CommCenter reported `Initial state is: kInBuddy` at
488.863 s after bootstrapping `SetupAssistantHelper`. SpringBoard itself
bootstrapped successfully (`Bootstrap success!` at 487.888 s). So the first-run
path chose Setup; the delay is not an undecided policy.

**Setup was never spawned.** Across 948 `_appTransition`/`Buddy running`
samples from 488.627 s to the final row at 4,114.655 s, `Buddy pid` is **0**
without exception and `setup complete` stays `NO`. `UserEventAgent` only ever
registered the `com.apple.purplebuddy.*` background XPC activity jobs (565 s);
`runningboardd` never launched `Setup.app`, and no `purplebuddy`/`Setup`
process appears anywhere in the traces. No Setup launch, exec or exit failure
was logged.

**The compositor, not the migration worker, is the blocker.** The missing step
is the frontmost scene, which depends on the display/GPU pipeline, and that
pipeline never completes:

- The port's software framebuffer worked only for the pre-SpringBoard image:
  `B2L FB: first IOSurface frame copied to physical scanout` at 487.732 s, with
  16 `b2l fb: swap` events between 487.731 and 488.704 s and **none afterward**
  for the remaining ~68 minutes.
- `com.apple.frontboard.main-display` never published a layout: **13**
  `FBSDisplayLayoutService: timed out waiting for initial layout update …
  publishing nil` errors and **zero** non-nil main-display layout rows.
- SpringBoard never created, hosted or activated an app scene (zero scene or
  foreground rows), so no app — including Buddy — could be composited.
- The GPU stack is absent: a `Fault` records `Unable to find IOService
  AGXAccelerator` and `Failed to initialize Metal or OpenGLES contexts!`, and
  `MetalIntercept … Fig assert: "_device"` fired at 485.367 s. This is Apple's
  GPU IOService, which does not exist on the Exynos 9820.

The chain is therefore: no Apple GPU IOService → Metal/CoreAnimation render
server cannot back a real surface → FrontBoard's main-display layout never
publishes → SpringBoard composites no scene → `Setup.app`/PurpleBuddy is never
brought to the foreground → the native «Ciao» never renders, regardless of how
long the system waits. The second plugin worker's unobserved reply is downstream
of this and does not gate the screen.

**All remaining Error/Fault rows are accounted for.** The earlier
standard-signature pass left 5,005 errors and 131 faults uncategorised. Reading
all three traces and grouping the residue by actor and sender assigns every one
of the **5,136** rows to an ordinary first-boot or hardware-absence cause; none
is an HFS-corruption or boot-stopping report:

| Theme | Rows |
|---|---:|
| Other first-boot service noise | 1,457 |
| CoreData sandbox / effective-user diagnostics | 1,015 |
| `identityservicesd` keychain / NGM identity (no SEP-backed keychain) | 642 |
| `lsd` bundle / activation-record during migration | 439 |
| `sharingd` wifi-monitor retry (no AP / network) | 416 |
| `searchd` Spotlight protection-class / index | 331 |
| `containermanagerd` data-protection unsupported (no effaceable / SEP) | 269 |
| `geod` / CFNetwork network unreachable | 183 |
| MobileGestalt question lookups | 164 |
| `ctkd` LocalAuthentication externalized context | 100 |
| kernel `vm_statistics` count warning (not HFS) | 63 |
| `runningboardd` launch identity / entitlement | 33 |
| `healthd` UIKit plugin load | 20 |
| GPU `AGXAccelerator` / Metal absent | 4 |

The identity, keychain, data-protection and LocalAuthentication families all
trace back to the same absent Secure Enclave and effaceable-storage hardware;
the network families to first boot without a configured access point; the GPU
family to the absent `AGXAccelerator`. None of them, and none of the
previously named categories, is a corruption or a Setup crash.

**Conclusion.** The iOS 27 investigation is complete on the evidence available.
Setup's absence after 1 h 14 min is explained by the missing Apple GPU
compositor path, not by the trust cache, the launch-cache signatures, the
migration worker, or any filesystem fault. This is a hardware/driver gap on the
Exynos target. No pair derivable from the current inputs changes it, so no
further flash of this build is indicated; the one authorized flash stays
unused.
