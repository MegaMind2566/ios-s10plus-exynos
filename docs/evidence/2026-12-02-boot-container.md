# Offline BOOT-container progress - 2026-12-02

No complete BOOT package, image delivery, handset write or iOS 27 runtime is
established here. All binary components and raw logs stay in ignored `out/`.

## Retained real components rechecked

`out/experiments/boot-components-01/result.json` records a fresh check of the
actual retained bytes, not a reuse of historical success labels:

- The 4 MiB FD again passed the existing bounded FV/FFS/LZMA inspector. Its
  54-entry inner FV contains exactly the selected 36,864-byte loader; both
  excluded Windows application GUIDs remain absent.
- Firmware, loader and the 112-byte BootShim hashes match the
  [previous build evidence](2026-12-02-efi-firmware.md). Shim magic, alignment and
  `FD_BASE=0xC9000000` / `FD_SIZE=0x400000` fields were checked again.
- The **376,078-byte DTB** matches the exact Git blob in the pinned **board
  overlay**, not the Mu root. SHA256:
  `f64aa61f7cac4366db56011cedee6ade1211f2d14f31d349f0e782870534d5df`.
  This verifies source identity/header length, not live handset compatibility or
  complete per-file licence clearance.

The initial source-recheck attempts failed and were not accepted: two detached
source repositories lacked their empty `.git/refs` directories, causing normal
Git discovery to fall through to the parent repository. Only those empty metadata
directories were recreated; no tracked source bytes or refs were changed.
An initial DTB lookup also used the wrong source repository. Final comparisons
use explicit Git directories and immutable object revisions. No blanket
clean-checkout claim is made for the Mu source's uninitialized submodule paths.

## Real Android prefix, not a complete image

After reviewing the entire pinned `Resources/Scripts/mkbootimg.py`, its workspace
bytes were compared with the Mu Git blob before execution. Its Apache 2.0 notice
remains with the source. It ran with only the real concatenated shim/FD/DTB,
empty ramdisk, Android header v1, 2048-byte pages and board `beyond2lte`.
No signing/key/tool integration or device command was used.

Result: **4,573,184-byte `android-prefix.component`**, command exit 0.
The component's **4,570,494 bytes**, exact load-address/header fields, board,
empty command lines/recovery fields, SHA-1 legacy image ID and all padding were
independently checked. SHA-1 is a legacy format field, not an authenticity claim.

- Android component SHA256:
  `5ae2c709a2d7fbcb4c6ceebc266c13be00c42b961df3a35c12195ba22f36e41c`.
- Prefix SHA256:
  `1e416c7b78c302a8f84d2a630a8c9ada07bef998691ca3b4e9931f8c4b21c991`.
- The future trailer would begin at offset **4,573,184** and require another
  **320 + actual kernel length** bytes. No BOOT capacity is inferred.

This file deliberately has a `.component` name, no XNU trailer and no flash
archive. The kernel is not available locally. Native runner validation does not
automatically deliver bytes, and the current workflow exports no binaries.

## Independent inspector and tests

The original pure function `scripts/inspect-boot.py:inspect` checks the audited
unpersonalized Android-v1 / B2LXNU02 container independently of the pack command.
It requires expected component/payload SHA256s, bounds the complete file, checks
header fields/image ID/padding and refuses unknown profile/personalization,
payload lengths, wrong ARM64 Mach-O file kind or digest mismatches. Seed bytes
are never returned. Supplied capacity is only an offline arithmetic comparison;
every success still reports runtime NOT_RUN and flash clearance BLOCKED.

It does **not** replace actual EFI Mach-O parsing or embedded-loader inspection.
No synthetic fixture is a kernel, package or hardware acceptance. RED initially
failed because the inspector was absent; eight focused tests now pass. An initial
length-guard mutation was rejected by the digest check and exposed a missing
matching-hash case. The new matching-hash/trailing-byte test detects that mutation.
The full local suite passed **123 tests**, zero skipped. Existing workflows and
native-build flags were not changed by this container slice.

## Current hardware observation

A bounded, read-only Windows query at **11:03:13 UTC** found **zero** present
interfaces matching the previous Samsung Download-mode prefix. No identifier or
raw listing was published. This does not exclude another connection mode.
Live model, firmware, unlock state, layout/BOOT capacity and a concrete recovery
route remain unverified. No mode/driver change, flash, wipe or partition write.
