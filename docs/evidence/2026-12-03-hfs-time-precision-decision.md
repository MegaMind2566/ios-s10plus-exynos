# HFS time precision: finding and subsequent owner decision

This is source inspection and accepted-table evidence, not a runtime test or
permission to reduce the metadata-fidelity requirement.

The retained numeric table preserves the original four nanosecond timestamps
as exact integers. Its accepted demand audit counts nonzero subseconds on:

| Timestamp | Source inode values with subseconds |
| --- | ---: |
| Creation | 2,959 |
| Access | 2,959 |
| Modification | 43,539 |
| Metadata change | 487,999 |

These are field counts, not disjoint inode populations. All observed seconds
fit classic HFS structurally; the issue is precision, not a parser cap or
the 2040 boundary.

The pinned Apple HFS source
[`core/hfs_vnops.c:1068-1075`](https://github.com/apple-oss-distributions/hfs/blob/124b970fd5390f1c2cd6f985478616a04f6eeb1f/core/hfs_vnops.c#L1068-L1075)
explicitly reports zero `tv_nsec` for all four fields in `hfs_vnop_getattr`.
The privately retained 229,782-byte source is SHA256
`a07a8cd9bad0e485a6c7248facac3edcf66736727777715f8cf6a86fb77f3f44`.
A sidecar preserves the original values but does not make those HFS runtime
timestamps nanosecond-precise.

The remaining policy alternatives must stay explicit:

1. Retain every original timestamp in a verified sidecar and deliberately map
   HFS fields to seconds, counting every subsecond conversion and acknowledging
   the runtime precision difference. This is **not native timestamp fidelity**.
2. Require equivalent precision through the target runtime API. That needs
   additional kernel/driver or filesystem work, not only an image-generator
   change. No such implementation or runtime acceptance exists.

At this source-inspection checkpoint no timestamp had been converted/applied,
no original value discarded and no policy selected. The original constraint
against silent truncation remained unchanged.

## Subsequent owner selection — 2026-12-03

After being told that a sidecar does not make HFS runtime timestamps
nanosecond-precise, the owner selected **“Sidecar esatto (Recommended)”**:
preserve all original values in a verified archive and use seconds in HFS,
explicitly declaring the reduced precision seen by applications.

This authorizes the separate `exact-sidecar-classic-hfs-seconds-v1` projection,
not loss of the original values, float conversion, rounding/clamping or a claim
of native nanosecond fidelity. The accepted full numeric sidecar remains the
authority; a second export of its original APFS observations is unnecessary.
Copier/journal/root integration and all complete-package/live-restoration gates
remain separate.
