# HFS metadata conversion boundaries — source inspection only

This is source research during the separate numeric-inode observation. It is
**not** an HFS conversion implementation, a copied root or a replay test.
No writer, new formatter, mount or handset command was executed for this record.
The owner's deferred optional copier smoke remains **NOT RUN**.

## References inspected

- Apple HFS pin `124b970fd5390f1c2cd6f985478616a04f6eeb1f`:
  [`core/hfs_format.h`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_format.h),
  [`core/hfs_catalog.c`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_catalog.c),
  [`core/hfs_vfsutils.c`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_vfsutils.c),
  [`core/hfs_journal.{c,h}`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_journal.c)
  and
  [`lib_fsck_hfs/fsck_journal.c`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/lib_fsck_hfs/fsck_journal.c).
- Apple's archived [TN1150](https://developer.apple.com/library/archive/technotes/tn/tn1150.html):
  primitive dates, BSD metadata, names, hardlinks and journal structures.
  It is an older format reference, not a complete description of later flags.
- Privately retained `justtestingafewthings/libdmg-hfsplus` pin
  `a220c95d4b5693bf52f2ff018d06e2c65814f635`:
  `hfs/manifest.c`, `hfs/xattr.c` and `includes/hfs/hfsplus.h`.
  This project's verifier-unwind repair does not accept its importer as a copier.

## Required distinctions before conversion

1. **Times are not interchangeable integers.** APFS numeric observations preserve
   four raw nanosecond values. Classic HFS dates are unsigned 32-bit seconds from
   1904; the pinned Apple code also recognizes per-record
   `kHFSCatExpandedTimesMask` and a volume expanded-times flag. Its catalog reads
   pass that flag to `to_bsd_time`. Neither blindly adding an epoch offset nor
   silently treating 2040 as every supported mode's maximum is justified.
   The selected mode, range checks and any subsecond loss need explicit tests
   and a counted conversion receipt. Retain the original numeric sidecar.
2. **UID/GID/mode fit structurally; flags need classification.** HFS BSD records
   have 32-bit owner/group, 16-bit mode, 8-bit owner flags and 8-bit admin flags.
   Apple catalog writes take flag bits 0–7 and 16–23 respectively. APFS internal
   inode flags, protection classes and other BSD flag bits are not established
   HFS mappings. Preserve/refuse unsupported semantics rather than masking them.
   Already decoded ordinary file data must not acquire stale compression
   metadata that would make a reader decompress it a second time.
3. **Hardlinks require native topology, not repeated contents.** HFS uses link
   stubs and a private backing-inode directory; some stub fields have link-chain
   rather than ownership meanings. Allocate HFS catalog IDs independently of
   source `(component, inode)` IDs, and reconcile every alias and its link count.
4. **Names and attributes have different representations.** HFSX still requires
   HFS-compatible decomposed UTF-16 names and binary catalog ordering.
   APFS UTF-8 byte/name bounds alone do not prove this representation or rule
   out decomposition collisions. FinderInfo is a fixed catalog payload; a
   resource fork is a real fork, not an arbitrary inline attribute.
5. **The candidate native importer is not a blob-index interface.**
   `manifest.c` opens a host tree/storage directory, checks host paths/inodes,
   limits its whole JSON document to 256 MiB and accepts only bounded ASCII
   inline xattrs. `setAttribute` writes inline data records. Do not feed it the
   current concatenated content store as if it supported per-file byte ranges,
   publish firmware paths, or assume arbitrary large/Unicode xattrs are supported.
   These source constraints need an explicit integration design and real-class
   copier tests, not a permissive manifest or a raised guard.

## Journal follow-up remains unimplemented

The pinned `journal_create` initializes a complete journal header, including
geometry, start/end at the first data sector, sequence state and a checksummed
write. `hfs_vfsutils.c` handles the need-init state through that creation path;
clearing the JIB flag alone does not reproduce it.

The independent userspace `lib_fsck_hfs` replay implementation accepts a
byte-offset writer callback and falls back to the supplied block size when a
regular-file ioctl is unavailable. It also examines possible transactions past
the advertised end and treats some malformed transaction cases as termination.
Therefore command success alone would not prove replay of a nonempty control:
check actual callback ranges/bytes, checksum-negative behavior and unchanged
out-of-scope bytes. A portable/native reference harness has **not** been built
or run. The original journal fixture still has need-init flags **5**.

Full metadata export, an explicit conversion policy, genuine initialization and
nonempty replay, HFS writer acceptance and matched bootstrap/system packaging
remain separate requirements. No flash clearance follows from these sources.
