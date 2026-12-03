# Private host HFSX formatter fixture: preparation

This slice is **not** a populated iOS filesystem or a phone write. It tests a
fresh 64-MiB original regular-file filesystem only, inside a new owned private
directory, with no mount, driver, escalation or global package installation.

## Host tool provenance, not full binary/security clearance

The official Ubuntu noble hfsprogs **540.1.linux3-5build3 / amd64** package is
166,708 bytes, SHA256
`21aab68916cdba913b8571f1d83285f958878d2378255ee87a225575b917b77f`.
The retained existing APT metadata and
[official HTTPS download page](https://packages.ubuntu.com/noble/amd64/hfsprogs/download)
agree exactly. The official archive download matched; only the two ELF programs
and complete copyright notice were privately extracted:

| Private file | Bytes | SHA256 |
| --- | ---: | --- |
| `mkfs.hfsplus` | 45,424 | `c33793b0d85ee40ee4e45488c67ac910f57c18f614c1c300fe7952b117d09242` |
| `fsck.hfsplus` | 287,696 | `552993bcce0621dd2dc78919dca551c00de8fcefeb616e6ece8e13e036776aff` |
| `copyright` | 21,820 | `78cd06e21475e60d6a30071e2c938dd7b3322b7990fbc9a56eda42141db463eb` |

No package/maintainer script or host formatter was executed during staging.
No independent package signature check or complete binary audit is claimed.
The [Debian manual](https://manpages.debian.org/testing/hfsprogs/mkfs.hfsplus.8.en.html)
documents `-s`, `-J`, allocation size and numeric root ownership options.

## Independent original bounded inspector

`scripts/inspect-hfsx-fixture.py` reads only primary/alternate volume headers,
the first catalog header node, journal info and the journal's first sector.
It checks exact raw geometry, HFSX/version, unmounted/journaled/non-inconsistent
state, binary (not case-folding) catalog comparison and in-volume, non-overlapping
metadata/journal ranges. It exposes no FinderInfo, journal machine identity or
volume UUID. This narrow profile deliberately does not claim all catalog/allocation
records or copy fidelity.

The existing pinned Apple HFS source at
`124b970fd5390f1c2cd6f985478616a04f6eeb1f`, `core/hfs_format.h` and
`newfs_hfs/makehfs.c:WriteJournalInfo`, defines the packed fields/masks and shows
the fresh formatter setting **internal + need-init flags**, then zeroing the
journal. A need-init journal is not an initialized clean journal. The inspector
reports `FRESH_HFSX_GEOMETRY_WITH_JOURNAL_INIT_REQUIRED`, keeps flash clearance
BLOCKED, and refuses other journal states rather than guessing/clearing flags.

Seven original in-memory fixtures passed after RED on the absent inspector.
The full local suite now passes **296 Python tests**; removing the binary
catalog-comparison guard is caught by its dedicated fixture.
Actual host-format/read-only-fsck behavior has not yet been measured. The next
experiment must use a fresh, identity/ACL-checked regular file and require fsck
to leave the entire fixture hash unchanged; failures/partials remain private.

Private package staging record:
`out/experiments/ios27-userspace-filesystem-tooling-source-01/hfsprogs-private-staging.json`.

## Actual host-only fixture

The source-**1ccbcc3bf380da924aad5ed9dfcc1e43df623b0d** experiment now formatted
only the new **67,108,864-byte regular file**, after ACL/containment/exclusive-
identity and tool-hash checks. The host formatter returned zero without a mount
or driver. The independent inspector observed matching primary/alternate HFSX
headers, 4096-byte blocks/catalog nodes and actual binary catalog comparison.

The fresh internal journal is **524,288 bytes**, not an assumed manual-default
size, with **flags 5 (internal + need-init)** and a zero first sector. Read-only
`fsck.hfsplus -f -n` returned zero with its known clean-output class and left the
entire 64-MiB hash unchanged. See
[reviewed native evidence](2026-12-03-hfsx-host-fixture-local-01.json).

This demonstrates a local userspace formatting/checking route without global
installation. It does **not** prove journal initialization/replay, a populated
root, metadata/content copying, iOS execution or flash readiness. No journal
flag or byte was modified to convert the need-init state into a false clean
journal. All original Apple inputs and the handset remain unchanged.
