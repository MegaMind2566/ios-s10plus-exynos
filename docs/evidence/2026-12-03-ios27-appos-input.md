# Explicit private AppOS input acquisition

The three-component metadata check found a small **16-MiB AppOS** member,
ZIP-DEFLATED to **8,962,415 bytes**, unlike the two large STORED OS/SystemOS
members. This separate local input slice explicitly supports that component;
it does not weaken the existing sparse SystemOS reader or fetch the full IPSW.

The original standard-library reader pins the fixed restore URL/size, exact
member path, local-header offset, compressed/logical lengths, compression method,
entry count and retained BuildManifest SHA384:
`2ba33eb6964dba7ac3a139ba8946e1ead45e1e4ae373bfcc2f27c72b3dc29bfe5a1ad5898cb2dc1ba90be40e063dc5e7`.

The range boundary retains **24 requests / 16 MiB aggregate / 8 MiB per read**,
exact HTTPS 206/URL/Content-Range/identity encoding, no proxy/redirect and no
whole-archive request. Failed requests reserve their budget too.

Selected-member DEFLATE is streamed in at most one-MiB chunks to a fresh private
partial file. Exact length, the standard reader's complete CRC check and full
SHA384 must pass before atomic no-overwrite publication using an owned hardlink.
An intervening destination file is retained, not replaced. Failed partials stay
unaccepted for diagnosis. No image is mounted/executed or publicly exported.

**260 Python tests** pass locally, including nine original AppOS fixtures for
DEFLATE, CRC, complete-digest refusal, output isolation, failed-request budgeting
and atomic no-overwrite behavior. Removing the digest gate was caught. Workflow
lint remains clean; the earlier 31 Go checks are unchanged and not recounted.

```sh
python3 scripts/ios27-appos-input.py --output out/experiments/ios27-appos-input-01
```

Actual component acquisition is **NOT RUN** until a hash-verified local receipt
exists. Image signature/APFS seal validation, complete root assembly, host
scratch/storage/delivery capacity, ownership/link fidelity, runtime and flashing
remain separate requirements. No large Actions artifact or release is enabled.

## Completed local component acquisition

Source **75ffb5ffb2c4daaac5c569bc9eb78ec351e36f7e** acquired the fixed component
locally at **2026-12-02 23:46 UTC** (recorded December 3).
It fetched **8,973,867 bytes in 19 ranges**, inside the unchanged budgets.
The complete **16,777,216-byte** output passed ZIP CRC, exact size and retained
manifest SHA384. An independent local full-file readback reproduced that digest.

The [reviewed receipt](2026-12-03-ios27-appos-local-01.json) reports APFS container
magic and no UDIF footer: these exact bytes are a raw APFS-shaped component,
not an already mounted/copied root. Its signature/seal and filesystem content/
metadata fidelity have not been validated. No image was executed, mounted,
uploaded or added to Git, and no phone accessed.

Private bytes: `out/experiments/ios27-appos-input-01/AppOS.dmg`.
Private acquisition/source/readback records:
`out/experiments/ios27-appos-acquisition-01/`.
The partial filename is absent after successful acceptance.

## Full-root storage boundary

A separate read-only query of only the current workspace filesystem found
**9,694,375,936 free bytes**; the three compressed root inputs alone total
**10,410,836,335 bytes**, before decrypted images and populated-root staging.
This does not prove that every possible streaming strategy is impossible, but
a complete local root/scratch/delivery plan is not established by this input.
No other host volume or personal directory was enumerated and no file deleted.
Private capacity record: `out/experiments/root-workspace-capacity-01/`.

Standard public runner compute is free under the inspected
[GitHub billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions);
this must not be generalized into an unverified claim that large artifact
storage/delivery is free. No new large artifact, paid runner/storage, repository
deletion or broad local cleanup is enabled.
