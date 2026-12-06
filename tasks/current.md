# Active work checkpoint — 2026-12-06

## Latest execution handoff

- **iOS 27 investigation completed from the saved product-ID capture; root
  cause identified; no device write.** Reading all three decoded traces of
  boot `ec1f2313…` (own clock, range 11.6–4,114.7 s) resolves the two open
  questions. The [decision to present Setup was made](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#why-setup-never-reached-the-foreground-completed-analysis)
  — `backboardd` logged `SetupDone: NO, ForceNoBuddy: NO` and CommCenter
  `kInBuddy` — but `Buddy pid` is **0** across all 948 samples to the final
  row, so `Setup.app`/PurpleBuddy was never spawned. The blocker is the
  display/GPU compositor: the port's software framebuffer ran only 16 swaps
  (487.73–488.70 s) for the pre-SpringBoard image, then `frontboard.main-display`
  never published a layout (13 `publishing nil` timeouts, zero non-nil rows),
  SpringBoard hosted no scene, and the GPU stack is absent (`Unable to find
  IOService AGXAccelerator`; `Failed to initialize Metal or OpenGLES contexts!`).
  No Apple GPU → no CoreAnimation render surface → no FrontBoard layout → no
  foreground Setup. All 5,136 previously-unclassified Error/Fault rows were
  grouped by actor/sender into ordinary first-boot or hardware-absence causes
  (SEP-less keychain/identity, no effaceable data protection, no network, GPU
  absence, CoreData sandbox diagnostics); none is HFS corruption or a Setup
  crash. Conclusion: Setup's absence is a hardware/driver gap on the Exynos,
  not a trust-cache, launch-cache-signature, migration-worker or filesystem
  fault. No pair derivable from current inputs changes this; the one authorized
  flash stays unused. Offline reads only; the handset was in TWRP for logs.
- **[iOS 26.6.2 flash authorized; no write started](../docs/evidence/2026-12-06-ios26-comparison.md#authorized-ios-26-flash-host-result).**
  N104 and the upstream D94 profile now have verified 23G90 input files,
  including native Setup and the original launch cache. The author installed
  0099 BOOT alone; no matching 23G90 pair was found. The host guard refused
  both original and altered trust lists before verification. The pinned
  [loader](../docs/evidence/2026-12-06-ios26-comparison.md#the-signature-check-is-impossible-in-this-ports-boot-configuration)
  fixes `cs_enforcement_disable=1` and `b2l_unsealed_root=1` on every boot, and
  the port's build 0022 says signature attachment is skipped in that mode.
  The requested on-device enforcement test therefore cannot exist for any
  pair from this port; only the host page comparison is achievable. The owner
  approved the same enforcement-disabled configuration as the accepted 27
  boots and the removal of failed or superseded artifacts. Six files were
  removed, the seventh listed name was a hardlink to a retained complete copy,
  and free space rose from 2.40 GiB to 85.33 GiB with every receipt kept
  (`ios26-space-release.private.json`). Acquisition of the two remaining N104
  members (OS and SystemOS) has started under
  `ios26-23g90-root-inputs-01/`; its ZIP directory and both AEA prefixes are
  verified. Receipt:
  `ios26-23g90-flash-preflight-01/flash-decision.private.json`.
- **Corrected N104 boot measured; “Hello” not reached in the saved evidence.**
  TWRP rehashed the installed BOOT and read one new 24B119 clock at
  00:12:08–00:12:32 UTC on December 6. The 181,896 rows include 11,857
  errors and 173 faults in 873 families. The null-product signature went
  from eight to zero with coverage of the original window and all callers.
  Scanout: 612.801656 s. The last of 948 no-Buddy holds is at 4,488.896164 s.
  Of 1,448.079448 s across 78 registrations, 1,345.284099 s precede the
  bundle-record build marker. Both late samples land in that phase, with the
  second worker waiting on a runnable registration thread doing directory
  traversal and plist filtering. A PID/thread join puts the actual registration
  markers on `rebuildWorkPipe` in both samples, inside `__LSCreateRegistrationData`.
  The directory and plist frames are on `registrationIO`. In 72 of 78
  start-to-building intervals the emitting thread has no interior log; the
  remaining six have only a localization diagnostic. No final reply or Setup
  spawn was found.
  The [tail of the same capture](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#activity-after-the-last-complete-registration)
  records the next bundle start and subsequent container work for 53 further
  apps identified in Wi-Fi A. The last `registrationIO` protection request
  starts at 4,481.980270 s. Across the boot 76 apps complete registration
  after their own code-72 warning; 137 request-to-warning intervals total
  29.757549 s. Six `PurpleBuddy` activity registrations belong to `budd`.
  [Runtime report, matched comparisons and file checks](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md).
  Private capture, decode and analysis: `ufs-n104-product-audit-01/`,
  `ufs-n104-product-decode-01/`, `ufs-n104-product-analysis-01/`.
  Offline replay: `out/experiments/check-n104-product-registration-tail.py`;
  aggregate receipt: `ufs-n104-product-analysis-01/registration-tail.private.json`.
  The [two late kernel samples](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#what-the-kernel-was-doing-in-the-two-samples)
  put `registrationIO` on the return-to-userspace path in the first and both
  LaunchServices threads in instruction-address validation in the second.
  Of 74 kernel scheduler warnings, 39 identify the BackBoard main thread
  before the second migration worker started; none names `lsd`.
  Replay: `out/experiments/check-n104-registration-kernel.py`; private result:
  `ufs-n104-product-analysis-01/registration-kernel-samples.private.json`.
  The 76 named protection warnings preceded their own app's registration by
  a median 82.70 s; 71 fell in another app's start-to-build phase. None of the
  five marker threads in the measured interval occurs in both snapshots.
  Private result: `ufs-n104-product-analysis-01/registration-overlap.private.json`.
  [Process CPU accounting](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#cpu-time-outside-registrationio)
  gives 562.05 CPU s for `lsd` over the 500.03 s interval. Of the 216.98 s
  outside `registrationIO`, 113.84 s are on two threads that logged registration
  stages and were created in the interval. Their queue-exclusive cost remains
  unknown. Receipt: `ufs-n104-product-analysis-01/lsd-task-cpu.private.json`.
  The 105 N104 proxy “did complete” events and 138 in Wi-Fi A concern client
  requests. None identifies either plugin worker as its sender. Receipt:
  `ufs-n104-product-analysis-01/migration-proxy-completions.private.json`.
- **The earlier iOS 27 follow-up flash authorization was not used.** A
  [read-only TWRP and local candidate check](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#status-of-the-next-trial)
  found only the N104 product-ID pair already installed. No successor has
  been verified beyond the host page comparison; the port runs with
  enforcement disabled by design. No write
  or reboot was requested. Keep the prior installation receipt closed; do
  not use the new authorization for a repeat, BOOT alone, resume or retry.
  Inventory: `ufs-n104-product-analysis-01/next-trial-inventory.private.json`.
  After reconnection, [TWRP read the migration preference](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#migration-preference-after-reconnection)
  twice at 08:37 UTC. It was absent before the flash; the 157-byte post-boot
  file contains `DMUserDataDisposition` and no named plugin result. Private
  receipt: `ufs-n104-product-analysis-01/migration-preference-check.private.json`.
  The [original launch cache](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#what-the-original-launch-cache-verifies)
  and its `.sig` are present in initial USERDATA. All 619 original pages
  match; none of the alternate cache's 619 pages do. The pinned loader
  disables signature enforcement, so this host comparison is the achievable
  check; no on-device verifier exists that could accept or reject a cache.
  Private receipts in the same analysis directory:
  `launch-cache-page-comparison.private.json`, `launch-cache-original-in-image.private.json`.
  The [24B119 OS trust list](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#firmware-trust-list-and-the-on-device-lookup)
  contains both original CodeDirectory hashes. Its signer chain is unverified.
  At 13.725 s the installed kernel reported its trust service unavailable;
  the two extension errors followed local `NotFound` results on the same
  `lsd` threads. Wi-Fi A registered Setup after both errors. Receipts:
  `static-trust-cache-membership.private.json`, `trust-cache-lookup.private.json`,
  `trust-cache-boot-comparison.private.json`.
  [Executable checks on initial USERDATA](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#signature-evidence-for-launchd-dyld-and-setup):
  all 1,522 ordinary pages of `launchd`, `dyld` and Setup match, all three
  CodeDirectory hashes occur in the OS list, and all three CMS payloads are
  empty. No signed evidence applicable to this boot has been identified.
  The exact list digest does not occur literally in the verified ordinary-file
  export. Next gate: authenticate the list and demonstrate that the candidate
  verifier accepts the original launch cache and rejects a changed copy.
  The PC page comparison already detected the one-byte change on page 619.
  Receipts: `startup-executables-trust.private.json`, `startup-trust-controls.private.json`,
  `trust-cache-manifest-digest-search.private.json`.
  [Restore and kernel verification before the next flash](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#can-the-restore-package-and-installed-kernel-support-the-next-flash):
  the restore has one hardware target (`n104ap`/`t8030`). The five trust lists
  and three volume-hash objects match their references; none includes an IM4M.
  The linked BOOT kernel's trust-cache interface has version 0 and no callbacks.
  On the PC the guards return `KERN_NOT_SUPPORTED` for both the original OS
  list and a one-byte change. No successor pair passed; no phone operation.
  Receipts: `restore-authorization-metadata.private.json`,
  `linked-trust-provider.private.json`, `next-flash-authentication-review.private.json`.
- **N104 product-ID pair installed and reread; system reboot accepted.**
  Offline reassembly and complete sender checks passed. The new BOOT is
  23,553,184 bytes (SHA-256 `ec1f2313f768c1d0046391bbdbe5ec09e3bfcaa7a3f17347139dc3726ebe45d6`);
  the 32-GiB USERDATA and UFS kernel match the prior pair. TWRP confirmed both
  unmounted targets and reread the previous personalized BOOT. USERDATA
  write intent: 22:31:16.503338 UTC, after the USB fixture and exclusive
  access checks. The entire USERDATA matched at 22:52:54.105276 UTC, before
  BOOT write intent at 22:52:54.117680. The BOOT readback and shell exit
  succeeded at 22:52:56.518286; reboot was accepted at 22:52:56.741366 UTC.
  [Trial record](../docs/evidence/2026-12-05-ios27-n104-product-install.md#installation).
  Local receipt: `out/experiments/ios27-ufs-n104-product-twrp-attempt-01/verified-install.json`;
  private journal: `ufs-n104-product-twrp-attempt-01/journal.private.jsonl`.
  The authorization is consumed. The [owner's photos](../docs/evidence/2026-12-05-ios27-n104-product-install.md#owners-screen-observation)
  show the Apple logo and progress bar. Host review times: 23:06:41 and
  23:41:32 UTC (13 min 45 s and 48 min 36 s after reboot acceptance).
  Capture times and intervening bar movement are unknown. The read-only
  collector, `out/experiments/capture-ufs-n104-product-audit.py`, rejected
  the four comparison clocks and recovered the new boot after the owner
  returned the phone to TWRP.
- **UFS post-flash logs recovered; native Setup still unobserved.** The
  21:38 UTC read-only TWRP capture binds one new 24B119 boot to the installed
  UFS BOOT. Its 78,968 rows contain 9,686 `Error` and 164 `Fault` records
  in 869 families. First scanout: 619.473103 s. `ContainerMigrator` succeeds
  at 948.007212 s; the second worker's rebuild peer activates at 1,156.999128 s.
  At 1,997.302335 and 2,512.615345 s the worker is waiting on LaunchServices
  registration. The 21 saved complete registrations omit Setup. All five
  process samples show only SpringBoard in front; 338 of 414 Buddy PID-zero
  holds come after the last saved registration. `Special` ends at 1,791.967884 s;
  `Persist` at 2,993.951137 s. No final worker reply or failed UFS command was
  found. [Chronology, CPU comparison and error inventory](../docs/evidence/2026-12-05-ios27-ufs-read-sync-runtime.md).
  Private capture: `ufs-read-sync-audit-01/`; decode: `ufs-read-sync-decode-01/`.
  The timing census, error dispositions and kernel/user stack results are
  in the capture directory.
- **Eight null-product faults traced to one missing property.** The opt-in
  matched EFI preparer now provides the exact private `/product/product-id`
  from the N104 tree. The IM4P, serialized C trees (168 unchanged properties
  plus the one 20-byte addition), linked AARCH64 loader and unchanged
  BootSurvey have been checked. All 452 local project tests pass. Receipts:
  private `ufs-product-host-control-01/result.json` and local
  `out/experiments/ios27-ufs-n104-product-efi-01/result.json`. The subsequent
  installation is recorded above. The [new capture](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#which-boot-was-measured)
  documents the effect on the eight faults; the final worker reply is still absent.
- **UFS pair installed; both device readbacks verified, system reboot accepted.**
  Run `47560230329` passed 434 native tests. The linked UFS selectors, both
  authenticated deliveries, ten EFI segments and the complete personalized
  pair passed inspection. The sender reproduced all 34,359,738,368 USERDATA
  bytes and 23,553,184 BOOT bytes offline. [Exact image hashes](../docs/evidence/2026-12-05-ios27-factory-wifi-runtime.md#ufs-read-synchronization-host-replay).
  The owner explicitly authorized one autonomous, complete USERDATA-first
  installation of this pair. Windows found no Samsung USB node, and the
  running ADB server found no transport. The host wait signaled recovery
  at 20:10:34 UTC; the ensuing probe again found no matching USB parent.
  The owner confirmed the cable was connected. At 20:13:55 UTC Windows
  still listed zero Samsung USB nodes and the existing ADB server listed
  zero endpoints. The only USB node with a reported problem was a
  non-Samsung device at a different location. At 20:18:08 UTC TWRP bound
  both candidate hashes and confirmed both partitions unmounted. A complete
  read of the previous personalized BOOT confirmed the handset. The owner's
  authorization was bound at 20:19:27 UTC. After locked source hashing and
  the inert USB fixture, USERDATA write intent was recorded at 20:21:24 UTC.
  USERDATA was independently verified at 20:43:05.927286 UTC, before BOOT
  write intent at 20:43:05.942400. BOOT and the shell exit were verified
  at 20:43:08.453233; reboot was accepted at 20:43:08.673884 UTC. The
  authorization is consumed. [Installation chronology](../docs/evidence/2026-12-05-ios27-factory-wifi-runtime.md#twrp-installation-of-the-ufs-read-variant).
  Local receipt: `out/experiments/ios27-ufs-read-sync-twrp-attempt-01/verified-install.json`.
  At the 21:09 and 21:31 UTC host checkpoints (about 26 and 48 minutes
  after the reboot command), the owner still saw the Apple logo. Bar position
  and movement were not reported. At 21:32 UTC there was no recovery endpoint
  and no UFS runtime capture. The ensuing read-only collection completed at
  21:38 UTC and is recorded above.
  The read-only post-boot collector, `out/experiments/capture-ufs-read-sync-audit.py`,
  rejects clocks from all three comparison boots. Offline receipts: `out/experiments/ios27-ufs-read-sync-matched-pair-01/result.json`
  and `out/experiments/twrp-adb-ufs-read-sync-pair-01/preparation.json`.
- **Factory Wi-Fi post-flash: still no native Setup.** The owner saw the bar
  at about halfway and returned the phone to TWRP. A fresh complete BOOT
  hash and two distinct timesync groups bind 241,456 events and eight stack
  reports to this installation. A/B scanout: 638.400091 / 450.240372 s.
  Pre-`launchd` to SpringBoard spawn entry took 247.043648 / 247.333036 s;
  spawn return to scanout took 341.523849 / 161.886463 s. Of this latter
  difference, 173.350158 s had accrued by the same `backboardd` message.
  Both kernels saw the MAC; A has zero of the baseline's 239 `lsd` Wi-Fi
  failures. Each remaining `SysCfgDict` error in A was followed on the
  same thread by a Bluetooth address failure (239/239); the baseline's
  corresponding next event named Wi-Fi (239/239). The same 247 bundles took
  363.358303 s less in summed registration
  intervals. Setup registered at 5,145.247351 s; 1,173 no-Buddy holds
  followed. B has no saved `lsd` rows, but its stackshots do contain the
  process. The earlier kernel message naming `backboardd` precedes its
  matching userspace message by 198.455558 / 25.649798 s. The last three A
  worker samples reach the runnable LS registration thread, which used 2,344.198243 s CPU
  (2,166.419417 s system) while registration continued. All three samples
  show traversal and plist filtering; two contain the emulation → PC validation
  → VM shared lock chain in the matched kernel. The primary display thread
  used 2,424.493133 CPU s concurrently. A records the second worker's
  connection to the LS rebuild service; no second-worker result, rebuild
  completion, foreground Setup decision or Setup process was recovered.
  [Audit, timing comparison and errors](../docs/evidence/2026-12-05-ios27-factory-wifi-runtime.md).
  Private capture: `factory-wifi-audit-02/`; offline decoder:
  `factory-wifi-decode-01/`; replay: `python -B out/experiments/compare-factory-wifi-runtime.py`.
  Private results: `compared-runtime-kernel-01.json` and `startup-phases-01.private.json`
  in the capture directory. Two original UUIDText dictionaries matched a
  reconstruction from their executables. Using the plugin images recovered all
  five missing messages; four are `IPConfiguration` notices, one is a Bluetooth
  session-attach error (9). All 196,899 other `Persist` rows matched.
  Private receipt: `factory-wifi-format-check-01/replay-01/result.json`.
  The old comparison and failed one-clock capture were preserved. All 446
  host tests pass.
- **UFS read variant tested from the BSD entry on the PC.** Both sides
  return all 369,876 bytes of 214 app plists through `b2l_strategy`, using
  216 commands and 884,736 transport bytes. Synchronization before + after
  the commands falls from 33,619,968 to 7,077,888 bytes (−78.95%); the
  failed-second-block control preserves the 4 KiB residual. Ten alternating
  host pairs: medians 1.052357 / 0.328992 ms per pass. Receipt:
  `out/experiments/ios27-ufs-read-sync-ab-02/result.json`; separate sanitizer
  runs: `ios27-ufs-read-sync-{baseline,candidate}-03/` in `out/experiments/`.
  [Corpus, error contracts and scope](../docs/evidence/2026-12-05-ios27-factory-wifi-runtime.md#ufs-read-synchronization-host-replay).
  The [native UFS build](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47560230329)
  succeeded at `62d27916ae554260567dde0ff14e5739ac293940` on
  `perf/ios27-ufs-read-sync`. All 434 tests on that branch passed on the PC
  and the native runner; the main working tree passed 449. The separate
  offline USERDATA check for this run matched all 34,359,738,368 bytes.
- **Post-flash audit of the EDR pair without Wi-Fi metadata: still at the Apple logo.** One boot, **223,695 rows**
  across `Persist`, `Special` and `Signpost`; six same-boot migration reports.
  The first physical copy is at **638.803820 s**, 589.533539 s after the
  pre-`launchd` marker. SpringBoard's spawn succeeds in 0.576636 s. The old
  EDR send timeouts are absent; 9,878 failed lookups (1102), 8,980 retries
  and 221 later QuartzCore synchronization timeouts start after scanout.
  Only SpringBoard is frontmost in the six samples. The 58 incomplete-Setup
  holds precede Setup's bundle registration; no foreground launch decision,
  spawn or Setup crash was captured. The owner returned the phone to TWRP.
  [Counts, timing and signal exits](../docs/evidence/2026-12-05-ios27-software-edr.md#post-flash-runtime-audit).
- **Native migration is still making registration progress.** `ContainerMigrator`
  completes; the second worker is sampled in `populateLSDatabase`'s collection
  enumerator three times. Its server dependency reaches Wi-Fi, rebuild work
  and container management at different instants. Of 247 timed registrations,
  Setup finishes at 5,695.716303 s; 79 finish later, the last at 7,139.217808 s.
  The next missing events are the worker's result, the migrator's completion
  and the first native request to present Setup before PID 1's spawn hook.
  [Worker and report times](../docs/evidence/2026-12-05-ios27-software-edr.md#what-the-migration-worker-was-waiting-for).
- **TWRP installed and independently verified the factory Wi-Fi pair.** On
  the preceding EDR image, 239 nonoverlapping `lsd`
  lookup intervals total 1,225.499126 s to abandonment; 923.040753 s lie
  inside timed app registrations. Replay: `python -B out/experiments/inspect-ios27-migration-timeline.py`
  on the retained private captures. TWRP provided the record from unmounted
  EFS; the private input and the complete `--with-verified-factory-wifi` pair
  passed independent checks. All 438 local Python tests pass. The 13:44:38 UTC
  read-only check bound [both candidate hashes](../docs/evidence/2026-12-05-ios27-software-edr.md#factory-wi-fi-pair).
  Local writer controls: `out/experiments/twrp-adb-software-edr-factory-wifi-pair-01/preparation.json`;
  binding: `out/experiments/ios27-software-edr-factory-wifi-recovery-check-01/result.json`.
  At 13:53:51 UTC the owner approved the exact pair. USERDATA readback
  matched at 14:16:50.118704 UTC before BOOT write intent; BOOT readback
  matched at 14:16:52.567076 UTC and the reboot command succeeded at
  14:16:52.785649 UTC. Receipt:
  `out/experiments/ios27-software-edr-factory-wifi-twrp-attempt-01/verified-install.json`.
  Approval consumed. The owner saw the boot console, then the Apple logo
  and a very slowly advancing bar. The recovery audit above records the
  subsequent halfway observation and the return to TWRP.
- **TWRP installed and independently verified the CPU-display EDR pair.**
  All 5,709 timeouts in the earlier boots
  target `backboardd`'s own named EDR endpoint, and both saved boots report
  CoreBrightness display-start failures. Two independent complete logical
  USERDATA reads pass with only the two same-length plist data forks changed.
  The isolated kernel variant pins that cache and records fixed PID 1 spawn
  boundaries, including Setup. All 428 local tests, fatal host sanitizer
  controls and workflow lint pass. Native
  [47495238725](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47495238725)
  passed 428 native tests. Both encrypted files authenticated, all ten local
  EFI segments passed and the temporary artifact was removed. The complete
  pair passed offline inspection. The fixed Windows sender verified all
  32 GiB through its actual shell-v2 framing without a device; 12 host and
  three Go controls passed. A fresh 08:08:31 UTC read-only TWRP check bound
  both hashes. The owner approved this exact pair. TWRP verified all 32 GiB
  of USERDATA at 08:35:57.884459 UTC before BOOT opened for writing, then
  verified all 23,553,184 BOOT bytes at 08:36:00.304873 UTC. The reboot
  command succeeded at 08:36:00.550473 UTC. Approval is consumed. The
  subsequent visible result and first scanout are recorded above.
  Local writer: `out/experiments/twrp-adb-software-edr-pair-02/`; binding:
  `out/experiments/ios27-software-edr-recovery-check-02/result.json`.
  Verified installation: `out/experiments/ios27-software-edr-twrp-attempt-01/verified-install.json`.
  Evidence: `docs/evidence/2026-12-05-ios27-software-edr.md`.
- **Historical log audit:** `DeviceConfigurationAgent` repeatedly exits
  with `SIGTRAP` in the framebuffer and HFS variants. All five HFS exits
  match Swift fatal errors. The first saved agent event is over 44 minutes
  after first scanout; the Setup hold already exists. Both HFS boots reject
  the auxiliary console and retain software instruction emulation. Only
  three of the 1,864 VM statistics count warnings are before scanout.
  Evidence: `docs/evidence/2026-12-05-ios27-historical-log-audit.md`.
- **The HFS-attribute pair still stops at the Apple logo.** The owner reports
  very slow startup and returned the handset to TWRP. Read-only recovery
  captured two verified iOS 27.2 identity receipts and all four saved traces.
  The continuous first-frame times are 648.320533 and 463.573971 seconds,
  after pre-launchd markers at about 49 seconds. The 5,709 observed EDR Mach
  timeouts all follow first scanout. In one boot LaunchServices explicitly
  registers Setup, then 1,514 further incomplete-setup reports still have
  no Buddy PID. The augmented decode checks the Setup executable identity
  across all 318,788 saved rows and finds no events; the setup launch
  condition remains unresolved. No selected Setup crash report was found.
  Evidence:
  `docs/evidence/2026-12-05-ios27-hfs-attributes.md#runtime-still-at-the-apple-logo`.
- **The HFS attribute compatibility variant passed host controls.** Same-boot
  recovery confirms `/Applications/Setup.app/Setup`. The augmented decode
  identifies background `budd` and 1,760 reports of no Buddy app PID and
  incomplete setup. The actual 24B119 client masks out two existing HFS
  file identity attributes; the new B2L-root-only variant advertises them and
  adds bounded startup timings. The causal link to Setup is still unproven.
  All 421 local project tests and workflow lint passed. The unchanged complete
  USERDATA was rehashed. Native
  [47449265156](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47449265156)
  passed 421 tests. The local receiver reauthenticated both components,
  confirmed the linked checks and verified removal of the temporary encrypted
  artifact. The complete pair passed independent offline inspection; the
  BOOT prefix matches the installed framebuffer pair, and USERDATA is
  unchanged. The owner gave advance approval for one complete installation
  of this run's verified pair. The fresh 00:17:37 UTC read-only TWRP check
  passed and binds the exact pair and recovery endpoint. TWRP verified all
  32 GiB of USERDATA at 00:41:11.435855 UTC before BOOT opened for writing,
  verified every BOOT byte at 00:41:13.833596 UTC, and accepted the system
  reboot at 00:41:14.070175 UTC. The one-write approval is consumed; the
  subsequent visible and timed runtime is recorded above.
  Evidence: `docs/evidence/2026-12-05-ios27-hfs-attributes.md`.
- **The installed framebuffer pair executed iOS 27.2 / 24B119 and copied a
  physical IOSurface frame at 634.013542 s on the continuous counter.**
  The read-only TWRP capture includes the complete live identity receipt.
  The bounded native decode covers 145,687 rows in the selected traces.
  In the first-frame boot group, 1,760 distinct Home-transition deferrals
  cite incomplete setup and span 4,483.231667 s. The previous `swap_end`
  BadArgument signature has no matches in the new selection. The cause of
  incomplete setup and the cost before first scanout remain unmeasured.
  Evidence: `docs/evidence/2026-12-04-ios27-framebuffer-runtime.json`.
  The owner reports both console and graphical startup are slow. The last
  device action was the owner's return to TWRP; the log readers did not
  mount USERDATA or change it. The targeted setup-crash follow-up found no
  selected reports and matched the live timesync to the first capture.
- **Owner reports Apple logo with a full bar, then no further screen
  change.** The exact matched loader uses six labeled diagnostic
  rectangles. The screen report preceded the native first-copy evidence. See
  `docs/evidence/2026-12-04-ios27-framebuffer-apple-logo.json`.
- **The framebuffer pair is installed and independently verified in TWRP.**
  Full USERDATA readback matched at 20:57:25.316921 UTC before BOOT opened
  for writing. Full BOOT readback and shell completion matched at
  20:57:27.736363 UTC; the reboot command returned success at
  20:57:27.936132 UTC. The journal and exact image pins reconcile in
  `out/experiments/ios27-framebuffer-twrp-attempt-01/verified-install.json`.
  Evidence: `docs/evidence/2026-12-04-ios27-framebuffer-twrp-readback.json`.
  The single write approval is consumed.
- **The owner approved one complete installation of the verified
  framebuffer pair.** Native [47411221380](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47411221380)
  passed 418 tests and built the 18,979,456-byte XNU. The local linked method
  contains both size comparisons; both Lockdown Mode OIDs, ten loader
  segments and the byte-identical helper pass. The retained encrypted files
  reauthenticated after a deletion-visibility delay; the exact public
  artifact now returns 404. Complete BOOT is 23,552,960 bytes; the verified
  USERDATA remains 34,359,738,368 bytes. Evidence:
  `docs/evidence/2026-12-04-ios27-framebuffer-swap-pair.json`.
- **TWRP validated read-only at 20:10:09 UTC.** Both aliases and capacities
  match, USERDATA is unmounted and the retained rollback reference is present.
  The new writer has passed 12 host and three Go controls. Terminal package
  receipt: `out/experiments/ios27-framebuffer-matched-pair-01/result.json`.
  The writer is `out/experiments/twrp-adb-framebuffer-pair-01/start.ps1`.
  The owner replied “Vai” to that one complete USERDATA-then-BOOT attempt.
- **The framebuffer fix is integrated as `--ios27-swap-record`.** Local
  `4d77e64` / isolated build commit `6792547a30ead46b9af3aee563a06b9a20ea2e96`.
  All 417 project tests and workflow lint pass. A fresh exact source
  preparation compares 6,245 files and preserves all 59 patches; the
  framebuffer source is byte-identical to the sanitizer-tested derivative.
  Two runs stopped at the BearSSL Git RPC fetch before compilation; no
  artifacts. Both the official and mirror fetches passed locally and gave
  identical Git archives. Local `54754db` / isolated build commit
  `6d2dabfa7d8488710437b6c4c5f439b60c17249a` changes the transport only for
  this variant. All 418 local tests pass with it.
  The mirror-backed terminal result is recorded above.
- **Read-only TWRP logs identify the next graphics incompatibility.**
  Two saved sessions show `UserEventAgent`, `SpringBoard` and `backboardd`
  running. The primary framebuffer opens, then QuartzCore in `backboardd`
  records 8,001 and 4,949 `swap_end` errors across two native boot groups.
  The exact 24B119 kernel-open callback sends 1,760 bytes; the pinned B2L
  selector 5 requires 1,416. Four-layer CPU fields are at the same offsets.
  A private derivative of the real case passes host scanout and malformed-input
  checks for both shapes under fatal sanitizers. All 413 repository tests
  passed at this host-only checkpoint.
  Evidence: `docs/evidence/2026-12-04-ios27-lockdown-userspace-display.json`.
  The local proof is `out/experiments/verify-ios27-framebuffer-contract.py`;
  the checked source is under `out/experiments/ios27-framebuffer-host-green/`.
  This capture left the handset in TWRP with USERDATA unmounted.
- The owner's 26-second clip shows the console changing, with repeated
  `bluetoothd` activity and new service names. The visible process/PID
  combination matches `launchd.log.1`. The capture also includes two
  `Persist` traces, one `Special` trace and matching timesync. A partial
  UUIDText selection limits interpretation of other log events. Neither the
  photo nor the video shows a graphical session or a PID 1 exit.
- Earlier in that runtime, at 18:20:13 UTC (2,229 seconds after the reboot
  command), Windows reported no matching USB nodes. No ADB, serial, reboot
  or write command was issued during that host-only check.
- **Authorized Lockdown Mode installation completed through TWRP.** The full
  32-GiB USERDATA readback matched at 17:43:02 UTC; only then did the
  23,552,960-byte BOOT start. Both readbacks matched and the reboot command
  returned success at 17:43:04 UTC. Twelve host controls and three Go stream
  controls passed for the new exact BOOT pins. The private terminal record
  is `out/experiments/ios27-lockdown-twrp-attempt-01/verified-install.json`.
  Evidence: `docs/evidence/2026-12-04-ios27-lockdown-twrp-readback.json`.
  No transfer is active. Runtime and the subsequent TWRP capture are recorded
  above. The authorization was for this one complete write.
- **24B119 Lockdown Mode compatibility pair verified offline.** The
  installed-profile kernel lacks the public query; static inspection of the
  actual 24B119 `launchd`/libsystem cache resolves an eight-byte
  `sysctlbyname` and its `abort_report_np` error path. This is a confirmed
  compatibility gap and a plausible explanation for PID 1's `SIGABRT`.
  The opt-in B2L kernel adds one read-only OID to expose the live state.
  Native run 47379613986 passed 413 tests and built XNU. Both linked OIDs
  were checked locally. The complete pair uses the new 23,552,960-byte BOOT
  and the entire rehashed, unchanged 32-GiB USERDATA. No Odin archive or
  new filesystem copy is needed. The previous pair remains available.
  Evidence: `docs/evidence/2026-12-04-ios27-public-lockdown-state.json`.
  The pre-approval TWRP rebind at 17:09:01 UTC matched `sda14` and `sda31`,
  both capacities and USERDATA unmounted.
- **Read-only TWRP capture passed:** recovered three distinct 10,700-byte
  `launchd` logs and the 373-byte cache-loader log. One rotation matches
  three boot event times in the video. All three end at the same
  `com.apple.UserEventAgent-System` spawn transition, without a result or
  abort backtrace. Its launch-cache entry matches the original.
  Active journal inspection verified six block lists and all four selected
  log fork descriptors, with no pending payload targeting their data.
  No core file in the catalog; the abort trigger remains unknown.
  Evidence: `docs/evidence/2026-12-04-ios27-twrp-userdata-diagnostics.json`.
  The phone was last bound in TWRP; no mount, write or reboot was requested.
- **Owner video:** USERDATA HFS root mounted read-write, journal replay
  completed, preinstalled cache passed admission, and launchd reported
  early boot complete. At 199 seconds, `launchd[1]` exits with `SIGABRT`
  and no description, and its core dump fails at open with `ENOENT`.
  The display is black by the 199.25-second sample. This matches the earlier
  photo's exit signature without identifying the same boot. No UI was seen.
  Evidence: `docs/evidence/2026-12-04-ios27-video-pid1-exit.json`.
  SYSTEM console setup was rejected with error 22, and the offline matched
  root lacks `/private/var/cores`.
- **First actual runtime evidence:** the owner's post-reboot photo shows XNU's
  `initproc exited` panic, PID 1, signal namespace 2 / code 0x6 (`SIGABRT`),
  description `none`. The exact XNU branch requires the PID 1-only
  `initproc_spawned` marker for reaching launchd's `main()`. The photo alone
  does not show later daemon execution. Abort cause remains unknown.
  Evidence: `docs/evidence/2026-12-04-ios27-first-runtime-init-panic.json`.
- TWRP/ADB run02 **wrote and independently read back the entire matched pair**.
  USERDATA 34,359,738,368 bytes verified at 14:42:58 UTC before BOOT began;
  BOOT 23,552,800 bytes verified at 14:43:00 UTC. Both SHA-256s match the
  accepted host artifacts. The system reboot command returned success after
  both readbacks and the shell exit. The job exited; no flash is active.
  A 14:44:01 UTC host-only snapshot found no matching Samsung/Apple/Google
  USB interfaces. At that checkpoint the handset display was still unknown.
  The later owner photo is recorded above.
  Evidence: `docs/evidence/2026-12-04-twrp-adb-pair-readback.json`.
- Owner explicitly approved one full TWRP/ADB attempt after the read-only
  check. Use the existing binary-safe ADB service. Normally release only
  USERDATA's `/sdcard` bind and `/data` mount; require exclusive access to the
  existing BOOT and USERDATA block devices. Transfer the unchanged pair from
  zero; verify all USERDATA bytes from the device before sending BOOT, then verify
  BOOT before reboot. No automatic retry or resume. Run01 passed the actual
  283,115,537-byte inert USB fixture in 10.65 seconds, then refused the mount
  plan BEFORE a partition-write intent (exit 74, zero image bytes sent).
  Read-only diagnosis shows the same `sda31` ext4 filesystem at `/data`
  and `/sdcard` (bind root `/media/0`), in both init and shell mount tables.
  Run02 continued only from that proven prewrite result, with the original
  image/transport tests and the added exact-bind mount fixtures passing.
  Run02 normally unmounted both references and passed exclusive checks.
  Sanitized terminal result:
  `out/experiments/ios27-matched-pair-twrp-attempt-02/result.json`.
- The owner took over the requested BL/TWRP/VBMETA reflash ("faccio io") and
  later reported USB connected in TWRP. The project did not start or observe
  that flash. The authorized **read-only recovery ADB check passed**: one
  USB `recovery` transport, TWRP `3.7.0_9-2` / `beyond2lte`, shell UID 0.
  BOOT maps to `sda14` and USERDATA to `sda31`, with the prior capacities;
  USERDATA was mounted read-write at `/data`.
  The Windows shell client truncated an inert binary fixture at Control-Z
  and expanded LF on output. A separate raw shell v2 loopback through the
  existing local ADB server passed byte-exact 4 KiB and remote exit status.
  Evidence: `docs/evidence/2026-12-04-twrp-adb-readonly.json`.
  No mount change, partition payload access, reboot or flash was authorized
  by that read-only check. The later authorized write is recorded above.
- Complete-pair attempt03 **FAILED at 09:24:53 UTC** after 8 USERDATA sequence
  acknowledgements (251,658,240 bytes / 240 MiB), the same count as attempt02.
  The new observer identifies a 1-MiB `SerialStream.Write` in sequence nine:
  `IOException`, `0x800703E3` (Win32 995), after 30,002 ms. Cause of the stall
  and unacknowledged bytes are unknown. Treat USERDATA as partially overwritten.
  BOOT was never sent, the sender requested no reboot, and iOS runtime was not
  tested. The job exited; the post-failure handset screen has not been checked.
  See `docs/evidence/2026-12-04-post-recovery-odin-transfer-failure.json`.
  The original failure logs and complete source images are retained privately.
  No recovery/pair retry, stock restore or driver change is active.
- Both the Odin and separately authorized TWRP/ADB write experiments are closed.
  A further recovery write requires explicit authorization and validation.
- Owner requests one authorized TWRP + modified VBMETA flash, then the
  complete matched USERDATA + BOOT transfer via Odin. Owner separately reports
  flashing BL to regain Download after an update-error screen seen after a
  reboot. No BL payload was requested by the project's prior sender; the cause
  of the screen and on-device BL bytes were not independently diagnosed.
  Windows then saw 2 Samsung Download interfaces / 1 modem / 0 Odin processes.
  Owner explicitly deferred the standalone post-BL DVIF query; the prepared
  `out/experiments/verify-post-owner-bl.py` was NOT RUN.
- Offline host package batch02 passes: TeamWin `3.7.0_9-2-beyond2lte` archive
  SHA256 and detached OpenPGP signature against TeamWin's published key, and
  maintainer AVB companion raw/TAR agreement (flags 2). Batch01 failed at
  the isolated Git-for-Windows GPG Windows-path import, retained; batch02 uses
  relative MSYS paths and the same downloaded files. The two freshly reopened
  USTAR APs contain only VBMETA23 + RECOVERY15; stock rollback uses the
  retained exact extracts and does not reopen the firmware archives.
- Odin confirmed VBMETA23 and RECOVERY15 at 09:16:28 UTC. GUI runs 01/02
  stopped before Start (file-dialog discovery / unsupported value pattern);
  run03 was the first write. The terminal log lists vbmeta.img then recovery.img,
  one success/zero failures, internal mapping lookup only. No auto-reboot,
  independent byte readback or iOS payload in this stage. Only the matched
  owned terminal GUI was closed; no background flash remains.
  Evidence: `docs/evidence/2026-12-04-twrp-vbmeta-odin.json`.
- Owner responds "pronto" to the requested TWRP -> Download sequence. That is
  an owner report in context, not independent TWRP image/runtime readback.
  Host-only snapshot shows the same private modem and zero Odin processes.
  Exclusive `post-twrp-owner-ready.private.json` records that basis.
  The one newly authorized complete-pair attempt03 ran with the derived
  driver hash 2ec7a617... and frozen original sender 31cb....
  Passive I/O diagnostics/inverted-write mutation and original
  real-body controls pass. Two earlier host exact-render refusals retained;
  final host03 passes. Original full locked hash, current DVIF, whole USERDATA
  before BOOT, and session-end-before-reboot gates remain. No automatic retry.
  Separate post-BL DVIF stays deferred; built-in prewrite binding remains.
  Public-safe terminal result path:
  `out/experiments/ios27-matched-pair-device-attempt-03/result.json`.
- Offline `G975FXXUHHXJ1` check: S-Boot contains the `Secure Download : Enabled`
  literal; existing owner screen shows it alongside `OEM LOCK: OFF(U)`. Stock
  `vbmeta` matches BOOT directly and matches RECOVERY through chained metadata.
  No verified route from these changes to Secure Download Off, no new handset
  access, and no change to the partial-USERDATA stop line. Recovery sideload is
  documented externally for this model; this project's pair remains untested.
  Evidence: `docs/evidence/2026-12-04-secure-download-avb.md`.
- HISTORICAL ATTEMPT02 SCREEN ANSWER: "Downloading senza errori". At that
  checkpoint only offline diagnosis followed the partial failure.
  New `tests/odin_matched_stream_boundary_test.cs`26a33a... PASS against SAME
  frozen sender31cb... + original test40c3.... Generated270MiB+17 root crosses
  240/256MiB in10 sequences, full independent fixture/wire hashes and BOOT order.
  Four injected source-read/serial-write/serial-read/progress exceptions all
  produce SAME coarse stage and240MiB root/zeroBOOT, refuse reboot/reuse.
  Actual02 log does NOT distinguish the failing I/O handle/stack; don't claim
  proven serial failure, timeout root cause, working protocol or 256MiB ceiling.
  Eight-sequence cap mutation detected; first host runner incorrectly expected
  inner refusal vs test assertion, retainedFAILED01. Only runner expectation
  corrected; host02 PASS08:30:59UTC9.876s. Original sender/tests unchanged.
  Driver `out/experiments/check-matched-stream-boundary.py 02` already finished;
  no background job. Full32GiB payload simulation stillNOT_RUN;408 Python tests
  PASS19.539s. Additional pinned source-only samloader-rs9d6cfeb/odin4_7c444740
  inspected, Git blobs/licences retained, NOT built/run/adopted. No source
  difference is a measured fix; do not change framing/RTS/ZLP/timeout speculatively.
  Storage event metadata: no matching disk/storahci/stornvme/Ntfs/UASPStor/
  USBHUB3/DriverFrameworks events; StorPort/USBSTOR queries UNAVAILABLE.
  Source volume USB/NTFS/Healthy/Online is not proof of no I/O fault.
  Actual cause remainsUNRESOLVED. Need private per-I/O-boundary/native exception
  diagnostics plus explicit recovery/restart decision BEFORE considering any
  further handset write. The recorder was implemented later for attempt03.
  Stock recovery inputs remain available; restoration was not attempted.
  Evidence: `docs/evidence/2026-12-04-partial-transfer-host-diagnosis.json`.
- STOP: ATTEMPT02 FAILED08:09:21UTC AFTER REAL USERDATA PAYLOAD:
  RootBytesAcknowledged=251658240 (240MiB,8*30MiB), PayloadWriteStarted=true.
  Additional unacknowledged next sequence UNKNOWN. Treat USERDATA as partially
  overwritten/unusable; no independent handset byte readback. BOOT NEVER STARTED,
  BootBytesAcknowledged0, RebootRequestedfalse. No PIT/BL/modem/NVEFS or driver
  action. NO automatic retry/resume/append, BOOT-only fallback, timeout relaxation,
  stock restore, new COM open or device query. No background job remains.
  Sender31cb... images/metadata remain frozen; private attempt02 intent + progress
  + stdout/stderr retained. Complete image hashes/current private identity/setup
  ACK gates PASSED; eight sequence ACKs are not complete-root or runtime success.
  Native IOException: I/O terminated due thread exit/application request.
  Intent08:07:09.901, first preflight record08:08:43.151,
  last ACK progress08:08:51.156, failure08:09:21.376:30.22s later, matching configured
  write30s interval but NOT proof of cause. Actual Win32 code NOT captured.
  Host supervisor7200/8400s budgets were NOT reached. No matching Kernel-Power/
  Power-Troubleshooter/Kernel-PnP System events in bounded failure-window queries.
  One host snapshot after failure:2 Download interfaces/1 modem/0 AndroidADB;
  enumeration is not working transfer proof. Owner later reports Download
  without errors at that checkpoint; no additional lock photos or device probes.
  Stock rollback inputs remain available; don't promise universal recovery or
  silently write BL/CP/CSC/PIT. Actual iOS runtime NOT RUN. Attempt03 above was
  separately authorized; the attempt01/02 driver was not reused.
  Evidence: `docs/evidence/2026-12-04-partial-userdata-transfer-failure.json`.
- Owner reconnected USB and said "Fatto". Host-only precheck now sees2 OK
  Download interfaces,1 OK modem,0 Odin processes; no diagnostic session sent.
  HISTORICAL COMPLETE-PAIR ATTEMPT02 LAUNCH (finished; see failure above):
  `python out/experiments/flash-complete-matched-pair.py 02`,
  shell `sh_24017c4d1001sqFK7cljpLLvrN`, PID9660, outer9000000ms.
  During the run, await notification, not polling or competing COM/ADB/Odin.
  At launch payload state/outcome was PENDING; final partial failure is above.
  Same frozen sender31cb... + file/hash/identity/
  measured-capability/sequence-ACK gates; source images locked and full-hashed
  before COM opening, fresh modem/contention check afterwards, DVIF timeout1s.
  Dedicated private `matched-pair-device-attempt-02`;01 remains unchanged.
  Complete root before BOOT, reboot only after both acknowledged, no auto retry.
  Final public-safe result will be
  `out/experiments/ios27-matched-pair-device-attempt-02/result.json`.
  Missing completion after UPLOAD_CALL_ENTERED is UNKNOWN; never assume no write.
- Earlier owner fresh Download report ("atto, siamo pronti per il flash?"):
  Readonly Windows precheck finds ZERO OK Download interfaces/modems, no Odin.
  One family diagnostic also finds ZERO OK Samsung USB interfaces, not an
  Android fallback. No COM open, device request, second full hash or batch02
  invocation occurred. Need existing USB data cable connected/reconnected with
  Download active, then owner notification. Do not retry the old binary session,
  broaden discovery, change drivers or ask for another photo/approval.
  Batch02 remains NOT RUN; all previous complete-pair/hash/identity gates stay.
- ACTUAL ATTEMPT01 ENDED03:02:41UTC, FAILED BEFORE ANY IMAGE UPLOAD:
  current DVIF timed out with no reply. BOTH complete accepted image hashes had
  already passed in readonly FileShare.Read handles; durable log contains only
  BOTH_COMPLETE_IMAGES_LOCKED_AND_HASHED_BEFORE_COM_OPEN. Root/BOOT ACK counts0,
  PayloadWriteStarted=false, senderStageNOT_INVOKED, RebootRequested=false.
  No PIT/BL/modem/NVEFS, driver change or image write; no background job remains.
  One postfailure Windows snapshot:2 Download interfaces,1 modem,0 Android/ADB;
  no port opened by snapshot. Suspect prior ended/no-reboot LOKE protocol state,
  NOT independently proven. Need OWNER to leave/reenter Download for fresh
  private DVIF identity response. DO NOT retry, send resume/handshake guesses,
  weaken/bypass identity guard, reopen Odin or ask for another lock-state photo.
  Actual script now supports explicit fresh batch02 ONLY after proven01 prewrite
  refusal; before any later invocation wait for owner fresh-Download action.
  It adds post-full-hash modem/contention revalidation, same frozen sender31cb...
  and complete-pair/hash/identity guards. DVIF read timeout1s stays within original
  unchanged1s helper ceiling. Batch01 intent/logs/receipt untouched.
  Next after owner action: `python out/experiments/flash-complete-matched-pair.py 02`,
  outer tool9000000ms, no other device operation; await notification, never poll.
  Checkpoint evidence: `docs/evidence/2026-12-04-matched-pair-prewrite-refusal.json`.
  Pending repo changes are only status/evidence documentation. Source/control
  local commits e4d9c6c/82f2e3b preserved; original source bits unchanged.
- FIRST ACTUAL COMPLETE-PAIR DEVICE ATTEMPT LAUNCHED via
  `python out/experiments/flash-complete-matched-pair.py`.
  Background shell `sh_23effb729001muhOLOa5zlzFVL`, PID6152, outer9000000ms.
  WAIT FOR COMPLETION NOTIFICATION. DO NOT POLL, restart, open Odin/ADB/COM,
  send another diagnostic or start a competing device operation.
  Outcome is PENDING/UNKNOWN, NOT a flash success. Sender31cb6b8c... frozen,
  current tests40c3d35b...; actual-source/control/file-share pins checked first.
  Private `matched-pair-device-attempt-01/intent.private.json` is exclusive;
  root/BOOT full-hash+read-share lock BEFORE COM opening, current DVIF private
  UN/DID bind, exact measured0x28000/setup ACKs BEFORE image payload.
  Then all34359738368 USERDATA bytes before23552800 BOOT bytes; every sequence
  ACK and durable progress checked, no sparse/zero skip, no automatic retry.
  Core only requests reboot after BOTH images and session-end ACK.
  Private `acknowledged-progress.private.jsonl` and final stdout/stderr/receipt
  remain private; do not read progress repeatedly while running.
  Public result on completion:
  `out/experiments/ios27-matched-pair-device-attempt-01/result.json`.
  An interrupted attempt after UPLOAD_CALL_ENTERED is UNKNOWN unless native
  evidence proves otherwise. Never rerun/reuse its directory or assume no write
  from missing output. No PIT/BL/modem/NVEFS/repartition or driver action.
  Latest408 Python regressions PASS19.260s. New source/control commits:
  `e4d9c6c` (control-only session), `82f2e3b` (fixed raw sender/controls).
  They are local commits, not pushed yet; do not publish binary/private logs.
  First actual device runtime still NOT OBSERVED. Previous entries are history.
- Direct control session02 SUCCESS02:36:23UTC, same private DVIF UN/DID rebound
  without export; measured capability0x00028000 (163840), no64-bit declaration in
  original variant3-only helper. Session ended cleanly without reboot. No PIT/
  file transfer. Owned empty Odin02 CLOSED. Session01 render parser failure is
  retained; no execution there. Fixed single-pass token render + parse precheck.
  New original `scripts/odin-matched-stream.cs` source31cb6b8c... and
  `tests/odin_matched_stream_test.cs` current40c3d35b... PASS real-body transcript/
  both-source hashes/zero blocks/tails/response/progress failure and two mutations
  (wrong ROOT partition and missing hash). Native32GiB full payload NOT RUN,
  but64bit total and1093 sequence arithmetic PASS. Real locked readonly Windows
  FileStreams + actual durable PS delegate PASS02:51:59UTC; fixtures unchanged.
  Core admits only measured0x28000, requires1MiB/legacy-reset/64bit-total ACKs,
  USERDATA31 completely before BOOT14; no PIT/BL/modem/NVEFS, no automatic retry;
  reboot separately gated after both full images and session-end ACK.
  Reviewed actual driver `out/experiments/flash-complete-matched-pair.py` READY,
  NOT RUN at this checkpoint. It binds exact accepted root/BOOT receipts and
  immutable source pins, opens both `FileShare.Read`/readonly handles, full-hashes
  them before COM opening, rebinds private DVIF identity and writes durable intent/
  sequence progress. Exclusive private `matched-pair-device-attempt-01` must never
  be rerun/reused after an unknown hardware outcome. Use outer tool timeout
  >8400s child (e.g.9000000ms), not120s. Transfer core bound7200s; root32GiB+BOOT
 23552800 bytes; request test reboot only after both acknowledged.
  Evidence: `docs/evidence/2026-12-04-direct-odin-transport-controls.json`.
- Archive batch02 ended FAILED02:25:48UTC: `ustar_compressed_member_limit`.
  Full compressed root exceeds standard USTAR8GiB member limit. No complete
  archive/acceptance/readback exists, no handset access; retain both partials.
  NO background worker remains. Do not retry compression, relax TAR size guards,
  truncate root, skip zeros or load the incomplete TAR into Odin.
  Investigating direct raw Odin protocol on existing Samsung serial driver.
  New `scripts/odin-session.cs` + `tests/odin_session_test.cs` host RED/GREEN/
  reboot mutation PASS02:32:48UTC, sourceae8099cd..., test4f26fba0....
  Control-only fixed handshake/setup/no-reboot-end API, NO PIT/file-transfer.
  Only variant3 negotiates1MiB and declares complete34383291168 bytes as64-bit.
  Actual reviewed `out/experiments/negotiate-direct-odin-session.py` ready for
  one current private DVIF identity rebind + control session, NOT RUN at this
  checkpoint. It closes only owned empty Odin02 after WM_GETTEXT/log checks.
  Refuse malformed/changed target or unknown negotiation; no storage-write API.
  Pinned Heimdall BridgeManager source retained under
  `out/experiments/odin-raw-source-01`, hash3793c699..., not built/run.
  Old Heimdall SendFile uses32-bit fileSize; DO NOT reuse it for32GiB. Serial
  reference's setup packet has64-bit total bytes, but upload is still UNVERIFIED.
- User reaffirmed "procedi e vediamo come va": continue complete-package flash/
  actual test with prior constraints, no extra confirmations or live PIT step.
  New original `scripts/odin-root-archive.py` + explicit Linux control
  `tests/odin_root_archive_control.py` PASS5 native tests, missing-body RED and
  source-hash-guard mutation; source0ad28e3f..., testc01b9815....
  Existing liblz4 1.9.4; source/API pin5ff839680134437dbf4678f3d0c7b371d84f4964.
  Stock frame: independent1MiB/content-size64/content-checksum, fixed userdata.img.lz4,
  standard USTAR max8589934591 compressed bytes; no GNU/PAX or skipped raw zeros.
  Public header/format/BSD notices retained in ignored
  `out/experiments/odin-root-archive-source-01`. Windows408 regressions PASS26.848s.
  Actual archive batch01 FAILED due mistaken outer tool120s timeout, not a
  root/hash refusal. Private1326537447-byte partial retained, no accepted archive
  or native completion receipt. Adoption attempt FAILED because first diagnostic
  matched itself; corrected self-excluding snapshot proves ZERO native workers.
  Do not reuse01 partial or rerun that adoption script.
  Corrected `out/experiments/package-complete-root-odin.py 02` is NOW IN BACKGROUND,
  shell `sh_23ed15623001VRoCnGSUodgF8H`, outer timeout4000000ms, same native3600s.
  Wait for completion notification; DO NOT poll or start duplicate compression.
  It writes only new private `root-odin-package-02`, max8GiB compressed member,
  no extra32GiB raw copy. Requires entire input hash, reopened full32GiB decode/
  SHA256 including zeros, unchanged source identities and complete archive hash
  before `complete-NOT-FLASH-CLEARED/userdata.tar`. If USTAR cap refuses, preserve
  failure; do not silently switch formats or call an incomplete archive accepted.
  Owned existing Odin has been REOPENED; current owned PID receipt is
  `odin-transport-readiness-01/launched-process-02.private.json` (old one is stale).
  Identical informational warning dismissed only; Options tab currently selected.
  Re-Partition/Flash Lock/Nand Erase all0; Auto Reboot/F.ResetTime remain1 defaults.
  All firmware fields still empty, no Start/partition write. Only load full matched
  pair after actual root archive success, then verify exact fields/unsafe options
  and current Download recognition before conditionally authorized complete flash.
  Existing matched BOOT TAR at `matched-boot-01/matched-BOOT-only.NOT-FLASH-CLEARED.tar`
  SHA25606c566528ca848c9081726dea092a9325a09d7d92d37a710df1566c303f9b9bc.
  Do not Start with BOOT alone, load stock CSC/BL/PIT, change drivers or repartition.
  Latest host evidence: `docs/evidence/2026-12-04-root-archive-host-control.json`.
- Latest owner steering: USE RETAINED STOCK PIT; do NOT run
  `out/experiments/read-live-pit.py` or add further PIT-only device tests. Owner states
  layout remains original stock. Existing hash-matched6224-byte PIT maps
  BOOT14/boot.img and USERDATA31/userdata.img; prior live aliases sda14/sda31 and
  capacities57671680/119126622208 match and both complete components fit.
  Raw start offsets remain unmeasured, not PASS; target existing partitions only,
  no absolute-offset/PIT/repartition/BL/modem/NV/EFS writes. No archive re-audit.
  Second owner screen: SM-G975F, FRP OFF, OEM OFF(U), Secure Download Enabled.
  Owner explicitly reports KG OFF; not independently read, no more photos needed.
  DVIF live02 SUCCESS01:37:20UTC: own verified empty Odin closed, unique existing
  Samsung modem, one fixed4-byte request,173 private response bytes. No session/
  upload/reboot. Strict projection SUCCESS01:41:55UTC: SM-G975F/SAMSUNG/
  G975FXXUHHXJ1/profile0002;11 malformed/mismatch controls PASS; identifiers private.
  Failed live01 retained. Owned staged Odin is CLOSED, not still running.
  New PIT CSharp host RED/GREEN/reboot mutation PASS01:48:56UTC, but DEVICE
  EXECUTION NOT RUN/OWNER DEFERRED. Preserve prototype/tests, no further work.
  Full408 Python regressions completed PASS27.336s; no background shell remains.
  Essential remaining task: supported COMPLETE32GiB root+matched BOOT transfer
  using existing software/driver; do not invent root TAR, skip raw zero ranges or
  flash only BOOT. Stock/Odin recovery inputs reused, restoration not write-tested.
  No partition write/iOS runtime. Latest evidence:
  `docs/evidence/2026-12-04-stock-pit-selection-and-download-info.json`.
- Earlier execution entries below are historical and superseded where noted.
- Owner supplied actual Download screen; lock fields not visible. Barcode/DID
  NOT transcribed, saved to Git or published. Host refresh showed2 expected
  PID685D interfaces; owned Odin showed1 COM label/Added!! and no SetupConnection.
  Cross-process WM_GETTEXT confirms all5 firmware fields empty; never Start.
  Pinned public serial-reference `Alephgsm/SharpOdinClient` at
  `b5faccff3d325185edd9b0e609d20f692a1b675f` in ignored
  `out/experiments/odin-readonly-source-01`, GPL3 notice retained, not run/built.
  Original `scripts/odin-dvif.cs` + `tests/odin_dvif_test.cs` host RED/GREEN/
  command-mutation controls PASS, no COM access. Exact4-byte stateless request,
  8192-byte/64-read/5-second bounds; no session/PIT/write/reboot API.
  Actual reviewed `out/experiments/probe-stateless-dvif.py` FAILED01:29:54UTC at
  `unique_existing_Samsung_modem_refused`, BEFORE owned Odin close, COM creation/
  opening or capture invocation. No DVIF sent. Fresh Windows snapshot now shows
  5 Android/ADB-family interfaces, none Download PID685D; no agent mode command.
  Do not diagnose this as a reason to weaken discovery or send to an Android
  modem. Need handset left in Download+USB for the next bounded read.
  Failed private `dvif-live-01` retained. No raw DVIF/PIT exists, locks/layout
  still unverified, no flash. Owned Odin was not closed by this wrapper.
  New CSharp/helper/evidence changes are currently UNCOMMITTED; full408 Python
  regression rerun in background, wait for notification rather than polling.
  Latest evidence: `docs/evidence/2026-12-04-stateless-dvif-control-and-refusal.json`.
- Offline matched pair is COMPLETE; only actual handset/transport gates remain.
  Existing owner Odin now opens asInvoker from unchanged private binaries/config;
  startup informational warning only dismissed, no account removal/licence action.
  All5 BL/AP/CP/CSC/USERDATA file fields verified empty; Start never pressed.
  The364-control main-UI shape refused300; narrower24-control query kept the cap.
  Raw UI/logs stay in private `odin-transport-readiness-01`; the owned GUI remains
  open, its PID in `launched-process.private.json`. No background shell job remains.
  Do not call UI availability a working flash/recovery transport or lock check.
  Next indispensable owner action: Download/Odin screen's PRODUCT NAME, OEM LOCK,
  FRP LOCK and KG/RMM STATE, with identifiers omitted/redacted. Then continue
  necessary live raw layout and actual transport/format checks, no Start yet.
  Do not repeat stock audits, previous denied Android probes, or flash BOOT alone.
  Latest evidence: `docs/evidence/2026-12-04-odin-interface-readiness.json`.
- Matched ROOT SUCCESS01:03:03UTC, fresh `root-matched-bootstrap-01/complete/`.
  Image `iOS27-matched-diagnostic-root-NOT-FLASH-CLEARED.img`,34359738368 bytes,
  SHA256 `d975c29ad1fd20b407f3c840c5fa71892a53095978da04b5696d2b0c239914c8`.
  Clone/preinstall686.03s, full raw/delta99.58s, fsck35.52s, native27.33s.
  Exactly5 additions and all original485862 ranges/5275 chains/full bitmap/
  journal PASS; base and all source identities unchanged. Paired collector then
  passed real mismatched-kernel/pre-output refusal and actual positive closure.
  Private `matched-component-set-01/complete-NOT-FLASH-CLEARED/` now contains
  same-file `boot.img`, `userdata.img`, `matched-components.private.json`.
  BOOT23552800 bytes SHA256 `caff165bfeaa55242a9bc1ab45b387255ce821ea63bbc675392ee68308d3f795`.
  No extra32GiB copy, root rehash, binary upload or unverified Odin root TAR.
  Evidence: `docs/evidence/2026-12-04-{matched-root-accepted,matched-component-set}.json`.
  Base acceptance already committed/pushed in `01ab9dc`.
  Only host UI readiness is now running in background through
  `inspect-existing-odin-ui.py`: owner-existing Odin/dlls/ini copied unchanged
  into private `odin-transport-readiness-01`, launch asInvoker, inspect only its
  PID's controls. No file load, Start, mode change, elevation or driver change.
  Wait for notification, not polling. Odin component pin681ca9899151...
  Raw layout starts, Download lock states and actual restoration/flash transport
  still block all phone writes. Keep stock/Odin inputs, no archive re-audit.
- Complete base root ACCEPTED00:45:25UTC via `accept-native-root-readonly.py`.
  Full raw reconciliation87.48s, fsck38.95s, native37.09s; all485862 ranges,
  5275 chains,229736 files, source metadata, bitmap and full journal PASS.
  Complete32GiB hash `eada37269f729af17d9dc4a2add3854f7dd40b185a9f924c628d0f9e036492e1`.
  Accepted private paths:
  `root-native-validation-03/complete/{iOS27-native-root-NOT-FLASH-CLEARED.img,native-cnids.bin}`;
  map SHA256 `5145a7f7045a7e225e7754dde2e1561a426be3cf922cba9c1ea24f76c92eacc7`.
  Original failed02 receipt/image and first corrupted partial retained unchanged;
  no writer rerun. Actual `install-matched-root-bootstrap.py` is now RUNNING in
  background, fresh `root-matched-bootstrap-01`, not accepted. Wait, never poll.
  Evidence: `docs/evidence/2026-12-04-native-root-accepted.json`.
  Verifier repair already committed/pushed in `6754fae`;408 Python tests PASS.
  Still no handset write; raw layout/Download locks/available transport gates open.
  Prepared private `collect-matched-components.py` is NOT RUN and requires actual
  matched-root success. It binds root/helper/job/cache/kernel to the inspected
  real BOOT/embedded loader, then collects private hardlink aliases plus a
  NOT-FLASH-CLEARED manifest without another32GiB copy or an unverified Odin
  root archive. Its next negative control should refuse a mismatched kernel
  expectation before output creation, then run the unchanged recipe on success.
- Array-verifier validation SUCCESS00:38:37UTC: all11 old/new inert decisions/
  stdout/stderr identical; same60s instrumenter completes whole32GiB root in
  40.53s, ten large reallocations/25141248 requested bytes/0.01364s realloc.
  Complete root hash still `eada37269f729af17d9dc4a2add3854f7dd40b185a9f924c628d0f9e036492e1`.
  Actual `accept-native-root-readonly.py` is now RUNNING in background, new
  `root-native-validation-03`, using original raw verifier and unchanged900s
  fsck/native budgets; wait for its result, never poll. No root image write,
  repeated population, accepted base or bootstrap install yet.
  On SUCCESS run already reviewed `install-matched-root-bootstrap.py`, now bound
  to accepted validation03 paths/receipt and standalone new verifier. Keep02
  timeout receipt and all completed image bytes unchanged.
  Evidence: `docs/evidence/2026-12-04-hfs-verifier-array-repair.json`.
- Exact verifier profile confirms the vector bottleneck: last sample86,016
  large reallocations/90,897,924,096 requested bytes,50.99s in realloc versus5.54s
  pread; same image SHA256 before/after
  `eada37269f729af17d9dc4a2add3854f7dd40b185a9f924c628d0f9e036492e1`.
  New original array helper + exact-source transformer are implemented after
  native/Python RED.750000-item/error controls and capacity-guard mutation PASS;
  4 focused /408 full Python tests PASS. Fresh standalone verifier builds with
  unchanged predicates/strings/ownership/fatal sanitizers; SHA256
  `885a624c99f5e50d9b6d3901d67fd8ad70bd3d38e04de1b4bbc6e9b9be741741`.
  `out/experiments/validate-hfs-verifier-array.py` is now in background:11 inert
  original-versus-new cases and identical60s root timing, full image hash both
  ends. Wait for notification; no duplicate/poll.
  Reviewed `accept-native-root-readonly.py` is ready but NOT RUN; it requires
  those controls and a completed fixed timing run, then repeats full raw/fsck/
  native validation read-only and writes a NEW `root-native-validation-03`
  acceptance receipt/links. The failed02 receipt/image are never overwritten.
  Actual bootstrap recipe now points to that future accepted03 pair and the
  new checked standalone verifier, same900s bound. It still MUST NOT RUN before
  actual read-only acceptance. Public changes remain uncommitted at this point.
- Root population02 has now ENDED, status FAILED only at the final native
  read-only verifier's900s timeout/exit124 (00:20:49UTC). Writer exit0 in4783.66s:
  all517662 nodes,229736 files,25857 hardlink aliases and4670085748 RF bytes.
  Complete independent raw program/payload/metadata/bitmap/journal readback PASS
  in93.27s; readonly fsck PASS/appears OK in39.89s. No sanitizer output, but the
  final unchanged-hash acceptance/complete links were not reached. Retain the
  fully written second image; do NOT rerun population or preinstall yet.
  Bounded exact-source verifier allocation/I/O profiling is now in background
  via `out/experiments/profile-hfs-verifier.py`; wait for its notification.
  Source lead: catalog items reallocates by one record for each object.
  New array-helper/transform tests currently RED (helper/transform missing);
  no optimization is accepted or verifier predicate changed.
  Evidence: `docs/evidence/2026-12-04-root-population-verifier-timeout.json`.
- Minimal live refresh00:00UTC SUCCESS: stock/unlocked-orange target unchanged,
  BOOT alias`sda14` capacity57671680 and USERDATA`sda31`119126622208 via current
  by-name +kernel `/proc/partitions`. Matched BOOT independently fits;32GiB root
  fits USERDATA. No denied queries/archive audit repeated, no mode/driver change
  or phone write. Raw starts, Download lock states and working restoration
  transport still unverified. Evidence:
  `docs/evidence/2026-12-04-minimal-live-capacity-refresh.json`.
  Only the full root batch02 remains in background; wait for its result, never
  poll or accept partials. On SUCCESS, run reviewed
  `out/experiments/install-matched-root-bootstrap.py` for a new derivative and
  complete independent original-program/bitmap/journal plus five-owned-node
  reconciliation. Do not flash the already-built matched BOOT alone.
- Matched EFI03 SUCCESS; actual loader36864 bytes SHA256
  `e70f8edc9bd2690e92e5406f9226805f6ac76c1edbb2949808be138c9e81708d`,
  N104 DeviceTree unchanged, shared profile header314b1c812b1f..., BootSurvey
  unchanged. Two optional ignored PDB-copy errors retained; no new suppressions.
  FD reassembly03 SUCCESS via existing native tools and verified compiled
  components, not driver recompilation. Entire unchanged-loader4MiB control
  byte-identical to baseline; matched FD SHA256
  `feacab02fd957b0d3412df859c012e2c471827dd713819f0da598f69210c58a2`.
  All other inner FFS/outer Sec bodies and original inputs unchanged. First
  alignment/pre-relocation control and second six-header-byte refusal retained.
  Explicit matched inspector shares unchanged container predicates; old entry
  still refuses bootstrap-on.9 old/new tests, guard mutation,404 regressions PASS.
  Matched BOOT now built/read back:23552800 bytes SHA256
  `caff165bfeaa55242a9bc1ab45b387255ce821ea63bbc675392ee68308d3f795`.
  Private `matched-boot-01/packaged/boot.img` and
  `matched-boot-01/matched-BOOT-only.NOT-FLASH-CLEARED.tar` (23562240 bytes,
  SHA256 `06c566528ca848c9081726dea092a9325a09d7d92d37a710df1566c303f9b9bc`).
  Full base root02 is still in background, not accepted. Do not poll.
  Minimal read-only target/BOOT+USERDATA refresh subsequently succeeded; see
  latest entry above. Raw layout/Download lock/transport gates remain.
  No actual bootstrap root install or
  handset write has run. The prepared installer waits for successful base proof.
- Matched EFI source preparer `prepare-ios27-efi.py` now passes6 focused tests,
  source-digest guard mutation and400 Windows regressions. Keeps parent receipt,
  only switches exact profile guard/bootstrap plus unique diagnostic token,
  reuses identical N104 DeviceTree transform/header and leaves old EFI untouched.
  Actual fresh build is in background through `out/experiments/build-matched-efi.py`
  (`matched-efi-build-03`); wait for notification, not polling. Batch01 stopped
  before source preparation/compilation at the60-second full8132-entry Basecore
  Git-status check. No Git child remained;64 lstats measured0.209s. Retain01.
  Followup02 passed that entire predicate with300s/native timeout, then failed
  Windows Errno22 opening `lld-link`'s Linux symlink before source preparation.
  Followup03 keeps the same full predicate and hashes actual resolved ELF tools
  via WSL, with approved-root containment before/after; retain01/02. No skipped
  validation or modified Basecore inputs. It reuses the
  accepted old BaseTools/LLVM read-only with new output/Conf, not fresh downloads.
  Root population batch02 remains in background. Ready reviewed private
  `out/experiments/install-matched-root-bootstrap.py` must NOT run until the
  base root reports `COMPLETE_NATIVE_iOS27_ROOT_INDEPENDENTLY_READ_BACK`; it
  creates a new32GiB derivative, binds the actual received helper/kernel pins,
  installs only five owned records and retains full original raw reconciliation,
  bitmap/journal checks and unchanged-hash readonly fsck/verifier.
- Essential native bootstrap installer/driver are now verified on inert images:
  7 cases, independent raw nodes/threads/metadata/payload/JIB/journal/fsck/verifier,
  driver whole-image identity and wrong-hash/existing-output refusals PASS;
  ownership-guard mutation detected. Header SHA256
  `910165078d69a7a70dd08d688051648ec2e8d1b8396fe148ffe190821ceb19f9`.
  Private actual driver `hfs-bootstrap-copy-build-01/bootstrap-copy` SHA256
  `da02b1ed5cff7481625f095ac0f5a8e93b13c706d58ffc1f7e09593832d01257`.
  `out/experiments/verify-bootstrap-root.py` separately passes exact five-owned-node
  delta readback/refusal; its complete-root path retains original raw predicates
  and only adds those already checked IDs to the expected set. Original verifier
  is untouched, including the still-running base-root job's reader.
  Ready to prepare actual preinstallation runner once base-root success arrives.
  Do not repeat exports, accept a failed prefix or mutate the accepted base.
  Evidence: `docs/evidence/2026-12-03-hfs-bootstrap-install-control.json`.
- Run47221638272 completed SUCCESS. Actual matched kernel/helper now received
  and independently checked locally, including real ten-segment EFI parsing
  under fatal ASan/UBSan/LSan. Kernel18979296 bytes SHA256
  `9414ecef6644b8c77674b173f58fa7fa3f5d1870b2dabd2b4ba2b40d2f5cfcf9`;
  helper69200 bytes SHA256
  `70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e`.
  Accepted private paths are under `matched-kernel-helper-receipt-01/received/complete`.
  Only the new ciphertext artifact was deleted after both authentication/parser
  checks, DELETE204 then GET404; no identity or Apple cache upload. Evidence:
  `docs/evidence/2026-12-03-matched-root-components-received.json`.
  Full root batch02 remains active; do not poll or accept it before notification.
  Essential fixed-path installer `hfs-bootstrap.h` and actual-library control
  are new/uncommitted;7 native cases PASS, independent raw/fsck/verifier PASS.
  Initial independent check incorrectly required reserved root folder-count
  bytes to increment despite absent kHFSHasFolderCountMask; that failure stays,
  and corrected readback-only batch02 reuses the seven successful native cases.
  Ownership guard mutation detected; full Windows suite394 PASS. Native driver
  compilation in background; no actual root preinstallation has run.
- Actual matched build/delivery run47221638272 was dispatched on source
  `c8d7a37ff66747c50bba02d4c965a4c78917902a`, with the existing public recipient
  only. Background watch is active; wait for its completion notification, do not
  poll or dispatch a duplicate. Dispatch proof:
  `out/experiments/ios27-root-native-delivery-01/dispatch.json`.
  Full root batch02 also remains active in background; no completion accepted.
  New separate strict `ios27-root-transfer.py` keeps the old transfer untouched.
  Seven focused /394 full Windows tests PASS; real local age fixture roundtrip
  and late helper tamper PASS (131072 unaccepted partial bytes, neither component
  published). Helper-metadata guard mutation is detected in memory. Evidence:
  `docs/evidence/2026-12-03-matched-component-transfer-control.json`.
  Next after successful native notification: verify source/run/report, receive
  exactly the two ciphertexts into private storage, authenticate/check both and
  run real local EFI parser before accepting components or deleting that artifact.
- Matched source profile and read-only VFS adapter are now published in `6ba24dc`;
  actual-body host controls are PASS, not actual XNU. The new producer/workflow
  retain the guarded builder and original age tooling, encrypt only kernel plus
  original diagnostic, and upload exactly their two ciphertext paths. No Apple
  cache upload or old-profile/workflow change. Full Windows suite387 and lint
  pass; actual native dispatch/receipt and strict two-file receiver are next.
  HFS repair is published in `6cc3acf`; full root batch02 remains in background.
- Latest owner steering again requests HFS correction and complete root after
  briefly pausing that work. Extra native diagnostic remains deferred/NOT RUN;
  no sanitizer or complete-root acceptance gate is removed. Focus root + BOOT,
  reuse matching stock/Odin inputs without another archive audit; no BL/PIT/
  repartition/modem/NV/EFS write and no guarantee of permanent Download mode.
  New exact-source `prepare-hfs-btree-maps.py` repairs allocator map-local return
  and related mark/free offsets, preserving all other functions/archive members,
  previous endian fix, source/licences and failed images. Native library
  `hfs-btree-maps-fixed-01/libhfs.a` SHA256
  `2fb29c67c769458b07c225cb3e274c05e18844e6ede9c01619100b3b67a647f5`.
  Native writer build-04 SHA256
  `01a1e59bd812e1d86e094c5475dd0e53e09f8aa199aea31e12ca6a242534d1f9`.
  Existing five combined controls PASS in `hfs-root-writer-control-03` with
  whole-image hashes identical to old direct writer, all independent/fsck checks
  and all ten refusals intact. Evidence:
  `docs/evidence/2026-12-03-hfs-btree-map-repair.json`.
  Fresh full root `root-native-population-02` is RUNNING, timeout7200s; review
  final background result, never reuse failed batch01. Actual large-tree proof
  remains pending. Private runner now explicitly selects build04/control03.
  Full Windows working-tree suite387 PASS; new root-delivery workflow lint PASS.
  Matched root helper/kernel producer now implemented with exact two-ciphertext
  upload paths; not dispatched yet. Earlier draft missing-module note is
  superseded. Preserve old workflows and the original single-kernel transfer.
- Actual `root-native-population-01` FAILED after2620.08s/exit1, last printed
  checkpoint270000 nodes. Fatal ASan: updateCatalog line653 reads512 bytes as a
  thread from an88-byte folder allocation; its search is unchecked for exactness
  and record type. Partial/logs retained, no `complete`, no full readback ran.
  Evidence: `docs/evidence/2026-12-03-root-native-population-refusal-01.json`.
  STOP further feature implementation until this root blocker is diagnosed.
  Strong source lead: private library `btree.c:findFree` resets byteNumber on
  each map node but returns that LOCAL index, not the global node index.
  At4096-byte nodes the first bitmap covers30720 nodes; second-map allocations
  can overwrite earlier live nodes. Need minimal native RED, a fresh exact-
  source derivative retaining endian fix/licences, scalar/map error controls,
  unchanged small native image controls, then a fresh complete-root batch.
  Inspect related markUsed/removeNode global-versus-local bookkeeping rather
  than merely hiding the unchecked catalog cast. Do not retry unchanged, reuse
  this partial, lower metadata reserves or disable sanitizers.
  No background jobs remain active.
  Independent matched-profile work is uncommitted: `prepare-ios27-root.py`,
  `b2l-ios27-root-bootstrap.h`, `ios27-root-build.py` and new tests. Actual VFS
  adapter body passes native real-file/host-boundary-double controls and link-
  count-narrowing mutation (`bootstrap27-vfs-{build-02,control-01}`), not XNU.
  Eleven root-preparer / three root-build tests pass. Actual three source
  transforms and matched extension/CD pin predicates pass with every original
  detached function body byte unchanged; old sources and migration helper kept.
  `tests/test_ios27_root_delivery.py` was drafted for the next encrypted-pair
  producer; its implementation/workflow DO NOT EXIST yet, so the full new
  working-tree suite has NOT been run/accepted. Do not drop that pending test.
  Last committed/pushed checkpoint is `b23c754`.
- Matched-bootstrap input/core slice now passes: four actual cache/signature
  values selected from the existing accepted program/store, 2,653,467 bytes,
  no APFS query/export or whole content rehash. Actual source launch cache is
  unchanged 2,534,094 bytes / 86,930 objects / 732 daemons.
  Original `ios27-bootstrap-cache.py` preserves every source entry and exact
  handoff length, adds only the read-only diagnostic job (733 daemons), and
  passes six Windows/WSL tests plus a detected job mutation.
  Accepted private pair `root-bootstrap-cache-01/complete/{diagnostic-cache.plist,diagnostic-job.plist}`.
  Cache SHA256 `ec0c259f4ab010b662efac29a6bde7902b13a6164af9db21987a4fbd65631670`,
  job761 bytes SHA256 `38222fb2f034d6cac65135c7c001823953e045e599a54edd676f41d7f78c62c9`.
  New bounded read-only `b2l-bootstrap27-core.h` passes native real-file/error/
  metadata-fixture controls and digest mutation using the unchanged pinned
  CacheSha provider. No XNU VFS adapter/profile/build or bootstrap enablement yet.
  Build-01 failed because historical upstream port .git lacks refs and Git fell
  through to parent repo. Reused the clean pinned port already present at
  `ios27-geometry-source-01/inputs-attempt-02/port`, with explicit repo-root/HEAD
  guard; build-02 genuine missing-header RED, build-03 GREEN, control-01 PASS.
  Actual extension data remains98192 bytes, SHA256
  `0156ba24e4a16f82d56d57f1bcc0554ee2f6b6adb5fe689fe4024d0c74c87cdd`.
  Its actual980-byte SHA256 CodeDirectory has24 slots, codeLimit98192/pageShift12,
  SHA256 `c0b7e06ef5aca0ba94c9b2d97f8a84ea77c2815744770fd5f982778555ee082f`.
  Old size guards fit, but old exact digests DO NOT. Matched profile must address
  these explicitly without changing old profiles or claiming signature trust.
  Evidence: `docs/evidence/2026-12-03-ios27-bootstrap-inputs.json`.
  Windows suite366 PASS; WSL focused6 PASS. Root population remains in background.
  Proposed matched route in SPEC uses preinstalled hash-bound helper/job/cache
  and existing opt-in handoff, avoiding any Apple cache cloud upload; compile
  helper with kernel and deliver only the two small encrypted outputs through
  the established age/private-PC-identity route. This is not yet implemented.
- Host I/O blocker resolved for the formatter: bounded sixteen-page/one-MiB
  writeback cache passes actual LRU/boundary/error controls and lost-writeback
  mutation. Five combined native cached images are byte-identical to prior
  direct images; full raw/fsck/verifier and all ten refusals hold.
  Three paired 100-directory programs: direct/cached medians 8.928/1.010s,
  8.84x speedup, all six complete hashes identical; fatal sanitizers unchanged.
  Native writer build-03 SHA256
  `30244ddc19851f3684993c3bcce330e05a9d468d1ea2619036afcda5aa6a2fe0`.
  Formatter adapter build-03 is bound to the exact owned image and preserves
  real fortification; wrong binding and lost writes refuse. Evidence:
  `docs/evidence/2026-12-03-hfs-image-cache.json`. Windows suite remains360 PASS.
  Fresh full template `root-native-template-02` now PASS: actual 32GiB, 512MiB
  cat/attr, 32MiB extents, complete initialized 16MiB journal/JIB and unchanged-
  hash read-only fsck/verifier. Format36.58s, prior timeout retained.
  Accepted `root-native-template-02/complete/EMPTY-initialized-root-template.img`,
  SHA256 `602ae1e7e13699cf3ffcec75d1709fa496f1bd73c88fe13346143c41eedf864a`.
  Evidence: `docs/evidence/2026-12-03-root-native-template.json`.
  Actual complete-root population is RUNNING in fresh `root-native-population-01`
  through reviewed `out/experiments/populate-native-root.py`, using the accepted
  program and five existing stores, no repeated exports. Native timeout7200s;
  root remains unaccepted until full independent readback/fsck/journal checks.
  Private verifier preserves predicates but uses sets for attribute-ID and
  chain membership, avoiding billions of redundant linear scans at full size.
  Continue independent matched bootstrap/kernel/helper/loader/FD/BOOT work;
  live layout/locks/restoration still block any handset partition write.
- Native root executor now PASS on six actual 64-MiB inert programs: combined
  paths/threads/metadata/data/RF/inactive attrs, cross-component IDs, generated
  directory policy, empty data, >one-MiB payloads and largest 2,065-byte tag split.
  Complete independent raw readback includes all payloads, native chains,
  nonoverlapping extents, full allocation bitmap and parent/volume counters.
  All six read-only fsck/verifier checks pass with unchanged image hashes.
  Ten malformed/digest refusals and existing-output refusal hold. Preallocation
  guard refuses before mutation and its weakening mutation is detected.
  Native build `hfs-root-writer-build-02`, binary SHA256
  `525d3fd0c835851454e5170400995cc94b5fea8e02a990d19c89f8cda2a7d8ee`.
  Evidence: `docs/evidence/2026-12-03-hfs-root-writer.json`.
  Full 32-GiB template attempt `root-native-template-01` FAILED at formatter
  timeout 300s/exit124; no journal init or full population ran. Retain the
  partial/logs; do not retry unchanged or weaken metadata capacity requirements.
  No-create `root-formatter-plan-01` refused unsupported `-I`; plan-02 using
  supported `-c` verifies 512-MiB cat/attr, 32-MiB extents and 16-MiB journal.
  Fixed root-journal header helper passes four tests; Windows suite now360.
  WSL native virtual free space is NOT backed by enough C: free capacity (~8.7GB).
  Direct D: small I/O is a measured bottleneck (360-directory upper timing ~39.6s).
  Next: bounded original regular-file writeback I/O batching, instrumented
  before/after controls, then fresh template/root population without a root
  filesystem move, new mount, paid service, old partial reuse or phone write.
  No background job remains active.
- Owner requests continuous progress through flash without milestone stops;
  preserve all complete-package/live-layout/restoration gates and no-spend rules.
  Complete native program now compiled and independently reconciled against
  every plan/stat/value/time row: 517,662 nodes, 491,798 source inodes, 485,862
  ranges, 256,126 raw attrs, 5,275 hardlink groups / 25,857 aliases.
  Program 76,004,859 bytes, SHA256
  `a57808faf5688e33ba9a7f715858918ecfc7290dc3946e20cb2c07777b567a63`.
  Accepted private pair: `root-native-program-01/complete/{program.bin,inputs.private.json}`.
  Compiler SHA256 `f40ed5edecf4b5a4cb730e8de51bcd80bc631b0706e051e0f668a4ec2553016b`.
  Explicit decoded/native-fork/inactive-attr policy keeps source BSD flags and
  clears only runtime compression bit; generated Cryptexes inherits measured
  OS parent metadata, explicitly not an APFS record. All seconds match the
  accepted exact-sidecar projection. Original sources/blob identities unchanged;
  no repeated payload export/whole blob hash/APFS query/HFS or phone write.
  Evidence: `docs/evidence/2026-12-03-hfs-root-program.json`; 8 focused tests and
  compression-bit mutation pass; 356 Windows / 356 WSL regressions pass.
  No background job remains active. Next: actual native program execution into
  a fresh owned root image, full catalog/payload readback/root-sized journal,
  matched bootstrap/kernel/loader/FD/BOOT and all live layout/locks/restore gates.
- Native source-attribute layer PASS: 14 actual-library cases, five positive
  64-MiB images, exact native/raw value readback and all five read-only fsck/
  verifier checks. Raw decmpfs and symlink values use explicit inert project
  names, not original runtime xattr names; original names/flags remain in source
  sidecars. No compression enabled, no type-14 codec support claimed.
  Source/hash/type/decoded-length/type-9/symlink-byte/inline-capacity guards hold;
  only native has-attributes catalog flag changes. Both physical forks, source
  metadata, hardlink fields/threads/JIB/journal stay unchanged.
  Accepted private images: `hfs-source-attrs-control-01/complete/`.
  Evidence: `docs/evidence/2026-12-03-hfs-inactive-source-attributes.json`.
  Type-9 marker mutation detected; 348 Windows regressions pass. No redundant
  full WSL Python repeat. No background job remains active.
  Next is complete-root index/metadata joining and compact driver input, explicit
  generated-parent policy, then actual root writing/journal/matched boot/restore.
- Essential native ResourceFork bridge now PASS: independent raw catalog/
  physical bytes, actual write/reopen/both hardlink paths and read-only fsck/
  verifier agree for a 2,097,183-byte generated raw value. Full ordinary data,
  non-resource metadata, hardlink chain, threads, fixture/JIB/journal unchanged.
  Separate 512-MiB/value / 8-GiB aggregate / one-MiB-buffer profile; all exact/
  next limits checked as geometry, not claimed as huge native writes. Started
  scan errors poison the aggregate; wrong-hash and sink partials not accepted.
  Build-01 unused-header error retained, build-02 missing-API RED, build-03 GREEN.
  Accepted private image: `hfs-resource-fork-control-01/complete/INERT-native-resource.img`;
  SHA256 `0c1723be9c95d6bdc6ec320b8fca1b4858858e717f208063f0cb0d6cda098fa5`.
  Evidence: `docs/evidence/2026-12-03-hfs-resource-fork-integration.json`.
  Failure-poisoning mutation detected; 348 Windows regressions pass. No full WSL
  Python repeat for this native-only slice. No background job remains active.
  Actual iOS root, whole-root driver, inactive decmpfs/raw-xattr policy, generated
  Cryptexes metadata, root-sized journal and matched boot/restore still pending.
- Active essential namespace step: original `hfs-nodes.{c,h}` now constructs
  directories/files/symlinks and modern native file-hardlink chains directly
  from explicit metadata/CNIDs. RED missing API reproduced; build-02 compiled.
  The first native control passed its own write/reopen/read, but the independent
  raw readback FAILED: first-link 23 is stored as BE 385875968 / LE 23.
  Pinned `hfs/catalog.c:flipCatalogFile` omits `reserved1` byte conversion.
  Failed `hfs-nodes-control-01` image/receipt are retained and unaccepted.
  Exact base catalog SHA256:
  `160f5e01a3d4a0a3de509e96b3e57c9716e44627278c179ce465a43886fc5c11`.
  The original transformer `prepare-hfs-catalog-links.py` adds only that swap
  in a fresh private one-member library derivative; two refusal tests pass.
  Derivative `hfs-catalog-links-fixed-01` now built and all other archive members
  are byte-identical. Fixed catalog SHA256:
  `6cc7da851ddef7d3096ef98b4bb8809686bd0b532dbe0933fbb0ab020f8808ff`;
  new library SHA256:
  `fdf572ee7ad04c93bef0d2f7c932985706adb8ea0f5ab7f46ede06bc33d470c4`.
  Build-03 links that exact derivative; unchanged original native control and
  complete independent raw readback now PASS in fresh `hfs-nodes-control-02`.
  All 8 nodes/threads, source-visible metadata, kernel-required stub dates,
  first/prev/next IDs/counts, shared payload, symlink, parent/volume counts match.
  Read-only fsck/verifier pass with unchanged image/JIB/journal/original fixture.
  Accepted private control: `hfs-nodes-control-02/complete/INERT-native-nodes.img`;
  image SHA256 `c74b49d3e7460567b6c1ead7fddaab1549ddc6ac2573366f069326c64647b284`.
  Evidence: `docs/evidence/2026-12-03-hfs-native-namespace.json`.
  No full iOS root or flash result. Next: compact complete-root input/driver,
  raw attribute/ResourceFork and explicit decoded-data policy, generated
  Cryptexes metadata, root-sized journal and matched boot/restore gates.
  The unchanged plan requires 5,275 regular hardlink groups; compact node/name/
  symlink sizing is ~39,996,262 bytes before content/xattr descriptors, fitting
  the old 128-MiB planning budget without raising the legacy manifest cap.
  Previous-link mutation is detected, 348 Windows regressions pass, and no
  redundant full WSL Python repeat was added. No background job remains active.
- Latest owner steering: **only essentials toward flash and a real handset
  test**. Prioritize actual root writing and coherent boot/package integration,
  not extra research/polish or redundant unchanged-input checks. Preserve all
  existing tests and integrity/layout/restoration gates.
  Completed essential slice: original `hfs-data-fork.{c,h}` connects the accepted
  range reader to the real pinned HFS allocation/writer API. RED missing-symbol
  control reproduced; private build-02 compiled with unchanged fatal sanitizer
  flags and source-reverified existing HFS libraries. Actual native write/reopen,
  independent raw catalog/physical payload reconciliation and read-only fsck/
  verifier now PASS for 2,097,183 generated bytes plus an empty file. Original
  initialized fixture, JIB and full journal are unchanged. Only fresh O_EXCL
  regular-file copies were written; wrong-hash partials remain unaccepted.
  Evidence: `docs/evidence/2026-12-03-hfs-data-fork-integration.json`.
  Accepted private control: `hfs-data-fork-control-01/complete/INERT-data-fork.img`.
  Populated-fork overwrite mutation is detected; 346 Windows regressions pass,
  with no redundant repeat of the unchanged WSL Python suite. No background
  job remains active.
  No full-root or phone action is accepted. Next: root-level node/link/fork
  construction and explicit metadata policy, then matched boot and restore gates.
  Legacy importer and old optional CLI copy smoke remain untouched/NOT RUN.
- Native ordinary-data blob reader now **PASSED** five native control groups,
  eight no-hook readback cases, fatal ASan/UBSan/LSan and digest/short-read
  mutations. Checks use owned read-only regular descriptors, 64-GiB blob /
  16-GiB file / one-MiB buffers and unchanged source identity/time facts.
  Actual no-write native readback passes **9 values / 5,291,115 bytes**, all
  three components, four original first-process hashes, empty data and >4-GiB
  offsets; every selected hash independently matches on Windows. Complete
  229,736-record index/plan reconciliation and original content identity match.
  No full blob rehash/export, APFS query, HFS write or phone operation.
  Windows and WSL suites remain **346 Python tests**, separate from native C.
  Evidence: `docs/evidence/2026-12-03-hfs-data-blob-reader.json`.
  Private builds 01/02/03 and diagnostics are preserved; accepted build:
  `hfs-data-blob-build-04`, selected receipt `ios27-hfs-data-blob-readback-01`.
  Reader SHA256 `029954c5f876b0b7890828f195463374b778ad77f1a22a33fa2983c18c84d50d`;
  no-hook readback ELF:
  `e420c15df04b137ae4528898f2c12487229841000b0da16ea92d365de8dc5333`.
  No background job remains active. **Not a native HFS copier**: legacy
  host-tree/inode guards and 256-MiB manifest cap remain unchanged. Next:
  actual fork sink/class-fidelity controls, explicit compression/fork/native-link/
  generated-directory policy, then root-sized journal/matched bootstrap and
  all live restoration/layout gates. The old optional smoke remains NOT RUN.
- Latest owner steering: **proceed through the flash**. This does not bypass the
  complete matched-package/live-layout/restoration gates. No partition write or
  phone mode change has occurred.
- Source-value preservation is now complete for all **256,126 xattrs**:
  215,324 embedded / 1,771 small decmpfs streams / 39,031 raw ResourceForks,
  **4,742,543,151 raw bytes** across explicitly separate accepted private stores.
  Latest embedded run `766e5b8` reproduces every original raw length/SHA with no
  APFS query. Numeric/source namespace and ordinary-data stores are already
  accepted separately. **No HFS conversion/copier/journal/boot acceptance.**
  No background job remains active. Next: explicit HFS mapping/name/link policy,
  unresolved new-directory metadata and genuine journal/native copier work.
- Inert journal byte controls now pass **7 focused tests**, checksum mutation
  and **334 Windows regressions**. No image/journal byte has been modified.
  `scripts/hfs-journal-fixture.py` is intentionally little-endian, non-wrapping,
  at most two 512-byte writes; not a general recovery engine. Next: unchanged
  Apple reference compilation and real fresh-fixture initialization/replay.
  Source and Blocks dependency staging completed privately with notices; no
  active background job. Original need-init fixture/old inspector/smoke stay intact.
- Native journal reference work: preserved `build-01` missing Darwin UUID types
  and `build-02` missing the original harness's `<stddef.h>`. The unchanged
  reference already compiles in build-02. Build-03 adds only the source-backed
  16-/37-byte UUID type adapter and missing standard include; header/JIB layout
  assertions and all fatal sanitizer settings remain. Build-03 PASSED real
  compilation/linking and clean/intentional ASan/UBSan/LSan controls. ELF SHA256:
  `bb67256146c9589a12027ca0a4c07ff87f473662b92135a7157656503e364d05`.
  The reviewed runner `out/experiments/run-hfs-journal-reference.py` now PASSED
  real initialization and all eight native replay/refusal controls on new inert
  copies. Two actual callback writes / 1,024 bytes, repeat-replay idempotence,
  full out-of-scope byte comparison and readonly fsck/verifier checks pass.
  Callback-byte comparison mutation is caught; no mutation output is accepted.
  Original need-init fixture remains hash-identical, flags 5.
  Accepted private fixtures: `hfs-journal-reference-control-01/complete/`.
  Evidence: `docs/evidence/2026-12-03-hfs-journal-reference-control.json`.
  This is not root-sized integration, kernel journal execution, crash testing
  or all-node copy acceptance. Optional copier smoke stays NOT RUN.
  Windows and WSL regression suites both pass **334 tests**. No background job
  remains active. Next: explicit HFS metadata/name/link/fork policy and native
  copier integration; the synthetic Cryptexes parent still needs a defined
  metadata policy, not an invented source owner.
- Complete ASCII name projection now passes: **517,662 nodes / 517,661 leaf
  names**, all ASCII, max **157 UTF-16 units**, one colon-bearing name, zero per-parent
  key collisions. Every byte independently reconciles; the plan is unchanged.
  Six focused controls, colon mutation and **340 Windows / 340 WSL tests** pass.
  Evidence: `docs/evidence/2026-12-03-hfs-ascii-name-audit.json`.
  This is planning-only, not native copying or general Unicode normalization.
  No job remains active. Before adopting a time mapping, distinguish exact raw
  timestamp preservation from HFS runtime's second precision; never silently
  truncate or call a sidecar alone native timestamp fidelity. Root metadata/
  native-link/fork/copy integration and all complete-package/restore gates remain.
  Precision decision evidence:
  `docs/evidence/2026-12-03-hfs-time-precision-decision.md`. Pinned
  `hfs_vnop_getattr` explicitly returns zero `tv_nsec`; an exact sidecar does
  not alter that runtime fact. The owner subsequently selected **Sidecar esatto**:
  preserve originals exactly, deliberately use HFS seconds and disclose runtime
  precision loss. This is not permission to claim native nanosecond fidelity.
- Explicit owner-selected time profile now PASSED all **491,798 source inodes /
  1,967,192 timestamp values**, with complete independent identity/range/integer
  reconstruction. Six focused controls, float mutation and **346 Windows /
  346 WSL tests** pass. Raw sidecar hash/identity remain unchanged, not duplicated.
  Accepted private pair: `hfs-time-projection-01/complete/{projection.bin,projection.json}`.
  Binary **20,163,718 bytes**, SHA256
  `657bc607b789888b9a688a2993f40b4a68d3b22fa5d65c45a9d81eebffb5bcca`;
  descriptor SHA256:
  `dd2e5be1003f9905715be579ad1dd812998f46f17bb03d1c90eb5d27baba9c42`.
  Evidence: `docs/evidence/2026-12-03-hfs-time-projection.json`.
  No job remains active. No HFS field, timestamp xattr, journal or phone has
  been modified by this planning projection. Next: native blob-range copier,
  tested plaintext/compression/fork policy, native hardlink topology and an
  explicit synthetic-directory policy, then root-sized journal integration,
  matched bootstrap/kernel/loader/FD/BOOT and live layout/restoration gates.
- Latest explicit budget decision: **separate ResourceFork preservation profile
  approved**, 512 MiB per fork / 8 GiB aggregate. Measured full-fork footprint is
  39,031 values / 4,670,085,748 bytes; 765 exceed the old one-MiB limit.
  Keep the original small copier and all its tests unchanged; no chunking bypass,
  inferred fork disposal, mount or phone action. The tested implementation and
  actual retained refusal are below. Embedded exact-hash recovery, HFS policy/
  copier and real journal work remain separate.
- Latest ResourceFork execution `0596ab7` **PASSED** the exact-value/Fext control
  and only the 2,434-value tail. All **39,031 raw forks / 4,670,085,748 bytes**
  are preserved/verified, reusing the independently reconciled OS prefix without
  any repeated prefix exports. The failed `ad1f070` batch remains retained.
  Complete source hashes and original content/prefix identities match.
  No job is active. Raw values are not interpreted or applied to HFS.
  Evidence: `docs/evidence/2026-12-03-resource-fork-values-02.json`.
- Exact failed-request diagnosis completed with unchanged predicates:
  **2,067 FILE_INFO / zero filesystem extents**, lookup-error false, Fext present.
  **13 native tests** and scalar mutation pass; zero value bytes were written.
  All source and prefix/request hashes match. No background job remains active.
  Receipt: `out/experiments/ios27-apfs-resource-forks-build-02/result.json`;
  evidence: `docs/evidence/2026-12-03-resource-fork-lookup-diagnostic.json`.
  Next: RED/GREEN Fext namespace selection with missing/error/count/identity
  refusals intact, one exact-value control, then only the 2,434-value tail.
- Numeric source execution: `b31d73c`, metadata collection
  **accepted** for all **491,798** source inodes; no job remains active.
  Exactly 3,775 tail inodes were newly read, preserving all 488,023 prefix rows.
  All 229,736 regular permission records and complete source hashes reconcile.
  Values of 256,126 xattrs and HFS conversion/journal/integration remain pending.
  Evidence: `docs/evidence/2026-12-03-root-inode-stats-03.json`.
- Latest attribute execution `47d2476` also passed: **217,095 inodes / 256,126
  descriptors**, only decmpfs/ResourceFork/symlink names; all 2,715 link references
  and complete source hashes reconcile. No job remains active.
  At that catalog checkpoint 1,771 unread decmpfs streams were at most 2,065
  bytes; their later successful value readback is below.
  Evidence: `docs/evidence/2026-12-03-root-xattr-catalog-01.json`.
- Latest small-value execution `5990a3e` passed: all 1,771 raw decmpfs values /
  1,605,851 bytes have independently reconciled full hashes/ranges/headers;
  every header is type 9. All source hashes and catalog/content identities match.
  No job remains active. ResourceForks cannot be deemed disposable from
  compression headers alone; the later full-fork attempt is retained separately.
  Evidence: `docs/evidence/2026-12-03-small-compression-values-01.json`.
- Earlier source commit before the root continuation: `a0d5273`. New root namespace
  composer has eight original fixtures; full Windows and WSL suites now pass
  **316 tests**. Earlier 308-test macOS and native raw-stream/inventory/counter/
  inode/DeviceTree/identity results remain separate.
- Actual two raw ResourceFork streams (1552 / 263751 bytes) passed independent
  output hash/length readback in `ios27-apfs-attribute-streams-local-01`. They
  remain private; this is not all-file metadata/content copying.
- Read-only live target refresh at **09:43 UTC**: one authorized expected
  SM-G975F / beyond2 / universal9820 / G975FXXUHHXJ1, unlocked/orange. Raw layout,
  FRP/KG and working restoration still unverified.
- Earlier HFS staging (superseded by the completed repair below): review/build
  the private writer and prove full copy fidelity before any populated root. Source revision
  `a220c95d4b5693bf52f2ff018d06e2c65814f635` is clean/privately staged under the
  approved workspace's `hfs-writer-source-01/source`, with licence retained.
  Staging receipt: `out/experiments/ios27-hfs-writer-source-01/result.json`.
  **No build/script was executed at that staging checkpoint.** The reviewed
  build and error-unwind repair subsequently completed as recorded below.
- Runtime libraries exist (`libcrypto.so.3`, `libjson-c.so.5`); development
  metadata is absent. Candidate private-only header/library package records:
  `out/experiments/ios27-hfs-writer-source-01/dependency-metadata.json`.
  Development headers/static libraries are now privately staged, not installed.
  Do not install globally.
- Journal remains need-init in the original blank HFSX fixture; no initialized/
  replay/root-copy claim. N104/helper/bootstrap/BOOT integration remains open.
- Private development staging `hfs-writer-dependencies-01` failed safely on
  OpenSSL's `usr/share/doc/libssl-dev/copyright` symlink to the matching runtime
  package's notice, not on header/library integrity. The failed output and
  diagnostic remain retained. Do not drop the notice requirement or redownload
  either already hash-verified development package.
- Fresh `hfs-writer-dependencies-02` staging completed, using
  the two retained archives plus only the exact companion notice from
  `libssl3t64 3.0.13-0ubuntu3.17`, SHA256
  `39d433d97273dab1943ae15ad362d8c3dcd7c7f77135c67a15fd6a079dd7bc46`.
  Both previous development archives were reused. Full notice/hash/file
  inventories passed. Preserve every old failed batch/partial.
- Source CMake graph (root/common/dmg/hdutil/hfs) was read: only the owned
  `hfsplus` build target should be attempted next, never install/clean targets.
  Supply private JSON-C/OpenSSL include/library paths, including the multiarch
  OpenSSL include directory. Existing Zlib/Iconv runtime paths remain separate.
  Keep fatal ASan/UBSan and no new blanket warning suppression. Native writer
  compilation completed: private `hfs-writer-build-01`, ELF SHA256
  `a18a6aa85aae64f54f4869b795bdc6cf13749a86a6dd55f0feb62b175086aa2a`.
- Runtime startup passed, but read-only inert-fixture verification FAILED:
  journal need-init is correctly rejected and LSan reports 32 bytes / four
  allocations. Both fixture hashes are unchanged; no Apple image was used.
  `hfs/verify.c` frees local `Fork.ext` vectors only on the success path, while
  `require` longjmps on failure. Diagnose/fix cleanup in a fresh private
  derivative, covering other tree-local allocation error paths too; preserve
  the clean pinned source, original build and failed logs. Never turn off LSan
  or clear journal flags to obtain acceptance.
  Private reports: `ios27-hfs-writer-build-01` and
  `ios27-hfs-writer-runtime-01/{result,diagnostic}.json`.
- No background job is active. No populated iOS root or complete matched BOOT
  exists; target layout/FRP-KG/restore, journal initialization, all-node copying
  and N104/bootstrap/kernel userspace integration remain open.
- Current repair result: original ownership tracker plus hash-pinned transformer
  now builds in fresh private `hfs-writer-memory-fixed-01`. Final ELF SHA256
  `5482f090ddb66564d49d57bc9635dde5a148e1a43a0369bd57c4af26dd71d7b2`.
  The original C allocation/OOM/overflow/longjmp controls pass with fatal
  ASan/UBSan/LSan; two new Python tests bring the full suite to **298**.
  Six real inert verifier cases pass: five exact original refusals, one
  genuinely unjournaled positive, no sanitizer diagnostics or input changes.
  Journal need-init still correctly refuses. See
  `docs/evidence/2026-12-03-hfs-verifier-memory-fix.md`. Next: original
   write/copy-fidelity fixtures, then genuine journal handling; no Apple-data
   copying or flash clearance from the memory fix alone.
- Latest owner steering defers the optional inert copy smoke. It is NOT RUN,
  not accepted. Do not skip/delete existing tests or infer copier/flash clearance.
  Independent N104 profile input/decoding now completed: 45,289 bytes match the
  unchanged manifest/CRC/readback; bounded local JSON inspection observes
  iPhone12,1 / N104 / artwork subtype1792 / scale2 / source gamut P3. Full tree
  private. No loader/helper or Samsung P3 capability change/claim was made.
  Details: `docs/evidence/2026-12-03-n104-profile-observed.json`.
- Active N104 integration: shared measured profile + transformed real DeviceTree
  builder pass baseline/derivative host checks with original assertions retained.
  Samsung hardware/geometry/sRGB/GLES2 transport stays unchanged. Source P3 is
  not advertised as a verified transport capability.
- The legacy private SystemAppMigrator helper is NOT retargeted to 24B119;
  its 23G90 ABI remains unproven for these inputs. A separate owned read-only
  public-API diagnostic and strict opt-in runtime gate are now implemented.
  Fatal native C gate and real DT checks pass; actionlint clean. Native job
  **47094830199**, source `070868b`, FAILED in the 306-test suite before
  Objective-C compilation. Windows-only decoder fixtures reached real host/path
  guards on macOS; WSL reproduced this. Tests now isolate those boundaries and
  add host-refusal/drive controls; the decoder's operating guards are unchanged.
  Full **308-test** suites pass on Windows and WSL; host-gate mutation is caught.
  Follow-up **47097112495**, source `47bbd06`, passed 308 native tests and
  actual compilation/ad-hoc signing/inspection: 69,200-byte arm64e diagnostic,
  SDK 27.1/minimum iOS 27.0. Binary not exported, delivered or executed;
  migration/bootstrap remain disabled. No background job is active.
  Actual local N104 loader staging/build now also passed: 36,864-byte
  PE32+/ARM64/EFI, SHA256
  `e52ab459f09ce16b8d35dfb7194db3757dbbfb9782449be9b2227ef726b37bad`.
  BootSurvey is byte-identical to baseline. Bootstrap and diagnostic opt-in stay
  off; no FD/BOOT/kernel rebuild or EFI execution. Raw optional-PDB/clock-skew
  diagnostics are retained. The final derivative receipt is
  `n104-preparation.json`, not its preserved baseline `preparation.json`.
  See `docs/evidence/2026-12-03-n104-efi-build-01.json`.
  Fresh clean pinned Basecore/MIPI checkouts replaced the obsolete Git identities
  only in a new private workspace; old directories were left untouched.
  LLVM 18.1.3 was privately restaged from the twelve retained/rehashed packages,
  without installation or a package redownload. No background job is active.
  Next: complete root-copy/journal and coherent bootstrap/kernel integration,
  then matched FD/BOOT/root and live restoration/layout gates; do not flash the
  new standalone EFI or old baseline TAR.
  See `docs/evidence/2026-12-03-n104-source-integration.md`.
- Complete actual root namespace plan now reconciled: **517,662 paths**,
  **138 cryptex fallbacks**, **229,736 unique regular files**, **25,857 regular
  hardlink aliases**. Unique data remains **21,493,446,736 bytes**.
  The 96,356,024-byte private plan passed full hash readback and an independent
  every-node/parent/alias reconciliation; all source inventory hashes were
  rechecked without another APFS traversal. At that namespace checkpoint no
  Apple content had been copied; the later ordinary-data export is below.
  This is NOT a populated HFS root. Numeric owners/xattrs/content/journal remain
  open, and the new Cryptexes parent has explicitly unresolved metadata.
  Private files: approved workspace `root-layout-01/root-layout.jsonl`;
  receipts: `out/experiments/ios27-root-layout-01/`.
  See `docs/evidence/2026-12-03-root-layout-01.json`.
- Ordinary-data exporter now implemented and source-bound natively built:
  eight original Go tests pass; exact-read-length mutation is detected.
  ELF SHA256 `1c22df5b25ddaac36e756ec06ef81eb3bf27614a7d71b0f46e3fea893261003c`.
  First batch failed its checksum-file preservation post-check after an
  unnecessary `go mod download all` added 40 entries; it is retained.
  Fresh offline `apfs-content-build-02` preserves both original module files,
  passes module verification/tests/build, and reuses the same pinned Reader.
  That helper subsequently supplied the completed first-process and whole-data
  export/readback below, without an HFS/metadata claim.
  Private reviewed runner: `out/experiments/run-root-content-export.py`.
  See `docs/evidence/2026-12-03-apfs-content-build-02.json`.
- **Completed:** source-`293de4f` ordinary-data export/readback passed for all
  **229,736 unique regular files / 21,493,446,736 bytes**. Every content hash,
  index range and identity was independently checked against the root plan;
  all four first-process native references match. Source image SHA384s match
  completely before and after export. Full blob SHA256:
  `b149157472d87b21f4ff44315505f39bf7ea11b98fe22646357c1146b9e6089f`.
  Accepted private store: `root-content-export-01/complete/{contents.bin,contents.jsonl}`.
  This is NOT a populated HFS root or full metadata/copy acceptance.
  No export job remains active. Do not duplicate the successful 21.49-GB export.
  Actual receipt: `out/experiments/ios27-root-content-export-01/result.json`;
  reviewed metadata: `docs/evidence/2026-12-03-root-content-export-01.json`.
  Original images, HFS writer/journal flags and handset remain unchanged.
- Independent journal source inspection found a possible real replay control:
  the existing HFS pin's `lib_fsck_hfs/fsck_journal.c` exposes `journal_open`
  with a byte-offset write callback, regular-file ioctl fallback and header/
  transaction checksum handling. It depends on Darwin headers and C Blocks;
  no portable/native control has been compiled or run, and no journal readiness
  follows from source inspection. Do not clear the need-init flag to fake a
  clean journal. Genuine initialization/replay and HFS integration remain open.
- Current numeric metadata slice: separate `root-apfs-stat*.go` helper built
  offline against the unchanged pinned module; **11 native Go tests**, formatting,
  module verification and a namespace-identity mutation control pass. All
  **316 Windows Python tests** pass separately. ELF SHA256:
  `26ec0d50416f52ecc895b5a146b24e06154528492a9f0b6ab696f2247800c5f8`.
  Hash-bound requests cover **491,798 unique inodes** (487,999 OS / 2,787
  SystemOS / 1,012 AppOS), including exact physical child/path counts. Maximum
  directory children: 3,195; maximum regular hardlink paths: 6,131.
  The original eight-inode sampler and all its limits remain unchanged.
  Source build receipt: `docs/evidence/2026-12-03-apfs-stat-helper-build.json`.
  Next: one bounded private image run plus independent full table/source readback
  using reviewed `out/experiments/run-root-inode-stats.py`. This has NOT RUN at
  the build checkpoint. Raw numeric stat/FinderInfo/data-stream coverage is not
  all-xattr conversion or HFS copy acceptance. No image, content store or handset
  has been modified by the helper build.
- The source-`8f8a96d` whole-inode runner completed **FAILED**, not in background:
  `stat_request_or_record_budget_refused` after **488,023 rows** (487,999 OS /
  24 SystemOS). The next request is a one-path regular SystemOS inode.
  Private batch: `root-inode-stats-01`; receipt:
  `out/experiments/ios27-root-inode-stats-01/result.json`. Preserve its
  101,605,937-byte partial and do not rerun the completed prefix. Independent
  prefix reconciliation checked all completed identities/kinds/counts and
  226,995 regular permission rows; **no complete table is accepted**.
  The current diagnostic adds fixed numeric record-type failure counters only;
  its RED test failed on the missing function. The fresh offline build passed
  **12 native tests**; all **316 Windows Python tests** still pass. The one-request
  diagnostic reproduces the unchanged refusal with **8,031 records: one inode,
  one DSTREAM_ID and 8,029 FILE_INFO records**. All three complete image SHA384s
  match afterward; the original request and failed partial hashes are unchanged.
  No job remains active. Next: separately bounded FILE_INFO descriptor handling,
  retaining every existing v1 projection/sampler guard and explicit unexported
  hash/seal limitations; do not raise a blanket record cap or repeat the prefix.
  The pinned public API retains only a three-byte hash descriptor, not variable
  hash bytes; inspect physical-address/block-count semantics before coding.
  See `docs/evidence/2026-12-03-apfs-stat-refusal-01.json`.
  Diagnosis: `docs/evidence/2026-12-03-apfs-stat-record-diagnostic.json`.
  Independent HFS source findings are recorded in
  `docs/evidence/2026-12-03-hfs-metadata-conversion-source.md`: explicit time/flag/
  native-link/name/xattr conversion is required; the candidate importer does
  not directly consume the concatenated content store. No new HFS write or
  journal control was executed.
- The separate explicit FILE_INFO profile now passes **17 native Go tests**,
  module verification/build/formatting and a physical-end-bound mutation control.
  The original `root-apfs-stat.go` and sampler are byte-identical; their
  metadata/namespace guards and tests remain intact. New ELF SHA256:
  `0033df2592f9e6cf510c089572c81aa53cf787187f56c68c8922b7c279b11b4f`.
  Only subtype-1 fixed descriptors have a separate 65,536-record geometry budget;
  variable hash bytes remain unexported and no APFS seal is verified.
  Exactly **3,775 tail requests** now carry inventory-bound file sizes; the
  completed 488,023-row prefix is not queried again.
  Next: reviewed `out/experiments/run-root-inode-stat-tail.py` performs one-inode
  control, tail-only observation and independent all-row/source readback into
  a clearly identified v1-prefix/v2-tail numeric collection. This has NOT RUN at
  the helper-build checkpoint. No background job is active.
- The source-`5a67524` v2 **one-inode control FAILED** at
  `stat_file_info_descriptor_refused`, with zero numeric rows; the 3,775-inode
  tail was never started and no accepted collection exists. Preserve private
  `root-inode-stats-02/one-inode-control` and the original 488,023-row prefix.
  Evidence: `docs/evidence/2026-12-03-apfs-stat-fileinfo-refusal-02.json`.
  The new scalar-error fixture was RED on its missing typed error. Fresh
  `apfs-stat-build-06` plus one 60-second diagnostic completed: **18 native tests**
  pass; subtype 1 / declared length 4 / hash size 32 are observed, with physical
  block-span false and byte-span true. All three source SHA384s match afterward,
  the old prefix is unchanged, and no tail ran. All descriptor predicates/error
  strings remained unchanged for this diagnostic. No job remains active.
  Receipt: `out/experiments/ios27-apfs-stat-build-06/result.json`;
  reviewed evidence: `docs/evidence/2026-12-03-apfs-stat-descriptor-diagnostic.json`.
  Source lead: existing APFS candidate `66c4eda` `apfs/seal.c` uses `off=lba`
  as a file byte offset, not a physical block number, and multiplies only the
  declared length by the block size. Next: reproduce/correct this unit assumption
  with RED/GREEN tests and an actual one-file coverage/Fext control before any
  fresh tail run; preserve both failed controls and every v1/sampler limit.
  Review also detects a scalar-error mutation; all 316 Windows Python regressions
  still pass. The physical-address v2 hypothesis is retained, not reinterpreted
  silently as successful numeric coverage.
- Explicit `--file-info-ranges` v3 now builds offline: **25 native Go tests**,
  module/format/build checks and logical-gap mutation pass. All v1/v2 projection
  files and earlier tests are retained. ELF SHA256:
  `838f3fa33a13ca9e4153e981616d23c244ccef59e928aed3fd4c2e70bcd1881f`.
  The new profile requires exact aligned descriptor coverage in file-relative
  bytes plus bounded independent Fext geometry, plain dstream and inventory size
  agreement. Build evidence:
  `docs/evidence/2026-12-03-apfs-stat-ranges-build.json`.
  Next: reviewed `out/experiments/run-root-inode-stat-tail.py`, fresh private
  `root-inode-stats-03`, first one-file control (60 seconds), then only the 3,775
  remaining inodes if it passes. Failed `root-inode-stats-02` and its old runner
  source are preserved. No image run or combined acceptance is claimed here.
  No background job remains active at the build checkpoint.
- The source-`b31d73c` v3 one-file/tail runner completed successfully. Its
  one-inode control's 8,029 descriptors cover 32,116 blocks / one Fext extent;
  the tail's 332,293 descriptors cover 1,328,557 blocks / 298 inodes and extents.
  Complete independent reconciliation accepts **491,798 numeric rows** and all
  **229,736 regular permission records**, not xattr values or HFS fidelity.
  Accepted private table: `root-inode-stats-03/all-inode-stats.jsonl`,
  **102,248,054 bytes**, SHA256
  `7a56a5503a4ad3c0adcd17f15b0731aa2081931be163075523eef79211fb09c1`.
  The collection explicitly identifies v1-prefix/v3-tail scopes. All source
  SHA384s match before/after, the prefix/request hashes are unchanged, and there
  were zero repeated prefix APFS queries. Both failed batches remain preserved.
  Counts: 256,126 xattrs / 40,802 stream-backed / 39,031 ResourceFork observations.
  No job remains active. Next: classify actual remaining flags/times/xfields from
  this accepted table, then bounded value export and explicit HFS policy/journal
  and copier acceptance. Do not query the full numeric prefix again.
  Receipt: `out/experiments/ios27-root-inode-stats-03/result.json`.
- Accepted-table-only conversion-demand audit now passes five focused tests,
  exact-integer mutation and all **321 Windows Python tests**, with zero APFS
  queries. Source/table readback is verified. Actual flags are BSD 0/0x20,
  internal bits 14/15/18; raw protection fields are all zero, xfields are only
  name/data-stream, and no FinderInfo was present. All seconds fit classic HFS,
  but subsecond loss would affect 2,959 create / 43,539 mod / 487,999 change /
  2,959 access observations. No conversion policy is accepted by this audit.
  Exactly **217,095 xattr-bearing inodes** need a name/value-descriptor catalog.
  Counts alone do not classify the 2,715 attributes beyond decmpfs/ResourceFork.
  Evidence: `docs/evidence/2026-12-03-numeric-conversion-demand.json`.
- Targeted xattr descriptor helper built offline with **14 native Go tests**,
  module/format/build and count-mutation checks. Original stat/sampler/module
  files remain unchanged. ELF SHA256:
  `d5ecdce048c9921a414881f80e3251cabae3787f1b8bb2602d8068b30aa15b96`.
  Exactly 217,095 xattr-bearing requests are bound to the accepted numeric table,
  original namespace requests, content index and 2,715 inventory symlink hashes.
  No selected row has FILE_INFO. Request SHA256:
  `f0a40c79ae38f8c7ab2855530c8db5c21ff1992b2cf9da125582f72755901b4f`.
  Next: reviewed `out/experiments/run-root-xattr-catalog.py`, fresh private
  `root-xattr-catalog-01`, bounded image observation and independent all-row/
  symlink/source readback. This has NOT RUN at the build checkpoint; no job is
  active. Stream values and conversion policy remain unaccepted.
- Source-`47d2476` catalog image observation/readback **completed successfully**.
  Accepted private `root-xattr-catalog-01/catalog.jsonl`: **69,333,005 bytes**,
  SHA256 `f33b04e5a8ee48bd88a0b93d17e0dceff736b29f90d8064716fabb9e57a50f91`.
  The only names are 214,380 decmpfs / 39,031 ResourceFork / 2,715 symlink;
  no other attribute names. Embedded compression types are 4:36,597 / 9:173,578 /
  14:2,434. Remaining 1,771 decmpfs streams have max size 2,065 bytes; ResourceFork
  max is 256,771,285 bytes and those large values remain unread. All original
  source/numeric/content identities remain unchanged. No background job is active.
  Next: recover only small decmpfs streams under unchanged one-MiB/256-extent
  data-copy guards, then prove per-inode compression/fork policy; no large-fork
  exception or inferred full-value/HFS/copy acceptance.
- Small-decmpfs-only batch reader now builds with **nine native Go tests**,
  module/format/build, logical-size mutation and **321 Python regressions**.
  Original one-MiB/256-extent copier, its tests and old single-value adapter are
  unchanged. ELF SHA256:
  `525e1a37a5d23acae60382d3094d1da1ec893b939c641fe5b2f7bc83b424c980`.
  Exactly 1,771 OS streams / 1,605,851 raw bytes are requested from accepted
  catalog/content-index references, all declared crypto ID zero, max 2,065 bytes.
  Request SHA256:
  `e83b66bb33691d36f6cea3727cd86010efd4339781c072b3a023ef1d1364d9b1`.
  Next: reviewed `out/experiments/run-small-compression-values.py`, fresh private
  `small-compression-values-01`, full value/index/source readback. This has NOT
  RUN at the build checkpoint. No background job remains active.
- Source-`5990a3e` small-value observation/readback **completed successfully**.
  Accepted private pair: `small-compression-values-01/complete/{values.bin,values.jsonl}`.
  Blob **1,605,851 bytes**, SHA256
  `6206e70c56be1dbb5d08c1518a6fb1fab9d808b337ba0f3ffb624878699fe154`;
  index **416,548 bytes**, SHA256
  `4555fe247f56fd7d0374a9550c64e3081f72d0642cfd73340b4409ce33b3c3fb`.
  All 1,771 headers are type 9; complete source/catalog/content preservation
  checks pass. No value was decoded/applied and no ResourceFork was read.
  Next: exact hash-bound embedded-value recovery and explicit per-class HFS
  mapping. Do not infer fork disposal, bypass the old one-MiB stream guard or
  mark any metadata/copy/journal/flash policy accepted from this result alone.
- Owner-approved full ResourceFork profile now builds offline: **12 native Go
  tests**, module/format/build, aggregate-bound mutation and **321 Python tests**
  pass. Actual 512-MiB synthetic streaming and exact/next 8-GiB budgets are tested;
  the old one-MiB copier and all its tests remain byte-identical.
  ELF SHA256:
  `874634782723d74673791e6a8166700bc2ae80b3883e0406e20b59b77372d873`.
  All 39,031 ResourceFork requests / 4,670,085,748 bytes are bound to the accepted
  catalog, all declared stream crypto zero. Request SHA256:
  `31b430498f2cb398f5e1c7a4efe4037b3f86ff64c0da44be9e323d597c5ddf32`.
  Next: reviewed `out/experiments/run-resource-fork-values.py`, fresh private
  `resource-fork-values-01`, bounded native export and full streamed readback.
  This has NOT RUN at the build checkpoint. No background job remains active.
- Full-fork source-`ad1f070` run **FAILED**, now fully stopped, at
  `resource_fork_extent_lookup_refused` after **36,597 OS values**. All source
  SHA384s match after failure; no accepted `complete` directory exists.
  Independent prefix readback verified all identities/ranges/value hashes:
  **4,167,221,605 bytes**, blob SHA256
  `6ceee77bcce2bda722e48dc6edb8f468c347fb236593b8894ee137ad0437bafb`;
  index **7,066,945 bytes**, SHA256
  `be1ac3e280f83ebcc15b41104d8b4b15120bba3b51a8c4329f1ffd32fcd9d01d`.
  The remaining **2,434** requests and exact failed request are privately derived
  in `resource-fork-requests-02`. Do not repeat any OS fork reads.
  Source lead: pinned modern Reader selects Fext directly when available, while
  our adapter refuses filesystem-tree errors/counts before reaching its fallback.
  Next: bounded one-request diagnosis distinguishing lookup error/count/Fext
  availability, preserving every predicate before a tested namespace correction.
  Evidence: `docs/evidence/2026-12-03-resource-fork-refusal-01.json`.
  No background job remains active. Six embedded-recovery controls and a raw-
  hash mutation pass in private `out/embedded-recovery-source-01`; no actual
  embedded batch or public code publication has run yet.
- Fext namespace correction builds with **15 native Go tests**, module/format/
  build, preference mutation and **321 Python regressions**. Old copier/extent/
  crypto/buffer/count guards remain intact. Missing/error/foreign/over-budget
  Fext cannot fall back to another tree; no-Fext still rejects 2,067 records.
  ELF SHA256:
  `2bcbaa60b3056297af9d870a0009eb885a82b5165e941c63fe55ae53d3e43559`.
  Next: reviewed `out/experiments/run-resource-fork-tail.py`, fresh private
  `resource-fork-values-02`, one exact-value control (60 seconds), then only the
  2,434-value / 502,864,143-byte tail. Source prefix stays as an explicitly
  identified reused part; do not re-export OS values. This has NOT RUN at the
  correction-build checkpoint. No background job remains active.
- Source-`0596ab7` exact control and tail **completed successfully**. All 39,031
  raw forks / 4,670,085,748 bytes are verified in the explicit prefix/tail collection:
  `resource-fork-values-02/complete/{forks-prefix.bin,forks-tail.bin,forks.jsonl}`.
  Collection index **7,824,056 bytes**, SHA256
  `71f83e36e793fa3ad58879d7a7c43e81e1c30edf6484920c1c2668ddfdca827b`.
  The exact failed-value control reads back 12,831,652 bytes correctly.
  Tail raw blob **502,864,143 bytes**, SHA256
  `de711d8969da7844333df798d42b47acb8efd7e71a86364a0543c2d8dc5c581e`.
  Full source SHA384s match before/after; no repeated OS fork exports or content
  export. Failed batch and all original partials are unchanged. No job active.
  Next: finish exact-hash embedded values, then explicit HFS policy/copy/journal.
- Exact embedded-value recovery source is now staged for publication:
  `scripts/ios27-embedded-recovery.py`, six focused controls and raw-hash mutation
  pass (including refusal of an unobserved marker and Python boolean lengths).
  No format-plausible candidate is accepted without the original raw length/SHA.
  Expected demand: 215,324 values / 70,851,552 bytes, under unchanged embedded
  per-value/per-inode bounds. Reviewed runner:
  `out/experiments/run-embedded-recovery.py`. Actual batch NOT RUN.
  Full Windows suite passes **327 tests**; source-control receipt:
  `docs/evidence/2026-12-03-embedded-recovery-controls.json`.
- Source-`766e5b8` embedded batch **completed successfully** for all 215,324
  values / 70,851,552 bytes, with original raw length/SHA matches and independent
  complete catalog/output reconciliation. Accepted private pair:
  `embedded-values-01/complete/{values.bin,values.jsonl}`.
  Blob SHA256:
  `88c81df22f0614ee10d2dbcdb5304a69de65bcc8e925607eb5c17105de0ee681`;
  index **42,766,375 bytes**, SHA256
  `b3bf5547c7bf59defcb6fd107a0ae4ffb3f2018c470cdd3a09d1c5d9ecaa0d1d`.
  Selected 173,578 content ranges / 67,200,850 bytes rehash against accepted
  per-file references. No APFS queries or full 21.49-GB content-blob rehash;
  original content identity and catalog/index/inventory hashes are unchanged.
  Evidence: `docs/evidence/2026-12-03-embedded-values-01.json`.
- Detailed historical checkpoints follow.

## Goal and constraints

Continue through a complete experimental iOS 27 flash package for the owner's
SM-G975F/DS, not merely a kernel. No handset flash has occurred. The owner
permits losing Android/user data but target/layout, matched bytes and working
restoration remain write gates. Preserve EFS/calibration and all privacy rules.

Existing AI/client plan and connection are accounted for. No additional
purchases, paid runner/storage/services or unverified large-artifact delivery.
No subagents unless the owner explicitly requests them.

## Accepted results

- Guarded kernel build: run **46990867898**, source **1172bda0dd284ea8654ac3ebaeee22f77a64811c**;
  251 native Python tests, fatal sanitized original C tests, full XNU build and
  ten-segment EFI acceptance. Kernel SHA256:
  `ec384cfa2c67a4096d44ec1bd1334852eea5dc353d6e588a37bc4abe0b33b5e5`.
  Same 18,978,872-byte length as older kernels, different identity.
- Kernel profile `kernel-only-ios27-spawn-guarded` retains older pinned XNU,
  SDK target 26.5/Darwin 25.5.0 and bootstrap exclusion. Known legacy policy
  subset only; unknown policy/options/sanitizer requests refuse.
- No guarded kernel was delivered locally or packaged. Local BOOT/TAR still
  uses the original baseline, not either newer derivative. Never flash it as
  the completed iOS 27 outcome.
- Fixed comparison input: **27.2 / 24B119 / iPhone12,1 / n104ap**.
  AppOS 16-MiB raw APFS-shaped component privately acquired; CRC, manifest
  SHA384 and independent local readback passed. No mount/signature/seal claim.
- Current project code has **316 passing local Python tests** and clean
  workflow lint. Earlier 31 Go checks are separate, not recounted as native
  full-input tests.

## Actual acquisition failure — no retry

- Script: `scripts/ios27-root-inputs.py`, source **3bbfdb3**.
- Private request/result location: `out/experiments/ios27-root-inputs-local-01/`.
- The collector completed FAILED at OS manifest comparison, not in background.
- Authorized D: workspace has about 250 GB free and verified owner-only ACL.
  Exact private path is only in
  `out/experiments/root-workspace-placement-01/report.json`.
- Batch `inputs-01` copies the existing AppOS locally, then reads only the two
  fixed STORED OS/SystemOS AEA spans: 10,401,873,920 body bytes, 1240 requests,
  at most 8 MiB each. Metadata has its unchanged separate small budget.
- Acceptance requires exact length, ZIP CRC, manifest SHA384 and independent
  disk readback. Partials stay unaccepted; no automatic retry or output reuse.
  No decryption, mount, Apple execution, phone write or cloud artifact upload.
- OS's full 7,985,954,816-byte ciphertext passed CRC 394932163 and 952 body
  requests. Transferred and independent disk SHA384 are both `f7483a9c...`;
  the manifest reference is `bb235312...`. Pinned 2148-byte OS prefix matches.
  SystemOS was not started; AppOS local copy passed. Do not redownload or
  replace the manifest reference with the observed ciphertext digest.
- The isolated pinned decoder subsequently completed with exit zero. Full
  9,265,217,536-byte plaintext disk SHA384 exactly matches `bb235312...` and
  has APFS magic. OS digest domain is now measured, not hypothesized. Original
  input partial/failure and diagnostic output remain preserved.
- Source `0ad742b` accepted OS with newly rehashed ciphertext/plaintext and bound
  original decoder records; no OS redownload. AppOS's local copy passed.
  First SystemOS transfer completed 2,415,919,104 bytes / 288 requests, CRC
  2243114796 and independent ciphertext readback. Source `4ad5caf` authenticated
  its complete 6,178,209,792-byte APFS-shaped plaintext, matching the unchanged
  `c1977c62...` manifest. Private `SystemOS.dmg` is accepted; both digest domains
  are independently measured. No background transfer/decryption remains.
- Source `f924270` final input-set verification passed all three fresh readbacks,
  **15,460,204,544 plaintext component bytes**, zero body-network requests.
  Private files are in the approved workspace's `root-inputs-accepted-01`;
  exact mapping is in `ios27-root-input-set-local-01/result.json`.

## Next actions

For the product-ID pair, focus on the [two distinct registration threads](../docs/evidence/2026-12-06-ios27-n104-product-runtime.md#which-thread-logged-the-slow-phase):
isolate what accounts for the kernel time on `registrationIO` during app
data construction. Container checks continue beyond the last registration
markers. Only a native database publication or a response from the identified
worker can establish the corresponding handoff; neither was found. The
decision to present Setup is likewise unobserved.
The [latest execution handoff](#latest-execution-handoff) records the available
capture and host-tested loader. The numbered items below are the earlier
root-acquisition work and its results.

1. Inspect actual unmounted APFS presentation/metadata and establish a complete
   copy-fidelity contract. Initial shallow OS/AppOS root listings returned zero
   through the pinned CLI; raw outputs stay private. This is not a full traversal,
   seal or copy proof.
   The next explicit local inventory uses the pinned reader and original helper;
   see SPEC.md for its separate traversal/footprint bounds and metadata gaps.
   Go 1.27.4 Linux is privately staged/version-checked; the exact final helper
   passed six original native Go tests and compiled against the pinned reader.
   Binary SHA256: `545f44c1baec02fc2273cac98debebb07ab37e979667c3c2b500c76f294da218`.
   Source `756560b` completed SystemOS (3146 entries / 7,507,910,002 unique
   regular logical bytes) and AppOS (1309 / 18,214,059). Both manifests passed
   independent readback. OS FAILED at the unchanged 250,000-entry budget after
   249,980 records; its 52,338,725-byte partial remains intact.
   The separate declared-volume diagnostic observed 487,998 objects including
   258,298 directories. No failed traversal retry or budget change occurred.
   Two original counter/overflow Go tests passed separately from the six
   inventory tests. No background job is active.
   The owner explicitly approved 750,000 entries on 2026-12-03. Only that ceiling
   changes; all other bounds, input/failure records and the completed SystemOS/
   AppOS manifests remain unchanged. The new exact/next-entry fixture was RED
   under the old ceiling, then GREEN with the one-constant change. Seven native
   Go tests and the source-bound third helper build passed; new binary SHA256
   `1d0176a7f77963176ce2ffda163f7af1716a418d0860d45fff651aa04261daa8`.
   The OS-only source-`40e42a2` continuation completed **513,068 entries**, with
   independent 106,822,770-byte JSONL readback. OS plaintext SHA384, retained
   failed manifest and completed cryptex hashes were reverified first.
   Combined unique regular logical bytes: **21,493,446,736**, excluding HFS
   metadata/journal/free space. No background job is active. Private records:
   `out/experiments/ios27-apfs-inventory-os-750k-01/`.
2. Then establish root-copy fidelity, coherent N104/helper/loader/bootstrap
   contracts, a real Journaled case-sensitive HFS+ image, private zero-spend
   delivery and complete matched packaging.
   Local userspace tool source candidates are pinned in
   `docs/evidence/2026-12-03-userspace-filesystem-tools-source.md`. None is
   selected/executed: the HFS fork creates unjournaled images; the APFS fork
   does not provide an HFS root. Debian hfsprogs documents real `-s`/`-J`.
   Fresh read-only host query: compiler/build tools and zlib pkg-config 1.3
   exist; json-c/OpenSSL development metadata is not advertised. Do not infer
   all runtime libraries absent or install globally. No root image exists yet.
   The official noble hfsprogs package is now privately checksum/ELF/notice
   staged without installation. The original 64-MiB regular-file host fixture
   now formatted as HFSX and passed read-only fsck with the entire hash unchanged.
   Independent geometry/binary-catalog checks pass; the 512-KiB internal journal
   still needs initialization (flags 5). No driver/mount/escalation/phone write
   occurred. Full populated-root copying and journal initialization/replay still
   need separate proof; never clear flags or relabel the blank file as iOS.
   A separate typed inode metadata sampler now has four original Go tests green.
   Final-source native build/four typed tests passed without an upstream patch.
   New ELF SHA256:
   `6f2ed5b13222be4928b5de4cdf78240b1597271b7a281c8a240a380bd8519b39`.
   Actual bounded sampling now passed 8 selected inodes (OS 4 / SystemOS 2 /
   AppOS 2), with numeric UID/GID/POSIX modes observed. Two OS stream-backed
   xattrs remain unread. The original selection failed before native execution
   because AppOS has `/System`, not `/Applications`; only that selection changed
   in fresh `ios27-apfs-inode-probe-local-02`. No background probe is active.
   Scope/results: `docs/evidence/2026-12-03-apfs-inode-metadata-probe.md`.
3. Resolve live raw layout/FRP-KG and restoration transport before any write.
   The latest owner request reaffirms continuing through the flash, not skipping
   the complete-package/target/restore gates. Read-only refresh at 09:43 UTC
   confirms one authorized expected SM-G975F/Exynos stock/unlocked transport;
   no mode or partition changed. Raw layout/FRP-KG/restore still unverified.

Active next slice: `root-apfs-stream*.go` retrieves the two measured ResourceFork
values under separate 1-MiB/256-extent readback bounds. Four original/native Go
tests and real build passed; native ELF SHA256
`0f52cd230d633d43da4fe7a3c6d5521a1d99dd1f66f050bbf232c94149c67ff7`.
Actual two-stream readback passed; see the latest execution handoff above.

## Relevant host/tool limits

- Existing WSL capability-only probe found no advertised HFS+ filesystem,
  standard-path module, `mkfs.hfsplus` or `fsck.hfsplus`. Loop-control presence
  alone is not HFS support. No module/root escalation/mount was attempted.
- Standard public macOS runner compute is verified free. Do not infer free
  large artifact storage/delivery from that fact.
  The new cost review records a separate included 10-GiB cache allowance as a
  possible boundary, not a verified/authorized large-output transfer protocol.
  See `docs/evidence/2026-12-03-delivery-cost-review.md`; no account/budget
  settings were read or changed and large cloud delivery remains BLOCKED.
- Official Go index inspected for optional local Linux reader tooling:
  `go1.27.4.linux-amd64.tar.gz`, 70,680,823 bytes, SHA256
  `7226736c2339719cda28fbf3a54d71aa63bcefe376e98cef00034268dab24840`.
  Now privately staged, safe-path/notice checked and exact version invoked.
  Inventory tooling receipt: `ios27-apfs-inventory-tooling-01/result.json`.
- Instead, the same ipsw 3.1.758 Linux release is now privately staged, hash/
  ELF/license checked, and version invocation passed. It is not system-installed.
  Exact pins: `docs/evidence/2026-12-03-ios27-linux-decoder-staging.json`.
  Its isolated authenticated diagnostic completed; exact output matches the
  OS plaintext manifest reference. See the OS digest-domain evidence. No
  diagnostic or layered transfer/decryption is running.
- The old C: GitHub CLI executable disappeared; its retained official archive
  was reverified and unpacked into a fresh `github-cli-2.106.0-restore-01`.
  Publication works with an explicit per-command HTTPS credential-helper
  override; no auth material or global Git/account configuration was changed.
- Baseline loader/helper presentation still refers to iPhone17,2/D94/23G90.
  Do not change only strings or infer N104 artwork/timing traits without input
  evidence.
  The selected fixed N104 DeviceTree member is now metadata-pinned (45,289
  logical bytes); its payload has NOT been fetched or inspected. See the N104
  profile metadata and observed-property records. Artwork/scale were measured
  from source; safe-area/rendering compatibility and Samsung P3 support were not.

For detailed commands/pins/dated results read `docs/development.md`, `SOURCES.md`
and `docs/evidence/`; read `README.md`, `SPEC.md`, `CONSTRAINTS.md` and actual
working-tree state before resuming.
