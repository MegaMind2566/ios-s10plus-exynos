# Bounded raw attribute stream readback

The actual typed OS sample left two `com.apple.ResourceFork` values unread:
**1552** and **263751 bytes**. This separate helper reads raw attribute bytes,
not decoded executable data, from the already accepted immutable OS image.

`root-apfs-stream.go` validates all mappings before output: 1 MiB maximum logical
size, at most 256 extents, contiguous coverage, no gaps/overlaps/zero physical
address/out-of-image allocation, and exact logical bytes excluding allocation
padding. Short reads/writes fail. `root-apfs-stream-main.go` uses the same pinned
public inode/extent/Fext APIs, exact inode/attribute identities, unencrypted
known-flag records and exclusive output creation. Source images are opened
read-only. Failed outputs stay private/unaccepted.

Four original Go data/geometry/size/short-read/CLI fixtures pass after RED.
The actual native build against unchanged go-apfs/module sums also passed four
tests and produced a 5,507,440-byte ELF, SHA256
`0f52cd230d633d43da4fe7a3c6d5521a1d99dd1f66f050bbf232c94149c67ff7`.
Source/test hashes are retained privately in
`out/experiments/ios27-apfs-stream-source-01/build-result.json`.

Actual attribute acquisition/readback is next, not yet claimed. Each output
requires independent full-file hash/length readback. This is not a full metadata
export, copier, initialized HFS journal, populated root or flash clearance.
