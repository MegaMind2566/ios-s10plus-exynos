# Research constraints

Established 2026-12-02 from the existing safety/evidence floor and the owner's
decision to use a public, separate research repository.

- Preserve unrelated repositories, user changes and exact source/artifact pins.
- Never weaken guards, assertions or tests to obtain a passing result. No new
  suppressions, skipped/deleted tests, fabricated success or placeholder drivers.
- Keep firmware, IPSWs, SDKs/KDKs, generated images, private keys, raw logs,
  partition dumps and identifiers out of Git and public releases.
- Do not publish IMEI, serials, MAC addresses, SIM data, credentials, SSIDs,
  personal filesystem contents or unredacted recordings.
- No flash, wipe, partition/layout, bootloader, radio, NV or EFS change without
  explicit approval for that experiment. The public-repository decision is not
  a hardware-write approval. Preserve EFS/calibration recoverability.
- Require live model/layout verification and a specific rollback method before
  any proposed partition write. Do not assume Samsung supports fastboot boot.
- A source file, successful build, detected driver or running daemon is not
  hardware acceptance. External runtime reports are not our runtime evidence.
- Missing dependencies and unexecuted tests are BLOCKED/NOT RUN, never PASS.
- For new logic, require focused RED/GREEN tests and regression checks.
- Before publication, review every staged file and run `git diff --cached --check`.
- Ignore rules are a convenience, not a security scanner. No CI, coverage,
  complete build or device test is claimed enforced until actually verified.
- Resolve upstream licensing and redistribution boundaries before importing code.

## Confirmed iOS 27 launch-cache analysis budget

On 2026-12-02 the owner initially retained the old limits, then explicitly asked
to raise the code-imposed object ceiling after its origin was clarified.
The authorized budget is now **100,000 declared objects**; keep **100,000
traversal visits**, depth **32** and **4 MiB** input unchanged. The object ceiling
is a project parser budget, not an Apple, Samsung or binary-plist format limit.
Do not raise other budgets, introduce per-file exceptions, skip validation or
substitute a permissive parser. Acceptance still requires actual parsing and all
remaining checks; the new ceiling alone proves neither valid input nor a
flash-ready iOS image.

## Confirmed local APFS inventory budget

On 2026-12-03, after the 250,000-entry OS traversal refused and a separate
diagnostic measured 487,998 declared volume objects, the owner explicitly
approved **750,000 entries**. This changes only the local physical-inventory
entry ceiling. Keep depth 64, 255-byte names, 4096-byte paths/link targets,
16-GiB individual logical files, 64-GiB unique regular data, 128-MiB private
JSONL output, 900-second per-component execution and every integrity/type/
cycle/no-overwrite/privacy gate unchanged. Preserve failed/completed records;
do not rerun SystemOS/AppOS or redownload images for the OS-only continuation.

## Confirmed separate ResourceFork preservation profile

On 2026-12-03, after the complete catalog measured 39,031 ResourceForks totaling
4,670,085,748 bytes, including 765 over the old one-MiB copier cap and a
256,771,285-byte maximum, the owner explicitly approved a **separate profile**
with **512 MiB per fork / 8 GiB aggregate** limits.

Keep the original one-MiB copier, sampler and every existing test unchanged.
Do not split a too-large value into fake independent streams or discard forks
from compression-header observations. The new profile must preserve complete
raw values, retain 256-extent/crypto/identity/geometry/privacy bounds, stream with
bounded buffers, require full independent per-value/index/source readback and
fail closed above either new limit. No mount, HFS mutation, handset action or
additional spending follows from this authorization.

## Confirmed timestamp preservation / runtime precision policy

On 2026-12-03 the owner selected **exact sidecar preservation** with classic HFS
seconds after the native API's reduced precision was explicitly explained.
Retain all original nanosecond values and verify integer reconstruction from
every converted second/remainder. Count conversions; never round/clamp silently
or describe a sidecar as nanosecond-precise HFS runtime metadata. This policy
does not relax any other copy, journal, source-integrity or flash prerequisite.
