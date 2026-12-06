# Audit tasks

- [x] **1. Pinned-source inventory**
  - Acceptance: exact revision, build/firmware dependencies and licence gaps recorded.
  - Verify: Git revision, source-path checks and direct review of build entry points.
  - Files: `docs/development.md`, `SOURCES.md`.
  - Dependencies: none.
- [x] **2. Read-only connection readiness**
  - Acceptance: ADB/USB result recorded; live identity/layout only if actually readable.
  - Verify: bounded transport query, redacted USB summary and allowlisted reads.
  - Files: `docs/evidence/2026-12-02-audit.md`, `README.md`.
  - Dependencies: none; never write to the phone.
- [x] **Checkpoint: no fabricated device or build acceptance**
  - Source claims, local checks and missing inputs remain distinguishable.
- [x] **3. Compatibility and reproducibility assessment**
  - Acceptance: inspect ARM64e, graphics and security boundaries; give a concrete
    go/no-go with blockers and one next action.
  - Verify: cited source paths and reviewed host-only checks where feasible.
  - Files: `docs/development.md`, `docs/evidence/2026-12-02-audit.md`.
  - Dependencies: 1 and 2.
- [x] **4. Publish reviewed audit**
  - Acceptance: no private data, binaries or upstream code staged; remote matches commit.
  - Verify: documentation checks, actual staged diff, whitespace and remote readback.
  - Files: `README.md`, `tasks/todo.md`.
  - Dependencies: 3.

## Result boundaries

Tasks 1-3 are complete as an audit, not a passing build/device acceptance.
The owner confirms Download/Odin, not recovery. Live model/layout reads remain
blocked. Upstream firmware fixture suite: six failures, retained and explained.
The metadata-only macOS runner preflight was subsequently approved on 2026-12-02.

Publication verified: public commit `db959ad2b68f4665c4f6cfa4d139b0d118919d91`;
all 12 project files read back byte-for-byte, with a clean local working tree.

## Owner-selected TWRP and complete-pair continuation

- [x] Verify and privately stage TWRP/VBMETA and matching stock rollback APs.
      Require official recovery hash/signature and exact two-member readback.
- [x] Run the one authorized recovery/VBMETA flash through the owned Odin GUI.
      Require the known modem, exact AP path, protected options and terminal receipt.
- [x] Run the fresh root-first Odin attempt after the owner reports readiness.
      Attempt03 failed on serial write after 240 MiB of USERDATA acknowledgements.
- [x] Complete USERDATA then BOOT and verify both full image hashes from the
      handset. The separate [TWRP/ADB attempt](../docs/evidence/2026-12-04-twrp-adb-pair-readback.json)
      passed after the prior Odin failure. The system reboot command succeeded.
- [x] Observe the handset's actual boot stage. XNU and launchd ran; PID 1
      aborted with `SIGABRT`, [documented from the display](../docs/evidence/2026-12-04-ios27-first-runtime-init-panic.json).
- [x] Localize the video blackout: [launchd finished early boot, aborted,
      and XNU could not open its core file](../docs/evidence/2026-12-04-ios27-video-pid1-exit.json).
- [x] [Recover surviving USERDATA logs in read-only TWRP](../docs/evidence/2026-12-04-ios27-twrp-userdata-diagnostics.json).
      All three `launchd` logs stop at `UserEventAgent-System` spawning.
- [ ] Identify the PID 1 abort trigger. No spawn result, abort call stack or
      graphical session has been observed.
- [x] Repair the missing 24B119 public Lockdown Mode query in an opt-in kernel
      variant and verify the legacy interface and actual state in
      [host controls](../docs/evidence/2026-12-04-ios27-public-lockdown-state.json).
- [x] Build and inspect the [complete Lockdown Mode candidate](../docs/evidence/2026-12-04-ios27-public-lockdown-state.json)
      and verify TWRP target binding read-only.
- [x] Install the authorized complete Lockdown Mode pair, [verify both images
      from the handset and request system reboot](../docs/evidence/2026-12-04-ios27-lockdown-twrp-readback.json).
- [ ] Observe whether the new pair passes the prior PID 1 abort.

## Native setup and startup correction

- [x] [Verify iOS 27.2 userspace and first scanout](../docs/evidence/2026-12-04-ios27-framebuffer-runtime.json)
      on the installed framebuffer pair and measure the setup hold.
- [ ] Resolve the setup hold to a native failure and attribute the pre-frame
      delay using the retained traces and bounded recovery observations.
- [x] [Verify the HFS-attribute variant](../docs/evidence/2026-12-05-ios27-hfs-attributes.md)
      with exact-source controls, native build and complete offline BOOT and
      USERDATA checks.
- [x] [Install the authorized complete HFS-attribute pair with both readbacks](../docs/evidence/2026-12-05-ios27-hfs-attributes.md#twrp-installation).
- [x] [Measure both HFS-attribute boots on the same continuous clock](../docs/evidence/2026-12-05-ios27-hfs-attributes.md#runtime-still-at-the-apple-logo).
- [ ] Identify the reason the registered Setup app does not start and verify
      a visible setup transition on the handset.

## macOS metadata preflight

- [x] **5. Bounded collector and tests**
  - Acceptance: strict typed readings, no raw command errors/private metadata,
    wrong platform/Xcode and failed/malformed probes reject.
  - Verify: focused RED/GREEN `unittest` suite and a negative control.
  - Files: `scripts/macos-preflight.py`, `tests/test_macos_preflight.py`.
  - Dependencies: approved preflight scope.
  - Local result: 17 tests passed; the deliberately inverted Xcode acceptance
    was caught, then restored. Real Windows execution rejects before host probes.
- [x] **6. Publish manual workflow**
  - Acceptance: manual-only, pinned checkout, read-only token, no retained
    credentials, installs, builds, inputs or artifact uploads.
  - Verify: workflow lint, boundary tests, staged review and remote source identity.
  - Files: `.github/workflows/macos-preflight.yml`, `README.md`.
  - Dependencies: 5.
  - Local result: 22 project tests passed, actionlint passed; an unknown runner
    label was rejected. Published source:
    `8c96454a88f530f799719aab94ff7c079cf54b82`; all 17 files byte-verified remotely.
- [x] **7. Real runner observation**
  - Acceptance: one run's ID, source commit, conclusion and sanitized readings
    recorded; build/device acceptance stays unclaimed.
  - Verify: completed Actions run and public evidence readback.
  - Files: `docs/evidence/2026-12-02-macos-preflight.md`,
    `docs/evidence/2026-12-02-macos-preflight.json`, `docs/development.md`.
  - Dependencies: 6.
  - Result: run `46773756786`, attempt 1, completed successfully; 22 tests passed,
    sanitized metadata captured, zero artifacts. Build clearance remains BLOCKED;
    kernel/firmware build, image readback and iOS runtime remain NOT_RUN.

## Source-only build-input closure

- [x] **8. Kernel/private-payload dependency seam**
  - Acceptance: all generated-payload consumers traced; existing opt-out proven
    or a complete, explicitly unimplemented change/testing proposal described.
  - Verify: pinned source paths, feature guards and symbol/include references.
  - Files: `docs/development.md`, dated input-closure evidence.
  - Dependencies: approved source-only scope; no upstream execution.
  - Result: current opt-out absent; generator/seeder/exec paths traced.
    Explicit profile proposed; historical 52-patch control identified, not selected.
- [x] **9. Kernel versus firmware input closure**
  - Acceptance: ordered public/proprietary input inventory with exact known pins,
    unresolved values and licence/provenance limits; fixture mismatch localized.
  - Verify: pinned scripts, build rules, dependency metadata and licence text.
  - Files: `SOURCES.md`, `docs/development.md`, dated input-closure evidence.
  - Dependencies: 8.
  - Result: ordered input recipe, retained `cc_kext`, generated availability
    installation, SDK/target distinction and licence gaps recorded. No build run.
- [x] **10. Publish source-only findings**
  - Acceptance: no Apple binary inputs or third-party code import; no new workflow
    execution; one bounded next experiment and all NOT_RUN limits retained.
  - Verify: project regression checks, citation/privacy review, staged diff,
    unchanged upstream and remote readback.
  - Files: `README.md`, `tasks/todo.md`, dated input-closure evidence.
  - Dependencies: 8 and 9.
  - Result: documentation/evidence only; 22 project tests passed and 13 reviewed
    upstream file hashes verified. Next proposal is profile implementation/tests,
    not KDK acquisition, a kernel link, firmware packaging or device access.

## Kernel-only implementation

- [x] **11. Coherent compile-time profile**
  - Acceptance: strict edits cover persona include/call and exec include/call;
    unknown/duplicate source anchors reject, no fake payload/readiness provider.
  - Verify: RED/GREEN transformation tests and a negative control.
  - Files: `scripts/prepare-kernel.py`, `tests/test_kernel_profile.py`.
  - Result: five focused tests passed (27 project tests); enabling the bootstrap
    in the generated profile was caught by the negative control and restored.
- [x] **12. Isolated local source preparation**
  - Acceptance: pinned clean inputs, explicit profile, fresh output, no generator
    or network/build/device command; a complete receipt only after success.
  - Verify: local Git fixtures, refusal/failure tests, unchanged inputs.
  - Files: `scripts/prepare-kernel.py`, `tests/test_kernel_preparation.py`.
  - Dependencies: 11.
  - Result: 15 local preparation/command tests passed (42 total). Real pinned
    sources prepared separately with all 59 patches; no generator/image access.
- [x] **13. Actual-source preparation and publication**
  - Acceptance: real source/patch result and honest preprocessing/SDK limitations;
    no money spent, new Actions run, Apple binary input or phone write.
  - Verify: pinned source hashes, actual preparer invocation, regression suite,
    staged review and public remote readback.
  - Files: `docs/development.md`, dated evidence, `README.md`, `SOURCES.md`.
  - Dependencies: 12.
  - Result: all 59 real patches applied; 127 files copied; 42 project tests passed.
    Actual-source feature-edge probes and their negative controls passed.
    Full SDK/KDK translation units/link remain BLOCKED; no phone operation or cost.
  - Publication verified: public commit
    `512ffd01dfbc1e1ee326376d15484f6595a31e43`; all 26 project files read back
    byte-for-byte, clean local working tree and no additional Actions run.

## Toward a flash candidate

- [ ] **14. Exact firmware and Apple-input candidates**
  - Acceptance: immutable workspace pins, retained notices and actual Apple
    download/access findings; no mirror treated as an authorized/signed input.
  - Verify: Git trees/history, selected real source and official documentation.
  - Files: `docs/development.md`, dated evidence, `SOURCES.md`.
- [x] **15. Standalone AARCH64 EFI build**
  - Acceptance: real loader and tool hashes, inspected machine/subsystem identity,
    no SDK/KDK requirement or write to the phone.
  - Verify: reviewed BaseTools/compiler setup, actual build, parser/host checks.
  - Files: original build orchestration/tests as needed, dated evidence.
  - Dependencies: compatible Mu Basecore pin from 14.
  - Result: real 36,864-byte loader and 11,264-byte survey app; PE32+/AARCH64
    identity checked. [Build/host evidence](../docs/evidence/2026-12-02-efi-firmware.md).
- [x] **16. Real-source firmware preparation**
  - Acceptance: compatible memory/GIC/boot-manager edits, failures reproduced and
    repaired without erasing the six historical fixture failures.
  - Verify: real pinned-source integration and focused RED/GREEN regressions.
  - Files: original orchestration/tests as needed, dated evidence.
  - Dependencies: 14; actual loader required for the final preparation.
  - Result: actual-source preparation/idempotence passed; eight sanitized RAM
    host cases passed with an overflow negative control. All six upstream checks
    passed under a completed-fixture adapter without changing assertions or the
    original checkout; historical failures retained.
- [ ] **17. Verified standalone XNU build**
  - Acceptance: verified SDK/KDK and real providers, generic ARM64 symbol closure,
    inspected kernel artifact; no dummy library or unconditional success.
  - Verify: actual production compilation/link and artifact inspection.
  - Files: isolated build tooling/tests, dated evidence.
  - Dependencies: 14 and complete authorized Apple/tool inputs.
  - First input check: manual free macOS job to authenticate and inspect the pinned
    KDK mirror candidate without installing it. A passing inventory is not a link
    or licence clearance.
  - Result: KDK native inventory passed, with no `libcc_kext.a` in either payload.
    Native SDK inventory also passed: no `libcc_kext.a`/`.tbd` in the selected
    macOS 27.0 or iPhoneOS 27.1 SDKs. A real generic-arm64 provider and permitted
    input use are required before the remaining dependency stages/kernel link.
  - Correction: `cc_kext` is compiler-rt, not corecrypto. Earlier inventories did
    not inspect Clang's resource directory or `libclang_rt.cc_kext*.a`.
    First native toolchain inventory passed 88 tests but rejected its architecture
    list. Source-backed Darwin-slice correction: native follow-up passed all 90
    tests and found both real archives with generic arm64 and four defined
    profiling symbols. A further native run passed all 98 tests and verified
    291 / 182 `ARM64_ALL` object headers; six profiling objects/indexes were present;
    zero artifacts. Full ABI/link and permitted use remain open. No input staged.
  - Private-use continuation: real local availability generation completed
    (pinned data ends at iOS 17.3); separate strict AES/MD5/abort host controls
    passed after retained recipe/header/sanitizer failures. The new private-output
    native build experiment passed 109 tests on the actual runner and completed
    real staging/KDK merge/header export. Firehose failed on `TargetConditionals.h`;
    the genuine-SDK-header correction passed 111 local tests and workflow lint.
    A native follow-up is pending; the standalone kernel build was not reached.
  - The follow-up passed 111 tests, built/checked real ARM64 firehose and completed
    XNU `make build` with exit 0. The final artifact locator used the wrong name/
    root; no kernel bytes were inspected. The canonical embedded-target locator
    and real-loader parser path passed 115 local tests; native validation pending.
  - Third native result: all 115 tests passed and the real 18,978,872-byte generic
    ARM64 executable was located/hashed. The sanitized inspector compiled then
    aborted with SIGABRT; no loader acceptance or local kernel delivery. A small
    separate native sanitizer diagnostic is next; no blind full-build retry.
  - Native smoke diagnosis completed: 129 tests passed; the opt-in leak option
    aborts clean startup as unsupported. Clean ASan/UBSan and both intentional
    fatal controls work without it. Correct only that unavailable option, report
    leak detection NOT RUN and retain all real-loader acceptance gates.
  - **Technical build/parser milestone complete:** fourth native run passed 131
    tests, built/hashed the actual generic ARM64 kernel, accepted 10 segments
    with the real EFI parser under fatal ASan/UBSan and rechecked unchanged input
    repositories. No local kernel, runtime or licence clearance is inferred.
- [ ] **18. Firmware, package and target readiness**
  - Acceptance: actual 4 MiB firmware with the selected loader, coherent profile,
    checked container/target capacity and a concrete recovery route.
  - Verify: build, independent package inspection and live target facts.
  - Files: isolated packaging tooling/tests, dated evidence.
  - Dependencies: 15-17; not equivalent to iOS 27 runtime acceptance.
  - Partial result: real 4 MiB FD, exact embedded-loader match, Windows UFP
    exclusions verified from FFS bytes; 112-byte BootShim built. No kernel,
    BOOT package or verified target/recovery yet.
  - Earlier USB observation: no matching Download-mode interface; do not infer
    the earlier connection is still present or that model/layout is verified.
  - Fresh FD/loader/shim checks passed; DTB matched the pinned board-overlay blob.
    A real 4,573,184-byte Android prefix was built/checked, without XNU/trailer or
    a flash archive. Independent BOOT container checks have eight focused tests;
    no complete real package has been inspected. The 11:03 UTC USB query again
    found zero matching Download-mode interfaces.
  - Actual continuation: the authenticated received kernel is now in a complete
    **23,552,376-byte BOOT**; independent component/container/TAR readback passed.
    A BOOT-only TAR remains explicitly NOT-FLASH-CLEARED. The supplied original
    stock set passed full checksum checks and provides actual BOOT/recovery/PIT
    reference bytes. Both stock image lengths support the same 4096-byte unit;
    the candidate fits the offline reference, not a verified live capacity.
  - Reconnected at 12:45 UTC: two Samsung Download-mode interfaces, status OK.
    OEM unlock is reaffirmed by the owner; live model/SWREV/layout and a tested
    recovery transport remain open. No driver change or phone write.
- [ ] **19. Actual iOS 27 userspace/ABI integration**
  - Acceptance: verified real 27.x system/root inputs, matching loader/kernel/
    launch-cache/ABI contracts and actual first-process/UI evidence on the target.
  - Partial result: Apple-hosted 27.2/24B119 BuildManifest identity checked using
    seven bounded ranges; no full IPSW, payload extraction or ABI changes.
    Baseline shared-region/spawn/helper gates require further verification.
  - Kernel-only builds and offline BOOT checks cannot complete this task.
  - Next slice: actual OS/SystemOS AEA prefix metadata checked; a pinned sparse
    reader and separate no-export native probe are implemented for the actual
    SystemVersion.plist and launchd. Twelve focused / 163 full tests passed.
    No actual userspace file, ABI change or native extraction result yet.
  - First native probe 46894378261 passed 163 tests and the fixed prefix, then
    refused the actual FCS 301 before tool acquisition/extraction; zero artifacts.
    The exact same-key HTTPS one-hop correction passed 17 focused / 168 full
    tests and a local HTTP-200/no-body control. Corrected native result pending.
  - Corrected native probe 46897164744 succeeded: 168 tests, exact one-hop FCS,
    actual 27.2/24B119 plist (571 bytes) and ARM64e launchd (639,568 bytes), zero
    artifacts. No binary/key export or Apple-program execution. Loading/cache/
    spawn ABI, complete root, first process and UI remain unverified.
  - Next bounded slice implemented: exact dyld/launch-cache reads, prior-file
    hash gates and pure Mach-O/binary-plist metadata inspectors. 188 tests passed;
    native four-file validation pending. No baseline helper/kernel guard change.
  - Four-file native run 46900017367 passed 188 tests and extraction, then refused
    the cache table without numeric observations. Failure retained; a diagnostic
    correction passes 191 tests with all acceptance ceilings unchanged.
  - Native diagnosis 46901190426 passed 191 tests: the 2,534,094-byte cache has
    86,930 declared objects, above our 50,000 ceiling; all other trailer predicates
    pass. Partial launchd/dyld command metadata retained, cache graph not parsed.
    No threshold changed; parser-budget decision remains open.
  - Owner decision: maintain current limits; proposed budget expansion declined.
    Original 50,000 objects / 100,000 visits / depth 32 / 4 MiB remain enforced.
    Actual larger launch-cache validation is BLOCKED; no bypass or new retry.
  - Subsequent owner instruction supersedes only the object ceiling: raise the
    code-imposed limit to 100,000 objects, with every other budget unchanged.
    194 local tests pass, including valid 86,930/exact-100,000 fixtures and
    over-limit/traversal refusals. Native real-cache follow-up pending.
  - Native follow-up 46911133597 succeeded: 194 tests, all four selected file
    inspections, unchanged reference hashes and zero artifacts. Actual cache:
    86,930 objects / 732 daemons / zero agents; no modification or export.
    Parser-budget refusal resolved; handoff/ABI/root/runtime remain open.
  - [x] Shared-cache inspector: original bounded-prefix inspector and seven new
    tests; 201 Python tests pass. Actual geometry acquisition remains pending.
  - [x] Header-only acquisition: pinned AEA/APFS readers, fixed SystemOS/cache
    paths, bounded HTTP and prefix output, with original transport/path tests.
    Implementation and separate workflow ready: 210 Python / 11 Go local tests
    pass; native reader compilation and acquisition still pending.
  - [x] Native geometry evidence: separate free public-only no-export workflow,
    actual source/prefix hashes and numeric result; no kernel/phone modification.
    Run 46950606288 passed 210 Python / 11 Go native tests and all command phases;
    39 sparse ranges / 4,168,221 bytes, zero artifacts. Actual required virtual
    span is 7,106,510,848 bytes, beyond the six-GiB baseline.
  - [x] B2L-only seven-GiB geometry derivative: real fresh source preparation
    applied all 59 patches with reviewed evidence and the original baseline
    untouched. Actual macro-block C checks passed for B2L/non-B2L/other board.
    221 project tests pass; the full native kernel build remains separate.
  - [x] Native geometry-derivative kernel build/parser inspection: run
    46955774360 passed 221 tests, both native macro checks and real build/parser
    stages. Actual kernel 18,978,872 bytes; ten segments accepted under fatal
    sanitizers. Zero artifacts, no local receipt or runtime. Watcher connection
    failure recovered without another build; all pins/flags preserved.
  - [x] Cache-family metadata: bounded identity/mapping/slide checks for the 79
    declared subcaches, without copying payloads or changing the spawn ABI.
    Implementation/local checks pass 223 Python / 15 Go tests; member-identity
    bypass mutation caught. Separate native no-export acquisition is pending.
    First run refused the table; native numeric diagnosis found its valid
    referenced 4,424-byte range outside the header prefix. Exact-range correction
    passes 224 Python / 16 Go checks; real-family follow-up remains pending.
    Native run 46968922402 succeeded: all 79 identities, 105 non-overlapping
    mapping intervals, 18 v5/16-KiB slide regions, seven-GiB fit; 224 Python /
    16 Go tests, zero artifacts. Payload/signature/runtime acceptance not inferred.
  - [ ] Actual spawn-attribute setter/layout evidence and bounded B2L adaptation,
    without discarding unknown fields or copying external patches speculatively.
    Original bounded fixed-function probe now implemented; 232 Python / 27 Go
    local tests, including end-to-end in-memory acquisition. Separate no-export
    native assembler/actual-function evidence is next. Kernel ABI unchanged.
    Native run 46976269390 succeeded (232 Python / 27 Go): seven functions /
    1032 bytes, exact assembler control, zero artifacts. Security setter stores
    32 bits at 0xac versus the older uint16_t field; do not apply a tail-only
    external adjustment. Leaf provenance and changed-field semantics remain open.
    Follow-up 46979968597 passed 234 Python / 31 Go: 56 setters, 19 whole-leaf
    proofs, 37 unclassified. Named task-security/sanitizer APIs write 0xac/0xb0;
    their semantics must not be silently discarded. Kernel remains unchanged.
    Original security-wrapper control matched all 60 actual bytes (243 native
    tests). A limited guarded decoder now passes host fatal ASan/UBSan tests.
    Separate real source preparation applied 59 patches; UTF-8 regression fixed
    after preserving the CP1252 failure; B2L/non-B2L routing blocks compile.
    Full modern-policy/sanitizer support is not implemented. Separate no-export
    native guarded build is next; userspace/root/runtime/flash remain open.
    Native run 46990867898 succeeded: 251 Python tests, fatal sanitized original
    C tests, both geometry macros, actual XNU build and EFI acceptance of ten
    segments. Guarded kernel SHA256 ec384cfa2c67a4096d44ec1bd1334852eea5dc353d6e588a37bc4abe0b33b5e5.
    Zero artifacts/local receipt/new BOOT. This does not complete task 19 or
    full modern-policy/sanitizer/root/runtime integration.
  - [x] Local AppOS byte-input closure: complete 16-MiB fixed DEFLATE member,
    exact size/CRC/manifest SHA384 plus independent local readback; 19 ranges /
    8,973,867 bytes. Private APFS-shaped image, not mounted or a populated root.
  - [ ] Resolve a sufficiently sized authorized root/scratch/delivery workspace,
    without spending, exposing firmware or deleting unrelated/local private work.
    Owner approved only fixed-volume capacity/format/new private-directory work;
    D: workspace created with about 250 GB free and verified owner-only ACL.
    Existing AI/connection costs are accounted for; no extra spending permitted.
    Complete-input collector now passes 272 Python tests and exact manifest
    cross-checks; OS/SystemOS full acquisition is next. Cloud delivery, full-root
    construction and validated flash transport remain unresolved.
- [x] **20. Temporary encrypted kernel delivery**
  - Acceptance: one encrypted-only GitHub artifact, local full authentication and
    own-run hash/size/header checks, then removal of only that temporary artifact.
    No promise of erasing all traces and no plaintext/private-key publication.
  - Actual result: run 46881723402 passed 147 native tests, rebuilt/validated the
    baseline and uploaded exactly one encrypted file. Local full authentication,
    own-run hash/size/header and actual fatal-sanitizer EFI parsing passed.
    Artifact 15606371110 was deleted only afterward (204, then 404 / zero remaining).
    Private identity stayed local; historical runs/evidence were not removed.
