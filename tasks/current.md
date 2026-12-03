# Active work checkpoint — 2026-12-03

## Goal and constraints

Continue through a complete experimental iOS 27 flash package for the owner's
SM-G975F/DS, not merely a kernel. No handset flash has occurred. The owner
permits losing Android/user data but target/layout, matched bytes and working
restoration remain write gates. Preserve EFS/calibration and all privacy rules.

Existing AI/client plan and connection are accounted for. No additional
purchases, paid runner/storage/services or unverified large-artifact delivery.
No subagents unless the owner explicitly requests them.

## Accepted results

- Guarded kernel build: run **46990867898**, source **1172bda0dd284ea8654ac3ebaeee22f77a64811c**;
  251 native Python tests, fatal sanitized original C tests, full XNU build and
  ten-segment EFI acceptance. Kernel SHA256:
  `ec384cfa2c67a4096d44ec1bd1334852eea5dc353d6e588a37bc4abe0b33b5e5`.
  Same 18,978,872-byte length as older kernels, different identity.
- Kernel profile `kernel-only-ios27-spawn-guarded` retains older pinned XNU,
  SDK target 26.5/Darwin 25.5.0 and bootstrap exclusion. Known legacy policy
  subset only; unknown policy/options/sanitizer requests refuse.
- No guarded kernel was delivered locally or packaged. Local BOOT/TAR still
  uses the original baseline, not either newer derivative. Never flash it as
  the completed iOS 27 outcome.
- Fixed comparison input: **27.2 / 24B119 / iPhone12,1 / n104ap**.
  AppOS 16-MiB raw APFS-shaped component privately acquired; CRC, manifest
  SHA384 and independent local readback passed. No mount/signature/seal claim.
- Current complete-input code has **272 passing local Python tests** and clean
  workflow lint. Earlier 31 Go checks are separate, not recounted as native
  full-input tests.

## Active background acquisition

- Script: `scripts/ios27-root-inputs.py`, source **3bbfdb3**.
- Private request/result location: `out/experiments/ios27-root-inputs-local-01/`.
- The collector runs in this session's background shell; wait for its automatic
  completion notification rather than polling.
- Authorized D: workspace has about 250 GB free and verified owner-only ACL.
  Exact private path is only in
  `out/experiments/root-workspace-placement-01/report.json`.
- Batch `inputs-01` copies the existing AppOS locally, then reads only the two
  fixed STORED OS/SystemOS AEA spans: 10,401,873,920 body bytes, 1240 requests,
  at most 8 MiB each. Metadata has its unchanged separate small budget.
- Acceptance requires exact length, ZIP CRC, manifest SHA384 and independent
  disk readback. Partials stay unaccepted; no automatic retry or output reuse.
  No decryption, mount, Apple execution, phone write or cloud artifact upload.

## Next actions

1. On acquisition completion, inspect the retained report, source receipt,
   all three accepted files and independent readback evidence. Diagnose a
   failure before retrying; retain the failed batch.
2. Plan/implement bounded local decryption and filesystem/presentation
   inspection only after input-byte acceptance. Preserve exact FCS rules and
   keep key material private; never execute extracted Apple programs.
3. Then establish root-copy fidelity, coherent N104/helper/loader/bootstrap
   contracts, a real Journaled case-sensitive HFS+ image, private zero-spend
   delivery and complete matched packaging.
4. Resolve live raw layout/FRP-KG and restoration transport before any write.

## Relevant host/tool limits

- Existing WSL capability-only probe found no advertised HFS+ filesystem,
  standard-path module, `mkfs.hfsplus` or `fsck.hfsplus`. Loop-control presence
  alone is not HFS support. No module/root escalation/mount was attempted.
- Standard public macOS runner compute is verified free. Do not infer free
  large artifact storage/delivery from that fact.
- Official Go index inspected for optional local Linux reader tooling:
  `go1.27.4.linux-amd64.tar.gz`, 70,680,823 bytes, SHA256
  `7226736c2339719cda28fbf3a54d71aa63bcefe376e98cef00034268dab24840`.
  Not yet downloaded or executed. Pinned AEA Reader `Size`/`ReadAt` interfaces
  were source-checked; do not assume a local decoder already exists.
- Baseline loader/helper presentation still refers to iPhone17,2/D94/23G90.
  Do not change only strings or infer N104 artwork/timing traits without input
  evidence.

For detailed commands/pins/dated results read `docs/development.md`, `SOURCES.md`
and `docs/evidence/`; read `README.md`, `SPEC.md`, `CONSTRAINTS.md` and actual
working-tree state before resuming.
