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

## Measured OS domain: authenticated plaintext matches unchanged reference

The bounded diagnostic completed at **2026-12-03 01:41:05 UTC**. The pinned
decoder returned zero after its reviewed root/cluster/segment/padding and
output-size checks. The complete **9,265,217,536-byte** output has APFS magic;
full-file disk SHA384 equals exactly the **unchanged** OS manifest reference:
`bb23531277f5ce2cce19b17b75f3e1d66f3c6bb198bf102487ce0c1d3d413cf2c843d2aff2a3d123e5adabdacecf0f88`.

The [reviewed OS result](2026-12-03-ios27-os-digest-domain.json) establishes that
this OS reference covers authenticated plaintext, not its AEA ciphertext.
The original failure, partial and observed ciphertext hash remain preserved;
no expected hash was replaced, no ciphertext-only CRC was accepted as an image,
and no archive bytes were redownloaded.

This does not prove SystemOS's domain/output or every AEA format, an APFS seal/
Apple image signature, root-copy fidelity, hardware runtime or flash readiness.
SystemOS has not yet been acquired. The collector's acceptance path must now
represent ciphertext transport/readback and authenticated plaintext reference
verification as separate gates, with both failures still blocking publication.
Private output remains in the owned diagnostic workspace, not a public artifact.

## Fail-closed transport/domain separation

The correction passes **274 local Python tests**, including the two new domain
fixtures. `acquire_stored` remains a raw-reference-only acceptance route.
The production default collector now returns
`root_authenticated_plaintext_pipeline_required` before creating output or
opening network readers. Do not rerun the original command as an AEA acquisition.

The explicit `transfer_aea_ciphertext` helper retains length/ZIP-CRC/readback
gates, but returns `AWAITING_AUTHENTICATED_PLAINTEXT_REFERENCE`, leaves `.partial`
and never claims manifest acceptance or publishes a component filename.
The next layer must require successful pinned-decoder provenance bound to the
input/output identities plus a complete plaintext manifest match.

The reusable acceptance layer now implements those independent checks with
fresh full-file readbacks, owned-workspace containment and no-overwrite plaintext
publication. Its six original fixture tests reject failed/unpinned/fallback
decoder receipts, another input/output, CRC/size/reference mismatch, changed or
non-APFS plaintext, out-of-workspace paths and intervening destination files.
The receipt records local execution provenance; it is not signed attestation.
The additional SystemOS-only transport fixture verifies that its **288-request**
budget cannot reserve/read OS bytes. **281 local Python tests** pass; a mutation
removing the plaintext manifest comparison is caught. Actual reuse/acquisition
is still next.

The reusable Windows/WSL decoder wrapper has six original boundary fixtures;
**287 local Python tests** now pass. Wrong tool/prefix/CRC, existing outputs,
embedded-key fallback, failed authentication despite an existing output, and a
plaintext manifest mismatch all refuse. The command keeps key bytes out of its
arguments, uses the exact FCS helper and native timeout/resource limits, and
returns a bound proof rather than an accepted image. Removing its zero-exit
authentication gate is caught. Required native timeout/Python files are present.

## Actual OS reuse and first SystemOS authentication

Source **0ad742bbf82f863a7e8e03bd79483684cec1e397** accepted the retained OS after
full input/output readbacks and binding the original diagnostic records. It did
not download OS again. AppOS was copied locally. The first SystemOS-only transfer
completed **2,415,919,104 bytes / 288 body requests**, with ZIP CRC **2243114796**
and matching independent ciphertext readback.

The subsequent source-**4ad5cafb5344eb2c0e41a1993873fc2eaafd12b4** wrapper returned
zero and matched the full **6,178,209,792-byte** SystemOS plaintext against the
unchanged manifest. The separate acceptance layer rehashed ciphertext/plaintext
and published only the private `SystemOS.dmg` name. See the
[reviewed result](2026-12-03-ios27-systemos-digest-domain.json). SystemOS's domain
is therefore independently measured, not copied from the OS assumption.

The next final input-set verifier requires all three receipts and fresh full-file
readbacks; it cannot complete on two accepted components plus pending ciphertext.
Input-set completion is not HFS assembly, copy-fidelity, seal/signature, N104
presentation/helper/bootstrap, runtime or a complete flash package.

The final verifier's two new original fixture tests bring the local suite to
**289 passing tests**. Removing its AEA-receipt gate is caught. The public
SystemOS evidence was checked against retained transfer/decode/readback records
and a separate local recheck of the fixed 2172-byte envelope prefix.

The source-**f9242704ffc314f86a70b3f34311a82fd23d04aa** input-set verifier now
completed fresh full-file readbacks on all three accepted files:
**15,460,204,544 plaintext component bytes**, each matching its unchanged fixed
reference. It fetched no image-body bytes. See
[reviewed final input evidence](2026-12-03-ios27-root-input-set.json).
All input/failure/proof files remain private. This completes the input-integrity
stage only; it is not the requested complete iOS 27 flash package.
