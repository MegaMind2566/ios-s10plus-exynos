# Complete private root inputs: bounded local acquisition

The owner approved fixed-volume capacity/format checks and a new private
workspace on another suitable disk. D: provides approximately **250 GB free**;
a fresh directory was created with a verified protected owner-only ACL.
No personal/existing files were read/deleted, no disk formatted and no phone
accessed. The private path and marker remain in the ignored
`out/experiments/root-workspace-placement-01/report.json`, not in public records.

The owner also clarified that the existing AI/client plan and connection are
already accounted for. The project still adds **no purchases, paid runner/
storage/services or unverified large-artifact delivery**.

## Separate explicit input stage, not a sparse-reader fallback

`scripts/ios27-root-inputs.py` acquires only the two fixed ZIP-STORED AEA members:

| Component | Fixed member bytes | Maximum 8-MiB body requests |
| --- | ---: | ---: |
| OS | 7,985,954,816 | 952 |
| SystemOS | 2,415,919,104 | 288 |

Body budget: **10,401,873,920 bytes / 1240 requests**, bound to only those exact
two physical spans. Failed requests reserve their budget; there is no automatic
retry. Metadata lookup retains its earlier **24 requests / 16-MiB total /
8-MiB per read** boundary. Fixed paths, entry count, local-header/name/data-offset
bindings, stored sizes/method/flags, exact HTTPS 206/URL/Content-Range and no
proxy/redirect are required. No entire IPSW or other member is requested.

Each private partial requires exact length, CRC32 against the checked ZIP
directory, full SHA384 against the retained manifest, and an independent
full-file disk readback before atomic no-overwrite publication. Failures retain
unaccepted partials. The already accepted small AppOS is copied and rehashed
locally, with **zero additional network requests**.

**272 Python tests** pass locally, including twelve new original root-input
fixtures. They cover the complete inert three-component flow, marker/UTF-8 BOM,
reference/CRC/readback refusal, exact ranges/local offsets, interrupted HTTP,
budgeting and no-overwrite acceptance. Removing the readback gate is caught.
The stored-member references were independently matched to the retained
hash-pinned n104ap Customer Erase manifest before acquisition.

```sh
python3 scripts/ios27-root-inputs.py --workspace <authorized-private-workspace> --batch inputs-01
```

Actual large-component acquisition is next, **not yet completed**. All files
stay local and private. No decryption, image mount/execution, HFS assembly,
helper/identity/bootstrap integration, large cloud upload or handset write is
performed by this stage. Verified input bytes are not a populated root or
flash-ready package.

## First actual transfer: CRC correct, manifest domain unresolved

The actual source-**3bbfdb3** batch failed closed at the OS digest comparison.
It received the complete **7,985,954,816-byte** OS ciphertext in **952 body
ranges**. The ZIP CRC matched **394932163** before the manifest test; metadata
lookup used eight ranges / 11,507 bytes. AppOS's local copy passed. SystemOS
was **not started**.

An independent read-only full-file pass reproduced the transferred SHA384 and
CRC; the first 2148 bytes also match the already pinned OS envelope prefix.
The [reviewed failure](2026-12-03-ios27-root-inputs-failure-01.json) preserves
both unequal digests. The ciphertext remains `.partial`; no accepted OS
filename exists, no guard was removed and no download was retried.

This is not yet evidence that the file is corrupt or that the manifest
references plaintext. The next diagnosed experiment must authenticate/decrypt
the retained AEA and hash the complete output against the **unchanged**
manifest reference. CRC alone must never become root-input acceptance.
Private failure/source/readback records:
`out/experiments/ios27-root-inputs-local-01/` and
`out/experiments/ios27-root-digest-diagnostic-01/`.

## Bounded authenticated digest-domain diagnostic

The same source-pinned **ipsw 3.1.758** Linux x86_64 release was privately staged
on the authorized disk. Archive and official checksum-list digests agree with
GitHub's release metadata; only the executable and unchanged MIT notice were
extracted. The first local 128-MiB member ceiling refused its larger Linux
executable. Retained authenticated archive metadata identifies its exact
**137,090,040-byte** size; the Linux-specific staging uses exactly that size,
not a changed Darwin/probe budget or unrestricted extraction. No redownload,
package/completion/manpage/example-config installation followed.

The [reviewed staging record](2026-12-03-ios27-linux-decoder-staging.json)
contains only hashes/counts/version and key-source metadata. The isolated tool
reported 3.1.758. Source inspection confirms the explicit-PEM path avoids
embedded/online lookup; the pinned envelope contains no embedded encryption
key. The public restore key was fetched through only the already authorized
same-key HTTPS/301 transition, and stays in private files, never command output.

The diagnostic now uses a fresh unaccepted output, isolated home/config/temp,
single-worker bounded-memory settings, a 64-GiB per-file ceiling and one-hour
execution limit. It authenticates root/cluster/segment/padding through the
reviewed pure-Go Linux path, then hashes the complete output. It does not mount
an image, execute Apple programs or touch the phone. The digest-domain hypothesis
is still **UNVERIFIED** until the actual output comparison returns.
