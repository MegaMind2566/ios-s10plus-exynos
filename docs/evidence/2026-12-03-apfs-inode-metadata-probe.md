# Bounded typed inode metadata probe

The completed physical inventories expose regular-file size/Go mode, but not
full ownership/xattr metadata. The same pinned go-apfs module also has public
typed filesystem-record APIs; a separate helper can inspect those without
patching the library or mounting/copying a filesystem.

`root-apfs-inode-metadata.go` projects exactly one matching inode plus bounded
xattr metadata: numeric UID/GID/POSIX mode, raw BSD/internal/protection fields,
link/child count, embedded-value SHA256s and explicitly unread stream-backed
attributes. It retains other record-type numbers without treating them as
implemented copying semantics. It never outputs attribute bytes, maps unsupported
protection classes to a false capability, or grants copy/flash acceptance.

`root-apfs-inode-main.go` uses the pinned legacy public OMap/filesystem record
lookup on at most eight explicit physical inode IDs in a regular accepted image.
It checks exact object matches, one inode, at most 256 records, 64 xattrs,
255-byte names and 1 MiB embedded data per inode. Private ID/path selections
must come from reverified original inventories, not arbitrary host paths.

Source contract: go-apfs **v1.0.33**, immutable source
`7276edc9498844cb9bc19708372f50b6af5983b8`, public `types.JInodeVal`,
`JXattrValT/JXattrDstreamT`, `GetFSRecordsForOid` and read-only `disk.Open`.
No upstream source/registration patch or dependency upgrade is used.

Four original typed-record/CLI tests passed after a missing-function RED. They
cover scalar preservation, missing/duplicate/mismatched IDs, malformed xattrs
and the refusal to label unread stream data complete. Full final-source native
compilation and actual accepted-image sampling are next; no such observation is
claimed yet. This sample is not a full metadata export or root copier.

The exact final formatted source now passed all four native Go tests and built a
**5,387,792-byte** ELF, SHA256
`6f2ed5b13222be4928b5de4cdf78240b1597271b7a281c8a240a380bd8519b39`,
using unchanged module sums and proxy-disabled existing caches. The
[source-bound receipt](2026-12-03-apfs-inode-probe-build.json) records every source/
test hash. No upstream module was patched or system package installed.

## Actual selected records, with a retained selector failure

The first selection stopped **before native execution**: it assumed AppOS had
a physical `/Applications` directory. Reverified inventories show AppOS contains
`/System` instead. OS's requested paths and the SystemOS cache path were present.
The failed selection and read-only diagnosis remain in private `local-01`
records; no parser, guard, image or budget was changed to conceal it.

A fresh source-**c7abc423c7ecde84b780ca9183c4705ccf5c5aa6** experiment changed
only that AppOS directory selection. All eight selected inode records then
returned UID/GID/POSIX mode: four OS, two SystemOS and two AppOS. Four sampled OS
xattrs include **two stream-backed attributes left explicitly unread**; no
attribute bytes were exported or applied. See
[reviewed native sample](2026-12-03-apfs-inode-probe-local-02.json).

This proves the second public API exposes the sampled metadata, not every inode/
xattr, a faithful full copier, protection-policy semantics or a working root.
The two unread streams and other required metadata remain real work, never
replaced with zero/empty placeholders.
