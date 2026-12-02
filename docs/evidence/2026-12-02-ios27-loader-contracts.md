# Bounded iOS 27 loading contracts - 2026-12-02

The [actual two-file native probe](2026-12-02-ios27-input-native-02.json) verified
27.2/24B119 and an ARM64e launchd header. It did not inspect dyld, launch-cache
contents, shared-cache bounds, spawn attributes or a root filesystem.

## Next implemented inspection, not kernel adaptation

`ios27-input-probe.py --loader-contracts` keeps the same fixed archive/device,
verified tool, exact FCS policy, ranged-only extraction and child limits. It
adds only `usr/lib/dyld` and `System/Library/xpc/launchd.plist` to the anchored
physical-path selection. Their post-read ceilings are 8 MiB and 4 MiB; existing
plist/launchd limits remain 64 KiB / 8 MiB. The two previously observed file
hashes are now exact reference gates in this mode. Unsupported or missing inputs
fail; there is no whole-image or shared-cache extraction fallback.

The original pure `ios27-loader-contracts.py` inspector checks thin ARM64 Mach-O
headers and exact load-command framing, segment file/VM bounds and overlap, the
iOS build platform, known dylinker identity and the executable entry's file-backed
text extent. It reports bounded counts, version numbers, hashes, libSystem/fixup
presence and code-signature length. Unknown command payloads, thread state,
section contents, actual fixups and signatures are **not validated**. Apple code
is neither executed nor disassembled.

The launch-cache inspector checks a bounded binary-plist trailer/object table,
parsing complexity, daemon/agent dictionary shapes and absence of the port's
owned bootstrap job. Only counts/hash/size are reported, not job paths or
contents. It neither mutates/pads the cache nor establishes a compatible handoff.
No helper, boot argument, model identity, kernel source or root image changes.

## Source and verification boundaries

The format reference is the existing XNU pin's `EXTERNAL_HEADERS/mach-o/loader.h`
(segment/dylinker/build-version/entry/linkedit structures), not imported parser
code. The unchanged port's `scripts/b2l_launch_cache.py` and bootstrap generator
explain the existing four-MiB original-cache/handoff requirement. These references,
`spawn_internal.h`, `shared_region.h` and `b2l-runtime-mode.h` were byte-compared
with their immutable source blobs. The baseline still has the six-GiB shared
region, pre-27 spawn layout and iPhone17,2/23G90 helper gate. None was loosened.

Fifteen initial contract tests and the extended command/workflow tests passed
after RED on missing implementations. The expanded suite has **188 passing
tests**, zero skipped; workflow lint passed. Review found that an initially
generic negative test also accepted an unrelated entry rejection, hiding removal
of a segment bound. Requiring the specific segment/linkedit error fixed that
test gap. Both segment-bound and exact-reference-hash mutations are now caught.
Original fixtures are metadata only, not runnable Apple programs. Private
source/mutation records remain in `out/experiments/ios27-loader-contracts-01/`.

The workflow now selects this exact four-file mode. One native acquisition is
next; dyld/cache acceptance and 27.x loading/ABI/runtime remain **NOT RUN**.

## First native result: extraction succeeded, cache table refused

[Run 46900017367](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46900017367),
source **fd848d1ece87b056c5f654285fdc87e7050f74a9**, completed at **14:13:46 UTC**.
All **188 native tests** passed; ranged extraction returned **0**, but file
inspection refused `launch_cache_table_invalid`. The
[reviewed failure record](2026-12-02-ios27-loader-native-01.json) is not four-file
acceptance. The original source did not retain the rejected numeric trailer
fields or preceding partial load-command reports; their values are unknown.
Actual log/report/metadata and the zero-artifact response are retained in
`out/experiments/ios27-loader-native-01/`.

The diagnostic correction keeps every existing acceptance predicate, including
the **50,000-object** ceiling. On refusal it retains only numeric trailer fields,
fixed predicate booleans and preceding checked metadata, explicitly under a
failed/partial result. No cache payload, job text or arbitrary diagnostic string
is printed. Two new regressions first failed; a third exercises collector
propagation. **191 full tests** passed, and the collector regression proves
partial observations cannot become acceptance.
One native diagnostic is next, not an unexplained retry or threshold increase.

An independent source check also confirms the baseline loader's **iPhone17,2 /
D94 / scale 3** presentation and its helper's **23G90** gate. The selected input
is **iPhone12,1 / n104ap / 24B119**. Their agreement requires an actual coherent
profile review, not merely replacing a build string; Samsung driver identity
and all baseline properties remain unchanged.

## Native diagnosis: the project's object ceiling, not a bad table extent

[Run 46901190426](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46901190426)
used **4fd1e701a0eba376ca4d0924e1a5427ed17db5a4** and completed at **14:19:43 UTC**.
All **191 native tests** passed, extraction again returned 0, and the diagnostic
correctly remained FAILED with zero artifacts. The
[reviewed result](2026-12-02-ios27-loader-native-02.json) records the exact cause:

- The **2,534,094-byte** cache declares **86,930 objects**, exceeding our
  deliberately conservative **50,000-object** parser ceiling.
- Four-byte offset/reference widths, root index 0 and table extent all pass the
  existing trailer checks. The table begins at byte **2,186,342**.
- The cache object graph was **not parsed or accepted**. Neither its contents nor
  a cache handoff is validated merely because the other trailer checks pass.
- Partial real launchd/dyld command checks are now retained: launchd has five
  segments / 27 commands and the expected dyld/libSystem identities; dyld is an
  ARM64e `MH_DYLINKER`, **1,446,480 bytes**, seven segments / 20 commands.
  Both declare iOS **27.2.0**, SDK **27.2.0**, and chained fixups. These are
  metadata checks, not signature, fixup, spawn or execution validation.

No ceiling or test was changed after this diagnosis. A parser-budget change
must be explicit and reviewed rather than quietly raising a threshold to turn
the job green. Native input files remain unexported; actual reports/logs stay in
`out/experiments/ios27-loader-native-02/`. No job remains running.

## Owner decision: retain the existing budgets

After reviewing the actual object count, the owner selected **maintain the
current limits**, declining the proposed 100,000-object / 500,000-visit expansion.
The original **50,000 objects / 100,000 visits / depth 32 / 4 MiB** remain.
No code, test, threshold or acceptance status was changed to accommodate the
larger cache, and no further job was dispatched.

This leaves a concrete blocked validation, not a damaged-cache diagnosis or a
completed root integration. The independent real launchd/dyld command metadata
remains evidence within its stated limits. Shared-cache/spawn ABI, coherent
device presentation, userspace root and live target/recovery still remain open.

## Subsequent owner instruction: raise the code-imposed object ceiling

The owner asked where 50,000 came from. It was introduced by this project in
`fd848d1`, not found in Apple/Samsung documentation or the binary-plist format,
and was not derived from measured resource requirements. Exceeding it was a
refusal by our inspector, not evidence that iOS or the cache was incompatible.
After that clarification, the owner explicitly requested an increase.

`MAX_CACHE_OBJECTS` is now **100,000**, shared by the acceptance check and numeric
diagnostic. The **100,000 visits / depth 32 / 4 MiB** limits and all other
input/extraction/time/privacy guards remain unchanged. No per-file bypass,
skipped validation or firmware/kernel change was introduced. This later owner
instruction supersedes only the earlier object-ceiling decision.

Real original binary-plist fixtures with **86,930** and exactly **100,000**
declared objects now parse successfully. A structurally complete **100,001**
fixture refuses before `plistlib.loads`; a small-object fixture with more than
100,000 traversal visits still refuses. A malformed 50,001-object table also
still refuses on its extent rather than being accepted by the increased budget.
The new expected behavior first failed against the old ceiling, then **194 full
tests** passed, zero skipped; workflow lint passed. Both restoring 50,000 and
overshooting to 100,001 were detected by mutation controls.

One native four-file validation is next. The existing public-only standard
`xcode-27` workflow, ten-minute job limit and zero-artifact policy are unchanged.
GitHub's current official billing/runner documentation confirms that standard
hosted runners in public repositories are free, unlike larger paid runners.
This statement concerns GitHub execution, not any separate AI/API subscription.
Private verification is in `out/experiments/ios27-cache-budget-01/`.

## Completed native check under the owner-approved object ceiling

[Run 46911133597](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46911133597)
used **a6e6b60639ef8cda1c5a01be1edd636eff244524** and completed successfully at
**15:10:09 UTC**. All **194 native tests** passed, extraction returned 0, and the
unchanged reference hashes and all four selected file inspections passed.
The [reviewed native record](2026-12-02-ios27-loader-native-03.json) matches the
actual metadata/report/log and zero-artifact response retained under
`out/experiments/ios27-loader-native-03/`.

The actual **2,534,094-byte** binary launch-cache now parses within the
100,000-object ceiling and the unchanged visit/depth/file budgets. It declares
**86,930 objects**, with **732 daemon entries** and **zero agent entries** in the
inspected dictionaries. SHA256:
`7e241a31f72fdd6026c156180b9c43fc415a8fcd897c6b9399b75844fbeb42c6`.
No owned bootstrap job was present and no cache bytes were modified or exported.
The actual launchd/dyld version, command metadata and hashes match the preceding
partial observations.

This removes the inspector's self-imposed object-count refusal. It establishes
only bounded four-file inspection, not complete job semantics, cache signature,
handoff compatibility, shared-cache mapping, spawn ABI, a populated root or
execution on Exynos. No phone operation, binary/key export or new paid service
occurred. No job remains running.
