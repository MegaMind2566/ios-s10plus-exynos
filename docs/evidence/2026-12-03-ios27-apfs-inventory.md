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
