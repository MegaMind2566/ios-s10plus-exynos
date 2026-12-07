# iOS research on Galaxy S10+ Exynos

Independent research toward **iOS 27 on Samsung Galaxy S10+ SM-G975F/DS**
(`beyond2lte`, Exynos 9820). Not affiliated with Apple or Samsung.

## Status - 2026-12-07

**[iOS 26.6.2 flash request](docs/evidence/2026-12-06-ios26-comparison.md#authorized-ios-26-flash-host-result):**
the PC verified the original 23G90 launch cache and Setup files for N104 and
D94. The upstream Settings result used an existing private USERDATA. The
[signature check cannot exist](docs/evidence/2026-12-06-ios26-comparison.md#the-signature-check-is-impossible-in-this-ports-boot-configuration)
in this port: its loader fixes `cs_enforcement_disable=1`. Space is the other
blocker, at 2.40 GiB free against about 70 GiB needed. No iOS 26 image was
flashed to this Galaxy.

**The [iOS 27.2 DVFS boot](docs/evidence/2026-12-06-ios27-dvfs-runtime.md)
reached first physical scanout at 5 min 0.118 s**, down from 7 min 0.434 s
on the immediately preceding software-render boot. Both delivered a 720 × 1520
main-display layout. Setup still had no PID at the last DVFS sample (7 min
17.236 s); no usable “Hello” screen has been observed.

In both boots, [BackBoard requested the Apple logo, then accepted a
connection from SpringBoard](docs/evidence/2026-12-07-ios27-native-boot-ui.md).
The last saved BootUI message said the logo overlay was pending or already in
place. The “transition deferred” message came from the accessibility Home
click controller; it does not explain why Setup had no PID.

On the earlier N104 product-ID boot, first scanout took 10 min 13 s.
At 1 h 14 min 49 s, native Setup was still not running. The
[read-only TWRP capture](docs/evidence/2026-12-06-ios27-n104-product-runtime.md)
binds 181,896 events to the installed N104 product-ID correction. All eight
null-product faults from the [preceding UFS boot](docs/evidence/2026-12-05-ios27-ufs-read-sync-runtime.md)
are absent from the new traces, including the same time window and processes.
LaunchServices logged 78 complete app registrations, then started a 79th.
Its [container checks continued](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#activity-after-the-last-complete-registration)
through **1 h 14 min 42 s**. All five process snapshots show SpringBoard in
front; the [owner's two photos](docs/evidence/2026-12-05-ios27-n104-product-install.md#owners-screen-observation)
show the Apple logo and progress bar. No time to a usable “Hello” screen
has been measured.

The [framebuffer run's recovery logs](docs/evidence/2026-12-04-ios27-framebuffer-runtime.json)
verify iOS 27.2 / 24B119 from the running diagnostic and show the kernel copying
an IOSurface to the physical display. The first copy occurs at about **10 min
34 s** on the kernel's continuous clock. The owner sees the Apple logo with a
full bar. The logs repeatedly report incomplete setup. No setup, lock or
Home Screen was observed on that run.

The [setup follow-up](docs/evidence/2026-12-05-ios27-hfs-attributes.md) confirms
the Setup app is present, while the background `budd` service and the visible
app have distinct runtime evidence. A new compatibility variant advertises
two existing HFS file attributes that the 24B119 client otherwise discards.
Local controls, native build and complete offline image checks passed. TWRP
[installed and verified both images](docs/evidence/2026-12-05-ios27-hfs-attributes.md#twrp-installation)
before accepting the reboot. The owner again saw the Apple logo without
Setup. [Logs from two boots](docs/evidence/2026-12-05-ios27-hfs-attributes.md#runtime-still-at-the-apple-logo)
measure first scanout at 7 min 44 s and 10 min 48 s. In one boot, LaunchServices
registered Setup, but `backboardd` still reported no Buddy PID and incomplete
setup.

The [CPU-display follow-up](docs/evidence/2026-12-05-ios27-software-edr.md)
removes the unsupported EDR service advertisement and records native
Setup spawn boundaries. TWRP
[installed and independently verified both complete images](docs/evidence/2026-12-05-ios27-software-edr.md#twrp-installation)
and accepted the reboot. In the [post-flash audit](docs/evidence/2026-12-05-ios27-software-edr.md#post-flash-runtime-audit),
SpringBoard started and the first frame reached the display at **10 min 39 s**.
The owner still saw the Apple logo. The earlier EDR send timeouts are absent,
but `libEDR` now fails to find the service 9,878 times, starting after that
first frame. Across three traces and six same-boot stack reports, SpringBoard
is the only sampled frontmost process. LaunchServices finished registering
Setup at **1 h 34 min 56 s** and went on to register 79 more bundles. The
second migration worker was waiting on LaunchServices enumeration in all
three samples of that plugin; its return and a foreground Setup launch are
absent from the saved evidence. The handset was returned to TWRP.

The [Wi-Fi timing analysis](docs/evidence/2026-12-05-ios27-software-edr.md#launchservices-registration-and-wi-fi-lookup-timing)
found 239 failed address lookups in `lsd`. The fast-path-to-abandonment
intervals sum to **20 min 25 s** across the boot, including **15 min 23 s**
inside app registrations. All start after the first frame; the sums are
elapsed time between messages, not a measured speedup. TWRP supplied this
handset's factory Wi-Fi record without mounting EFS. The [personalized BOOT
and complete USERDATA](docs/evidence/2026-12-05-ios27-software-edr.md#factory-wi-fi-pair)
passed offline verification and a read-only recovery check. TWRP then
installed and independently reread all 32 GiB of USERDATA before writing
BOOT. BOOT also matched its approved SHA-256, and the reboot command
succeeded at **14:16:52 UTC**. The owner saw `launchd`, then the Apple logo
with a slow bar at about halfway, and returned the S10+ to TWRP without
seeing Setup. The [read-only Wi-Fi runtime audit](docs/evidence/2026-12-05-ios27-factory-wifi-runtime.md)
identifies two new boots and **241,456 saved events**. The kernel saw the
MAC in both; first scanout was at **10 min 38 s** and **7 min 30 s**. In
the longer boot the 239 `lsd` Wi-Fi failures fell to zero and LaunchServices
registered Setup **9 min 10 s earlier**, but BackBoard still reported no
foreground Buddy PID at **2 h 10 min 40 s**. The screen report cannot be
assigned to a particular boot.

The [logs recovered from TWRP](docs/evidence/2026-12-04-ios27-lockdown-userspace-display.json)
from the earlier Lockdown-only pair show `SpringBoard` and `backboardd` running
in two sessions. The primary framebuffer opens,
then `backboardd` repeatedly reports `kIOReturnBadArgument` on `swap_end`.
The 24B119 client sends a 1,760-byte record; the installed driver requires
1,416 bytes. An isolated adapter passes host pixel and rejection checks.
No visible iOS frame was captured on that earlier pair.

The [framebuffer compatibility pair](docs/evidence/2026-12-04-ios27-framebuffer-swap-pair.json)
passed native compilation and offline readback. The linked driver accepts both
measured swap-record sizes. TWRP [installed and independently verified both
images](docs/evidence/2026-12-04-ios27-framebuffer-twrp-readback.json) before the
system reboot command returned success. The
[owner's screen observation](docs/evidence/2026-12-04-ios27-framebuffer-apple-logo.json)
is recorded separately from the native logs.

TWRP [verified both images of the Lockdown Mode pair](docs/evidence/2026-12-04-ios27-lockdown-twrp-readback.json)
before reboot. BOOT is 23,552,960 bytes; USERDATA is the complete 32-GiB root.

**On the prior pair, the handset mounted the iOS root and ran userspace boot tasks. `launchd`
reported early boot complete, then PID 1 aborted with `SIGABRT`.**
The [owner's video](docs/evidence/2026-12-04-ios27-video-pid1-exit.json)
shows the exit and a failed core dump at 3:19, immediately before the display
goes black. The [panic photo](docs/evidence/2026-12-04-ios27-first-runtime-init-panic.json)
shows the same exit reason. The abort trigger is unknown; no graphical
session was observed.

The [read-only TWRP capture](docs/evidence/2026-12-04-ios27-twrp-userdata-diagnostics.json)
recovered three `launchd` logs that end at the same `spawning` event for
`com.apple.UserEventAgent-System`. The files do not record the spawn result
or why PID 1 aborted.

The [source and offline evidence](docs/evidence/2026-12-04-ios27-public-lockdown-state.json)
shows that 24B119 requests the missing read-only 64-bit Lockdown Mode query
and aborts if the query fails. The new kernel provides it. The follow-up ran
past the previous recorded exit point; the old abort's call site was never
captured.

Recovery [verified the complete 32-GiB root and 23,552,800-byte BOOT
image](docs/evidence/2026-12-04-twrp-adb-pair-readback.json) from the device
against the accepted SHA-256s before the system reboot. BOOT was written only
after USERDATA passed. No firmware is provided.

The [first Odin attempt](docs/evidence/2026-12-04-matched-pair-prewrite-refusal.json)
stopped before upload. The [second](docs/evidence/2026-12-04-partial-userdata-transfer-failure.json)
and [third](docs/evidence/2026-12-04-post-recovery-odin-transfer-failure.json)
stopped at 240 MiB of USERDATA acknowledgements. Odin separately
[acknowledged TWRP and VBMETA](docs/evidence/2026-12-04-twrp-vbmeta-odin.json).

The fixed **27.2 / 24B119 / iPhone12,1 / n104ap** OS, SystemOS and AppOS inputs
are now [privately verified](docs/evidence/2026-12-03-ios27-root-input-set.json):
**15,460,204,544 plaintext component bytes**, including full authenticated AEA
decryption and unchanged manifest references for OS/SystemOS. The complete base
HFS root and its matched bootstrap derivative passed offline verification.

All **229,736 unique regular files / 21,493,446,736 logical bytes** are now
[exported and independently rehashed](docs/evidence/2026-12-03-root-content-export-01.json)
in a private local content store. These stores back the accepted populated
HFS root.

The [native range reader](docs/evidence/2026-12-03-hfs-data-blob-reader.json)
now passes fatal sanitizer/error controls and independent readback of nine
selected stored values. Its [native HFS data-fork bridge](docs/evidence/2026-12-03-hfs-data-fork-integration.json)
now writes/reopens a fresh inert host image with independent byte/fsck checks.
The [native namespace layer](docs/evidence/2026-12-03-hfs-native-namespace.json)
also creates directories, symlinks and genuine hardlink chains, including a
measured writer byte-order repair. Complete-root acceptance is recorded below.
The separate [ResourceFork bridge](docs/evidence/2026-12-03-hfs-resource-fork-integration.json)
now preserves a raw fork on the same backing inode without changing ordinary data.
The [source-attribute bridge](docs/evidence/2026-12-03-hfs-inactive-source-attributes.json)
preserves raw compression/symlink values under explicit inactive native names.
The [complete native root program](docs/evidence/2026-12-03-hfs-root-program.json)
reconciles every planned node and stored value in 76 MB; the complete image
has now passed the separate full-root checks below.
The [native executor](docs/evidence/2026-12-03-hfs-root-writer.json) now passes
six combined inert-image controls. The first 32-GiB format timed out and is
retained. [Bounded host I/O batching](docs/evidence/2026-12-03-hfs-image-cache.json)
now produces byte-identical native controls, with an 8.8x paired speedup.
A fresh [32-GiB template and complete 16-MiB journal](docs/evidence/2026-12-03-root-native-template.json)
now pass independent geometry/readback and unchanged-hash read-only checks.
The [first full population](docs/evidence/2026-12-03-root-native-population-refusal-01.json)
stopped after the 270,000-node checkpoint on a fatal library memory error.
Its partial is retained and unaccepted. An exact-source
[B-tree map-index repair](docs/evidence/2026-12-03-hfs-btree-map-repair.json)
now builds and preserves the five native control images byte for byte.
The [second full population](docs/evidence/2026-12-04-root-population-verifier-timeout.json)
has written all 517,662 nodes and passed complete independent readback plus
read-only fsck. Its last native verifier timed out. The
[catalog-array repair](docs/evidence/2026-12-04-hfs-verifier-array-repair.json)
verifies the complete image in 40.5 seconds with all original predicates.
The [new full read-only acceptance](docs/evidence/2026-12-04-native-root-accepted.json)
now passes every program/payload/bitmap/journal check, fsck and uninstrumented
native verifier with the entire 32-GiB image hash unchanged. The
[fresh matched bootstrap root](docs/evidence/2026-12-04-matched-root-accepted.json)
also passes complete original-program reconciliation and the exact five additions
(two directories, three files), fsck and native verification with unchanged final hash.

The matched diagnostic-root kernel and original helper now
[build natively and are received privately](docs/evidence/2026-12-03-matched-root-components-received.json).
Both complete encrypted transfers and the actual local ten-segment EFI parser
pass. These components alone establish neither a complete system nor iOS runtime.
The [matched N104 loader](docs/evidence/2026-12-03-matched-efi-build.json),
[reassembled 4-MiB FD](docs/evidence/2026-12-03-matched-firmware-assembly.json) and
[23,552,800-byte BOOT component](docs/evidence/2026-12-03-matched-boot-component.json)
now pass real builds/assembly and independent readback. The
[complete matched component pair](docs/evidence/2026-12-04-matched-component-set.json)
is privately collected and hash-bound. The later device results are recorded above.

The [numeric inode sidecar](docs/evidence/2026-12-03-root-inode-stats-03.json)
now covers all **491,798 source inodes**, with every regular-file mode
cross-checked. Its preserved v1 prefix and independently checked v3 tail remain
identified separately; attribute values, APFS seals and HFS fidelity are not
accepted by this result.

All **256,126 attribute values** are now privately preserved across the
[embedded-value recovery](docs/evidence/2026-12-03-embedded-values-01.json),
[small decmpfs streams](docs/evidence/2026-12-03-small-compression-values-01.json)
and [complete raw ResourceFork collection](docs/evidence/2026-12-03-resource-fork-values-02.json).
Original byte/hash agreement is not HFS metadata conversion, copier/journal
acceptance or an iOS boot result.

The separate [inert HFS journal control](docs/evidence/2026-12-03-hfs-journal-reference-control.json)
now verifies real initialization, nonempty reference replay and read-only fsck.
It is a 64-MiB host fixture, not the iOS root or on-device journaling.

Measured N104 software traits now pass real DeviceTree host controls. The separate
[read-only diagnostic](docs/evidence/2026-12-03-n104-source-integration.md) compiled,
was ad-hoc signed and inspected natively; **308 Python tests** passed on the runner.
That earlier job did not run it or deliver a matched BOOT/root.

The owner reports stock firmware, an unlocked bootloader and **Download/Odin
mode**, correcting the earlier recovery description. The initial Windows query
found Samsung USB interfaces and ADB found no transport. A later
[read-only query][current-device] found no matching Download-mode interface.
After reconnection, the **12:45 UTC** query again found two matching interfaces
with status OK. Model, firmware and live partition layout remain unverified.
The owner later enabled ADB. Bounded live reads now identify **SM-G975F /
Exynos 9820**, stock **G975FXXUHHXJ1**, unlocked boot state and a kernel-reported
**57,671,680-byte BOOT**. Raw PIT/GPT offsets and a working restoration transport
are still unverified. No phone writes, mounts or driver changes were made.
The owner's local **G975FXXUHHXJ1** stock set has now passed complete archive
checksum checks; its BOOT/recovery/PIT are inspected [offline][stock-reference].
This is a concrete recovery input, not a tested restoration or a live identity read.
A [minimal 00:00 UTC refresh](docs/evidence/2026-12-04-minimal-live-capacity-refresh.json)
again matches the stock unlocked target and BOOT/USERDATA aliases. The matched
BOOT fits the reported 57,671,680 bytes, and the planned 32-GiB root fits reported
119,126,622,208-byte USERDATA. Raw start offsets, Download lock states and the
restoration transport remain unverified; no mode/driver change or phone write.

An external project for this exact model reports partial **iOS 26.6.2** boot,
UI and touch. A separate Qualcomm project reports iOS 27.2 boot. Neither is
proof that iOS 27 works on this handset. See the [pinned sources](SOURCES.md).

## Next step

The [BGRA and native EDR configuration build](docs/evidence/2026-12-07-ios27-blending-and-backlight.md)
passed 465 tests on the native runner. Its kernel matches the original EDR
declaration on the 32-GiB root. On the PC, this S10+'s calibration reproduced
all 74 normal gamma rows; the register values expected at all 512 normal
brightness steps are now known for gamma, AOR and IRC. The next measurement
needs the phone connected in TWRP to read the panel. XNU still lacks a
verified panel-control transport, and the DVFS boot remains installed.

The [neutral framebuffer scale](docs/evidence/2026-12-06-ios27-brightness-scale.md)
targets the 712 missing-key messages in the first 120 s after DVFS scanout.
The native build passed. The compiled driver sets the scale to the same 1.0
that QuartzCore uses on a miss. A full-screen replay on the PC
matched every pixel at the measured row strides. The variant has not been
installed; the on-device error count and the reason Setup has no PID remain open.

The [earlier N104 timings and stacks](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#where-registration-time-went)
identify the expensive part of LaunchServices registration: **22 min 25 s
out of 24 min 08 s** pass between the start and “building bundle record”
messages. At
**33 min 25 s and 41 min 45 s**, the [thread that logs the stages](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#which-thread-logged-the-slow-phase)
is building registration data. A different thread is traversing directories
and filtering property lists while the migration worker waits. That thread
spent at least **287.59 CPU seconds in the kernel** during the measured
start-to-building intervals between samples. Across the whole 500-second
interval, [other LaunchServices threads used another 216.98 CPU seconds](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#cpu-time-outside-registrationio).
No final worker reply, rebuild completion or native decision to present Setup
has been observed.

The [24B119 firmware trust list contains both original cache hashes](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#firmware-trust-list-and-the-on-device-lookup).
The installed kernel reported the verifier unavailable; in the longer Wi-Fi
control, LaunchServices still registered Setup after the same two lookup
errors. [Checks on `launchd`, `dyld` and Setup](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#signature-evidence-for-launchd-dyld-and-setup)
confirm that all 1,522 pages match their CodeDirectories and all three
CodeDirectory hashes are in that list. The pinned loader fixes
`cs_enforcement_disable=1`, and the port skips signature attachment in that
mode, so no on-device verifier exists to accept the original list or reject a
changed copy; the page comparison is the achievable check. The
[restore and kernel check](docs/evidence/2026-12-06-ios27-n104-product-runtime.md#can-the-restore-package-and-installed-kernel-support-the-next-flash)
found only the iPhone hardware target in the restore and no trust-cache
callbacks in the installed port's AMFI table. At the time of that N104
inspection, no successor BOOT/USERDATA pair had been validated or flashed.

The [N104 product-ID correction](docs/evidence/2026-12-05-ios27-ufs-read-sync-runtime.md#n104-product-id-correction-verified-on-the-pc)
adds one verified binary property and preserves the 168 others. The
[authorized installation](docs/evidence/2026-12-05-ios27-n104-product-install.md#installation)
removed the observed fault signature without a demonstrated boot-time gain.
Both UFS boots' first-frame times fall between the two prior Wi-Fi boots;
the **78.95%** reduction in bytes
synchronized was measured in the [host replay](docs/evidence/2026-12-05-ios27-factory-wifi-runtime.md#ufs-read-synchronization-host-replay).

Before Odin attempt03, Download DVIF matched **SM-G975F / G975FXXUHHXJ1**. The
second owner screen shows FRP OFF/OEM OFF(U); KG OFF is owner-reported. At the
owner's request, reuse the
[existing stock PIT and prior live aliases/capacities](docs/evidence/2026-12-04-stock-pit-selection-and-download-info.json),
without another live PIT session or repartitioning. Raw offsets remain unmeasured.
The compressed root exceeds standard USTAR's member limit. The
[recovery ADB preflight](docs/evidence/2026-12-04-twrp-adb-readonly.json) verified
the expected aliases and byte-exact transport, and found `/data` mounted
read-write. The actual flash released the measured USERDATA bind and mount
before opening the partitions exclusively.
In the earlier [Odin readiness check](docs/evidence/2026-12-04-odin-interface-readiness.json),
the owner's existing tool opened without elevation or a driver change. The
five firmware fields stayed empty and Start was not pressed during that check.
The owned GUI was closed to release the port for the DVIF-only query.
The earlier [baseline BOOT and TAR candidates][complete-boot] remain untouched.
Input-use clearance remains unclaimed.
A kernel-only package is a prerequisite experiment, not the requested iOS 27
installer or a working handset image.

The [source-only follow-up][input-closure] locates the private-payload dependency,
an older pre-bootstrap source control and the required kernel-only profile seam.
The [kernel-only preparer][kernel-only] is now implemented and exercised on real
pinned sources: **all 59 patches applied, no private iOS payload needed, 42 local
project tests passed**. This prepares source only, not a kernel or phone image.
That preparation alone did not establish dependency staging or cleared input use.
No money spent or phone writes performed.

The continuation has built real AARCH64 EFI applications and a 4 MiB firmware FD
in isolated local workspaces; [actual FD inspection][efi-firmware] matched the
selected loader and excluded Windows UFP applications. BootShim also built. **98
project tests passed**; six upstream firmware checks also passed with completed
fixtures, preserving their earlier failures. [Native KDK inspection][kdk-inspector]
passed but found no `libcc_kext.a`. [Actual SDK inventory][sdk-inventory] also
found no provider in Xcode's selected macOS/iPhoneOS SDKs. The corrected
[Clang runtime inventory][compiler-runtime] found both real runtime archives with
**generic arm64 and all four inspected profiling symbols**. The native follow-up
checked **291 / 182 arm64 object headers** and all six profiling members; all
**98 project tests passed** on that runner. `cc_kext` is compiler runtime support,
not cryptography. Those inventories alone did not establish full ABI/link,
staging or permitted use;
the earlier SDK/KDK-only searches did not establish toolchain absence.
Neither a firmware build nor these component files are an
iOS 27 flash package; do not flash the standalone FD or shim.

The owner reaffirmed private experimental use. The [compilation follow-up][private-compilation]
has generated the real pinned availability tool and completed strict AES/MD5 host
checks, preserving diagnosed failures. A new manual native compilation experiment
keeps every binary/input/raw log private and uploads no artifacts. The first run
completed real provider/runtime staging, KDK merge and **native XNU header export**,
then firehose failed on a missing SDK header. The follow-up built real ARM64
firehose and XNU `make build` returned 0, but the checker searched the wrong
output name/root. The third run found and hashed the real **18,978,872-byte
ARM64 kernel**, but the sanitized loader inspector aborted with `SIGABRT`.
The native diagnostic identified unsupported `detect_leaks=1`: the clean control
aborted, while supported fatal ASan/UBSan controls worked. Loader acceptance
was subsequently verified in the fourth native run: **10 real kernel segments
accepted**, all **131 native project tests passed**, original inputs unchanged.
No kernel runtime or iOS boot follows from parser acceptance.
The separate BOOT-container checks initially passed **123 local project tests**;
the later complete image now contains the authenticated real XNU trailer.
The owner approved a temporary **encrypted-only GitHub artifact** handoff.
Its [transfer controls](docs/evidence/2026-12-02-encrypted-transfer.md) keep the
private key only on this PC and reject partial authentication; deletion is not
a guarantee of complete erasure. Delivery run **46881723402** passed **147 native
tests**; the same kernel then passed local fatal-ASan/UBSan EFI parsing.
Only its temporary encrypted artifact was removed after verified receipt
(DELETE 204, GET 404). No plaintext image or private identity was published.
The extended receiver gates passed **151 local project tests**.
The next [read-only iOS 27 input slice][ios27-input] uses a pinned sparse reader,
not a full-image swap. The first native probe passed **163 tests**, then refused
Apple's FCS redirect before extraction. The exact one-hop HTTPS correction passed
**168 local tests**. The corrected native run also passed **168 tests**, checked
the actual **27.2/24B119 plist and ARM64e launchd**, and produced zero artifacts.
Loading/cache/spawn contracts and the root filesystem remain open; no phone
write or iOS 27 runtime is claimed.
The next [bounded loader/cache inspection][ios27-contracts] adds only dyld and the
launch-cache metadata. The native run passed **188 tests** and extracted the
files, then refused the cache table. The **191-test native diagnostic** found
**86,930 declared cache objects**, exceeding the inspector's 50,000 ceiling.
Actual dyld/launchd command metadata is checked, but cache acceptance, root
integration and iOS 27 runtime remain unverified at that checkpoint.
After clarification that 50,000 was our own arbitrary parser budget, the owner
asked to raise it. The ceiling is now **100,000 declared objects**, with all other
budgets unchanged. **194 local and native tests** pass; the real cache now
parses with **86,930 objects and 732 daemon entries**, and all four selected file
inspections pass. No phone operation, binary export or paid runner was added.
Cache handoff, shared-cache/spawn ABI, root integration and runtime remain open.
The [actual shared-cache geometry probe][ios27-shared-cache] passed **210 Python /
11 Go native tests**. Its advertised cache/slide span needs **7,106,510,848 bytes**
of virtual space and does not fit the six-GiB baseline. A separate B2L-only
[seven-GiB source derivative][ios27-geometry] has now applied all 59 patches and
passed board/non-board macro checks. Its native run passed **221 tests**, built
the **18,978,872-byte** derivative kernel and accepted it with the real EFI
parser under fatal sanitizers. No local derivative-kernel receipt, phone
operation or iOS 27 runtime is claimed.
The [family-metadata probe][ios27-family] then verified all **79 members / 105
mapping intervals**, slide v5 / 16-KiB pages and seven-GiB fit, with **224 Python /
16 Go native tests**. Process ABI, populated root and actual boot remain open.
The [bounded spawn-function probe](docs/evidence/2026-12-02-ios27-spawn-observations.md)
passed **232 Python / 27 Go native tests**, native assembler control and seven
actual fixed-function observations. A changed security-setter store width/offset
requires further ABI work; no spawn adapter or iOS 27 boot is claimed.
The follow-up proved **19 of 56 setter bodies** and reproduced the complete
security-shim wrapper text from an original C control, with **243 native Python
tests**. Modern policy/sanitizer behavior and the complete BOOT/root remain open.
The [guarded kernel derivative](docs/evidence/2026-12-03-ios27-spawn-kernel-native-01.json)
then passed **251 native Python tests**, fatal native C sanitizer checks,
the real XNU build and ten-segment EFI parsing. No derivative binary was received
locally or packaged/executed; the old local BOOT remains the original baseline.

The initial [metadata-only workflow][preflight] established host availability,
not a kernel build route at that time. It [passed once][preflight-evidence]:
actual ARM64/Xcode 27.1, SDK iOS 27.1,
7 GiB RAM and about 45 GiB free; **22 project tests passed**.
No build, firmware/KDK downloads, binary artifacts or phone access.

[Audit evidence](docs/evidence/2026-12-02-audit.md) |
[Approved scope](SPEC.md) | [Task status](tasks/todo.md)

Read [CONSTRAINTS.md](CONSTRAINTS.md) before contributing. No phone writes are
authorized by repository setup. No upstream code has been committed, and no
project licence has been selected yet; public visibility is not a licence.

[preflight]: .github/workflows/macos-preflight.yml
[preflight-evidence]: docs/evidence/2026-12-02-macos-preflight.md
[input-closure]: docs/evidence/2026-12-02-input-closure.md
[kernel-only]: docs/evidence/2026-12-02-kernel-only.md
[kdk-inspector]: docs/evidence/2026-12-02-kdk-inspector.md
[efi-firmware]: docs/evidence/2026-12-02-efi-firmware.md
[current-device]: docs/evidence/2026-12-02-current-device.md
[sdk-inventory]: docs/evidence/2026-12-02-sdk-inventory.md
[compiler-runtime]: docs/evidence/2026-12-02-compiler-runtime.md
[private-compilation]: docs/evidence/2026-12-02-private-compilation.md
[complete-boot]: docs/evidence/2026-12-02-complete-boot.md
[stock-reference]: docs/evidence/2026-12-02-stock-recovery-reference.md
[ios27-input]: docs/evidence/2026-12-02-ios27-ranged-input.md
[ios27-contracts]: docs/evidence/2026-12-02-ios27-loader-contracts.md
[ios27-shared-cache]: docs/evidence/2026-12-02-ios27-shared-cache.md
[ios27-geometry]: docs/evidence/2026-12-02-ios27-geometry-profile.md
[ios27-family]: docs/evidence/2026-12-02-ios27-cache-family.md
