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
