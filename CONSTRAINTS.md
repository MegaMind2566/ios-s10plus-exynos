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

The owner explicitly chose **maintain the current limits** after the actual
86,930-object cache diagnosis on 2026-12-02. Keep at most **50,000 declared
objects**, **100,000 traversal visits**, depth **32** and **4 MiB** input.
Do not raise these budgets, introduce a per-file exception, skip the cache check
or substitute a permissive parser to turn the failed acquisition into acceptance.
The known larger cache remains unaccepted; independent investigations must not
be presented as completing that blocked validation or a flash-ready iOS image.
