# Audit tasks

- [x] **1. Pinned-source inventory**
  - Acceptance: exact revision, build/firmware dependencies and licence gaps recorded.
  - Verify: Git revision, source-path checks and direct review of build entry points.
  - Files: `docs/development.md`, `SOURCES.md`.
  - Dependencies: none.
- [x] **2. Read-only connection readiness**
  - Acceptance: ADB/USB result recorded; live identity/layout only if actually readable.
  - Verify: bounded transport query, redacted USB summary and allowlisted reads.
  - Files: `docs/evidence/2026-12-02-audit.md`, `README.md`.
  - Dependencies: none; never write to the phone.
- [x] **Checkpoint: no fabricated device or build acceptance**
  - Source claims, local checks and missing inputs remain distinguishable.
- [x] **3. Compatibility and reproducibility assessment**
  - Acceptance: inspect ARM64e, graphics and security boundaries; give a concrete
    go/no-go with blockers and one next action.
  - Verify: cited source paths and reviewed host-only checks where feasible.
  - Files: `docs/development.md`, `docs/evidence/2026-12-02-audit.md`.
  - Dependencies: 1 and 2.
- [x] **4. Publish reviewed audit**
  - Acceptance: no private data, binaries or upstream code staged; remote matches commit.
  - Verify: documentation checks, actual staged diff, whitespace and remote readback.
  - Files: `README.md`, `tasks/todo.md`.
  - Dependencies: 3.

## Result boundaries

Tasks 1-3 are complete as an audit, not a passing build/device acceptance.
The owner confirms Download/Odin, not recovery. Live model/layout reads remain
blocked. Upstream firmware fixture suite: six failures, retained and explained.
The metadata-only macOS runner preflight was subsequently approved on 2026-12-02.

Publication verified: public commit `db959ad2b68f4665c4f6cfa4d139b0d118919d91`;
all 12 project files read back byte-for-byte, with a clean local working tree.

## macOS metadata preflight

- [x] **5. Bounded collector and tests**
  - Acceptance: strict typed readings, no raw command errors/private metadata,
    wrong platform/Xcode and failed/malformed probes reject.
  - Verify: focused RED/GREEN `unittest` suite and a negative control.
  - Files: `scripts/macos-preflight.py`, `tests/test_macos_preflight.py`.
  - Dependencies: approved preflight scope.
  - Local result: 17 tests passed; the deliberately inverted Xcode acceptance
    was caught, then restored. Real Windows execution rejects before host probes.
- [ ] **6. Publish manual workflow**
  - Acceptance: manual-only, pinned checkout, read-only token, no retained
    credentials, installs, builds, inputs or artifact uploads.
  - Verify: workflow lint, boundary tests, staged review and remote source identity.
  - Files: `.github/workflows/macos-preflight.yml`, `README.md`.
  - Dependencies: 5.
  - Local result: 22 project tests passed, actionlint passed; an unknown runner
    label was rejected. Publication and the real run remain pending.
- [ ] **7. Real runner observation**
  - Acceptance: one run's ID, source commit, conclusion and sanitized readings
    recorded; build/device acceptance stays unclaimed.
  - Verify: completed Actions run and public evidence readback.
  - Files: `docs/evidence/2026-12-02-macos-preflight.md`,
    `docs/evidence/2026-12-02-macos-preflight.json`, `docs/development.md`.
  - Dependencies: 6.
