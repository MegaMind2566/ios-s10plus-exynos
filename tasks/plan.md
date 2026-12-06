# Plan: source reproducibility and connection readiness audit

Approved scope: `SPEC.md`, owner confirmation on 2026-12-02.
Task checklist: [todo.md](todo.md).

## Order and dependencies

1. Inspect the pinned S10+ checkout, build inputs, licences and referenced paths.
2. Independently query host tools, USB detection and ADB transport; read only
   allowlisted model/layout facts if exactly one shell-capable device is found.
3. Assess ARM64e/display/security contracts against the available source and
   document a go/no-go result using the findings from 1 and 2.
4. Review the public evidence for accuracy/privacy, then commit and push.

No production build/flash pipeline is run. Selected host-only tests may run
reviewed preparation code on synthetic temporary fixtures, never a real Mu tree
or a phone. Source and filesystem/process effects must be reviewed first.
No code is imported into this repository from the audit checkouts.

## Checkpoints and risks

- Stop device inspection if transport/model identity is ambiguous.
- Stop before any device write, filesystem mount, reboot or driver change.
- A missing dependency is a build blocker, not proof the upstream report is false.
- A source path or host test does not establish runtime on this handset.
- Report unclear upstream licensing before choosing code reuse.
- Ignore raw upstream checkouts and captures; publish only reviewed summaries.

## Deliverables

- `docs/development.md`: dependency audit, reproducibility assessment and next step.
- `docs/evidence/2026-12-02-audit.md`: compact observed results and test limits.
- Updated README status with no implied kernel build or iOS execution.

## Approved continuation: macOS metadata preflight

Owner approval: 2026-12-02; the initial audit tasks above remain historical.

1. Add failing standard-library tests, then the bounded metadata collector.
2. Add a manual-only, read-permission workflow; validate its syntax and safety
   boundaries locally before publishing.
3. Dispatch one run, wait for its completion and inspect the source-linked
   result. Record sanitized evidence without committing raw logs.

Scope is the approved extension in `SPEC.md`. No package/binary input downloads,
builds, artifact uploads or phone operations. Missing build dependencies remain
blocked even if the core host metadata preflight succeeds.

## Approved continuation: source-only input closure

Owner approval: 2026-12-02; scope is the final section of `SPEC.md`.

1. Trace private-image coupling from preparation through every generated-header
   consumer; identify a complete existing opt-out or a testable proposed seam.
2. Resolve the kernel dependency order, source pins, SDK/KDK layout assumptions
   and licensing. Inspect firmware/test fixtures separately from the kernel path.
3. Verify source citations and unchanged upstream state; publish the findings
   and one bounded next proposal. Do not execute a build or change Actions.

No source/binary substitution is treated as acceptance. Unresolved version,
licence and private-input questions remain explicit blockers.

## Approved implementation: kernel-only preparer

Owner approved implementation and conditional necessary flashing, with no spending.
Immediate scope is the final section of `SPEC.md`, not a handset experiment.

1. Implement strict source transformations with RED/GREEN tests.
2. Add a fail-closed local preparer: validate inputs/profile/output, prepare only
   a new isolated tree, retain provenance and reject stale/partial output reuse.
3. Exercise the real 59-patch XNU preparation and actual-source preprocessor-edge
   checks where host tools permit. Keep full SDK/KDK compilation/link BLOCKED.
4. Review, publish and read back code/evidence. Do not alter the metadata workflow,
   spend money or write a phone with an unvalidated artifact.

## Continuation toward a flash candidate

Owner approved continuing the existing build-input sequence through packaging,
with zero spending, on 2026-12-02. Do not stop at each completed preparatory slice.

1. Establish exact candidate firmware-workspace pins compatible with the recorded
   Mu Basecore pin, and verify Apple input availability without credentials.
2. Build the standalone AARCH64 EFI loader independently of blocked Apple inputs.
   Review tool/bootstrap sources and use isolated outputs, not the upstream launcher.
3. Exercise firmware preparation against pinned real sources; repair demonstrated
   fixture/preparation defects with RED/GREEN evidence in an isolated derivative.
4. Close SDK/KDK/provider/tool identities, then compile and inspect a real kernel.
   No missing-library stubs, changed test gates or blanket warning suppression.
5. Build the 4 MiB firmware and validate its embedded loader. Package only matching
   kernel/profile/boot arguments and verified board geometry.
6. Verify live target/layout and a concrete recovery route before flash readiness.
   Preserve the distinction between first-boot experiments and the iOS 27 goal.

Kernel and EFI/firmware work can progress independently until packaging. Source
pins are candidate compatibility inputs until actual builds/runtime verify them.

## iOS 27 shared-cache geometry continuation

The owner asked to continue after real loader/launch-cache inspection succeeded.
Keep that four-file experiment and its budgets unchanged. The next thin slices
are recorded under task 19 in `tasks/todo.md`:

1. Add an original pure inspector for a bounded main dyld-cache prefix, grounded
   in Apple's pinned cache header. Test valid geometry, overflow, truncated
   mapping tables and comparisons against the unchanged six-GiB baseline.
2. Add a header-only sparse acquisition helper using the already reviewed pinned
   AEA/APFS readers. Read only the fixed SystemOS image and known cache paths,
   never copy the cache or whole image. Test transport/path/output boundaries.
3. Add a separate manual, public-only free native job. Pin and retain Go/library
   sources/notices, isolate configuration and keep raw files/logs private. Verify
   the real prefix and numeric geometry with zero artifacts and no device access.
4. Only after actual geometry evidence, assess the smallest kernel adaptation.
   Do not copy Qualcomm changes or change VM/spawn/helper guards speculatively.

Each slice gets tests/review before its commit. Unsupported layouts and exhausted
read budgets remain diagnosed failures, not an implicit full-image fallback.

After the geometry derivative builds, verify the actual 79-member cache family
with the same sparse reader before locating selected process-ABI evidence.
Keep the successful main-prefix mode and kernel build unchanged. First test
subcache-entry/header/mapping/slide decoders with original fixtures, then run a
separate no-export native mode. Only subsequent actual setter/attribute evidence
can justify a spawn-layout adapter.

## Owner-selected TWRP and VBMETA, then a fresh complete-pair attempt

The owner authorizes these two additional named partitions, followed by one
complete USERDATA/BOOT attempt over Odin. The owner separately reports restoring
Download with their BL flash after an update-error screen and defers the standalone
post-BL DVIF query. Reuse the retained stock layout and existing Windows driver.

1. Authenticate the official `beyond2lte` TWRP and inspect the companion from
   its maintainer. Prepare an AP with exactly VBMETA and RECOVERY, and an AP-only
   rollback using the matching retained stock extracts. Reopen both and verify
   complete payload hashes and exact member lists.
2. With the known Windows modem bound to the owned Odin window, load only the
   experimental AP. Keep repartition/erase/lock/auto-reboot off. Verify the
   terminal Odin result; never send BL, modem, PIT, NV/EFS, or a full CSC.
3. Verify TWRP actually starts and obtain a fresh Download session. Reuse the
   unchanged root and BOOT and the original sender's prewrite guards. Record
   the failing I/O boundary if the transfer stops. Start USERDATA from byte zero
   and send BOOT only after complete root acknowledgement.
4. Require the complete-pair and session-end acknowledgement gates before reboot.
   Record execution independently; the prior 240-MiB attempt remains a failure.

Outcome: Odin acknowledged VBMETA and RECOVERY. The fresh complete-pair attempt
stalled at the same 240-MiB USERDATA acknowledgement count, with BOOT and reboot
gates unmet. [Attempt03 evidence](../docs/evidence/2026-12-04-post-recovery-odin-transfer-failure.json).
Recovery ADB was outside this Odin write scope.

## Separate complete TWRP/ADB test

The owner authorizes normal unmount and one complete raw USERDATA+BOOT write
through TWRP/ADB. The [first launch](../docs/evidence/2026-12-04-twrp-adb-prewrite-mount-refusal.json)
passed the USB fixture and refused a second mount on the target before writing.
The [prewrite continuation](../docs/evidence/2026-12-04-twrp-adb-pair-readback.json)
removed the exact bind and mount and verified both complete images independently.
The [actual handset screen](../docs/evidence/2026-12-04-ios27-first-runtime-init-panic.json)
then shows XNU running and PID 1 aborting after launchd reaches `main()`.
The [owner video](../docs/evidence/2026-12-04-ios27-video-pid1-exit.json) captures
the HFS root mount, launch-cache handoff, and launchd reporting early boot
complete before PID 1 aborts with the same reason. The display goes black
after XNU fails to open the core file. The
[bounded TWRP capture](../docs/evidence/2026-12-04-ios27-twrp-userdata-diagnostics.json)
recovers three launchd logs ending at `UserEventAgent-System` spawning.
Identifying the abort trigger requires a spawn result or PID 1 call stack.

## Repair the missing public Lockdown Mode query

Check the 24B119 caller and the pinned kernel's sysctl dispatch, then add a
separate opt-in variant of the matched-root kernel with the native read-only
64-bit view of the existing state. Require the exact installed helper and
preserve the existing default build. Verify the declaration against the
pinned implementation and build/inspect the complete matched candidate
offline. The independent port's symptom is a lead; the handset's abort
still needs a post-install observation to establish causality.

## Finish native setup and improve the measured startup

The [framebuffer runtime](../docs/evidence/2026-12-04-ios27-framebuffer-runtime.json)
confirms first scanout and an incomplete setup state. The owner asks to
continue through correction and another device test.

1. Reconcile the current traces with their missing string dictionaries and
   check the actual Setup app, services and root paths. Identify a specific
   failing operation before changing setup or filesystem behavior.
2. Measure the cold-start path against the 634.013542-second first frame.
   Reuse available runtime logs and add bounded timing only if existing data
   cannot attribute the delay. Trace the relevant ABI before changing the
   display-mode report.
3. Implement the measured compatibility fix in a separate candidate with a
   failing control, a passing native control and unchanged input pins. Build
   through the existing encrypted delivery, then validate the entire pair
   offline and rebind TWRP in read-only mode.
4. Require the exact-pair write approval and the existing USERDATA-before-BOOT
   readback order. After reboot, verify a visible setup, lock or Home transition
   and compare same-clock timings. Preserve a new failure if either result
   remains open.

### Follow-up after the HFS-attribute installation

The new traces bind all 5,709 EDR send timeouts to the same named endpoint
in the sending process. The CPU scanout variant has no EDR display backend;
the endpoint is still declared by the backboardd job in both the physical
plist and the admitted launch cache. The timeouts start after first scanout.

1. Prepare a software-display variant that removes only that one
   advertisement from the two matching configurations. Verify the complete
   plist round trips and preserve their lengths, every other key and job, and
   the original private USERDATA. With limited host space, validate a
   bounded byte stream over the accepted root instead of duplicating an image
   unless a full closed readback can be demonstrated.
2. Keep the two startup markers and localize the missing Setup launch at the
   exact executable boundary. Reuse the native boot diagnostic option and
   avoid repeatedly parsing it on the hot syscall path. Source and host
   checks must preserve the early fallback and all launch decisions.
3. Before any new flash, verify the linked kernel, encrypted delivery, all
   logical bytes of both images and a fresh candidate-bound read-only TWRP
   result. Obtain separate exact-pair approval. The transfer still writes
   and rereads all USERDATA before opening BOOT for writing.
