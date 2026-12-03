# Local APFS inventory before root-image copying

The complete 24B119 plaintext input set is verified; its image byte lengths are
not the eventual populated HFS payload size. This separate local slice measures
physical directory entries, unique regular-file logical sizes, hardlink aliases
and symlinks, without a mount or content-copy attempt.

## Original helper and bounds

`scripts/root-apfs-inventory.go` is the standard-library traversal/counter;
`scripts/root-apfs-local-main.go` adapts only the already pinned go-apfs public
`OpenReader`, `ReadDirID`, `OpenFileID` and `Readlink` API. Neither the upstream
reader nor any sparse remote probe is modified.

Per component: at most **250,000 entries**, depth **64**, **255-byte names**,
**4096-byte paths/link targets**, **16-GiB individual logical files**, **64-GiB
aggregate unique regular data**, and **128 MiB of private JSONL output**. These
are local analysis budgets, not format/hardware limits. Physical directory
cycles/aliases, duplicate names, contradictory inode types, unknown node kinds,
read/output errors and exceeded budgets fail; symlinks are recorded, not followed.

Private records contain paths/inodes/link targets and the reader's Go mode bits
for regular files. Public reports may include only aggregate counts, sizes and
inventory hashes. The API does **not** expose complete ownership/xattr metadata;
the helper explicitly leaves ownership/xattr availability, all-file hashing and
copy fidelity false. A completed traversal is not a faithful root copy, APFS
seal/signature, N104 resource profile, HFS filesystem or runtime.

## Tooling and verification so far

The official **Go 1.27.4 Linux amd64** archive was privately staged and pinned to
70,680,823 bytes / SHA256
`7226736c2339719cda28fbf3a54d71aa63bcefe376e98cef00034268dab24840`.
All 17,375 archive entries were checked before safe-path extraction;
the unchanged Go BSD notice and PATENTS remain with the toolchain. Isolated
`go version` returned the exact expected version/OS/architecture. No system
package or global configuration was installed/changed; telemetry is disabled.

Four original standard-library Go tests passed after RED on the absent helper.
They cover exact footprint/budget boundaries, hardlink accounting, no symlink
following, deterministic output order, malformed entries/cycles and failures.
Two additional CLI fixtures are staged for the actual module/native build.
The existing **289 Python tests** and earlier sparse-probe Go results remain
separate; no new native module build or actual full inventory is claimed yet.

The private native build uses go-apfs **v1.0.33**, immutable source
`7276edc9498844cb9bc19708372f50b6af5983b8`, the retained module h1 sums and exact
`reader.go` SHA256. Module/tool caches, home/temp and raw logs are fresh/owned;
Go's public proxy/checksum database remain enabled, automatic toolchain/VCS
fallback and inherited credentials are excluded. The existing lzfse-cgo
v1.3.0 dependency's Cgo include/build boundary was inspected; no setup/install
script, library-registration patch or package manager is run.

Private records: `ios27-apfs-inventory-tooling-01` and
`ios27-apfs-inventory-build-01` under the ignored experiment directory.

## Actual native helper compilation

The first full module build passed all six original Go tests and produced a real
x86_64 ELF. The subsequent formatter check found one alignment space; its initial
assertion lost the diff, so a separate retained diagnostic reproduced the exact
one-space finding. The source was corrected, not a check disabled. Removing the
unique-byte guard is also caught by its boundary fixture.

A fresh second build used the exact final formatted source, retained module/cache
inputs with proxy fallback disabled, passed all **six native Go tests** and built
the **5,264,368-byte** helper, SHA256
`545f44c1baec02fc2273cac98debebb07ab37e979667c3c2b500c76f294da218`.
The [reviewed build receipt](2026-12-03-ios27-apfs-helper-build.json) binds all four
source/test hashes. The earlier ELF and failed formatting diagnostic are retained;
its equal byte length does not establish binary identity.

This is helper runtime/build evidence, not an actual complete-image inventory.
No filesystem mount, root creation, source-library patch, binary upload or phone
operation occurred.

The first actual three-component inventory is now running from published source
**756560b**, with the exact final ELF, reverified private workspace ACL and the
accepted input-set receipt. Each component has a native 900-second timeout;
private JSONL output is independently re-read/count/hash checked after success.
Wait for its automatic completion rather than polling. No actual traversal
result is claimed by this launch checkpoint.

## Actual first traversal: two complete components, OS budget refusal

The [source-756560b run](2026-12-03-ios27-apfs-inventory-local-01.json) completed
SystemOS (**3146 entries**, **7,507,910,002 unique regular logical bytes**) and
AppOS (**1309 entries**, **18,214,059 unique regular logical bytes**). Both private
JSONL manifests passed independent count/hash readback.

OS failed closed with `inventory_entry_budget_refused` after **249,980 entries**,
not a completed 250,000-entry traversal. The guard can refuse a directory whose
children exceed the remaining allowance before emitting those children.
Its **52,338,725-byte** partial and failed report are intact. The overall run
remains **FAILED**; partial OS byte totals are not the complete root footprint.

A separate bounded read-only
[volume-counter diagnostic](2026-12-03-ios27-apfs-volume-diagnostic.json), not a
retry or limit override, observed **226,987 declared files / 258,298 directories /
2713 symlinks**, sum **487,998**, with zero snapshots/other objects. Declared
superblock counts are not independently traversed directory-entry totals;
hardlink aliases can matter separately. The directory count alone exceeds our
250,000-entry budget.

The failed OS manifest was independently re-read: 249,980 valid JSONL records,
matching file length, SHA256 recorded, maximum observed depth **12** and path
length **270 bytes**. The unchanged helper's final emitted record is a directory
at depth four / 56 path bytes; the entry allowance is the diagnosed bottleneck,
not a download/decryption failure. No budget was raised, source image changed or
failed traversal retried. The counter helper passed two additional original Go
scalar/overflow fixtures; those are separate from the six inventory tests.

An increased entry allowance needs an explicit owner decision under the written
quality floor. All other traversal/output/time/readback/privacy limits remain
unchanged, and complete copy fidelity is still unverified even for the two
completed inventories.

## Owner-approved entry ceiling, unchanged remaining guards

The owner subsequently selected **750,000 elements** explicitly. Only
`defaultInventoryLimits().Entries` changes from 250,000 to 750,000; all remaining
bounds and the native runner/reader path are byte-for-byte unchanged. No
SystemOS/AppOS rerun or image download is needed.

The new fixture first failed under the old ceiling, then exercised exactly
750,000 inert entries and refusal immediately above it while asserting every
other default bound. A fresh third native helper build passed **seven original
Go tests**, unchanged module sums and formatter checks. Its
[source-bound receipt](2026-12-03-ios27-apfs-750k-helper-build.json) records the
new ELF SHA256 `1d0176a7f77963176ce2ffda163f7af1716a418d0860d45fff651aa04261daa8`.
All earlier helpers, failed partials and completed inventories remain preserved.
The approved OS-only traversal is the next actual experiment, not yet complete.

## Completed approved OS-only continuation

The source-**40e42a2f5addd8849b2438a6642e2c748fb520a3** experiment now completed
OS with **513,068 entries**, **226,987 unique regular files**, **25,069 hardlink
aliases**, **258,299 directories** (including the traversal root) and **2713
symlinks**. The **106,822,770-byte** private JSONL passed independent full count/
hash readback within the unchanged 128-MiB output limit. The earlier failed OS
partial was rehashed and preserved; SystemOS/AppOS manifests were reverified,
not traversed again. The OS plaintext reference was also rechecked before work.

The [reviewed combined checkpoint](2026-12-03-ios27-apfs-inventories-complete.json)
measures **21,493,446,736 unique regular logical bytes** across all components:
OS 13,967,322,675; SystemOS 7,507,910,002; AppOS 18,214,059. This excludes HFS
metadata/journal/free space and is not the final image length. It also does not
deduplicate identical content between components or add any runtime files.

The completed OS traversal also reconciles with the separately observed declared
volume counters: unique regular files and symlinks match exactly; traversed
directories equal declared directories plus the traversal root; total entries
equal the declared object sum plus 25,069 hardlink aliases and that root. This
cross-check is stronger than accepting the new budget alone, but is not a seal
or every-content/metadata-copy proof.

Ownership and complete xattr metadata, every copied file's content, HFS
construction/checking, N104/helper/bootstrap integration and runtime remain
unverified. Completed physical inventories are not a populated flash package.
