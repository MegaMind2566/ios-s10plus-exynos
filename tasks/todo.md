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
Next proposed scope is a metadata-only macOS runner preflight; approval pending.

Publication verified: public commit `db959ad2b68f4665c4f6cfa4d139b0d118919d91`;
all 12 project files read back byte-for-byte, with a clean local working tree.
