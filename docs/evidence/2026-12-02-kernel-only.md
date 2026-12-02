# Kernel-only source preparation - 2026-12-02

**Result: actual pinned source preparation succeeds without the private iOS
payload. Kernel/firmware build, packaging and phone runtime remain NOT_RUN.**

[Structured evidence](2026-12-02-kernel-only.json) |
[Usage and limitations](../development.md#kernel-only-preparer-implemented---2026-12-02)

The owner approved implementation and necessary future flashing with no spending.
This experiment did not need a phone operation, paid service or Apple binary.
The conditional flash authorization does not supply the missing image, live
model/layout or rollback prerequisites.

## Code and real inputs

- Original preparer: `scripts/prepare-kernel.py`, implementation commit
  `6e2252e0833cdb06fa5042d18e7a6097b7ca568b`.
- Port: `9c6bae4dab4345ff537b1fc2c9de90ae01362c4b`.
- Public XNU: `ac9718fb1af618d5ce8678d0dc6e8a58f252216f`, with its licence retained.
- A separate local LF port checkout avoided Windows CRLF conversion; the
  original audit checkout was not normalized, reset or edited.
- Final invocation:

```sh
python scripts/prepare-kernel.py --profile kernel-only \
  --port-source out/sources/b2l-9c6bae4d \
  --xnu-source out/sources/xnu-ac9718fb \
  --output out/prepared/kernel-only-02
```

The final receipt reports **PREPARED, 59 patches applied and 127 copied files**.
The shared compile-time header disables both seeder and exec-cache paths, without
inventing a payload or readiness provider. No generator, Objective-C compiler,
signer or image reader was invoked. The private payload header is absent.
The original bootstrap entry point was not modified or executed.

Inputs remained clean and unchanged. Attempting to reuse the real final output
returned exit status 1 / `output_exists`, with its receipt and prepared bytes
unchanged. Preparation output and its source checkouts remain under ignored
`out/`; the original audit checkout remains under ignored `upstream/`.
The receipt SHA256 and the compact, sorted-JSON patch-list digest are in the
structured record, along with hashes of the three profile-modified/generated files.

## Tests and checks

- **42 project tests passed locally; zero skipped.** Twenty new tests cover
  transformations, real local Git fixtures and command boundaries.
- RED/GREEN included the missing implementation, then a stale final-byte receipt
  hash and immutable-tree inventory behavior. All were fixed; no assertion,
  failure gate or pre-existing upstream test was removed.
- A deliberately bootstrap-enabled header was caught by the unit negative control.
- GCC 13.3.0 in WSL preprocessed actual include/call blocks extracted from the
  prepared persona/exec files. Both kernel-only probes returned 0; bootstrap-enabled
  negative controls each returned 1 through error-only canary headers.
- The persona host-test macro was **not** defined. No fake Apple types, payload
  arrays or readiness function supplied missing production interfaces.
- The final preparation followed a pin-inventory hardening change. Its three
  profile-file hashes exactly match the earlier preprocessed bytes.

These are **feature-edge probes, not complete kernel translation units or a
kernel link**. Missing SDK/KDK headers keep those checks BLOCKED. The initial
probe-construction script hit an implicit Windows CP1252 decode error before
preprocessing; explicit UTF-8 corrected that probe without changing prepared bytes.
The six earlier upstream UEFI-fixture failures remain unresolved and separate.

## Remaining boundary

The private-image coupling is removed for this separate source-preparation route,
not for every upstream build path. Apple SDK/KDK provenance, generic-arm64
`cc_kext`, staged providers/firehose, firmware pins and licensing remain open.
No installable image exists, so no flash was necessary or attempted.

No new Actions job, paid operation, SDK/KDK download, image build or device query
ran. The prior 22-test macOS metadata job is historical; this 42-test result is local.
